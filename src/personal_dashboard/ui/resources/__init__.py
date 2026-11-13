"""Bundled UI stylesheet and visual resource helpers."""

from __future__ import annotations

from importlib.resources import files


def load_stylesheet() -> str:
    """Read the bundled QSS stylesheet as UTF-8 text."""
    return files(__package__).joinpath("dashboard.qss").read_text(encoding="utf-8")