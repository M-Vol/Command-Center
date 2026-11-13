"""Tests for zero-I/O configuration and storage isolation."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

import pytest

import personal_dashboard
from personal_dashboard import config


def test_import_performs_no_io_and_loads_no_qt(isolated_data_dir: Path) -> None:
    assert personal_dashboard.__version__ == "0.1.0"
    assert not isolated_data_dir.exists()

    env = os.environ.copy()
    env[config.DATA_DIR_ENV_VAR] = str(isolated_data_dir)
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys, personal_dashboard, personal_dashboard.config; "
                "assert 'PySide6' not in sys.modules"
            ),
        ],
        env=env,
        check=True,
    )
    assert not isolated_data_dir.exists()


def test_build_config_uses_isolated_env_root_and_defaults(
    isolated_data_dir: Path,
) -> None:
    cfg = config.build_config()

    assert cfg.data_dir == isolated_data_dir
    assert not config.is_default_windows_root(cfg.data_dir)
    assert cfg.db_path == isolated_data_dir / "personal.sqlite3"
    assert cfg.logs_dir == isolated_data_dir / "logs"
    assert cfg.timezone == ZoneInfo("Europe/Berlin")
    assert cfg.units == config.UnitPreferences(
        distance="km",
        elevation="m",
        heart_rate="bpm",
        duration="minutes",
    )
    assert config.PAGE_NAMES == (
        "Today",
        "Planner",
        "Projects",
        "Training",
        "Learning",
        "Shortcuts",
        "Settings",
    )
    assert not isolated_data_dir.exists()


def test_explicit_data_dir_overrides_env_and_default(tmp_path: Path) -> None:
    explicit_root = (tmp_path / "explicit root with spaces").resolve()
    cfg = config.build_config(
        data_dir=explicit_root,
        env={"PERSONAL_DASHBOARD_DATA_DIR": str(tmp_path / "ignored")},
    )

    assert cfg.data_dir == explicit_root
    assert not config.is_default_windows_root(cfg.data_dir)


def test_ensure_directories_creates_paths_deliberately(
    isolated_data_dir: Path,
) -> None:
    cfg = config.build_config()
    assert not cfg.data_dir.exists()
    assert not cfg.logs_dir.exists()

    cfg.ensure_directories()

    assert cfg.data_dir.is_dir()
    assert cfg.logs_dir.is_dir()


def test_invalid_timezone_or_units_rejected(isolated_data_dir: Path) -> None:
    with pytest.raises(ValueError, match="Invalid IANA timezone"):
        config.build_config(data_dir=isolated_data_dir, timezone_name="Mars/Olympus")

    with pytest.raises(ValueError, match="Unsupported distance unit"):
        config.UnitPreferences(distance="furlongs")

    with pytest.raises(ValueError, match="Unsupported duration unit"):
        config.UnitPreferences(duration="seconds")