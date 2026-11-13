# Gemini Browser Session Prompts

Paste one prompt at a time. Replace bracketed fields with non-sensitive context.
Upload current versions of the referenced documents explicitly; filenames alone
do not give browser chat access to local files. When upload limits are reached,
use smaller batches or start a fresh chat with a resume snapshot.

## 1. Kickoff / M00

```text
I am building a separate personal Windows desktop dashboard with Python/PySide6.
Read my uploaded START-HERE.md, GEMINI.md, product-spec.md, implementation-plan.md,
progress.md and verification.md. Tell me which files you can actually read.

This session is M00 only. Do not generate the whole app. Confirm scope and the
smallest blocking decisions. Keep detailed health/training values and secrets out
of chat; those will be entered locally in app setup. Proposed defaults are not
confirmed preferences. I apply changes and run commands on my laptop.

The Strava API analytics/retention gate G01 is blocked under the policy review in
the handoff. Do not assume personal use exempts it or switch to imports without
asking. Core modules may proceed independently. Ask for strava-and-training.md if
you need the exact finding. Source reuse depends on transfer permission; do not
claim to have read reference code I haven't uploaded.

Return: scope decisions to confirm, any blocking questions, proposed progress-log
update, and the exact upload set and first small change for M01. Stop before code.
```

## 2. Implement the Next Slice

```text
Follow the uploaded GEMINI.md and relevant skill. Current milestone: [Mxx].
Current accepted state and local test output are in the uploaded progress.md.
Files attached now are the latest local versions; preserve unrelated edits.

Implement only this slice: [one behavior]. First state the controlling code path,
one falsifiable hypothesis and the focused test. If required files are missing,
ask for those exact files; do not reconstruct them from memory.

Provide exact relative paths and runnable complete new files or bounded anchored
edits for existing files. Keep this change set small. Give the exact PowerShell
commands using .venv/Scripts/python.exe and the expected observable results. Do
not claim commands passed until I provide their output. Do not access real user
storage, secrets or the network in automated tests.

End with the affected requirement, verification gate, remaining risks and a draft
progress entry. Wait for my local results before starting another slice.
```

## 3. Review or Debug the Current Slice

```text
Review only the attached current files and the sanitized test output below.
Milestone / intended behavior: [Mxx and behavior].
Command run: [exact command].
Observed result: [redacted traceback or synthetic reproduction].

Prioritize bugs, data loss, security, regressions and missing focused tests.
Identify the smallest supported cause and one discriminating check. If editing,
fix the current slice and rerun the same check before expanding scope. Preserve
unrelated changes. Ask for a missing nearby file only when necessary.

Do not ask for a real Strava payload or credentials. Create an independently
invented fixture if needed; anonymizing API data does not resolve G01. Explain
which facts are observed, inferred or unverified. Report remaining blockers.
```

## 4. Resume in a Fresh Conversation

```text
Continue this project from the uploaded GEMINI.md and progress.md; this is a new
conversation, so do not assume earlier chat context. I also uploaded [list].
Report which files you can read and the current milestone, last verified result,
open decisions and next smallest slice. Ask only for additional current files
needed for that slice. Do not regenerate completed modules.

Keep G01 and any other blocked feature visibly blocked unless the decision log
contains new verified permission. Never assume a working UI implies a working
live provider integration. Follow the implementation and verification gates.
```

## End-of-Session Request

```text
Prepare a concise resume snapshot and progress.md update using only results I
actually reported. Include changed paths, accepted behavior, exact commands and
statuses, local edits to preserve, unresolved blockers and the next required files.
Do not include credentials, real activity records or private machine paths.
```