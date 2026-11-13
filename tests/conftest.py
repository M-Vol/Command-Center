"""Shared test fixtures enforcing strict storage isolation."""

from __future__ import annotations

from pathlib import Path
import pytest

from personal_dashboard.config import (
    AppConfig,
    DATA_DIR_ENV_VAR,
    build_config,
    is_default_windows_root,
)


@pytest.fixture(autouse=True)
def isolated_data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Inject a unique temporary data root before any app code executes."""
    test_root = (tmp_path / "personal_dashboard_data").resolve()
    assert not is_default_windows_root(test_root), (
        "Test data root must never resolve to the real personal app directory."
    )
    monkeypatch.setenv(DATA_DIR_ENV_VAR, str(test_root))
    return test_root


@pytest.fixture
def app_config(isolated_data_dir: Path) -> AppConfig:
    """Provide a validated AppConfig bound to the isolated temporary directory."""
    return build_config(data_dir=isolated_data_dir)