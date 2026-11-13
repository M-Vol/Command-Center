# Progress and Decisions

Updated: 2026-11-11. Keep this file current on the private laptop.

## Current State

- The implementation handoff package has been authored. It is not the personal app.
- No application source, runtime data, credentials or virtual environment is bundled.
- The original dashboard code and saved data have not been intentionally modified.
- No private-laptop environment, app test or live Strava check has been executed.
- Next action: begin M00 with the kickoff prompt, resolve its limited scope questions,
  then implement M01 in the new private project.

## Decisions

| ID | Status | Decision |
| --- | --- | --- |
| D01 | Confirmed | Separate Windows/Python/PySide6 personal app; fresh data |
| D02 | Confirmed | Gemini browser chat; user applies edits and runs tests |
| D03 | Confirmed | Planning, projects/hobbies, learning/studies, shortcuts |
| D04 | Confirmed | Running/cycling training; adaptations need user approval |
| D05 | Confirmed | Duration, distance, elevation and HR are available metrics |
| D06 | Confirmed preference | Strava API; no automatic switch to file imports |
| D07 | Confirmed | Seven main pages; Activities/Trends inside Training |
| D08 | Confirmed | SQLite main store; new namespace; vault/cache separate |
| D09 | Confirmed | Manual local weekly calendar; no external calendar sync |
| D10 | Confirmed | Learning mode: courses/exams and optional ECTS/grades |
| D11 | Confirmed | Source-free route |
| D12 | Confirmed | Supported Python 3.13 if current PySide6 wheels support it |
| D13 | Confirmed | Personal time zone, units and training setup defaults confirmed locally |
| G01 | BLOCKED | Strava API data limited to a 7-day cache (5.5/6.2), no AI context (5.3); analytics clause 5.4 ambiguous; clarify with Strava |
| D14 | Open | Alternative activity source for long-term history: Strava bulk export, device files, manual only, or none |

No default here grants permission to transfer employer-held source or to use data
contrary to a provider's terms. No new source or hosted infrastructure is approved.

## Milestones

| Milestone | Status | Evidence / next action |
| --- | --- | --- |
| M00 Scope and transfer | DONE | Confirm open decisions and acknowledge G01 |
| M01 Personal shell | NEXT | Needs new private project and verified Python |
| M02 Persistence | NOT STARTED | Needs M01 |
| M03 Planner | NOT STARTED | Needs M02 |
| M04 Projects | NOT STARTED | Needs M03 |
| M05 Learning | NOT STARTED | Needs M04 and learning choice |
| M06 Shortcuts/settings | NOT STARTED | Needs core storage |
| M07 Fixed training | NOT STARTED | Needs planning and local setup constraints |
| M08 Strava | BLOCKED | G01; no live integration promised |
| M09 Metrics/adaptation | NOT STARTED | Synthetic/manual-eligible development after M07; real sources gated |
| M10 Release readiness | NOT STARTED | Depends on accepted core milestones |

## Open Risks

- G01 means the requested API-backed analysis is not currently implementable as
  originally envisaged under the reviewed published policy. Seek clarification;
  do not bury this as an ordinary OAuth setup step.
- Desktop-only webhook/deauthorization feasibility is unresolved. Hosting would
  require a separate user decision and security/maintenance plan.
- Original reference has no verified persistent automated suite; establish tests
  rather than claiming existing coverage.
- Timer crash/checkpoint policy, learning grading convention and training template/
  cap defaults need explicit choices before their milestone can pass.

## Change Log Template

Append after a locally verified slice; do not overwrite earlier evidence.

```text
Date:
Milestone / slice:
Files changed:
Behavior delivered:
Decisions changed (IDs):
Focused command and environment:
Result: PASS / FAIL / NOT RUN / BLOCKED
Manual checks actually performed:
Known issues and deferred work:
Next smallest action:
Files needed in next Gemini chat:
```

## Resume Snapshot Template

```text
Current accepted milestone:
Current in-progress slice:
Python/PySide6/package versions:
Launch command:
Data-root configuration (no personal absolute paths needed):
Last focused test and result:
Last full test and result:
Uncommitted/local edits to preserve:
Active blockers, including G01:
Next action:
```

Upload this file, the project instructions, relevant specification/skill and current
files when resuming. Do not rely on Gemini remembering an earlier conversation.

## Change Log
Date: 2026-11-12
Milestone / slice: M03 / Slice M03.2 — Schema v2 Migration & Parameterized PlanningRepository
Files changed: src/personal_dashboard/domain/planning.py, src/personal_dashboard/storage/__init__.py, src/personal_dashboard/storage/database.py, src/personal_dashboard/storage/repositories.py, tests/test_storage.py, tests/test_planning.py
Behavior delivered: Added SQLite v2 migration (daily_notes, priorities, schedule_blocks) and PlanningRepository with atomic quick-add priority+task, duplicate-free carry-over, daily reflection persistence, and schedule block CRUD with overlap warnings, explicit overrides, and optimistic version checks.
Decisions changed (IDs): None (M01 and M02 DONE; M03 in progress; D01–D13 confirmed; G01 remains BLOCKED; D14 remains Open).
Focused command and environment: .\.venv\Scripts\python.exe -m pytest -q tests/test_planning.py tests/test_storage.py (Windows PowerShell, CPython 3.13.17 / PySide6 6.12.0)
Result: PASS (21 passed focused, 29 passed full suite)
Manual checks actually performed: None (automated storage & planning suite).
Known issues and deferred work: G01 remains blocked pending Strava API policy clarification; Planner & Today PySide6 UI follows in Slice M03.3.
Next smallest action: Implement Slice M03.3 (Planner & Today views + controllers + offscreen UI tests) to complete M03.
Files needed in next Gemini chat: GEMINI.md, docs/progress.md, docs/architecture.md, docs/product-spec.md, skills/pyside6-module/SKILL.md, src/personal_dashboard/app.py, src/personal_dashboard/__main__.py, src/personal_dashboard/storage/repositories.py, tests/test_ui.py.