"""Parameterized SQLite repositories with post-commit change notifications.

All writes commit atomically before notifying observers.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime, timezone
import json
import sqlite3
from typing import Any

from personal_dashboard.domain.models import (
    EntityNotFoundError,
    OptimisticLockError,
    Project,
    ProjectStatus,
    Task,
    ValidatedSettings,
    ensure_non_secret_setting_key,
    new_id,
    validate_id,
)
from personal_dashboard.domain.planning import (
    DailyNote,
    PriorityItem,
    ScheduleBlock,
    ScheduleOverlapError,
    compute_carry_over_task_ids,
    find_overlapping_blocks,
    local_day_range_utc,
    resolve_priority_slot,
    validate_block_times,
    week_bounds_local,
)
from personal_dashboard.storage.database import DatabaseManager

ChangeCallback = Callable[[str], None]
PreCommitHook = Callable[[sqlite3.Connection], None]


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _format_optional_date(value: date | None) -> str | None:
    return None if value is None else value.isoformat()


def _parse_optional_date(raw: str | None) -> date | None:
    return None if raw is None else date.fromisoformat(raw)


def _format_optional_utc(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        raise ValueError("UTC timestamp must be timezone-aware.")
    return value.astimezone(timezone.utc).isoformat()


def _parse_optional_utc(raw: str | None) -> datetime | None:
    if raw is None:
        return None
    parsed = datetime.fromisoformat(raw)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


class _BaseRepository:
    """Shared transaction, observer, and test-hook plumbing for repositories."""

    def __init__(
        self,
        db: DatabaseManager,
        *,
        on_committed: ChangeCallback | None = None,
    ) -> None:
        self._db = db
        self._on_committed = on_committed

    def _notify_committed(self, topic: str) -> None:
        if self._on_committed is not None:
            self._on_committed(topic)


class SettingsRepository(_BaseRepository):
    """Persists validated, non-secret application settings in SQLite."""

    def load(self) -> ValidatedSettings:
        """Load validated settings from SQLite, falling back to defaults when empty."""
        conn = self._db.connect()
        try:
            rows = conn.execute(
                "SELECT key, value_json FROM settings ORDER BY key ASC"
            ).fetchall()
        finally:
            conn.close()

        entries = {str(row["key"]): str(row["value_json"]) for row in rows}
        return ValidatedSettings.from_settings_map(entries)

    def save(
        self,
        settings: ValidatedSettings,
        *,
        updated_at_utc: datetime | None = None,
        before_commit: PreCommitHook | None = None,
    ) -> ValidatedSettings:
        """Persist validated settings atomically and notify after commit."""
        encoded = settings.to_settings_map()
        timestamp_str = _format_optional_utc(
            _utc_now() if updated_at_utc is None else updated_at_utc
        )
        assert timestamp_str is not None

        with self._db.transaction() as conn:
            for key, value_json in encoded.items():
                conn.execute(
                    """
                    INSERT INTO settings (key, value_json, updated_at_utc)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value_json = excluded.value_json,
                        updated_at_utc = excluded.updated_at_utc
                    """,
                    (key, value_json, timestamp_str),
                )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("settings")
        return settings

    def set_raw_value(
        self,
        key: str,
        value: Any,
        *,
        updated_at_utc: datetime | None = None,
    ) -> None:
        """Store a single non-secret JSON value; rejects credential-like keys."""
        safe_key = ensure_non_secret_setting_key(key)
        encoded = json.dumps(value, ensure_ascii=False)
        timestamp_str = _format_optional_utc(
            _utc_now() if updated_at_utc is None else updated_at_utc
        )
        assert timestamp_str is not None

        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO settings (key, value_json, updated_at_utc)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value_json = excluded.value_json,
                    updated_at_utc = excluded.updated_at_utc
                """,
                (safe_key, encoded, timestamp_str),
            )

        self._notify_committed("settings")


class ProjectRepository(_BaseRepository):
    """Parameterized persistence for personal projects."""

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Project:
        return Project(
            id=str(row["id"]),
            title=str(row["title"]),
            goal=str(row["goal"]),
            due_date=_parse_optional_date(row["due_date"]),
            status=ProjectStatus(str(row["status"])),
            version=int(row["version"]),
        )

    def create(
        self,
        project: Project,
        *,
        before_commit: PreCommitHook | None = None,
    ) -> Project:
        """Insert a new project at version 1 and notify after commit."""
        created = replace(project, version=1)
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO projects (id, title, goal, due_date, status, version)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    created.id,
                    created.title,
                    created.goal,
                    _format_optional_date(created.due_date),
                    created.status.value,
                    created.version,
                ),
            )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("projects")
        return created

    def get(self, project_id: str) -> Project | None:
        """Return a project by stable ID, or None if not found."""
        validate_id(project_id, "project_id")
        conn = self._db.connect()
        try:
            row = conn.execute(
                """
                SELECT id, title, goal, due_date, status, version
                FROM projects
                WHERE id = ?
                """,
                (project_id,),
            ).fetchone()
        finally:
            conn.close()

        return None if row is None else self._row_to_project(row)

    def list_all(self, *, include_archived: bool = True) -> list[Project]:
        """Return all persisted projects ordered by title and ID."""
        conn = self._db.connect()
        try:
            if include_archived:
                rows = conn.execute(
                    """
                    SELECT id, title, goal, due_date, status, version
                    FROM projects
                    ORDER BY title COLLATE NOCASE ASC, id ASC
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, title, goal, due_date, status, version
                    FROM projects
                    WHERE status != ?
                    ORDER BY title COLLATE NOCASE ASC, id ASC
                    """,
                    (ProjectStatus.ARCHIVED.value,),
                ).fetchall()
        finally:
            conn.close()

        return [self._row_to_project(row) for row in rows]

    def update(
        self,
        project: Project,
        *,
        before_commit: PreCommitHook | None = None,
    ) -> Project:
        """Update an existing project using optimistic version checking."""
        next_version = project.version + 1
        with self._db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE projects
                SET title = ?, goal = ?, due_date = ?, status = ?, version = ?
                WHERE id = ? AND version = ?
                """,
                (
                    project.title,
                    project.goal,
                    _format_optional_date(project.due_date),
                    project.status.value,
                    next_version,
                    project.id,
                    project.version,
                ),
            )
            if cursor.rowcount == 0:
                exists = conn.execute(
                    "SELECT 1 FROM projects WHERE id = ?", (project.id,)
                ).fetchone()
                if exists is None:
                    raise EntityNotFoundError(f"Project {project.id} does not exist.")
                raise OptimisticLockError(
                    f"Project {project.id} version conflict (expected {project.version})."
                )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("projects")
        return replace(project, version=next_version)

    def delete(self, project_id: str) -> None:
        """Delete a project if no tasks reference it (enforced by foreign key)."""
        validate_id(project_id, "project_id")
        with self._db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM projects WHERE id = ?",
                (project_id,),
            )
            if cursor.rowcount == 0:
                raise EntityNotFoundError(f"Project {project_id} does not exist.")

        self._notify_committed("projects")


class TaskRepository(_BaseRepository):
    """Parameterized persistence for shared personal tasks."""

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        return Task(
            id=str(row["id"]),
            title=str(row["title"]),
            notes=str(row["notes"]),
            project_id=None if row["project_id"] is None else str(row["project_id"]),
            due_date=_parse_optional_date(row["due_date"]),
            estimate_seconds=(
                None
                if row["estimate_seconds"] is None
                else int(row["estimate_seconds"])
            ),
            completed_at_utc=_parse_optional_utc(row["completed_at_utc"]),
            version=int(row["version"]),
        )

    def create(
        self,
        task: Task,
        *,
        before_commit: PreCommitHook | None = None,
    ) -> Task:
        """Insert a new task at version 1 and notify after commit."""
        created = replace(task, version=1)
        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO tasks (
                    id, title, notes, project_id, due_date,
                    estimate_seconds, completed_at_utc, version
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created.id,
                    created.title,
                    created.notes,
                    created.project_id,
                    _format_optional_date(created.due_date),
                    created.estimate_seconds,
                    _format_optional_utc(created.completed_at_utc),
                    created.version,
                ),
            )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("tasks")
        return created

    def get(self, task_id: str) -> Task | None:
        """Return a task by stable ID, or None if not found."""
        validate_id(task_id, "task_id")
        conn = self._db.connect()
        try:
            row = conn.execute(
                """
                SELECT id, title, notes, project_id, due_date,
                       estimate_seconds, completed_at_utc, version
                FROM tasks
                WHERE id = ?
                """,
                (task_id,),
            ).fetchone()
        finally:
            conn.close()

        return None if row is None else self._row_to_task(row)

    def list_by_project(self, project_id: str) -> list[Task]:
        """Return all tasks linked to *project_id* by stable foreign key."""
        validate_id(project_id, "project_id")
        conn = self._db.connect()
        try:
            rows = conn.execute(
                """
                SELECT id, title, notes, project_id, due_date,
                       estimate_seconds, completed_at_utc, version
                FROM tasks
                WHERE project_id = ?
                ORDER BY title COLLATE NOCASE ASC, id ASC
                """,
                (project_id,),
            ).fetchall()
        finally:
            conn.close()

        return [self._row_to_task(row) for row in rows]

    def list_all(self) -> list[Task]:
        """Return all persisted tasks ordered by title and ID."""
        conn = self._db.connect()
        try:
            rows = conn.execute(
                """
                SELECT id, title, notes, project_id, due_date,
                       estimate_seconds, completed_at_utc, version
                FROM tasks
                ORDER BY title COLLATE NOCASE ASC, id ASC
                """
            ).fetchall()
        finally:
            conn.close()

        return [self._row_to_task(row) for row in rows]

    def update(
        self,
        task: Task,
        *,
        before_commit: PreCommitHook | None = None,
    ) -> Task:
        """Update an existing task using optimistic version checking."""
        next_version = task.version + 1
        with self._db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET title = ?, notes = ?, project_id = ?, due_date = ?,
                    estimate_seconds = ?, completed_at_utc = ?, version = ?
                WHERE id = ? AND version = ?
                """,
                (
                    task.title,
                    task.notes,
                    task.project_id,
                    _format_optional_date(task.due_date),
                    task.estimate_seconds,
                    _format_optional_utc(task.completed_at_utc),
                    next_version,
                    task.id,
                    task.version,
                ),
            )
            if cursor.rowcount == 0:
                exists = conn.execute(
                    "SELECT 1 FROM tasks WHERE id = ?", (task.id,)
                ).fetchone()
                if exists is None:
                    raise EntityNotFoundError(f"Task {task.id} does not exist.")
                raise OptimisticLockError(
                    f"Task {task.id} version conflict (expected {task.version})."
                )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("tasks")
        return replace(task, version=next_version)

    def set_completed(
        self,
        task_id: str,
        completed_at_utc: datetime | None,
        *,
        expected_version: int,
        before_commit: PreCommitHook | None = None,
    ) -> Task:
        """Mark a task completed or reopened with optimistic version checking."""
        validate_id(task_id, "task_id")
        if completed_at_utc is not None and completed_at_utc.tzinfo is None:
            raise ValueError("completed_at_utc must be timezone-aware UTC.")

        formatted_ts = _format_optional_utc(completed_at_utc)
        next_version = expected_version + 1

        with self._db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE tasks
                SET completed_at_utc = ?, version = ?
                WHERE id = ? AND version = ?
                """,
                (formatted_ts, next_version, task_id, expected_version),
            )
            if cursor.rowcount == 0:
                exists = conn.execute(
                    "SELECT 1 FROM tasks WHERE id = ?", (task_id,)
                ).fetchone()
                if exists is None:
                    raise EntityNotFoundError(f"Task {task_id} does not exist.")
                raise OptimisticLockError(
                    f"Task {task_id} version conflict (expected {expected_version})."
                )
            if before_commit is not None:
                before_commit(conn)
            row = conn.execute(
                """
                SELECT id, title, notes, project_id, due_date,
                       estimate_seconds, completed_at_utc, version
                FROM tasks
                WHERE id = ?
                """,
                (task_id,),
            ).fetchone()

        assert row is not None
        self._notify_committed("tasks")
        return self._row_to_task(row)

    def delete(self, task_id: str) -> None:
        """Delete a task by stable ID."""
        validate_id(task_id, "task_id")
        with self._db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM tasks WHERE id = ?",
                (task_id,),
            )
            if cursor.rowcount == 0:
                raise EntityNotFoundError(f"Task {task_id} does not exist.")

        self._notify_committed("tasks")


class PlanningRepository(_BaseRepository):
    """Parameterized persistence for daily priorities, notes, and weekly blocks."""

    @staticmethod
    def _row_to_priority(row: sqlite3.Row) -> PriorityItem:
        return PriorityItem(
            id=str(row["id"]),
            local_date=date.fromisoformat(str(row["local_date"])),
            task_id=str(row["task_id"]),
            position=int(row["position"]),
        )

    @staticmethod
    def _row_to_block(row: sqlite3.Row) -> ScheduleBlock:
        start_parsed = _parse_optional_utc(str(row["start_utc"]))
        end_parsed = _parse_optional_utc(str(row["end_utc"]))
        assert start_parsed is not None and end_parsed is not None
        return ScheduleBlock(
            id=str(row["id"]),
            title=str(row["title"]),
            start_utc=start_parsed,
            end_utc=end_parsed,
            display_zone=str(row["display_zone"]),
            task_id=None if row["task_id"] is None else str(row["task_id"]),
            version=int(row["version"]),
        )

    def _fetch_priorities_in_tx(
        self, conn: sqlite3.Connection, local_date: date
    ) -> list[PriorityItem]:
        rows = conn.execute(
            """
            SELECT id, local_date, task_id, position
            FROM priorities
            WHERE local_date = ?
            ORDER BY position ASC
            """,
            (local_date.isoformat(),),
        ).fetchall()
        return [self._row_to_priority(row) for row in rows]

    def list_priorities(self, local_date: date) -> list[PriorityItem]:
        """Return ordered priority items (positions 1..3) for *local_date*."""
        conn = self._db.connect()
        try:
            return self._fetch_priorities_in_tx(conn, local_date)
        finally:
            conn.close()

    def assign_priority(
        self,
        local_date: date,
        task_id: str,
        *,
        preferred_position: int | None = None,
        before_commit: PreCommitHook | None = None,
    ) -> PriorityItem:
        """Assign an existing task to a daily priority slot (1..3)."""
        validate_id(task_id, "task_id")
        with self._db.transaction() as conn:
            task_row = conn.execute(
                "SELECT 1 FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
            if task_row is None:
                raise EntityNotFoundError(f"Task {task_id} does not exist.")

            existing = self._fetch_priorities_in_tx(conn, local_date)
            slot = resolve_priority_slot(
                existing, task_id, preferred_position=preferred_position
            )
            created = PriorityItem(
                id=new_id(),
                local_date=local_date,
                task_id=task_id,
                position=slot,
            )
            conn.execute(
                """
                INSERT INTO priorities (id, local_date, task_id, position)
                VALUES (?, ?, ?, ?)
                """,
                (
                    created.id,
                    created.local_date.isoformat(),
                    created.task_id,
                    created.position,
                ),
            )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("planning")
        return created

    def quick_add_priority(
        self,
        local_date: date,
        title: str,
        *,
        notes: str = "",
        project_id: str | None = None,
        due_date: date | None = None,
        preferred_position: int | None = None,
        before_commit: PreCommitHook | None = None,
    ) -> tuple[Task, PriorityItem]:
        """Atomically create a new task and assign it as a daily priority."""
        task = Task(
            id=new_id(),
            title=title,
            notes=notes,
            project_id=project_id,
            due_date=due_date,
            version=1,
        )
        with self._db.transaction() as conn:
            existing = self._fetch_priorities_in_tx(conn, local_date)
            slot = resolve_priority_slot(
                existing, task.id, preferred_position=preferred_position
            )
            conn.execute(
                """
                INSERT INTO tasks (
                    id, title, notes, project_id, due_date,
                    estimate_seconds, completed_at_utc, version
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task.id,
                    task.title,
                    task.notes,
                    task.project_id,
                    _format_optional_date(task.due_date),
                    task.estimate_seconds,
                    None,
                    task.version,
                ),
            )
            priority = PriorityItem(
                id=new_id(),
                local_date=local_date,
                task_id=task.id,
                position=slot,
            )
            conn.execute(
                """
                INSERT INTO priorities (id, local_date, task_id, position)
                VALUES (?, ?, ?, ?)
                """,
                (
                    priority.id,
                    priority.local_date.isoformat(),
                    priority.task_id,
                    priority.position,
                ),
            )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("tasks")
        self._notify_committed("planning")
        return task, priority

    def remove_priority(self, priority_id: str) -> None:
        """Unlink a priority slot without deleting its underlying task."""
        validate_id(priority_id, "priority_id")
        with self._db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM priorities WHERE id = ?",
                (priority_id,),
            )
            if cursor.rowcount == 0:
                raise EntityNotFoundError(f"Priority {priority_id} does not exist.")

        self._notify_committed("planning")

    def carry_over_priorities(
        self,
        source_date: date,
        target_date: date,
        *,
        before_commit: PreCommitHook | None = None,
    ) -> list[PriorityItem]:
        """Carry unfinished priorities from *source_date* to *target_date* safely."""
        if source_date == target_date:
            return []

        with self._db.transaction() as conn:
            source_items = self._fetch_priorities_in_tx(conn, source_date)
            target_items = self._fetch_priorities_in_tx(conn, target_date)
            if not source_items:
                return []

            task_ids = tuple({item.task_id for item in source_items})
            placeholders = ", ".join("?" for _ in task_ids)
            task_rows = conn.execute(
                f"""
                SELECT id, title, notes, project_id, due_date,
                       estimate_seconds, completed_at_utc, version
                FROM tasks
                WHERE id IN ({placeholders})
                """,
                task_ids,
            ).fetchall()
            tasks_by_id = {
                str(row["id"]): TaskRepository._row_to_task(row) for row in task_rows
            }

            eligible_ids = compute_carry_over_task_ids(
                source_items, target_items, tasks_by_id
            )
            if not eligible_ids:
                return []

            current_target = list(target_items)
            created_items: list[PriorityItem] = []
            for task_id in eligible_ids:
                slot = resolve_priority_slot(current_target, task_id)
                new_item = PriorityItem(
                    id=new_id(),
                    local_date=target_date,
                    task_id=task_id,
                    position=slot,
                )
                conn.execute(
                    """
                    INSERT INTO priorities (id, local_date, task_id, position)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        new_item.id,
                        new_item.local_date.isoformat(),
                        new_item.task_id,
                        new_item.position,
                    ),
                )
                current_target.append(new_item)
                created_items.append(new_item)

            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("planning")
        return created_items

    def get_daily_note(self, local_date: date) -> DailyNote:
        """Return the daily reflection note for *local_date*, defaulting to empty."""
        conn = self._db.connect()
        try:
            row = conn.execute(
                "SELECT local_date, reflection FROM daily_notes WHERE local_date = ?",
                (local_date.isoformat(),),
            ).fetchone()
        finally:
            conn.close()

        if row is None:
            return DailyNote(local_date=local_date, reflection="")
        return DailyNote(
            local_date=date.fromisoformat(str(row["local_date"])),
            reflection=str(row["reflection"]),
        )

    def save_daily_note(
        self,
        local_date: date,
        reflection: str,
        *,
        updated_at_utc: datetime | None = None,
        before_commit: PreCommitHook | None = None,
    ) -> DailyNote:
        """Persist daily reflection text for *local_date* and notify post-commit."""
        timestamp_str = _format_optional_utc(
            _utc_now() if updated_at_utc is None else updated_at_utc
        )
        assert timestamp_str is not None

        with self._db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO daily_notes (local_date, reflection, updated_at_utc)
                VALUES (?, ?, ?)
                ON CONFLICT(local_date) DO UPDATE SET
                    reflection = excluded.reflection,
                    updated_at_utc = excluded.updated_at_utc
                """,
                (local_date.isoformat(), reflection, timestamp_str),
            )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("planning")
        return DailyNote(local_date=local_date, reflection=reflection)

    def _query_overlapping_in_tx(
        self,
        conn: sqlite3.Connection,
        start_utc: datetime,
        end_utc: datetime,
        *,
        ignore_block_id: str | None = None,
    ) -> list[ScheduleBlock]:
        validate_block_times(start_utc, end_utc)
        start_iso = _format_optional_utc(start_utc)
        end_iso = _format_optional_utc(end_utc)
        assert start_iso is not None and end_iso is not None

        rows = conn.execute(
            """
            SELECT id, title, start_utc, end_utc, display_zone, task_id, version
            FROM schedule_blocks
            WHERE end_utc > ? AND start_utc < ?
            ORDER BY start_utc ASC, id ASC
            """,
            (start_iso, end_iso),
        ).fetchall()
        candidates = [self._row_to_block(row) for row in rows]
        return find_overlapping_blocks(
            start_utc,
            end_utc,
            candidates,
            ignore_block_id=ignore_block_id,
        )

    def list_blocks_for_range(
        self,
        range_start_utc: datetime,
        range_end_utc: datetime,
    ) -> list[ScheduleBlock]:
        """Return all schedule blocks intersecting [range_start_utc, range_end_utc)."""
        validate_block_times(range_start_utc, range_end_utc)
        conn = self._db.connect()
        try:
            return self._query_overlapping_in_tx(conn, range_start_utc, range_end_utc)
        finally:
            conn.close()

    def list_blocks_for_week(
        self,
        anchor_date: date,
        zone_name: str,
    ) -> list[ScheduleBlock]:
        """Return all schedule blocks intersecting the Monday..Sunday local week."""
        monday, sunday = week_bounds_local(anchor_date)
        week_start_utc, _ = local_day_range_utc(monday, zone_name)
        _, week_end_utc = local_day_range_utc(sunday, zone_name)
        return self.list_blocks_for_range(week_start_utc, week_end_utc)

    def create_block(
        self,
        block: ScheduleBlock,
        *,
        allow_overlap: bool = False,
        before_commit: PreCommitHook | None = None,
    ) -> ScheduleBlock:
        """Create a schedule block, refusing overlaps unless explicitly overridden."""
        created = replace(block, version=1)
        start_iso = _format_optional_utc(created.start_utc)
        end_iso = _format_optional_utc(created.end_utc)
        assert start_iso is not None and end_iso is not None

        with self._db.transaction() as conn:
            if created.task_id is not None:
                task_row = conn.execute(
                    "SELECT 1 FROM tasks WHERE id = ?", (created.task_id,)
                ).fetchone()
                if task_row is None:
                    raise EntityNotFoundError(f"Task {created.task_id} does not exist.")

            overlaps = self._query_overlapping_in_tx(
                conn, created.start_utc, created.end_utc
            )
            if overlaps and not allow_overlap:
                raise ScheduleOverlapError(
                    "Schedule block overlaps an existing block.",
                    overlapping_blocks=overlaps,
                )

            conn.execute(
                """
                INSERT INTO schedule_blocks (
                    id, title, start_utc, end_utc, display_zone, task_id, version
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    created.id,
                    created.title,
                    start_iso,
                    end_iso,
                    created.display_zone,
                    created.task_id,
                    created.version,
                ),
            )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("planning")
        return created

    def update_block(
        self,
        block: ScheduleBlock,
        *,
        allow_overlap: bool = False,
        before_commit: PreCommitHook | None = None,
    ) -> ScheduleBlock:
        """Update an existing schedule block with overlap and version checks."""
        next_version = block.version + 1
        start_iso = _format_optional_utc(block.start_utc)
        end_iso = _format_optional_utc(block.end_utc)
        assert start_iso is not None and end_iso is not None

        with self._db.transaction() as conn:
            if block.task_id is not None:
                task_row = conn.execute(
                    "SELECT 1 FROM tasks WHERE id = ?", (block.task_id,)
                ).fetchone()
                if task_row is None:
                    raise EntityNotFoundError(f"Task {block.task_id} does not exist.")

            overlaps = self._query_overlapping_in_tx(
                conn,
                block.start_utc,
                block.end_utc,
                ignore_block_id=block.id,
            )
            if overlaps and not allow_overlap:
                raise ScheduleOverlapError(
                    "Schedule block overlaps an existing block.",
                    overlapping_blocks=overlaps,
                )

            cursor = conn.execute(
                """
                UPDATE schedule_blocks
                SET title = ?, start_utc = ?, end_utc = ?, display_zone = ?,
                    task_id = ?, version = ?
                WHERE id = ? AND version = ?
                """,
                (
                    block.title,
                    start_iso,
                    end_iso,
                    block.display_zone,
                    block.task_id,
                    next_version,
                    block.id,
                    block.version,
                ),
            )
            if cursor.rowcount == 0:
                exists = conn.execute(
                    "SELECT 1 FROM schedule_blocks WHERE id = ?", (block.id,)
                ).fetchone()
                if exists is None:
                    raise EntityNotFoundError(
                        f"ScheduleBlock {block.id} does not exist."
                    )
                raise OptimisticLockError(
                    f"ScheduleBlock {block.id} version conflict (expected {block.version})."
                )
            if before_commit is not None:
                before_commit(conn)

        self._notify_committed("planning")
        return replace(block, version=next_version)

    def delete_block(self, block_id: str) -> None:
        """Delete a schedule block by stable ID."""
        validate_id(block_id, "block_id")
        with self._db.transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM schedule_blocks WHERE id = ?",
                (block_id,),
            )
            if cursor.rowcount == 0:
                raise EntityNotFoundError(f"ScheduleBlock {block_id} does not exist.")

        self._notify_committed("planning")