"""Explicit runtime configuration, storage paths, time zone, and unit defaults.

This module performs no filesystem I/O and imports no GUI libraries on import.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

APP_NAME = "Personal Dashboard"
PACKAGE_NAME = "personal_dashboard"
DATA_DIR_ENV_VAR = "PERSONAL_DASHBOARD_DATA_DIR"
DEFAULT_APP_DIR_NAME = "PersonalDashboard"
DB_FILENAME = "personal.sqlite3"
LOGS_DIRNAME = "logs"
DEFAULT_TIMEZONE = "Europe/Berlin"

PAGE_NAMES: tuple[str, ...] = (
    "Today",
    "Planner",
    "Projects",
    "Training",
    "Learning",
    "Shortcuts",
    "Settings",
)

ALLOWED_DISTANCE_UNITS: frozenset[str] = frozenset({"km", "mi"})
ALLOWED_ELEVATION_UNITS: frozenset[str] = frozenset({"m", "ft"})
ALLOWED_HEART_RATE_UNITS: frozenset[str] = frozenset({"bpm"})
ALLOWED_DURATION_UNITS: frozenset[str] = frozenset({"minutes", "hours"})


@dataclass(frozen=True)
class UnitPreferences:
    """Validated display unit preferences."""

    distance: str = "km"
    elevation: str = "m"
    heart_rate: str = "bpm"
    duration: str = "minutes"

    def __post_init__(self) -> None:
        if self.distance not in ALLOWED_DISTANCE_UNITS:
            raise ValueError(f"Unsupported distance unit: {self.distance!r}")
        if self.elevation not in ALLOWED_ELEVATION_UNITS:
            raise ValueError(f"Unsupported elevation unit: {self.elevation!r}")
        if self.heart_rate not in ALLOWED_HEART_RATE_UNITS:
            raise ValueError(f"Unsupported heart rate unit: {self.heart_rate!r}")
        if self.duration not in ALLOWED_DURATION_UNITS:
            raise ValueError(f"Unsupported duration unit: {self.duration!r}")


def resolve_default_windows_root(env: Mapping[str, str] | None = None) -> Path:
    """Return the default personal Windows storage directory without touching disk."""
    env_map = os.environ if env is None else env
    local_app_data = env_map.get("LOCALAPPDATA", "").strip()
    if local_app_data:
        return (Path(local_app_data).expanduser() / DEFAULT_APP_DIR_NAME).resolve()
    return (Path.home() / "AppData" / "Local" / DEFAULT_APP_DIR_NAME).resolve()


def resolve_data_dir(
    explicit_dir: Path | str | None = None,
    env: Mapping[str, str] | None = None,
) -> Path:
    """Resolve the active personal data directory from explicit path, env, or default."""
    if explicit_dir is not None:
        return Path(explicit_dir).expanduser().resolve()

    env_map = os.environ if env is None else env
    override = env_map.get(DATA_DIR_ENV_VAR, "").strip()
    if override:
        return Path(override).expanduser().resolve()

    return resolve_default_windows_root(env_map)


def is_default_windows_root(path: Path, env: Mapping[str, str] | None = None) -> bool:
    """Return True if *path* points to the live default Windows personal root."""
    return Path(path).expanduser().resolve() == resolve_default_windows_root(env)


@dataclass(frozen=True)
class AppConfig:
    """Immutable runtime configuration injected at application startup."""

    data_dir: Path
    timezone_name: str = DEFAULT_TIMEZONE
    units: UnitPreferences = UnitPreferences()

    def __post_init__(self) -> None:
        resolved_dir = Path(self.data_dir).expanduser().resolve()
        object.__setattr__(self, "data_dir", resolved_dir)

        if not self.timezone_name or not self.timezone_name.strip():
            raise ValueError("Timezone name must not be empty.")
        try:
            ZoneInfo(self.timezone_name)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"Invalid IANA timezone: {self.timezone_name!r}") from exc

    @property
    def db_path(self) -> Path:
        """Path to the primary SQLite database."""
        return self.data_dir / DB_FILENAME

    @property
    def logs_dir(self) -> Path:
        """Directory for non-sensitive application logs."""
        return self.data_dir / LOGS_DIRNAME

    @property
    def timezone(self) -> ZoneInfo:
        """Validated ZoneInfo instance for local calendar/UI boundaries."""
        return ZoneInfo(self.timezone_name)

    def ensure_directories(self) -> None:
        """Create required personal storage directories deliberately at startup."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)


def build_config(
    data_dir: Path | str | None = None,
    timezone_name: str = DEFAULT_TIMEZONE,
    units: UnitPreferences | None = None,
    env: Mapping[str, str] | None = None,
) -> AppConfig:
    """Construct a validated AppConfig without creating directories on disk."""
    resolved = resolve_data_dir(explicit_dir=data_dir, env=env)
    return AppConfig(
        data_dir=resolved,
        timezone_name=timezone_name,
        units=UnitPreferences() if units is None else units,
    )