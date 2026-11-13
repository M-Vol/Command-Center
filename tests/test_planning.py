"""Pure domain tests for priorities, carry-over, week boundaries, overlaps, and DST."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import sys

import pytest

from dataclasses import replace

from personal_dashboard.config import AppConfig
from personal_dashboard.domain.models import (
    EntityNotFoundError,
    OptimisticLockError,
    Task,
    new_id,
)
from personal_dashboard.domain.planning import (
    DstTransitionError,
    DuplicatePriorityTaskError,
    InvalidBlockRangeError,
    MaxPrioritiesExceededError,
    PriorityItem,
    ScheduleBlock,
    ScheduleOverlapError,
    block_overlaps_local_day,
    compute_carry_over_task_ids,
    find_overlapping_blocks,
    local_day_range_utc,
    local_wall_time_to_utc,
    resolve_priority_slot,
    utc_to_local,
    week_bounds_local,
    week_dates,
)
from personal_dashboard.storage.database import DatabaseManager
from personal_dashboard.storage.repositories import (
    PlanningRepository,
    TaskRepository,
)


def test_planning_domain_imports_without_qt_or_sqlite(isolated_data_dir: Path) -> None:
    env = os.environ.copy()
    env["PERSONAL_DASHBOARD_DATA_DIR"] = str(isolated_data_dir)
    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys, personal_dashboard.domain.planning; "
                "assert 'PySide6' not in sys.modules; "
                "assert 'sqlite3' not in sys.modules"
            ),
        ],
        env=env,
        check=True,
    )
    assert not isolated_data_dir.exists()


def test_priority_slot_assignment_refuses_fourth_and_duplicates() -> None:
    day = date(2026, 11, 12)
    t1, t2, t3, t4 = new_id(), new_id(), new_id(), new_id()

    p1 = PriorityItem(id=new_id(), local_date=day, task_id=t1, position=1)
    assert resolve_priority_slot([p1], t2) == 2

    p2 = PriorityItem(id=new_id(), local_date=day, task_id=t2, position=2)
    with pytest.raises(DuplicatePriorityTaskError):
        resolve_priority_slot([p1, p2], t1)

    p3 = PriorityItem(id=new_id(), local_date=day, task_id=t3, position=3)
    with pytest.raises(MaxPrioritiesExceededError):
        resolve_priority_slot([p1, p2, p3], t4)


def test_carry_over_skips_completed_and_prevents_duplicates() -> None:
    day1 = date(2026, 11, 12)
    day2 = date(2026, 11, 13)
    done_task = Task(
        id=new_id(),
        title="Completed task",
        completed_at_utc=datetime(2026, 11, 12, 14, 0, tzinfo=timezone.utc),
    )
    open_shared = Task(id=new_id(), title="Already on day 2")
    open_carry_a = Task(id=new_id(), title="Carry me A")
    open_carry_b = Task(id=new_id(), title="Carry me B")

    tasks_by_id = {
        t.id: t for t in (done_task, open_shared, open_carry_a, open_carry_b)
    }
    source = [
        PriorityItem(id=new_id(), local_date=day1, task_id=done_task.id, position=1),
        PriorityItem(id=new_id(), local_date=day1, task_id=open_shared.id, position=2),
        PriorityItem(id=new_id(), local_date=day1, task_id=open_carry_a.id, position=3),
    ]
    target = [
        PriorityItem(id=new_id(), local_date=day2, task_id=open_shared.id, position=1),
    ]

    carried = compute_carry_over_task_ids(source, target, tasks_by_id)
    assert carried == [open_carry_a.id]

    # When day 2 already has 3 priorities, nothing else can be carried over
    full_target = target + [
        PriorityItem(id=new_id(), local_date=day2, task_id=open_carry_a.id, position=2),
        PriorityItem(id=new_id(), local_date=day2, task_id=open_carry_b.id, position=3),
    ]
    assert compute_carry_over_task_ids(source, full_target, tasks_by_id) == []


def test_week_bounds_and_overnight_midnight_projection() -> None:
    thursday = date(2026, 11, 12)
    monday, sunday = week_bounds_local(thursday)
    assert monday == date(2026, 11, 9)
    assert sunday == date(2026, 11, 15)
    assert len(week_dates(thursday)) == 7

    # Overnight block in Europe/Berlin (CET = UTC+1): 22:30 Thursday -> 01:30 Friday
    start_utc = local_wall_time_to_utc(datetime(2026, 11, 12, 22, 30), "Europe/Berlin")
    end_utc = local_wall_time_to_utc(datetime(2026, 11, 13, 1, 30), "Europe/Berlin")
    overnight = ScheduleBlock(
        id=new_id(),
        title="Late simulation run",
        start_utc=start_utc,
        end_utc=end_utc,
        display_zone="Europe/Berlin",
    )
    assert overnight.duration_seconds == 3 * 3600
    assert not block_overlaps_local_day(overnight, date(2026, 11, 11), "Europe/Berlin")
    assert block_overlaps_local_day(overnight, date(2026, 11, 12), "Europe/Berlin")
    assert block_overlaps_local_day(overnight, date(2026, 11, 13), "Europe/Berlin")
    assert not block_overlaps_local_day(overnight, date(2026, 11, 14), "Europe/Berlin")


def test_invalid_block_ranges_and_overlap_detection() -> None:
    s1 = datetime(2026, 11, 12, 9, 0, tzinfo=timezone.utc)
    e1 = datetime(2026, 11, 12, 10, 0, tzinfo=timezone.utc)

    with pytest.raises(InvalidBlockRangeError):
        ScheduleBlock(
            id=new_id(),
            title="Zero-length block",
            start_utc=s1,
            end_utc=s1,
            display_zone="Europe/Berlin",
        )

    with pytest.raises(InvalidBlockRangeError):
        ScheduleBlock(
            id=new_id(),
            title="End before start",
            start_utc=e1,
            end_utc=s1,
            display_zone="Europe/Berlin",
        )

    block1 = ScheduleBlock(
        id=new_id(),
        title="Morning Focus",
        start_utc=s1,
        end_utc=e1,
        display_zone="Europe/Berlin",
    )

    # Adjacent back-to-back block (10:00-11:00) must NOT overlap
    assert (
        find_overlapping_blocks(
            e1,
            datetime(2026, 11, 12, 11, 0, tzinfo=timezone.utc),
            [block1],
        )
        == []
    )

    # Overlapping block (09:30-10:30) MUST be reported, unless ignored by its own ID
    s2 = datetime(2026, 11, 12, 9, 30, tzinfo=timezone.utc)
    e2 = datetime(2026, 11, 12, 10, 30, tzinfo=timezone.utc)
    assert find_overlapping_blocks(s2, e2, [block1]) == [block1]
    assert find_overlapping_blocks(s2, e2, [block1], ignore_block_id=block1.id) == []


def test_dst_spring_forward_gap_and_fall_back_fold_in_europe_berlin() -> None:
    # Spring forward: Sunday 2026-03-29 02:00 -> 03:00 in Europe/Berlin (23-hour day)
    spring_start, spring_end = local_day_range_utc(date(2026, 3, 29), "Europe/Berlin")
    assert spring_end - spring_start == timedelta(hours=23)

    with pytest.raises(DstTransitionError) as gap_exc:
        local_wall_time_to_utc(datetime(2026, 3, 29, 2, 30), "Europe/Berlin")
    assert gap_exc.value.kind == "nonexistent"

    # Fall back: Sunday 2026-10-25 03:00 -> 02:00 in Europe/Berlin (25-hour day)
    fall_start, fall_end = local_day_range_utc(date(2026, 10, 25), "Europe/Berlin")
    assert fall_end - fall_start == timedelta(hours=25)

    with pytest.raises(DstTransitionError) as fold_exc:
        local_wall_time_to_utc(datetime(2026, 10, 25, 2, 30), "Europe/Berlin")
    assert fold_exc.value.kind == "ambiguous"

    first_pass_utc = local_wall_time_to_utc(
        datetime(2026, 10, 25, 2, 30), "Europe/Berlin", fold=0
    )
    second_pass_utc = local_wall_time_to_utc(
        datetime(2026, 10, 25, 2, 30), "Europe/Berlin", fold=1
    )
    assert first_pass_utc == datetime(2026, 10, 25, 0, 30, tzinfo=timezone.utc)
    assert second_pass_utc == datetime(2026, 10, 25, 1, 30, tzinfo=timezone.utc)
    assert utc_to_local(first_pass_utc, "Europe/Berlin").fold == 0
    assert utc_to_local(second_pass_utc, "Europe/Berlin").fold == 1


def test_planning_repository_priorities_carry_over_and_shared_completion(
    app_config: AppConfig,
) -> None:
    events: list[str] = []
    day1 = date(2026, 11, 12)
    day2 = date(2026, 11, 13)

    with DatabaseManager(app_config.db_path) as db:
        tasks = TaskRepository(db, on_committed=events.append)
        planning = PlanningRepository(db, on_committed=events.append)

        t1, p1 = planning.quick_add_priority(day1, "Finish Thermo problem set")
        t2, p2 = planning.quick_add_priority(day1, "Review fluid mechanics notes")
        t3 = tasks.create(Task(id=new_id(), title="Prepare CAD assembly"))
        p3 = planning.assign_priority(day1, t3.id)
        assert [p1.position, p2.position, p3.position] == [1, 2, 3]

        # Fourth priority via quick_add_priority must roll back atomically (no orphan task)
        with pytest.raises(MaxPrioritiesExceededError):
            planning.quick_add_priority(day1, "Fourth overflowing task")
        assert len(tasks.list_all()) == 3

        # Complete t1 via TaskRepository; shared completion is immediately visible
        done_at = datetime(2026, 11, 12, 16, 0, tzinfo=timezone.utc)
        tasks.set_completed(t1.id, done_at, expected_version=t1.version)
        stored_t1 = tasks.get(t1.id)
        assert stored_t1 is not None and stored_t1.is_completed

        # Carry over unfinished priorities to day2; run twice to prove no duplicates
        carried_first = planning.carry_over_priorities(day1, day2)
        assert [item.task_id for item in carried_first] == [t2.id, t3.id]
        assert planning.carry_over_priorities(day1, day2) == []

        day2_items = planning.list_priorities(day2)
        assert [item.task_id for item in day2_items] == [t2.id, t3.id]

        # Unlinking a priority removes only the priority slot, leaving the task intact
        planning.remove_priority(day2_items[0].id)
        assert len(planning.list_priorities(day2)) == 1
        assert tasks.get(t2.id) is not None

        # Reflection note round trip
        assert planning.get_daily_note(day1).reflection == ""
        planning.save_daily_note(day1, "Good focus on thermodynamics today.")
        assert (
            planning.get_daily_note(day1).reflection
            == "Good focus on thermodynamics today."
        )


def test_planning_repository_blocks_overlap_override_and_optimistic_lock(
    app_config: AppConfig,
) -> None:
    events: list[str] = []
    with DatabaseManager(app_config.db_path) as db:
        planning = PlanningRepository(db, on_committed=events.append)

        s1 = local_wall_time_to_utc(datetime(2026, 11, 12, 9, 0), "Europe/Berlin")
        e1 = local_wall_time_to_utc(datetime(2026, 11, 12, 11, 0), "Europe/Berlin")
        b1 = planning.create_block(
            ScheduleBlock(
                id=new_id(),
                title="Deep Work Block",
                start_utc=s1,
                end_utc=e1,
                display_zone="Europe/Berlin",
            )
        )
        assert b1.version == 1
        assert events == ["planning"]

        # Overlapping block refused by default with conflicting block metadata
        s2 = local_wall_time_to_utc(datetime(2026, 11, 12, 10, 30), "Europe/Berlin")
        e2 = local_wall_time_to_utc(datetime(2026, 11, 12, 12, 0), "Europe/Berlin")
        candidate = ScheduleBlock(
            id=new_id(),
            title="Overlapping Review",
            start_utc=s2,
            end_utc=e2,
            display_zone="Europe/Berlin",
        )
        with pytest.raises(ScheduleOverlapError) as exc_info:
            planning.create_block(candidate)
        assert [b.id for b in exc_info.value.overlapping_blocks] == [b1.id]
        assert events == ["planning"]

        # Explicit allow_overlap=True persists the overlapping block
        b2 = planning.create_block(candidate, allow_overlap=True)
        assert b2.version == 1
        assert len(planning.list_blocks_for_week(date(2026, 11, 12), "Europe/Berlin")) == 2

        # Update b1 and reject stale version 1 update
        b1_v2 = planning.update_block(
            replace(b1, title="Renamed Deep Work"), allow_overlap=True
        )
        assert b1_v2.version == 2
        with pytest.raises(OptimisticLockError):
            planning.update_block(replace(b1, title="Stale Update"), allow_overlap=True)

        planning.delete_block(b2.id)
        with pytest.raises(EntityNotFoundError):
            planning.delete_block(b2.id)