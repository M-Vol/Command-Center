---
name: pyside6-module
description: "Use when implementing, debugging or testing a Personal Dashboard PySide6 page, controller, model, persistence integration or desktop lifecycle."
---

# PySide6 Module Workflow

Portable skill document. In Gemini browser chat the user must upload this file and
explicitly request its use; no automatic discovery or tools are assumed.

## Preconditions

Read the uploaded project instructions and relevant milestone. Obtain current
files, not remembered excerpts. Confirm personal storage isolation and the page's
service contract. Use the source map only to locate authorized reference patterns.

## Procedure

1. Identify one workflow and its acceptance check. Name the domain rule or service
   that controls it; a button handler alone is not the business logic boundary.
2. Write or extend a pure test with a fake clock/repository as appropriate. For
   persistence, use temporary SQLite and test rollback and foreign keys.
3. Implement a small domain/service change. Keep IDs stable, units explicit and
   completion state shared. Only update visible state after successful persistence.
4. Connect a controller signal and page refresh. Keep Qt widgets on the main thread;
   bound network worker lifetime, timeout and completion. Preserve unsaved drafts,
   selection and scroll position across refresh.
5. Use existing QSS/widgets where appropriate. Keep painter colours synchronized
   with QSS. Provide disabled/loading/empty/error states and keyboard focus.
6. Ask the user to run focused tests with isolated storage. For UI tests set
   QT_QPA_PLATFORM=offscreen before Python starts; never leave modal dialogs open.
7. Fix the same slice if the check fails. Then request a brief real Windows check
   for layout/DPI/keyboard behavior where the change affects it.
8. Report only observed results and update progress. Stop at the slice boundary.

## Specific Failure Checks

- No storage I/O during import, old app namespace access or second QApplication.
- No read from `store.data` if the new repository contract is SQLite-based.
- No repeated table rebuild on each timer tick or overwritten reflection draft.
- No renamed task/course losing sessions because names were used as keys.
- No forced thread termination or writes from a partially destroyed controller.
- No unreadable database silently replaced with a fresh one.

## Output Contract

Exact paths, small runnable change set, focused PowerShell test command, expected
observable behavior, passed/failed/not-run evidence and next action. Do not claim
browser chat executed local code. Consult the package architecture and verification
guide when supplied; request them explicitly if absent.