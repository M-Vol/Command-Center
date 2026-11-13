"""Application composition root for ``python -m personal_dashboard``."""

from __future__ import annotations

from collections.abc import Sequence
import sys

from PySide6.QtWidgets import QApplication

from personal_dashboard.app import MainWindow
from personal_dashboard.config import APP_NAME, AppConfig, build_config
from personal_dashboard.ui.resources import load_stylesheet


def create_application(argv: Sequence[str] | None = None) -> QApplication:
    """Return the existing QApplication or construct a configured instance."""
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing

    app = QApplication(list(sys.argv if argv is None else argv))
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(load_stylesheet())
    return app


def prepare_window(config: AppConfig | None = None) -> MainWindow:
    """Ensure personal storage directories exist and construct MainWindow."""
    active_config = build_config() if config is None else config
    active_config.ensure_directories()
    return MainWindow(config=active_config)


def main(
    argv: Sequence[str] | None = None,
    config: AppConfig | None = None,
) -> int:
    """Launch the desktop application and return its process exit code."""
    app = create_application(argv)
    window = prepare_window(config=config)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())