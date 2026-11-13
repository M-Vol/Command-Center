# Setup and Verification Guide

These commands are for the future private project. No application, test suite,
package metadata or lockfile is included in this handoff. Do not run install/test
commands expecting them to work before the relevant milestone creates those files.

## Supported Windows Setup

Install a supported CPython from an appropriate trusted source on the private
laptop. Proposed baseline is 3.13, subject to current PySide6 wheel compatibility.
No administrator rights or execution-policy change should be needed for the venv.
If `py` is not present, use the chosen interpreter's full path instead.

From the new project root, after checking the installed interpreter:

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

M01 creates `pyproject.toml` with a `src/` layout and a `dev` extra. Initially list
PySide6, Windows `tzdata`, pytest and pytest-qt as needed. Do not install pywin32,
provider clients or unrelated packages. Then run:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import sys, PySide6; print(sys.version); print(PySide6.__version__)"
.\.venv\Scripts\python.exe -m personal_dashboard
```

Record exact working versions in progress. At release, generate a reproducible
lock using the project's chosen packaging workflow. A `pip freeze` snapshot is
useful evidence, not automatically a portable cross-platform lock. Do not invent
package versions or reuse the employer laptop's environment.

## Storage Isolation and Test Harness

- `tests/conftest.py` must inject a unique temporary data directory for each test
  or appropriate fixture, before application construction. Domain imports perform
  no I/O. Tests fail if the real app root would be used.
- Use fake clocks, synthetic data and fake HTTP/launch adapters. No automated test
  opens a browser, launches a target app, reads a real vault or calls a live API.
- Set offscreen platform before starting the Python test process. For Windows
  offscreen fonts, use the Windows Fonts directory when needed.
- Scope environment overrides to the test process or restore them in `finally`.
- Use pytest-qt's application fixture; don't start multiple QApplication instances.
  Stub modal dialogs deliberately and assert their outcomes. Never leave a test
  waiting for input. The reference app's end-day flow opens a modal review dialog.

Example headless run once the relevant tests exist:

```powershell
$previousPlatform = $env:QT_QPA_PLATFORM
$previousFonts = $env:QT_QPA_FONTDIR
try {
    $env:QT_QPA_PLATFORM = 'offscreen'
    $env:QT_QPA_FONTDIR = Join-Path $env:WINDIR 'Fonts'
    .\.venv\Scripts\python.exe -m pytest -q tests/test_ui.py
} finally {
    $env:QT_QPA_PLATFORM = $previousPlatform
    $env:QT_QPA_FONTDIR = $previousFonts
}
```

Run only the tests for the slice just changed first. For example:

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_planning.py
.\.venv\Scripts\python.exe -m pytest -q tests/test_training.py -k proposal
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q src
```

The full suite also needs the offscreen environment if it includes UI tests. GUI
test failure is not fixed by deleting tests or suppressing unexpected exceptions.
Compilation does not prove a behavior test passed.

## Required Automated Acceptance Matrix

| Slice | Minimum discriminating checks |
| --- | --- |
| Startup | Temp root only; no import I/O/work imports/network; clean close |
| SQLite | FK enabled; parameterized writes; rollback; unsupported/corrupt schema untouched |
| Migration | Pre-migration backup; transactional rollback; restored old schema usable |
| Priorities | Maximum three; duplicate carry-over prevented; shared completion truth |
| Schedule | Invalid/end-before-start; UTC/local weeks; midnight; DST gap/fold; overlaps |
| Projects/timer | Fake monotonic clock; state transitions; retries; no duplicate sessions; crash recovery |
| Learning | Stable course IDs after rename; optional dates; weighted grade convention |
| Shortcuts | Mock targets; safe HTTP(S); no shell; quoted/spaced paths; removal preserves file |
| Training | Combined constraints; fixed preview has no writes; impossible schedule reasons |
| Metrics | Totals-based pace/speed; zero baseline N/A; missing HR; coverage and source purpose |
| Proposals | Atomic approval; stale/repeat/reject; failed write; safe undo; immutable completed history |
| Provider | Only if G01 cleared; fake auth/refresh/limits/deletion/cache expiry and account isolation |
| Backup/restore | Main DB round trip; no vault/cache; checksum/schema/integrity; invalid restore leaves live data |
| UI | Correct navigation; selection/draft retention; loading/error/empty states; worker late results |

Independently invented numerical examples for the metrics tests:

- Two runs: 1 km in 300 moving seconds and 3 km in 1,200 moving seconds. Aggregate
  pace is 375 seconds/km, not 350 seconds/km (the unweighted average).
- Two rides: 10 km in 1,800 moving seconds and 30 km in 3,600 seconds. Aggregate
  speed is approximately 26.6667 km/h, not 25 km/h.
- No valid HR stream means zone time is unavailable, even when average HR exists.
- A previous-week volume of zero produces no percentage-change value.

## Manual Windows Checklist

Use synthetic/example data until the user deliberately enters personal records.

1. Launch from a path with spaces. Confirm the personal data location in Settings.
   Confirm the work app's folder/data/registry entries were not touched.
2. Add a project task, make it a priority, schedule it, record focus time, complete
   it from Today, rename it and restart. Confirm all views remain consistent.
3. Create a learning course and study task, test single/alternative exam dates and
   inspect study totals without duplicate counting.
4. Create a combined run/ride week with a rest day and a fixed appointment. Preview,
   edit and accept; confirm the same sessions appear in Planner and Training.
5. Propose a reschedule, reject it, approve a fresh one and undo it. Edit a target
   before approving another proposal and confirm the conflict is detected.
6. Test every shortcut kind with a safe target. Move one target and verify a useful
   missing-path error. Remove its shortcut and confirm the file still exists.
7. Disconnect the internet. Core editing and manual planning still work. Do not
   display cached provider data beyond its permitted lifetime.
8. Use 100% and 150% display scaling, 1000x680 and a larger window, long titles and
   keyboard-only navigation. Check clipped/overlapping text and meaningful chart labels.
9. Save a backup, change data, restore, then attempt a corrupt backup. Verify the
   valid restore and that failed restore leaves the last live state intact.
10. Only after G01: exercise local consent denial, reconnect, authorized sync, rate
    limit/offline feedback, disconnect and required deletion. Do not upload outputs
    with codes, tokens, identifiers, private activity details or GPS coordinates.

## Result Reporting

For each change, record the command, local environment, result and relevant output
summary, plus manual checks actually performed. A proposed test is not a passed
test; a fake HTTP test is not proof of live OAuth or contractual compliance.
Use statuses PASS, FAIL, NOT RUN and BLOCKED. Include the next smallest action.