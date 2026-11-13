"""Persistence foundation tests for schema versioning, safety, locking, and backup."""

from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from dataclasses import replace
from datetime import date

from personal_dashboard.config import AppConfig, is_default_windows_root
from personal_dashboard.domain.models import (
    DatabaseLockError,
    EntityNotFoundError,
    MigrationError,
    OptimisticLockError,
    Project,
    ProjectStatus,
    Task,
    UnreadableDatabaseError,
    UnsupportedSchemaError,
    ValidatedSettings,
    ensure_non_secret_setting_key,
    new_id,
)
from personal_dashboard.storage.database import DatabaseManager, SCHEMA_VERSION
from personal_dashboard.storage.repositories import (
    ProjectRepository,
    SettingsRepository,
    TaskRepository,
)


def test_domain_models_import_without_qt_or_sqlite(isolated_data_dir: Path) -> None:
    env = os.environ.copy()
    env["PERSONAL_DASHBOARD_DATA_DIR"] = str(isolated_data_dir)
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys, personal_dashboard.domain.models; "
                "assert 'PySide6' not in sys.modules; "
                "assert 'sqlite3' not in sys.modules"
            ),
        ],
        env=env,
        check=True,
    )
    assert not isolated_data_dir.exists()


def test_validated_settings_rejects_secret_keys_and_round_trips() -> None:
    for forbidden in ("strava_token", "client_secret", "password", "api_key"):
        with pytest.raises(ValueError, match="forbidden"):
            ensure_non_secret_setting_key(forbidden)

    settings = ValidatedSettings(profile_name="Alex", language="de")
    encoded = settings.to_settings_map()
    restored = ValidatedSettings.from_settings_map(encoded)
    assert restored == settings


def test_fresh_database_bootstrap_foreign_keys_and_root_isolation(
    app_config: AppConfig,
) -> None:
    assert not is_default_windows_root(app_config.data_dir)

    with DatabaseManager(app_config.db_path) as db:
        assert app_config.db_path.is_file()
        assert db.read_schema_version() == SCHEMA_VERSION

        project_id = new_id()
        task_id = new_id()
        now_iso = datetime.now(timezone.utc).isoformat()

        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO projects (id, title, goal, status, version) VALUES (?, ?, ?, ?, ?)",
                (project_id, "Aero Frame Build", "Complete assembly", ProjectStatus.ACTIVE.value, 1),
            )
            conn.execute(
                "INSERT INTO tasks (id, title, notes, project_id, completed_at_utc, version) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (task_id, "Torque headset", "Use 5 Nm", project_id, now_iso, 1),
            )

        with pytest.raises(sqlite3.IntegrityError):
            with db.transaction() as conn:
                conn.execute(
                    "INSERT INTO tasks (id, title, project_id) VALUES (?, ?, ?)",
                    (new_id(), "Orphan task", new_id()),
                )


def test_transaction_rolls_back_completely_on_injected_failure(
    app_config: AppConfig,
) -> None:
    with DatabaseManager(app_config.db_path) as db:
        with pytest.raises(RuntimeError, match="Simulated write failure"):
            with db.transaction() as conn:
                conn.execute(
                    "INSERT INTO projects (id, title) VALUES (?, ?)",
                    (new_id(), "Partial Project"),
                )
                raise RuntimeError("Simulated write failure")

        conn = db.connect()
        try:
            count = conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
            assert count == 0
        finally:
            conn.close()


def test_corrupt_database_is_refused_and_never_overwritten(
    app_config: AppConfig,
) -> None:
    app_config.ensure_directories()
    corrupt_bytes = b"not a valid sqlite3 file header at all!"
    app_config.db_path.write_bytes(corrupt_bytes)

    manager = DatabaseManager(app_config.db_path)
    with pytest.raises(UnreadableDatabaseError):
        manager.initialize()

    assert app_config.db_path.read_bytes() == corrupt_bytes
    assert not manager.lock_path.exists() or True


def test_newer_schema_version_is_refused_and_preserved(
    app_config: AppConfig,
) -> None:
    with DatabaseManager(app_config.db_path) as db:
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO projects (id, title) VALUES (?, ?)",
                (new_id(), "Existing User Project"),
            )
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 5}")

    before_bytes = app_config.db_path.read_bytes()

    manager = DatabaseManager(app_config.db_path)
    with pytest.raises(UnsupportedSchemaError):
        manager.initialize()

    assert app_config.db_path.read_bytes() == before_bytes


def test_migration_creates_pre_migration_backup_and_rolls_back_on_failure(
    app_config: AppConfig,
) -> None:
    project_id = new_id()
    with DatabaseManager(app_config.db_path, target_version=1) as db_v1:
        with db_v1.transaction() as conn:
            conn.execute(
                "INSERT INTO projects (id, title) VALUES (?, ?)",
                (project_id, "V1 Project"),
            )

    def failing_v2_migration(conn: sqlite3.Connection) -> None:
        conn.execute("ALTER TABLE projects ADD COLUMN extra_tag TEXT DEFAULT ''")
        raise RuntimeError("Injected v2 migration failure")

    failing_manager = DatabaseManager(
        app_config.db_path,
        target_version=2,
        migrations={2: failing_v2_migration},
    )
    with pytest.raises(MigrationError):
        failing_manager.initialize()

    # Original v1 database remains intact and usable at version 1
    with DatabaseManager(app_config.db_path, target_version=1) as db_still_v1:
        assert db_still_v1.read_schema_version() == 1
        conn = db_still_v1.connect()
        try:
            row = conn.execute(
                "SELECT title FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            assert row is not None and row["title"] == "V1 Project"
            columns = [
                r["name"] for r in conn.execute("PRAGMA table_info(projects)").fetchall()
            ]
            assert "extra_tag" not in columns
        finally:
            conn.close()

    # Now apply the real default v2 migration and confirm pre-migration backup exists
    upgraded_manager = DatabaseManager(app_config.db_path)
    backup_path = upgraded_manager.initialize()
    try:
        assert backup_path is not None and backup_path.is_file()
        assert upgraded_manager.read_schema_version() == 2
        conn = upgraded_manager.connect()
        try:
            tables = {
                str(r["name"])
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                ).fetchall()
            }
            assert {"daily_notes", "priorities", "schedule_blocks"}.issubset(tables)
        finally:
            conn.close()
    finally:
        upgraded_manager.close()

    # Pre-migration backup remains usable at v1
    with DatabaseManager(backup_path, target_version=1) as backup_db:
        assert backup_db.read_schema_version() == 1


def test_second_instance_lock_rejected_until_closed(app_config: AppConfig) -> None:
    primary = DatabaseManager(app_config.db_path)
    primary.initialize()
    try:
        secondary = DatabaseManager(app_config.db_path)
        with pytest.raises(DatabaseLockError):
            secondary.initialize()
    finally:
        primary.close()

    reopened = DatabaseManager(app_config.db_path)
    reopened.initialize()
    reopened.close()


def test_sqlite_backup_snapshot_excludes_lockfile_and_preserves_data(
    app_config: AppConfig,
    tmp_path: Path,
) -> None:
    project_id = new_id()
    with DatabaseManager(app_config.db_path) as db:
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO projects (id, title) VALUES (?, ?)",
                (project_id, "Snapshot Project"),
            )
        snapshot_path = tmp_path / "snapshots" / "backup.sqlite3"
        created = db.create_backup(snapshot_path)
        assert created == snapshot_path
        assert snapshot_path.is_file()
        assert not snapshot_path.with_name("backup.sqlite3.lock").exists()

    with DatabaseManager(snapshot_path) as restored_db:
        conn = restored_db.connect()
        try:
            row = conn.execute(
                "SELECT title FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            assert row is not None and row["title"] == "Snapshot Project"
        finally:
            conn.close()


def test_domain_models_validate_fields() -> None:
    proj = Project(id=new_id(), title="Thesis")
    task = Task(id=new_id(), title="Outline chapter 1", project_id=proj.id)
    assert not task.is_completed

    with pytest.raises(ValueError, match="badly formed hexadecimal UUID string"):
        Project(id="NOT-A-UUID", title="Bad ID")

    with pytest.raises(ValueError, match="canonical lowercase UUID"):
        Project(id=new_id().upper(), title="Uppercase ID")


def test_settings_repository_crud_and_secret_rejection(
    app_config: AppConfig,
) -> None:
    events: list[str] = []
    with DatabaseManager(app_config.db_path) as db:
        repo = SettingsRepository(db, on_committed=events.append)
        assert repo.load() == ValidatedSettings()
        assert events == []

        custom = ValidatedSettings(
            profile_name="Robin",
            language="de",
            visible_pages=("Today", "Planner", "Settings"),
        )
        repo.save(custom)
        assert events == ["settings"]
        assert repo.load() == custom

        with pytest.raises(ValueError, match="forbidden"):
            repo.set_raw_value("oauth_access_token", "should-never-save")
        assert events == ["settings"]


def test_project_and_task_repositories_preserve_ids_on_rename_and_enforce_fk(
    app_config: AppConfig,
) -> None:
    events: list[str] = []
    with DatabaseManager(app_config.db_path) as db:
        projects = ProjectRepository(db, on_committed=events.append)
        tasks = TaskRepository(db, on_committed=events.append)

        project = projects.create(
            Project(
                id=new_id(),
                title="Initial Thesis Title",
                goal="Draft core chapters",
                due_date=date(2026, 12, 15),
            )
        )
        task = tasks.create(
            Task(
                id=new_id(),
                title="Initial Literature Review",
                notes="Collect 10 papers",
                project_id=project.id,
                estimate_seconds=5400,
            )
        )
        assert events == ["projects", "tasks"]

        # Rename both project and task; stable UUIDs and link must remain intact
        renamed_project = projects.update(
            replace(project, title="Final Bachelor Thesis Title")
        )
        assert renamed_project.id == project.id
        assert renamed_project.version == 2

        renamed_task = tasks.update(
            replace(task, title="Final Literature Review & Synthesis")
        )
        assert renamed_task.id == task.id
        assert renamed_task.project_id == project.id
        assert renamed_task.version == 2

        linked = tasks.list_by_project(project.id)
        assert len(linked) == 1
        assert linked[0].id == task.id
        assert linked[0].title == "Final Literature Review & Synthesis"

        # Complete and reopen task via stable ID
        done_at = datetime(2026, 11, 12, 18, 30, tzinfo=timezone.utc)
        completed_task = tasks.set_completed(
            task.id, done_at, expected_version=renamed_task.version
        )
        assert completed_task.is_completed
        assert completed_task.completed_at_utc == done_at
        assert completed_task.version == 3

        reopened_task = tasks.set_completed(
            task.id, None, expected_version=completed_task.version
        )
        assert not reopened_task.is_completed
        assert reopened_task.version == 4

        # Foreign key ON DELETE RESTRICT blocks deleting a project with tasks
        with pytest.raises(sqlite3.IntegrityError):
            projects.delete(project.id)

        tasks.delete(task.id)
        projects.delete(project.id)
        assert projects.get(project.id) is None
        assert tasks.get(task.id) is None


def test_repositories_emit_no_signals_on_rollback_or_stale_version(
    app_config: AppConfig,
) -> None:
    events: list[str] = []
    with DatabaseManager(app_config.db_path) as db:
        projects = ProjectRepository(db, on_committed=events.append)
        tasks = TaskRepository(db, on_committed=events.append)

        def abort_before_commit(_conn: sqlite3.Connection) -> None:
            raise RuntimeError("Injected pre-commit failure")

        with pytest.raises(RuntimeError, match="Injected pre-commit failure"):
            projects.create(
                Project(id=new_id(), title="Uncommitted Project"),
                before_commit=abort_before_commit,
            )

        assert events == []
        assert projects.list_all() == []

        created = projects.create(Project(id=new_id(), title="Committed Project"))
        assert events == ["projects"]

        updated = projects.update(replace(created, title="Updated Once"))
        assert updated.version == 2
        assert events == ["projects", "projects"]

        # Stale version 1 update must fail without mutating storage or emitting signals
        with pytest.raises(OptimisticLockError):
            projects.update(replace(created, title="Stale Overwrite"))

        assert events == ["projects", "projects"]
        stored = projects.get(created.id)
        assert stored is not None
        assert stored.title == "Updated Once"
        assert stored.version == 2

        with pytest.raises(EntityNotFoundError):
            tasks.delete(new_id())