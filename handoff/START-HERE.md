# Personal Dashboard: Gemini Handoff

Prepared: 2026-11-11. This is an implementation specification, not a working application.
Target: a separate, local Windows desktop app built with Python and PySide6.
Working name: Personal Dashboard. Rename it before packaging if desired.

## Read This First

The original work dashboard and its saved data must remain unchanged. Start with
a new project and fresh data on the private laptop. Gemini browser chat helps
write code; it does not automatically access local files, run tests, or install
packages. A Gemini subscription is not assumed to include developer API credits.
No Gemini API integration is required inside the application.

**Strava gate:** the currently published API Policy, reviewed on 2026-11-11,
clearly limits API data to a seven-day cache (sections 5.5 and 6.2) and forbids
putting it into AI context (5.3). That rules out a long-term activity history built
from the API. Whether section 5.4 (analytics) also covers showing you your own
statistics is ambiguous and needs clarification from Strava. Your own bulk export
or watch files are candidate alternatives for you to decide on. See
[the provider and training specification](docs/strava-and-training.md).
The rest of the app can proceed. Do not silently substitute file imports.

## Package Map

| File | Purpose |
| --- | --- |
| [GEMINI.md](GEMINI.md) | Rules Gemini must follow in every implementation conversation |
| [Product specification](docs/product-spec.md) | Confirmed scope, proposed defaults, workflows, exclusions |
| [Architecture](docs/architecture.md) | Target structure, contracts, storage, security, threading |
| [Source map](docs/source-map.md) | Exact existing components to reuse or leave behind |
| [Implementation plan](docs/implementation-plan.md) | Small milestones, tests, acceptance gates, stop conditions |
| [Strava and training](docs/strava-and-training.md) | Provider restrictions, conditional integration, training rules |
| [Verification](docs/verification.md) | Windows setup, test commands, acceptance matrix |
| [Progress](docs/progress.md) | Decisions, milestone ledger, next action, resume state |
| [Session prompts](prompts/session-workflow.md) | Kickoff, implementation, review/debug, resume prompts |
| [PySide6 skill](skills/pyside6-module/SKILL.md) | Build and test a desktop module |
| [Provider skill](skills/strava-integration/SKILL.md) | Review API eligibility, authentication, retention, sync |
| [Training skill](skills/training-rules/SKILL.md) | Implement explainable, tested training rules |

## Safe Transfer

1. Check that you are allowed to transfer or reuse the original source code from
   the employer-managed environment. This package does not grant that permission.
2. Transfer this documentation folder after reviewing it. It contains no copied
   runtime records or application credentials. Do not transfer the entire workspace.
3. If permitted, separately review and sanitize only these optional reference
   files: `morning-routine-dashboard.py`, `metrics.py`, and `dashboard.qss`.
   Remove personal defaults, employer names/links, local paths and sensitive comments
   in the transfer copies, not in the original files. The source map is sufficient
   for starting without these files; Gemini must not pretend to have read absent code.
4. Do not transfer saved JSON records, credentials, registry exports, screenshots
   containing private content, logs, caches, virtual environments, or unrelated work.
5. Keep original reference files read-only in a private `reference/` folder if
   authorized. Do not run that reference app: its defaults point to its old storage.

The old teaching handoff describes an earlier application state. It is not the
authority for this project and need not be uploaded.

## First Session on the Private Laptop

1. Create a new local project folder, outside any employer-managed sync folder.
   Place this package inside it as `handoff/`. No application files exist yet.
2. Open a Gemini browser conversation. Upload `START-HERE.md`, `GEMINI.md`,
   the product specification, implementation plan, progress document and verification
   guide. If uploads are limited, start with the first two and progress, then provide
   the others in smaller batches. Do not depend on a particular subscription quota.
3. Paste the kickoff prompt from [Session prompts](prompts/session-workflow.md).
4. Complete M00 before asking for application code. Resolve blocking questions only;
   retain explicit defaults for nonblocking design details.
5. For M01, upload architecture, the source map, the PySide6 skill and any authorized
   reference code needed for that slice. Ask for one small, complete change set.
6. Apply the returned changes locally, run the exact commands supplied, and return
   sanitized output. Gemini must not label a command passed before seeing its result.
7. Update the progress document after every accepted change. Start a fresh chat when
   context gets crowded, using the resume prompt and the current files, not old copies.

## Using the Skills

The three `SKILL.md` documents are portable, focused procedures. In Gemini browser
chat, upload the relevant document and explicitly say to follow it. Nested folder
uploads, automatic skill discovery, slash commands, persistent project memory and
special handling of `GEMINI.md` are not assumed. A future CLI workflow must verify
its own supported instruction locations before moving these files.

Options to verify on your plan before relying on them:

- **Gem:** create a Gem with `GEMINI.md` pasted as its instructions and the `docs/`
  and skill files attached as knowledge. This avoids re-uploading every session;
  still upload the current `progress.md` and code files, since knowledge is static.
- **Gemini CLI:** it reads a `GEMINI.md` in the project folder automatically and can
  run tests itself. Check its current file and permission handling first.
- **Upload format:** if `.md` files are rejected, rename copies to `.txt`.

## Done Means

The local app starts without work integrations, safely saves and restores personal
data, supports the agreed modules, passes the milestone tests, and has an honest
status for every blocked or deferred feature. A disabled Strava integration must
never be presented as a completed Strava analysis feature.