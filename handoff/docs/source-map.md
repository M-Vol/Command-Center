# Existing Source Map and Transfer Boundary

This is a reference map, not a transfer license or a claim that source is uploaded.
Original relevant files are `morning-routine-dashboard.py`, `metrics.py` and
`dashboard.qss` in the existing Morning routine project. Consult actual current
source before transplanting behavior. No code has been copied into this package.

## Reuse Map

| Existing surface | Personal use | Required adjustment |
| --- | --- | --- |
| `Page`, `MainWindow`, `scrollable` | Single window, navigation, scrollable views | New pages, no work controllers; avoid index assumptions |
| `Card`, `KpiTile`, charts | Summaries and visualizations | Use selectively; no employer branding or wall of KPI tiles |
| `Palette`, QSS, `load_stylesheet` | Consistent custom painting and widget styles | Personal palette and bundled resource lookup |
| `Worker`, `WorkerSignals`, `InfoFeeds._run` | Background requests and result signals | Explicit completion lifecycle, cancel/close handling, no Qt access in workers |
| `PlanStore`, `PlanController`, `fill_plan_list`, `PlanPage` | Priorities, carry-over, reflection | Daily top-three only; add new weekly block model and stable task links |
| `TaskStore`, `TaskTimer`, `TaskController`, `TaskTimerPanel` | Focus timer and manual sessions | Use stable task/course IDs and repository API instead of names/JSON internals |
| `DeadlineStore`, `DeadlineController`, `DeadlinesPage` | Personal due dates | Consolidate with task due dates where appropriate; avoid two completion truths |
| `StudyStore`, `StudyController`, `CourseEditDialog`, `StudiesPage` | Courses, exams, credits | Preserve two possible dates; replace name-matched study time |
| `DocumentStore`, `DocumentController`, `DocumentEditDialog`, `DocumentsPage` | Original-file shortcuts | Extend kinds to folders, websites and apps; preserve target files |
| `SettingsStore`, `apply_runtime_settings` | Editable preferences | Remove company defaults and mutable module globals in new app |
| `read_json`, `write_json` | Atomic-write and corruption-handling principles | Main data moves to SQLite transactions; no blind whole-app JSON migration |
| `metrics.task_totals`, `planned_vs_actual` | Project summaries | Adapt to new models/IDs and verify units |
| `metrics.plan_progress`, `plan_streak`, `plan_history` | Priority summaries | Keep optional, no productivity score |
| `metrics.is_passed`, `ects_progress`, `weighted_grade`, `grade_trend`, `next_exam` | Optional degree features | Read their conventions first; do not assume all grades/credits count |

## Do Not Bring Across

- `WorkdayStore`, `WorkdayTracker`, `WorkdayController`, `WorkdayControls`,
  `WorkdayPage`, overtime and ArbZG break calculations.
- `fetch_outlook_meetings`, `fetch_outlook_inbox`, Outlook COM/pywin32 and company
  application launch options. Do not install pywin32 in the personal environment.
- Existing employer links, browser executable path, location/name defaults,
  startup selection, branding, autostart registry entry or personal saved JSON.
- `build_day_review` and weekly work reports unchanged: they depend on removed
  workday data. Design personal summaries from personal models instead.
- Blind numeric page-index coupling: the old dashboard emits integers such as 8
  for Documents. Use named destinations in the new app.

## Important Limits of the Reference

- It has nine navigation entries including Documents; older handoff text predates
  the current multipage dashboard and is not reliable for current behavior.
- The data stores are embedded in a Qt-importing module. Pure tracker behavior is
  separable conceptually, but importing that file still requires its dependencies.
- The old UI reads `store.data` directly in many places. A new SQLite repository
  cannot be substituted without updating those callers. Do not recreate that
  mutable dictionary contract just to preserve UI code verbatim.
- Study time currently matches task names. This is precisely what stable IDs fix.
- Existing JSON writing is atomic for a single file, not transactional across files.
- No persistent automated suite was verified. Prior sessions used ad-hoc offscreen
  checks; do not claim the source arrived with a passing test suite.
- The legacy environment was reported as Python 3.9. Do not copy that venv or make
  it the new support target. Verify a supported Python/PySide6 combination locally.

## Source-Free Route

If source transfer is not authorized, implement from the product specification and
architecture in a new private project. Use standard Python/Qt documentation and
ordinary patterns. Mark reference reuse as unavailable in the progress log; never
invent implementation details of code Gemini has not received.