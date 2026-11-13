# Product Specification

## Status and Goal

This specification turns the agreed direction into implementable defaults. The user
requested a handoff for Gemini, not changes to the work application. Detailed module
boundaries and training parameters remain proposals until M00 records acceptance.

Goal: one calm, useful personal desktop workspace for deciding what to do today,
planning a week, progressing projects and studies, and organizing running/cycling.
It should be useful offline and should not judge the user with a productivity score.

## Decision Register

| Item | Status | Decision |
| --- | --- | --- |
| Platform | Confirmed | Windows; Python/PySide6 desktop |
| Project/data separation | Confirmed | New project, fresh data, old app untouched |
| Coding workflow | Confirmed | Gemini browser chat; user runs changes locally |
| Core interests | Confirmed | Planning, projects/hobbies, learning/studies, shortcuts |
| Training | Confirmed | Running and cycling; approve suggested adaptations |
| Available sensors | Confirmed | Duration, distance, elevation, heart rate |
| Provider preference | Confirmed | Strava API, not an imports-first substitution |
| API analytics feasibility | Blocked | Published policy restrictions; see provider specification |
| Navigation/page names | Proposed | Today, Planner, Projects, Training, Learning, Shortcuts, Settings |
| Activities/insights | Proposed | Views inside Training, rather than extra top-level pages |
| Calendar | Proposed | Manual local weekly schedule first; no external calendar sync |
| Learning depth | Open | Keep courses/exams/optional ECTS or generalize further? |
| Training goals and limits | Open | User enters sport goals, availability, baseline and constraints locally |
| Weather/news | Deferred | Optional later; not a prerequisite for the personal MVP |
| Other personal modules | Excluded | No added habits, finance, diet or home-admin module without approval |

## Today

- Today grows with the milestones: each module adds its summary when it lands
  (training appears after M07). Never show a summary for an unbuilt module.
- Show date, up to three priorities, due/overdue personal tasks, today's scheduled
  blocks, next planned training session and quick shortcuts.
- Complete a task or priority once and reflect the change everywhere via its ID.
- Select a summary to open the corresponding detailed page with the item selected.
- Show meaningful empty, loading, offline and error states independently per module.
- Do not show placeholder zero values as if the user had completed a sync.

Acceptance: adding/completing a priority refreshes Today and Planner; restarting
preserves it. No work timer, overtime, employer links or corporate mail appears.

## Planner

- Daily top-three priorities plus a seven-day view, with previous/next week and Today.
- Add, edit, move, resize through a form, or delete a personal scheduled block. Start
  with predictable forms and selection; drag/drop is optional polish, not a gate.
- A block has a title, start, end and optional task/training/learning reference.
- Warn about overlaps; require an explicit override for overlapping personal blocks.
  Training generation must not silently override an occupied or rest-only slot.
- Carry unfinished priorities forward explicitly, without duplicate references.
- Allow reflection notes per day without losing an unsaved draft during refresh.

Acceptance: changing the week does not lose edits; DST and overnight blocks are
handled deliberately; past completed training is not moved by planning suggestions.

## Projects

- Create projects with title, optional goal/date, status and tasks.
- Tasks support title, notes, optional due date, estimate and completion/reopening.
- Reuse tasks for priorities, scheduled blocks and optional focus sessions. Do not
  create independent copies that later disagree about completion.
- Optional Start/Pause/Stop timer records sessions per task, independently of any
  workday concept. Manual sessions accept positive duration and a chosen date.
- Renaming a project, task or course must not detach its session history.

Acceptance: a task completed from Today becomes completed in its project; a task
rename retains all sessions; a failed write leaves both UI and saved state consistent.

## Training

- Views: Calendar, Plan Builder, Activities, Trends, Proposed Changes.
- Build a combined running/cycling schedule from explicit goals, availability,
  fixed commitments, rest days and a user-confirmed conservative starting template.
- Manual editing and manual completion must work without Strava.
- Eligible activity sources are explicit. Real API-driven analysis remains blocked
  until the provider gate is resolved; development uses entirely synthetic data.
- Associate a completed activity with a planned session through an explicit match
  confirmation. A suggestion must explain sport/time/duration differences.
- Show duration/distance/elevation totals separately by sport and clearly label HR
  availability. Only offer HR zone time if valid timestamped samples and zones exist.
- Adaptation proposals show reason, inputs, before/after sessions and uncertainty.
  Approve, Reject and Undo operate on future sessions with version-conflict checks.
- Missing activity data must never be treated as proof the user skipped training.

Acceptance: fixed planning works offline; approving a proposal changes only its
listed future sessions atomically; rejection changes none; repeated approval cannot
apply it twice. Blocked provider features are visibly unavailable, not fake-synced.

## Learning

- Default scope: courses with goals, optional exams, optional credits/grades and
  linked study tasks/sessions. Confirm this default in M00.
- Retain optional two possible exam dates until the user chooses one.
- Track study time by a stable course ID, not exact name matching.
- If degree mode is enabled, use ECTS-weighted grades for passed courses only,
  respecting the existing metric's actual grading convention after verifying it.
- Keep general project time and study time views consistent without counting a
  linked session twice in combined totals.

Acceptance: rename a course without losing time; legacy-style single exam date and
no date remain valid; credit/grade widgets can be absent outside degree mode.

## Shortcuts

- Add, edit, reorder, categorize, launch and remove shortcuts.
- Kinds: website, local file, local folder and application with explicit arguments.
- Open original files in their registered application; never copy or delete them.
- Check HTTP(S) links and local target availability; use the default browser by
  default instead of assuming Edge exists at a particular path.
- App launch uses a chosen executable and separate argument entries, not a shell
  command string. Do not import or launch executable targets from untrusted data.
- A grouped launch asks for confirmation and reports each result separately.

Acceptance: spaces/non-ASCII in paths work; missing targets give a recoverable error;
removing a shortcut leaves its target intact; command-like text is never executed.

## Settings and Quality

- Profile name, language/date presentation, time zone, units and optional module
  visibility. Proposed units: kilometres, metres, bpm and minutes; confirm in M00.
- A local backup/restore flow validates version and integrity before replacement.
- No credentials, provider cache or source-restricted data in ordinary backups.
- Start manually first. Tray behavior/autostart/installer are later opt-in features.
- Controls work with keyboard focus; errors are not conveyed by colour alone.
- Check 100% and 150% Windows display scaling and a 1000x680 window. Scroll instead
  of clipping; keep long titles readable and use tooltips for elided labels.
- Network calls never freeze the interface. Local core functions need no internet.

## Explicit Non-Goals

No workday tracking, legal break compliance, corporate integrations, multi-user
service, cloud hosting, external calendar sync, generative coaching, wearable sync,
Strava uploads, social feeds or full financial/medical records. Do not promise
fitness gains or diagnose readiness/injury from the available metrics.