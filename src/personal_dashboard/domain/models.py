"""Core domain models, stable ID helpers, validated settings, and storage errors.

This module must never import Qt, SQLite, or HTTP clients.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum
import json
from typing import Any
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from personal_dashboard.config import (
    DEFAULT_TIMEZONE,
    PAGE_NAMES,
    UnitPreferences,
)

FORBIDDEN_SETTING_SUBSTRINGS: tuple[str, ...] = (
    "secret",
    "token",
    "password",
    "passwd",
    "credential",
    "api_key",
    "apikey",
    "auth_code",
    "private_key",
)


class DatabaseError(Exception):
    """Base error for persistence, schema, lock, and recovery failures."""


class UnreadableDatabaseError(DatabaseError):
    """Raised when an existing database file is corrupt or unreadable."""


class UnsupportedSchemaError(DatabaseError):
    """Raised when a database schema version is newer than this app supports."""


class MigrationError(DatabaseError):
    """Raised when a schema migration fails and is rolled back."""


class DatabaseLockError(DatabaseError):
    """Raised when another active instance already holds the database lock."""


class OptimisticLockError(DatabaseError):
    """Raised when an update or state change encounters a stale row version."""


class EntityNotFoundError(DatabaseError):
    """Raised when a targeted record does not exist in storage."""


class ProjectStatus(StrEnum):
    """Lifecycle status for a personal project."""

    ACTIVE = "active"
    COMPLETED = "completed"
    ARCHIVED = "archived"


def new_id() -> str:
    """Generate a new stable UUID4 string identifier."""
    return str(uuid.uuid4())


def validate_id(value: str, field_name: str = "id") -> str:
    """Validate that *value* is a non-empty canonical UUID string."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty UUID string.")
    parsed = uuid.UUID(value)
    if str(parsed) != value:
        raise ValueError(f"{field_name} must be a canonical lowercase UUID string.")
    return value


@dataclass(frozen=True)
class Project:
    """Personal project entity with optimistic concurrency version."""

    id: str
    title: str
    goal: str = ""
    due_date: date | None = None
    status: ProjectStatus = ProjectStatus.ACTIVE
    version: int = 1

    def __post_init__(self) -> None:
        validate_id(self.id, "project.id")
        if not self.title or not self.title.strip():
            raise ValueError("Project title must not be empty.")
        if self.version < 1:
            raise ValueError("Project version must be >= 1.")


@dataclass(frozen=True)
class Task:
    """Shared personal task entity reused across projects, priorities, and blocks."""

    id: str
    title: str
    notes: str = ""
    project_id: str | None = None
    due_date: date | None = None
    estimate_seconds: int | None = None
    completed_at_utc: datetime | None = None
    version: int = 1

    def __post_init__(self) -> None:
        validate_id(self.id, "task.id")
        if not self.title or not self.title.strip():
            raise ValueError("Task title must not be empty.")
        if self.project_id is not None:
            validate_id(self.project_id, "task.project_id")
        if self.estimate_seconds is not None and self.estimate_seconds < 0:
            raise ValueError("Task estimate_seconds must be >= 0 when provided.")
        if self.completed_at_utc is not None and self.completed_at_utc.tzinfo is None:
            raise ValueError("Task completed_at_utc must be timezone-aware UTC.")
        if self.version < 1:
            raise ValueError("Task version must be >= 1.")

    @property
    def is_completed(self) -> bool:
        """Return True if the task has a recorded completion timestamp."""
        return self.completed_at_utc is not None


def ensure_non_secret_setting_key(key: str) -> str:
    """Reject empty or credential-like keys from ever entering main settings."""
    if not isinstance(key, str) or not key.strip():
        raise ValueError("Setting key must be a non-empty string.")
    normalized = key.strip().lower()
    for forbidden in FORBIDDEN_SETTING_SUBSTRINGS:
        if forbidden in normalized:
            raise ValueError(
                f"Setting key {key!r} is forbidden in the main SQLite database."
            )
    return key.strip()


@dataclass(frozen=True)
class ValidatedSettings:
    """Validated non-sensitive personal application preferences."""

    profile_name: str = ""
    language: str = "en"
    timezone_name: str = DEFAULT_TIMEZONE
    units: UnitPreferences = UnitPreferences()
    visible_pages: tuple[str, ...] = PAGE_NAMES

    def __post_init__(self) -> None:
        if self.language not in {"en", "de"}:
            raise ValueError(f"Unsupported language code: {self.language!r}")
        try:
            ZoneInfo(self.timezone_name)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"Invalid IANA timezone: {self.timezone_name!r}") from exc

        if "Today" not in self.visible_pages or "Settings" not in self.visible_pages:
            raise ValueError("'Today' and 'Settings' must remain visible.")
        allowed = set(PAGE_NAMES)
        for page in self.visible_pages:
            if page not in allowed:
                raise ValueError(f"Unknown page name in visible_pages: {page!r}")

    def to_settings_map(self) -> dict[str, str]:
        """Serialize validated preferences into JSON strings keyed by setting name."""
        raw: dict[str, Any] = {
            "profile_name": self.profile_name,
            "language": self.language,
            "timezone_name": self.timezone_name,
            "units": {
                "distance": self.units.distance,
                "elevation": self.units.elevation,
                "heart_rate": self.units.heart_rate,
                "duration": self.units.duration,
            },
            "visible_pages": list(self.visible_pages),
        }
        return {
            ensure_non_secret_setting_key(k): json.dumps(v, ensure_ascii=False)
            for k, v in raw.items()
        }

    @classmethod
    def from_settings_map(cls, entries: Mapping[str, str]) -> ValidatedSettings:
        """Reconstruct ValidatedSettings from persisted JSON setting values."""
        defaults = cls()
        if not entries:
            return defaults

        for key in entries:
            ensure_non_secret_setting_key(key)

        profile_name = (
            json.loads(entries["profile_name"])
            if "profile_name" in entries
            else defaults.profile_name
        )
        language = (
            json.loads(entries["language"])
            if "language" in entries
            else defaults.language
        )
        timezone_name = (
            json.loads(entries["timezone_name"])
            if "timezone_name" in entries
            else defaults.timezone_name
        )

        if "units" in entries:
            raw_units = json.loads(entries["units"])
            if not isinstance(raw_units, Mapping):
                raise ValueError("Setting 'units' must decode to a JSON object.")
            units = UnitPreferences(
                distance=str(raw_units.get("distance", defaults.units.distance)),
                elevation=str(raw_units.get("elevation", defaults.units.elevation)),
                heart_rate=str(raw_units.get("heart_rate", defaults.units.heart_rate)),
                duration=str(raw_units.get("duration", defaults.units.duration)),
            )
        else:
            units = defaults.units

        if "visible_pages" in entries:
            raw_pages = json.loads(entries["visible_pages"])
            if not isinstance(raw_pages, list):
                raise ValueError("Setting 'visible_pages' must decode to a JSON list.")
            visible_pages = tuple(str(p) for p in raw_pages)
        else:
            visible_pages = defaults.visible_pages

        return cls(
            profile_name=str(profile_name),
            language=str(language),
            timezone_name=str(timezone_name),
            units=units,
            visible_pages=visible_pages,
        )