"""Headless UI shell and storage-isolation tests for M01."""

from __future__ import annotations

from pathlib import Path
from pytestqt.qtbot import QtBot

from personal_dashboard.__main__ import create_application, prepare_window
from personal_dashboard.app import DEFAULT_WINDOW_HEIGHT, DEFAULT_WINDOW_WIDTH, MainWindow
from personal_dashboard.config import (
    AppConfig,
    PAGE_NAMES,
    is_default_windows_root,
    resolve_default_windows_root,
)
from personal_dashboard.ui.resources import load_stylesheet


def test_stylesheet_loads_non_empty() -> None:
    qss = load_stylesheet()
    assert "QMainWindow" in qss
    assert "NavButton" in qss


def test_main_window_navigation_and_empty_today_shell(
    qtbot: QtBot,
    app_config: AppConfig,
) -> None:
    window = MainWindow(config=app_config)
    qtbot.addWidget(window)

    assert window.width() == DEFAULT_WINDOW_WIDTH
    assert window.height() == DEFAULT_WINDOW_HEIGHT
    assert window.current_destination == "Today"

    for page_name in PAGE_NAMES:
        button = window.nav_button(page_name)
        assert button.text() == page_name
        if page_name == "Today":
            assert button.isEnabled()
            assert button.isChecked()
        else:
            assert not button.isEnabled()
            assert not button.isChecked()
            assert not window.navigate_to(page_name)

    assert window.current_destination == "Today"
    window.resize(1280, 800)
    assert window.width() == 1280
    assert window.height() == 800
    assert window.close()


def test_prepare_window_uses_isolated_root_only(
    qtbot: QtBot,
    isolated_data_dir: Path,
) -> None:
    default_root = resolve_default_windows_root()
    existed_before = default_root.exists()

    app = create_application(["personal_dashboard"])
    assert app is not None
    assert not isolated_data_dir.exists()

    window = prepare_window()
    qtbot.addWidget(window)

    assert not is_default_windows_root(window.config.data_dir)
    assert window.config.data_dir == isolated_data_dir
    assert isolated_data_dir.is_dir()
    assert (isolated_data_dir / "logs").is_dir()
    assert not (isolated_data_dir / "personal.sqlite3").exists()
    assert default_root.exists() == existed_before
    assert window.close()