"""Pure domain models and rules for daily priorities, notes, and weekly blocks.

This module must never import Qt, SQLite, or HTTP clients.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from personal_dashboard.domain.models import Task, validate_id

MAX_DAILY_PRIORITIES = 3


class PlanningError(Exception):
    """Base error for daily priority, carry-over, and weekly schedule rules."""


class MaxPrioritiesExceededError(PlanningError):
    """Raised when assigning more than three priorities on a single local date."""


class DuplicatePriorityTaskError(PlanningError):
    """Raised when the same task is assigned twice as a priority on the same date."""


class InvalidBlockRangeError(PlanningError):
    """Raised when a schedule block has non-UTC timestamps or end <= start."""


class ScheduleOverlapError(PlanningError):
    """Raised when a schedule block overlaps an existing block without override."""

    def __init__(
        self,
        message: str = "Schedule block overlaps an existing block.",
        *,
        overlapping_blocks: Sequence[ScheduleBlock] = (),
    ) -> None:
        self.overlapping_blocks: tuple[ScheduleBlock, ...] = tuple(overlapping_blocks)
        super().__init__(message)


class DstTransitionError(PlanningError):
    """Raised when naive local wall time falls in a DST gap or ambiguous fold."""

    def __init__(
        self,
        local_dt: datetime,
        zone_name: str,
        kind: Literal["nonexistent", "ambiguous"],
    ) -> None:
        self.local_dt = local_dt
        self.zone_name = zone_name
        self.kind = kind
        if kind == "nonexistent":
            message = (
                f"Local time {local_dt.isoformat()} does not exist in {zone_name} "
                f"due to a DST spring-forward transition."
            )
        else:
            message = (
                f"Local time {local_dt.isoformat()} is ambiguous in {zone_name} "
                f"due to a DST fall-back transition; specify fold=0 or fold=1."
            )
        super().__init__(message)


def _require_zone(zone_name: str) -> ZoneInfo:
    if not zone_name or not zone_name.strip():
        raise ValueError("Timezone name must not be empty.")
    try:
        return ZoneInfo(zone_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Invalid IANA timezone: {zone_name!r}") from exc


def _require_aware_utc(value: datetime, field_name: str) -> datetime:
    if value.tzinfo is None:
        raise InvalidBlockRangeError(f"{field_name} must be timezone-aware UTC.")
    return value.astimezone(timezone.utc)


@dataclass(frozen=True)
class PriorityItem:
    """Reference linking a shared task to a daily priority slot (1..3)."""

    id: str
    local_date: date
    task_id: str
    position: int

    def __post_init__(self) -> None:
        validate_id(self.id, "priority.id")
        validate_id(self.task_id, "priority.task_id")
        if self.position < 1 or self.position > MAX_DAILY_PRIORITIES:
            raise ValueError(
                f"Priority position must be between 1 and {MAX_DAILY_PRIORITIES}."
            )


@dataclass(frozen=True)
class DailyNote:
    """Daily reflection text keyed by local ISO date."""

    local_date: date
    reflection: str = ""


@dataclass(frozen=True)
class ScheduleBlock:
    """Scheduled personal time block stored in UTC with its display IANA zone."""

    id: str
    title: str
    start_utc: datetime
    end_utc: datetime
    display_zone: str
    task_id: str | None = None
    version: int = 1

    def __post_init__(self) -> None:
        validate_id(self.id, "schedule_block.id")
        if not self.title or not self.title.strip():
            raise ValueError("Schedule block title must not be empty.")
        _require_zone(self.display_zone)
        if self.task_id is not None:
            validate_id(self.task_id, "schedule_block.task_id")
        if self.version < 1:
            raise ValueError("Schedule block version must be >= 1.")
        validate_block_times(self.start_utc, self.end_utc)

    @property
    def duration_seconds(self) -> int:
        """Return positive scheduled duration in whole seconds."""
        delta = self.end_utc.astimezone(timezone.utc) - self.start_utc.astimezone(
            timezone.utc
        )
        return int(delta.total_seconds())


def validate_block_times(start_utc: datetime, end_utc: datetime) -> None:
    """Ensure block boundaries are timezone-aware and end strictly follows start."""
    start_norm = _require_aware_utc(start_utc, "start_utc")
    end_norm = _require_aware_utc(end_utc, "end_utc")
    if end_norm <= start_norm:
        raise InvalidBlockRangeError("Schedule block end_utc must be after start_utc.")


def week_bounds_local(anchor_date: date) -> tuple[date, date]:
    """Return Monday and Sunday inclusive for the ISO week containing *anchor_date*."""
    monday = anchor_date - timedelta(days=anchor_date.weekday())
    sunday = monday + timedelta(days=6)
    return monday, sunday


def week_dates(anchor_date: date) -> tuple[date, ...]:
    """Return all seven local dates (Monday..Sunday) for *anchor_date*'s week."""
    monday, _ = week_bounds_local(anchor_date)
    return tuple(monday + timedelta(days=offset) for offset in range(7))


def local_day_range_utc(local_day: date, zone_name: str) -> tuple[datetime, datetime]:
    """Return [start_utc, end_utc) for a local calendar day in *zone_name*."""
    tz = _require_zone(zone_name)
    start_local = datetime.combine(local_day, time.min).replace(tzinfo=tz, fold=0)
    next_day = local_day + timedelta(days=1)
    end_local = datetime.combine(next_day, time.min).replace(tzinfo=tz, fold=0)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def local_wall_time_to_utc(
    local_dt: datetime,
    zone_name: str,
    *,
    fold: int | None = None,
) -> datetime:
    """Convert a naive local wall-clock datetime to aware UTC with DST checks."""
    if local_dt.tzinfo is not None:
        raise ValueError("local_dt must be a naive wall-clock datetime.")
    if fold not in (None, 0, 1):
        raise ValueError("fold must be None, 0, or 1.")

    tz = _require_zone(zone_name)
    utc_fold0 = local_dt.replace(tzinfo=tz, fold=0).astimezone(timezone.utc)
    utc_fold1 = local_dt.replace(tzinfo=tz, fold=1).astimezone(timezone.utc)

    roundtrip0 = utc_fold0.astimezone(tz).replace(tzinfo=None)
    roundtrip1 = utc_fold1.astimezone(tz).replace(tzinfo=None)

    if roundtrip0 != local_dt and roundtrip1 != local_dt:
        raise DstTransitionError(local_dt, zone_name, "nonexistent")

    if utc_fold0 != utc_fold1:
        if fold is None:
            raise DstTransitionError(local_dt, zone_name, "ambiguous")
        return utc_fold0 if fold == 0 else utc_fold1

    return utc_fold0


def utc_to_local(utc_dt: datetime, zone_name: str) -> datetime:
    """Convert an aware UTC datetime into *zone_name* for display."""
    aware_utc = _require_aware_utc(utc_dt, "utc_dt")
    tz = _require_zone(zone_name)
    return aware_utc.astimezone(tz)


def find_overlapping_blocks(
    candidate_start_utc: datetime,
    candidate_end_utc: datetime,
    existing_blocks: Sequence[ScheduleBlock],
    *,
    ignore_block_id: str | None = None,
) -> list[ScheduleBlock]:
    """Return existing blocks overlapping [candidate_start_utc, candidate_end_utc)."""
    validate_block_times(candidate_start_utc, candidate_end_utc)
    cand_start = candidate_start_utc.astimezone(timezone.utc)
    cand_end = candidate_end_utc.astimezone(timezone.utc)

    overlaps: list[ScheduleBlock] = []
    for block in existing_blocks:
        if ignore_block_id is not None and block.id == ignore_block_id:
            continue
        blk_start = block.start_utc.astimezone(timezone.utc)
        blk_end = block.end_utc.astimezone(timezone.utc)
        if cand_start < blk_end and cand_end > blk_start:
            overlaps.append(block)
    return overlaps


def block_overlaps_local_day(
    block: ScheduleBlock,
    local_day: date,
    zone_name: str,
) -> bool:
    """Return True if *block* intersects *local_day* in *zone_name* (handles overnight)."""
    day_start_utc, day_end_utc = local_day_range_utc(local_day, zone_name)
    blk_start = block.start_utc.astimezone(timezone.utc)
    blk_end = block.end_utc.astimezone(timezone.utc)
    return blk_start < day_end_utc and blk_end > day_start_utc


def resolve_priority_slot(
    existing: Sequence[PriorityItem],
    task_id: str,
    *,
    preferred_position: int | None = None,
) -> int:
    """Validate and choose a priority slot (1..3) for *task_id* on a single day."""
    validate_id(task_id, "task_id")

    if any(item.task_id == task_id for item in existing):
        raise DuplicatePriorityTaskError(
            f"Task {task_id} is already assigned as a priority for this date."
        )

    if len(existing) >= MAX_DAILY_PRIORITIES:
        raise MaxPrioritiesExceededError(
            f"At most {MAX_DAILY_PRIORITIES} priorities may be assigned per day."
        )

    used_positions = {item.position for item in existing}
    if preferred_position is not None:
        if preferred_position < 1 or preferred_position > MAX_DAILY_PRIORITIES:
            raise ValueError(
                f"Priority position must be between 1 and {MAX_DAILY_PRIORITIES}."
            )
        if preferred_position in used_positions:
            raise ValueError(f"Priority position {preferred_position} is already occupied.")
        return preferred_position

    for candidate in range(1, MAX_DAILY_PRIORITIES + 1):
        if candidate not in used_positions:
            return candidate

    raise MaxPrioritiesExceededError(
        f"At most {MAX_DAILY_PRIORITIES} priorities may be assigned per day."
    )


def compute_carry_over_task_ids(
    source_priorities: Sequence[PriorityItem],
    target_priorities: Sequence[PriorityItem],
    tasks_by_id: Mapping[str, Task],
) -> list[str]:
    """Return ordered unfinished task IDs eligible to carry over without duplicates."""
    remaining_capacity = MAX_DAILY_PRIORITIES - len(target_priorities)
    if remaining_capacity <= 0:
        return []

    already_assigned = {item.task_id for item in target_priorities}
    ordered_source = sorted(source_priorities, key=lambda item: item.position)

    carried: list[str] = []
    for item in ordered_source:
        if len(carried) >= remaining_capacity:
            break
        if item.task_id in already_assigned or item.task_id in carried:
            continue
        task = tasks_by_id.get(item.task_id)
        if task is None or task.is_completed:
            continue
        carried.append(item.task_id)

    return carried