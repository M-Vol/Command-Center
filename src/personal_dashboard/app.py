"""Main desktop window and named navigation shell for Personal Dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from personal_dashboard.config import APP_NAME, AppConfig, PAGE_NAMES

DEFAULT_WINDOW_WIDTH: Final[int] = 1000
DEFAULT_WINDOW_HEIGHT: Final[int] = 680

MILESTONE_AVAILABILITY: Final[dict[str, str]] = {
    "Today": "Active workspace overview",
    "Planner": "Available in M03 (Priorities, Tasks and Weekly Planner)",
    "Projects": "Available in M04 (Projects and Optional Focus Sessions)",
    "Training": "Available in M07 (Fixed Combined Training Planner)",
    "Learning": "Available in M05 (Learning and Studies)",
    "Shortcuts": "Available in M06 (Shortcuts and Local Settings)",
    "Settings": "Available in M06 (Shortcuts and Local Settings)",
}


@dataclass(frozen=True)
class DestinationSpec:
    """Metadata describing a named top-level navigation destination."""

    name: str
    enabled: bool
    description: str


DEFAULT_DESTINATIONS: Final[tuple[DestinationSpec, ...]] = tuple(
    DestinationSpec(
        name=page_name,
        enabled=(page_name == "Today"),
        description=MILESTONE_AVAILABILITY[page_name],
    )
    for page_name in PAGE_NAMES
)


class TodayShellPage(QWidget):
    """Minimal Today view for M01 without unimplemented module widgets."""

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TodayPage")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        heading = QLabel("Today", self)
        heading.setObjectName("PageHeadingLabel")
        layout.addWidget(heading)

        card = QFrame(self)
        card.setObjectName("TodayEmptyCard")
        card.setProperty("class", "SurfaceCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)
        card_layout.setSpacing(8)

        card_title = QLabel("Personal workspace ready", card)
        card_title.setObjectName("SectionHeadingLabel")
        card_layout.addWidget(card_title)

        card_body = QLabel(
            "No tasks, priorities, or scheduled blocks exist yet. "
            "Each module will appear here as its milestone is completed.",
            card,
        )
        card_body.setObjectName("MutedBodyLabel")
        card_body.setWordWrap(True)
        card_layout.addWidget(card_body)

        context_label = QLabel(
            f"Time zone: {config.timezone_name} | "
            f"Units: {config.units.distance}, {config.units.elevation}, "
            f"{config.units.heart_rate}, {config.units.duration}",
            card,
        )
        context_label.setObjectName("MutedBodyLabel")
        context_label.setWordWrap(True)
        card_layout.addWidget(context_label)

        layout.addWidget(card)
        layout.addStretch(1)


class MainWindow(QMainWindow):
    """Primary Personal Dashboard window with named destination routing."""

    def __init__(
        self,
        config: AppConfig,
        destinations: tuple[DestinationSpec, ...] = DEFAULT_DESTINATIONS,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._config = config
        self._destinations: dict[str, DestinationSpec] = {
            spec.name: spec for spec in destinations
        }
        self._nav_buttons: dict[str, QPushButton] = {}
        self._pages: dict[str, QWidget] = {}
        self._current_destination: str = ""

        self.setWindowTitle(APP_NAME)
        self.resize(DEFAULT_WINDOW_WIDTH, DEFAULT_WINDOW_HEIGHT)

        central = QWidget(self)
        central.setObjectName("CentralRoot")
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = self._build_sidebar(destinations)
        root_layout.addWidget(sidebar)

        self._stack = QStackedWidget(central)
        self._stack.setObjectName("PageStack")

        scroll_area = QScrollArea(central)
        scroll_area.setObjectName("PageScrollArea")
        scroll_area.setWidgetResizable(True)
        scroll_area.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        scroll_area.setWidget(self._stack)
        root_layout.addWidget(scroll_area, 1)

        self.setCentralWidget(central)

        status_bar = QStatusBar(self)
        status_bar.setObjectName("MainStatusBar")
        status_bar.showMessage(
            f"Storage: {self._config.data_dir.name} | Zone: {self._config.timezone_name}"
        )
        self.setStatusBar(status_bar)

        self._register_initial_pages(destinations)
        self.navigate_to("Today")

    @property
    def config(self) -> AppConfig:
        """Return the active runtime configuration."""
        return self._config

    @property
    def current_destination(self) -> str:
        """Return the name of the active navigation destination."""
        return self._current_destination

    def nav_button(self, name: str) -> QPushButton:
        """Return the sidebar button for a named destination."""
        return self._nav_buttons[name]

    def page_widget(self, name: str) -> QWidget:
        """Return the registered page widget for a named destination."""
        return self._pages[name]

    def navigate_to(self, destination_name: str) -> bool:
        """Switch to *destination_name* if it is registered and enabled."""
        spec = self._destinations.get(destination_name)
        if spec is None or not spec.enabled or destination_name not in self._pages:
            return False

        widget = self._pages[destination_name]
        self._stack.setCurrentWidget(widget)
        self._nav_buttons[destination_name].setChecked(True)
        self._current_destination = destination_name
        return True

    def _build_sidebar(
        self, destinations: tuple[DestinationSpec, ...]
    ) -> QFrame:
        sidebar = QFrame(self)
        sidebar.setObjectName("NavSidebar")
        sidebar.setFixedWidth(210)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(6)

        title = QLabel(APP_NAME, sidebar)
        title.setObjectName("AppTitleLabel")
        layout.addWidget(title)

        subtitle = QLabel("Local personal workspace", sidebar)
        subtitle.setObjectName("AppSubtitleLabel")
        layout.addWidget(subtitle)

        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)

        for spec in destinations:
            button = QPushButton(spec.name, sidebar)
            button.setObjectName(f"NavButton_{spec.name}")
            button.setProperty("class", "NavButton")
            button.setCheckable(True)
            button.setEnabled(spec.enabled)
            button.setToolTip(spec.description)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
            )
            button.clicked.connect(
                lambda _checked=False, name=spec.name: self.navigate_to(name)
            )
            self._nav_group.addButton(button)
            self._nav_buttons[spec.name] = button
            layout.addWidget(button)

        layout.addStretch(1)
        return sidebar

    def _register_initial_pages(
        self, destinations: tuple[DestinationSpec, ...]
    ) -> None:
        for spec in destinations:
            if spec.name == "Today":
                page: QWidget = TodayShellPage(self._config, self._stack)
            else:
                placeholder = QWidget(self._stack)
                placeholder.setObjectName(f"UnbuiltPage_{spec.name}")
                page = placeholder
            self._pages[spec.name] = page
            self._stack.addWidget(page)