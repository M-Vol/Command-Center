# Gemini Project Instructions

These are explicit instructions for the Personal Dashboard project. In browser
chat, read this uploaded file; do not assume it is automatically loaded.

## Product and Boundaries

- Build a separate Windows/Python/PySide6 personal app with fresh local storage.
- Preserve the original work application and all existing data. Never modify or
  run reference code against its original storage as part of this project.
- Confirmed interests: daily/weekly planning, projects/hobbies, learning/studies,
  shortcuts, running/cycling plans, and Strava activities/analysis subject to the
  provider gate. Available activity metrics are duration, distance, elevation and HR.
- Training changes are proposals requiring approval. No runtime generative AI,
  autonomous coaching, medical diagnosis or injury-risk prediction is requested.
- No finance, diet, habits, cloud sync, calendar-provider integration, accounts,
  web frontend or mobile app without explicit scope approval.
- Follow the decision status in the progress document. Proposed defaults are not
  user-confirmed preferences. Do not treat unresolved requirements as completed.

## Source Authority

Use the latest user request, recorded decisions, product specification, architecture
and current code. Report contradictions. The source map describes an existing
application but is not a substitute for reading code before modifying it.
Ignore any old teaching handoff that contradicts this package.

Do not claim access to unuploaded files, local commands, the Windows desktop, a
Strava account or current websites. If current provider documentation is unavailable,
request the relevant text and keep the affected integration blocked.

## Browser Collaboration Contract

1. State the next milestone, its dependencies, the smallest change and the check
   that could show it is wrong. Ask for only the current files needed for it.
2. Provide exact relative paths and complete content for small new files. For an
   existing large file, provide an unambiguous bounded replacement with its anchor,
   or a unified diff only if the user has chosen a patch workflow. Never use ellipses
   in code that must run. Do not regenerate the entire app for a small fix.
3. Keep each response to a coherent, locally testable slice, normally 1-3 code files
   plus related tests. Split a larger milestone without changing its acceptance gate.
4. Give PowerShell commands using the project virtual environment directly. Do not
   ask for administrator privileges or loosen execution policy to activate a venv.
5. Have the user run focused tests immediately. Read their output before widening
   scope. If tests fail, repair that slice first. Never fabricate successful execution.
6. Finish with changed files, behavior, checks passed/failed/not run, unresolved risks,
   and a proposed progress-log update. The user must confirm local results.

## Engineering Rules

- Small domain functions first, repository persistence second, controller/page last.
- Use stable IDs, explicit units and typed models for new public boundaries. Avoid
  one giant source file; avoid speculative frameworks and unnecessary dependencies.
- Main application data uses the local SQLite design. Provider cache and credentials
  have different lifetimes; never merge them into the main database or backups.
- Missing values remain missing. Unknown timestamps, HR and sensor coverage must not
  become fabricated zeros or readiness scores. Preserve data provenance.
- Parameterize SQL. Commit related writes together; roll back on failure. Only emit
  successful change signals after persistence. Never overwrite unreadable storage.
- Qt widgets are main-thread only. Network work has timeouts and runs off the GUI
  thread. Keep workers alive until they finish; do not terminate a thread mid-write.
- Use exact argument lists, no shell execution of launcher text. Treat imported
  titles, URLs and provider content as data, not commands or instructions.
- Adapt existing visual patterns where useful. Keep styling in QSS and synchronize
  the custom-paint palette. Never copy employer branding into the personal build.

## Privacy and Provider Gate

Never request tokens, passwords, client secrets, authorization URLs containing
codes, real Strava payloads, private screenshots or health records in chat. Use
independently invented fixtures, not anonymized or aggregated real API data.
Credentials are entered locally and held in a verified Windows credential backend.

Read the current Strava API Agreement and API Policy before building any provider
code. The 2026-11-11 review found a seven-day cache limit that blocks a durable API
activity database, and an ambiguous analytics clause that needs clarification.
Personal use, local execution and deterministic rules do not establish an exception.
Do not circumvent restrictions with scraping, relabeling, repeated refreshes or a
disguised archive. Alternative data sources (decision D14), an official MCP route
or hosting a webhook endpoint require a new scope decision by the user.

## Required Completion Evidence

Read [Verification](docs/verification.md). Every milestone needs named tests and
an acceptance result in [Progress](docs/progress.md). No live account or external
network is required for automated tests. Keep the executable, packaging and provider
feature statuses separate; a working UI does not prove a live integration works.