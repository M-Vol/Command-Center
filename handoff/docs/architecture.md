# Architecture and Data Contracts

## Design Decisions

Proposed implementation defaults, to record at M00:

- Supported CPython on Windows, with Python 3.13 as the proposed baseline after
  checking current PySide6 wheels. Do not upgrade the employer environment.
- PySide6 Widgets, one main window, named navigation destinations and a QSS theme.
- Standard-library SQLite for durable personal data. Cross-linked tasks, schedules
  and atomic proposal approval justify transactions; do not add an ORM initially.
- `pytest` for tests; `pytest-qt` only when GUI interaction tests are introduced.
- `requests` and `keyring` only for an explicitly cleared provider milestone.
- `zoneinfo` with `tzdata` on Windows for IANA zones. Example zone: Europe/Berlin;
  obtain the user's actual setting rather than infer it from the old application.
- No Strava persistence/analytics implementation until its gate is resolved.

## Target Layout

This is the future private project, not files included in this documentation package.
Create files as their milestone needs them; do not scaffold empty layers in bulk.

```text
personal-dashboard/
  handoff/                         this package
  reference/                       optional authorized sanitized source, never run
  pyproject.toml
  requirements-lock.txt            exact accepted environment, generated locally
  src/personal_dashboard/
    __init__.py
    __main__.py                     QApplication and composition entry point
    app.py                         window construction, named navigation
    config.py                      explicit paths, units, clock/zone injection
    domain/
      models.py                    shared IDs/enums/value objects
      planning.py                  blocks, priorities, schedule constraints
      projects.py                  task/project rules and timer state
      learning.py                  courses and exam/grade rules
      training.py                  fixed schedules, metrics, proposals
    storage/
      database.py                  connections, migrations, backup/restore
      repositories.py              parameterized persistence APIs
    services/
      launcher.py                   validated file/browser/executable operations
      credentials.py                conditional OS credential backend
      providers/                   only after the provider gate
    ui/
      controllers.py               service calls and Qt signals
      widgets.py                   shared widgets and chart wrappers
      pages/                       one file per implemented page
      resources/dashboard.qss
  tests/
    conftest.py                    temp storage, clock fixtures, fake services
    test_storage.py
    test_planning.py
    test_projects.py
    test_learning.py
    test_training.py
    test_launcher.py
    test_ui.py
    test_provider.py               conditional, synthetic fixtures only
```

Keep this structure modest. Split repositories or models only when their size and
ownership justify it. Domain modules must import neither Qt nor HTTP clients.

## Dependency Direction

UI -> controller/service -> domain rules and repository interfaces -> SQLite or
explicit provider adapter. Network adapters normalize inputs before domain use.
All callers use the same domain/repository contracts, including Today summaries.

Inject clock, data directory and external adapters at the composition root. Do not
compute storage paths at import time or read user data during module import.

## Storage Locations and Failure Policy

- Default personal root: `%LOCALAPPDATA%/PersonalDashboard`.
- Main file: `personal.sqlite3`, using schema version migrations.
- Non-sensitive logs: `logs/`, bounded retention, redacted identifiers and no
  credential/HTTP-body logging. Error reporting must be useful without real records.
- Test/portable override: `PERSONAL_DASHBOARD_DATA_DIR`, set before app creation.
- Credentials: verified Windows credential backend, never SQLite or source files.
- Conditional provider cache: separate, explicitly expiring storage outside normal
  backup/export. It is not an allowed long-term analytics database by default.

Create parent directories on deliberate startup, not import. Enable SQLite foreign
keys on every connection. Initially use default journaling and short transactions;
do not introduce WAL without a need and corresponding safe backup design. Use one
writer in the application, connection-per-thread if required, never a shared global
connection. Either prevent a second app instance or make concurrency explicit.

Fail visibly on an unreadable database, failed migration or unsupported newer
schema. Do not initialize over it. Back up before migrating; apply each migration
transactionally. A storage failure leaves unsaved form input available for retry.

## Proposed Main Schema, Version 1

Use UUID strings for local IDs. Keep external identifiers as source-qualified
strings. All foreign keys need documented deletion behavior and useful indexes.

| Entity | Fields and invariants |
| --- | --- |
| `settings` | key, JSON value; validated known values; no secrets |
| `projects` | id, title, goal, optional due_date, status, version |
| `courses` | id, name, optional credits, grade, exam_date, alternate_exam_date, version |
| `tasks` | id, title, notes, optional project_id/course_id/due_date/estimate_seconds, completed_at, version; CHECK at most one of project_id/course_id |
| `focus_sessions` | id, task_id, started_at_utc/end_at_utc or manual_date, duration_seconds, source |
| `daily_notes` | local_date primary key, reflection |
| `priorities` | id, local_date, task_id, position CHECK 1-3; unique day/task and day/position (together enforce at most three) |
| `schedule_blocks` | id, title, start_utc, end_utc, display_zone, optional task_id, version |
| `training_sessions` | id, block_id unique, optional plan_id (NULL = manual session), sport, kind, planned_seconds, optional target_distance_m, status, version |
| `training_plans` | id, goal, version, settings snapshot and rule_version |
| `training_completions` | id, session_id unique, optional eligible activity_ref, manual result, provenance |
| `training_proposals` | id, plan_id, base_version, rule_version, created_at, status, input provenance, before/after changes |
| `proposal_events` | id, proposal_id, action, timestamp, transaction/change reference |
| `shortcuts` | id, kind, label, category, target, JSON argument list, position |

Scheduled training owns one `schedule_blocks` row. Editing or removing it updates
both rows in one transaction. The planner displays that same block, not a copy.
Manual completion data is independent personal input, not a container for API-derived
data to evade provider retention. Do not auto-fill it from restricted sources.

A quick priority creates or selects a task. Completion comes from the task row;
there is no separate priority `done` flag. Deleting a referenced task is either
blocked with explanation or archives it; do not silently erase session history.
Unlinking a priority does not delete its task. Project/course names are display data.

## Service Contracts

- `PlanningService`: add/update block with expected version; list week; assign/remove
  priority; carry over unfinished task references without duplicates.
- `ProjectService`: task CRUD/completion; start/pause/stop timer; persist segments
  against task ID. A monotonic clock measures live elapsed time; UTC timestamps
  describe events. Choose and test the exit/restart policy before timer UI release.
- `TrainingService`: build a preview without writes; commit accepted fixed plan;
  generate proposals; approve/reject/undo with version checks and a transaction.
- `ActivitySource`: return normalized activity summaries with source/permissions/
  expiry metadata. This is a narrow app-internal boundary, not a re-exposed Strava
  proxy or generic platform. Real Strava analytics remains blocked.
- `ShortcutService`: validate kind/target/arguments, launch safely, return a result.
- `BackupService`: snapshot through SQLite backup API, manifest/version/checksum,
  validated restore with automatic pre-restore safety copy.

Return domain results/errors, not widgets. UI change signals follow successful
commits. A failed operation must not leave the in-memory view pretending it succeeded.

## Time, Units and Provenance

- UTC aware timestamps for actual instants; local ISO dates for priorities/due dates.
- Store durations in seconds, distance/elevation in metres and HR in bpm. Convert
  only at display/input boundaries. Never average speeds or paces unweighted.
- Retain provider UTC offset/zone metadata if permitted; use local day boundaries
  for weekly UI and UTC conversion for queries. Test DST gaps, folds and midnight.
- Naive input at a DST transition needs a user-visible ambiguity/nonexistence check.
- An unknown value is `None`, distinct from a measured zero. Track metric sample
  coverage; summary HR does not establish a timestamped HR stream.
- Every activity input carries source, acquired_at, allowed_purposes and expiry if
  applicable. Reject a disallowed source before calculating or persisting derivatives.
- No default maximum HR, FTP, HRV, fitness age or recovery score inferred from age.

## Qt and Resource Lifecycle

Use QObject signals to update main-thread views. Workers handle finite network
requests with timeouts; a busy flag disables duplicate requests. Worker completion
cleans up references on success and failure. On close, prevent new work, close local
transactions and ignore late results safely; do not kill active threads unsafely.

Refresh only necessary views. Preserve selection, scroll position and unsaved form
drafts. Timer ticks update elapsed labels, not entire tables. Keep chart calculations
outside paint events and provide a textual alternative for important values.

## Backup, Restore and Export

Backups contain only the main personal database and a manifest, never credentials,
provider cache, restricted derivatives, logs or original shortcut files. Exclude
secrets even if a future developer mistakenly adds a settings key for them.
Close/reopen connections safely for restore; validate schema, checksums, foreign
keys and SQLite integrity in staging first. An invalid archive leaves live data
untouched. No bulk deletion of user paths, and no shell extraction of archives.
CSV exports, if later added, must guard spreadsheet formula injection.