# Implementation Plan

Implement on the private laptop. This package supplies no runnable app or passing
application tests. Each milestone is split into small browser-chat change sets.
Read [Verification](verification.md) and update [Progress](progress.md) after each.

## Order and Rules

Main path: M00 -> M01 -> M02 -> M03 -> M04 -> M05 -> M06 -> M07 -> M09 -> M10.
M08 is a separate conditional provider branch after G01 and M07. Do not make
the personal app wait for API approval. M09 uses manual/eligible synthetic inputs
until a real source is explicitly allowed; that is not completion of the requested
Strava feature. No new import format/provider without user approval.

For every slice: read current relevant files, state one behavior and falsifying
test, implement domain/persistence before UI where relevant, run focused tests,
repair locally, then record results. Do not batch multiple failing milestones.

## M00: Scope, Transfer and Feasibility

**Inputs:** start guide, product specification, source map, provider specification.

**Deliverables:** update the decision register and milestone ledger only. Confirm
source transfer permission, supported platform, core navigation/defaults, learning
mode and units/zone. Decide whether an authorized source reference is available.
Keep goals/health/credentials for local app setup, not AI uploads. Record G01 as
blocked pending a provider decision; ask permission before changing the source.

**Check:** walk each confirmed requirement against a milestone. Review transfer
allowlist, no corporate runtime data, and the Strava policy finding.

**Exit:** no unacknowledged blocking assumptions about source transfer or platform.
Training data access may remain explicitly blocked. Stop source transfer if not
authorized, and use the source-free route rather than copying anyway.

## M01: Personal Shell and Environment

**Dependencies:** M00. **Inputs:** architecture, PySide6 skill, optional sanitized UI reference.

**Likely files:** `pyproject.toml`, package entry point, `app.py`, `config.py`,
`ui/resources/dashboard.qss`, `tests/conftest.py`, `tests/test_ui.py`.

Create a supported Windows venv, record actual versions and minimal dependencies.
Provide `python -m personal_dashboard`, a named-navigation window and an empty Today
view. Add no unimplemented widgets pretending to work. Enable later pages only when
their milestone is ready. Ensure no path or data read happens during import.
`config.py` provides a default IANA time zone and units from the start, because M03
needs them; the Settings UI to change them follows in M06.

**Focused checks:** import the domain/config package without launching Qt; offscreen
startup/close test with injected temp root; manual Windows launch and resize.

**Exit:** app launches, closes cleanly and uses only its personal root. No work
imports, pywin32, network request, registry mutation or old-app data access.
Stop if a supported Qt/Python combination cannot be installed; diagnose before UI work.

## M02: Persistence, IDs and Recovery Foundation

**Dependencies:** M01. **Inputs:** architecture schema and persistence verification cases.

**Likely files:** `domain/models.py`, `storage/database.py`, `storage/repositories.py`,
`tests/test_storage.py`, shared test fixtures. Add tables only as now needed, with
later migrations for later modules; keep the version-1 contract documented.

Implement stable IDs, parameterized SQL, transactions, validated settings and schema
versioning. Add the data-root override, safe failed-load behavior, pre-migration
backup and a second-instance/concurrency policy. Add backup plumbing using SQLite
backup API; expose its UI in M10. No provider data or credentials in the main store.

**Focused checks:** CRUD round trip, rollback on injected write failure, foreign-key
enforcement, migration success/failure, corrupted/newer schema preservation and root
isolation. Test that changing names preserves linked IDs.

**Exit:** invalid/unreadable data cannot be silently replaced and successful signals
cannot precede commit. Stop if schema/relationship ambiguity affects the next slice.

## M03: Priorities, Tasks and Weekly Planner

**Dependencies:** M02. **Inputs:** product Planner/Today, planning contracts, PySide6 skill.

**Likely files:** `domain/planning.py`, task repository methods, controllers,
`ui/pages/planner.py`, `ui/pages/today.py`, `tests/test_planning.py`, UI tests.

Build tasks and up-to-three daily priority references first. Add completion,
carry-over and reflection persistence. Then add local weekly blocks through forms,
week navigation, editing/deleting, overlap warning and UTC/zone conversion. Today
reads the same models. Preserve unsaved reflection drafts during refresh.

**Focused checks:** fourth-priority refusal, duplicate carry-over, task completion
visible in both views, unsaved draft retention, invalid/overnight blocks, DST folds/
gaps, week boundary and overlap behavior.

**Exit:** restart retains accepted data; no duplicate completion flags; weekly
planning is real editable functionality, not seven static copies of Today.

## M04: Projects and Optional Focus Sessions

**Dependencies:** M03. **Inputs:** project specification, relevant TaskTimer reference if available.

**Likely files:** `domain/projects.py`, repositories, `ui/pages/projects.py`, controllers,
`tests/test_projects.py`, existing UI tests. Reuse shared tasks, do not fork them.

Add projects, task notes/due dates/estimates and archive behavior. Implement optional
timer with injected monotonic clock, pause/stop/manual sessions. Select an explicit
restart policy: proposed default saves the active segment on normal close, marks
unclean termination incomplete and asks how to handle it; never count closed-laptop
time automatically. Persist enough checkpoints to support the chosen policy.

**Focused checks:** state transitions, no double saved segment, failed save retry,
close/restart, interrupted segment resolution, stable history after rename, manual
duration > 0 and task completion reflected on Today.

**Exit:** projects work without using the timer; focus time is not a workday total.
Stop if timer checkpoint/retry semantics risk duplicates or silent loss.

## M05: Learning and Studies

**Dependencies:** M04. **Inputs:** chosen learning mode, relevant studies/metric reference.

**Likely files:** `domain/learning.py`, course repository methods,
`ui/pages/learning.py`, `tests/test_learning.py`, shared UI tests.

Create courses, learning tasks and linked study sessions. Add optional exam dates,
two undecided date choices and selected-course editing. Add credits/grades only
in the approved degree mode. Reuse ID-based sessions, not task-name matching.

**Focused checks:** single/no/two dates, invalid duplicate dates, rename without
detached sessions, course deletion/archive links, weighted grade/pass conventions,
no duplicate session in combined project/learning totals.

**Exit:** chosen learning mode is usable; personal study summaries refresh correctly.
Stop for grading-system clarification rather than silently choose another convention.

## M06: Shortcuts and Local Settings

**Dependencies:** M02; follow M05 in the browser sequence. **Inputs:** shortcut workflow,
DocumentController/Launcher reference if allowed, architecture security rules.

**Likely files:** `services/launcher.py`, shortcut repository methods,
`ui/pages/shortcuts.py`, `ui/pages/settings.py`, `tests/test_launcher.py`.

Add website/file/folder/application shortcuts with validation and explicit argument
lists. Use the user's default browser. Add personal preferences and optional module
visibility; data is retained when a module is hidden. Group launch is explicit and
confirmed. Start manually; no autostart or registry reuse.

**Focused checks:** mock launch adapters (never launch real apps in automated tests),
missing paths, spaces/non-ASCII paths, unsafe schemes, shell-like input, edit/remove
without target mutation, and one result per grouped item.

**Exit:** all kinds work locally and failures are actionable. No arbitrary shell
execution, accidental file deletion or copied employer launcher entries.

## M07: Fixed Combined Training Planner

**Dependencies:** M03 and M06. **Inputs:** training spec, training skill, approved local setup defaults.

**Likely files:** `domain/training.py`, training repositories,
`ui/pages/training.py`, `tests/test_training.py`, shared UI tests.

First implement manual training sessions and completion independent of providers.
Then preview a fixed template-driven combined run/ride week using configured caps,
availability, rest days, locked sessions and hard-session spacing. Commit preview
only after acceptance. Create planner blocks in the same transaction. Add clear
reasons for unplaced sessions and input validation, not a fabricated best plan.

**Focused checks:** rest/availability constraints, maximum duration, hard run/ride
spacing, impossible schedule, no-history/manual route, preview has no writes,
commit rollback and the same session shown in Planner and Training.

**Exit:** fixed planning and manual completion work offline. No claim of live Strava
or scientifically validated readiness. Stop generation when required constraints
are missing or inconsistent; offer manual editing.

## M08: Conditional Strava Integration

**Dependencies:** G01 cleared for the exact operations, and M07 (Training page).
**Inputs:** current official documentation, permitted design decision, provider skill.

**Likely files:** conditional `services/providers/strava.py`, credential service,
separate expiring cache, `tests/test_provider.py`, Training connection controls.

Do not create a durable API archive. Implement only documented permitted purposes,
including subscription/registration eligibility, consent, loopback OAuth, vault
storage, serialized refresh, read-only requests, scoped cache/deletion rules,
rate-limit handling and required event/revocation detection. Resolve webhook
reachability before claiming compliance; do not add hosting without permission.

**Focused checks:** synthetic HTTP fixtures for state mismatch/replay, denied scope,
rotation failure, 401/403/429/5xx/timeouts, pagination, duplicate IDs, cancellation,
expiry on startup, source deletion, revocation and excluded backup content.

**Exit:** only if automated tests and authorized local account checks pass and all
policy obligations are met. Otherwise leave blocked with the specific reason.
Development assistance never receives actual API data or credentials.

## M09: Metrics and Approval-Based Adaptation

**Dependencies:** M07; real provider inputs additionally need G01 and M08 clearance.
**Inputs:** metrics definitions, eligible provenance rules, training skill.

**Likely files:** extend `domain/training.py`, repositories,
Training activities/trends/proposal views, `tests/test_training.py`.

Implement pure metrics from the specification with synthetic fixtures first.
Use explicitly permitted real inputs only; don't silently replace Strava with a
different feed. Add conservative rule families in order: availability changes,
confirmed missed-session reschedule, user-requested reduction/rest, then optional
metric progression under an agreed template and constraints.

Proposals include inputs/coverage/reason, before/after sessions, plan version and
rule version. Approve atomically; Reject changes no sessions; Undo checks conflicts.
No increase driven solely by missing data or isolated HR changes.

**Focused checks:** weighted pace/speed, zero/partial baseline, missing HR/streams,
source eligibility, stale proposal, repeat approval, reject, transactional failure,
undo after later edit/completion and invariant checks across sports.

**Exit:** each change is explainable and controlled by the user. Mark synthetic-only
analysis explicitly; this does not meet the original Strava-analysis requirement.

## M10: Release Readiness and Handoff

**Dependencies:** core milestones accepted; unresolved M08 must remain visible.
**Inputs:** verification matrix, all current code, progress/decision log.

**Likely files:** Settings backup/restore UI, resource handling, user setup/readme,
tests for restore and final UI integration. Optional installer work is a separate
approved change, not a condition for running the Python app.

Add validated backup/restore with pre-restore copy, confirm secrets/provider caches
are excluded, then test startup/offline/close and error states. Review navigation,
long text, keyboard focus, 100%/150% DPI and small-window scrolling. Document exact
accepted Python/dependency versions and launch commands. Capture only synthetic
screenshots for AI review. Provide known limitations and recovery instructions.

**Focused checks:** all automated tests; restore success/corruption/newer schema/
unsafe archive handling; manual Windows checklist and full personal workflow.

**Exit:** every requirement is passed, deliberately deferred or explicitly blocked;
no fake integration status. The user can restart and resume development using only
the current private project, progress document and a new Gemini conversation.