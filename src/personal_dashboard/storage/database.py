"""SQLite connection lifecycle, foreign-key enforcement, migrations, and backups.

This module uses standard-library sqlite3 only and performs no I/O on import.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import sys

from personal_dashboard.domain.models import (
    DatabaseLockError,
    MigrationError,
    UnreadableDatabaseError,
    UnsupportedSchemaError,
)

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

SCHEMA_VERSION = 2

MigrationFn = Callable[[sqlite3.Connection], None]

V1_SCHEMA_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE settings (
        key TEXT PRIMARY KEY,
        value_json TEXT NOT NULL,
        updated_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE projects (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL CHECK (length(trim(title)) > 0),
        goal TEXT NOT NULL DEFAULT '',
        due_date TEXT NULL,
        status TEXT NOT NULL DEFAULT 'active'
            CHECK (status IN ('active', 'completed', 'archived')),
        version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1)
    )
    """,
    """
    CREATE TABLE tasks (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL CHECK (length(trim(title)) > 0),
        notes TEXT NOT NULL DEFAULT '',
        project_id TEXT NULL REFERENCES projects(id) ON DELETE RESTRICT,
        due_date TEXT NULL,
        estimate_seconds INTEGER NULL
            CHECK (estimate_seconds IS NULL OR estimate_seconds >= 0),
        completed_at_utc TEXT NULL,
        version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1)
    )
    """,
    """
    CREATE INDEX idx_tasks_project_id ON tasks(project_id)
    """,
)

V2_MIGRATION_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE daily_notes (
        local_date TEXT PRIMARY KEY,
        reflection TEXT NOT NULL DEFAULT '',
        updated_at_utc TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE priorities (
        id TEXT PRIMARY KEY,
        local_date TEXT NOT NULL,
        task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE RESTRICT,
        position INTEGER NOT NULL CHECK (position >= 1 AND position <= 3),
        UNIQUE (local_date, task_id),
        UNIQUE (local_date, position)
    )
    """,
    """
    CREATE INDEX idx_priorities_local_date ON priorities(local_date)
    """,
    """
    CREATE INDEX idx_priorities_task_id ON priorities(task_id)
    """,
    """
    CREATE TABLE schedule_blocks (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL CHECK (length(trim(title)) > 0),
        start_utc TEXT NOT NULL,
        end_utc TEXT NOT NULL,
        display_zone TEXT NOT NULL CHECK (length(trim(display_zone)) > 0),
        task_id TEXT NULL REFERENCES tasks(id) ON DELETE RESTRICT,
        version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1)
    )
    """,
    """
    CREATE INDEX idx_schedule_blocks_start_end ON schedule_blocks(start_utc, end_utc)
    """,
    """
    CREATE INDEX idx_schedule_blocks_task_id ON schedule_blocks(task_id)
    """,
)


def migrate_v1_to_v2(conn: sqlite3.Connection) -> None:
    """Upgrade schema v1 by adding daily_notes, priorities, and schedule_blocks."""
    for statement in V2_MIGRATION_STATEMENTS:
        conn.execute(statement)


DEFAULT_MIGRATIONS: Mapping[int, MigrationFn] = {
    2: migrate_v1_to_v2,
}


class DatabaseManager:
    """Manages SQLite connections, single-instance lock, schema version, and backups."""

    def __init__(
        self,
        db_path: Path | str,
        *,
        target_version: int = SCHEMA_VERSION,
        migrations: Mapping[int, MigrationFn] | None = None,
    ) -> None:
        if target_version < 1:
            raise ValueError("target_version must be >= 1.")
        self._db_path = Path(db_path).expanduser().resolve()
        self._lock_path = self._db_path.with_name(f"{self._db_path.name}.lock")
        self._target_version = target_version
        self._migrations: dict[int, MigrationFn] = (
            dict(DEFAULT_MIGRATIONS) if migrations is None else dict(migrations)
        )
        self._lock_fd: int | None = None
        self._initialized: bool = False
        
    @property
    def db_path(self) -> Path:
        """Return the resolved path to the primary SQLite database file."""
        return self._db_path

    @property
    def lock_path(self) -> Path:
        """Return the resolved path to the single-instance sidecar lock file."""
        return self._lock_path

    @property
    def target_version(self) -> int:
        """Return the schema version targeted by this DatabaseManager."""
        return self._target_version

    def initialize(self) -> Path | None:
        """Acquire instance lock and safely initialize or migrate the database.

        Returns the path to a pre-migration backup if a migration was executed,
        otherwise None. Never overwrites corrupt or newer-schema databases.
        """
        if self._initialized:
            return None

        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._acquire_lock()

        try:
            has_existing_bytes = (
                self._db_path.exists() and self._db_path.stat().st_size > 0
            )
            if has_existing_bytes:
                backup_path = self._open_and_upgrade_existing()
            else:
                self._bootstrap_fresh_database()
                backup_path = None
        except Exception:
            self._release_lock()
            raise

        self._initialized = True
        return backup_path

    def close(self) -> None:
        """Release the single-instance database lock cleanly."""
        self._initialized = False
        self._release_lock()

    def __enter__(self) -> DatabaseManager:
        self.initialize()
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()

    def connect(self) -> sqlite3.Connection:
        """Open a short-lived SQLite connection with foreign keys enabled."""
        if not self._initialized:
            raise RuntimeError("DatabaseManager must be initialized before connecting.")
        return self._open_raw_connection(self._db_path)

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Execute related writes in a single atomic transaction with rollback."""
        conn = self.connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def read_schema_version(self) -> int:
        """Return the current PRAGMA user_version of the database."""
        conn = self.connect()
        try:
            row = conn.execute("PRAGMA user_version").fetchone()
            return int(row[0]) if row is not None else 0
        finally:
            conn.close()

    def create_backup(self, destination_path: Path | str) -> Path:
        """Create a consistent snapshot of the main SQLite database via backup API."""
        if not self._initialized:
            raise RuntimeError("DatabaseManager must be initialized before backup.")
        dest = Path(destination_path).expanduser().resolve()
        if dest == self._db_path:
            raise ValueError("Backup destination must differ from the active database.")
        dest.parent.mkdir(parents=True, exist_ok=True)
        self._backup_file(self._db_path, dest)
        return dest

    def _open_raw_connection(self, path: Path) -> sqlite3.Connection:
        conn = sqlite3.connect(str(path), timeout=5.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        fk_row = conn.execute("PRAGMA foreign_keys").fetchone()
        if fk_row is None or int(fk_row[0]) != 1:
            conn.close()
            raise UnreadableDatabaseError("SQLite foreign_keys pragma could not be enabled.")
        return conn

    def _bootstrap_fresh_database(self) -> None:
        conn = self._open_raw_connection(self._db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            for statement in V1_SCHEMA_STATEMENTS:
                conn.execute(statement)
            for next_version in range(2, self._target_version + 1):
                migration_fn = self._migrations.get(next_version)
                if migration_fn is None:
                    raise MigrationError(
                        f"Missing migration step to reach schema version {next_version}."
                    )
                migration_fn(conn)
            conn.execute(f"PRAGMA user_version = {int(self._target_version)}")
            conn.execute("COMMIT")
        except Exception as exc:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            if isinstance(exc, MigrationError):
                raise
            raise MigrationError(f"Failed to initialize schema: {exc}") from exc
        finally:
            conn.close()

    def _open_and_upgrade_existing(self) -> Path | None:
        try:
            conn = self._open_raw_connection(self._db_path)
        except sqlite3.DatabaseError as exc:
            raise UnreadableDatabaseError(
                f"Existing database file is unreadable or corrupt: {exc}"
            ) from exc

        try:
            try:
                integrity_rows = conn.execute("PRAGMA integrity_check").fetchall()
                version_row = conn.execute("PRAGMA user_version").fetchone()
            except sqlite3.DatabaseError as exc:
                raise UnreadableDatabaseError(
                    f"Existing database failed integrity check: {exc}"
                ) from exc

            if (
                not integrity_rows
                or len(integrity_rows) != 1
                or str(integrity_rows[0][0]).lower() != "ok"
            ):
                raise UnreadableDatabaseError(
                    "Existing database failed SQLite integrity_check."
                )

            current_version = int(version_row[0]) if version_row is not None else 0
            if current_version > self._target_version:
                raise UnsupportedSchemaError(
                    f"Database schema version {current_version} is newer than "
                    f"supported version {self._target_version}."
                )
            if current_version < 1:
                raise UnreadableDatabaseError(
                    "Existing non-empty database lacks a valid schema version."
                )
            if current_version == self._target_version:
                return None

            timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup_dir = self._db_path.parent / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup_path = (
                backup_dir
                / f"{self._db_path.stem}_pre_v{current_version}_to_v{self._target_version}_{timestamp}.sqlite3"
            )
            self._backup_file(self._db_path, backup_path)

            try:
                conn.execute("BEGIN IMMEDIATE")
                for next_version in range(current_version + 1, self._target_version + 1):
                    migration_fn = self._migrations.get(next_version)
                    if migration_fn is None:
                        raise MigrationError(
                            f"Missing migration step from v{next_version - 1} to v{next_version}."
                        )
                    migration_fn(conn)
                conn.execute(f"PRAGMA user_version = {int(self._target_version)}")
                conn.execute("COMMIT")
            except Exception as exc:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                if isinstance(exc, MigrationError):
                    raise
                raise MigrationError(
                    f"Migration from v{current_version} to v{self._target_version} failed: {exc}"
                ) from exc

            return backup_path
        finally:
            conn.close()

    def _backup_file(self, source_path: Path, destination_path: Path) -> None:
        source_conn = self._open_raw_connection(source_path)
        try:
            dest_conn = sqlite3.connect(str(destination_path), timeout=5.0)
            try:
                source_conn.backup(dest_conn)
            finally:
                dest_conn.close()
        finally:
            source_conn.close()

    def _acquire_lock(self) -> None:
        if self._lock_fd is not None:
            return
        fd = os.open(str(self._lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            if sys.platform == "win32":
                os.lseek(fd, 0, os.SEEK_SET)
                if os.fstat(fd).st_size == 0:
                    os.write(fd, b"\x00")
                    os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            os.close(fd)
            raise DatabaseLockError(
                f"Another instance already holds the lock on {self._db_path.name}."
            ) from exc
        self._lock_fd = fd

    def _release_lock(self) -> None:
        fd = self._lock_fd
        self._lock_fd = None
        if fd is None:
            return
        try:
            if sys.platform == "win32":
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            os.close(fd)