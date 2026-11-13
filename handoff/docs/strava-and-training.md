# Strava, Activity Analysis and Training Specification

## G01: Blocking Provider Finding

Reviewed official documentation on 2026-11-11. This is a technical feasibility
finding, not legal advice. Recheck the live documents at implementation time.

The published [API Policy](https://www.strava.com/legal/api_policy) states:

- Section 5.3 prohibits API material/data use in AI development or operation,
  including derived/anonymized data and ingestion into context; it describes a
  separate exception for the official Strava MCP in section 3.5.
- Section 5.4 prohibits processing Strava Data "for the purposes of analytics,
  analyses, customer insight generation, or product or service improvements".
  It is ambiguous whether this targets developer-side analysis or also covers
  showing an athlete their own statistics. Treat it as needing clarification.
- Section 5.5 prohibits persistent indexes/archives for later retrieval, except
  the transient cache permitted under section 6.2.
- Section 6.2 limits that cache to seven days. Refreshing records does not authorize
  an archive or a prohibited analytic purpose.
- Sections 6.3 and 7.4 require deletion/reflection of deletions, with different
  deadlines for different events. The app must satisfy the applicable requirement,
  not use the longest deadline for everything.

Consequently, the clear constraint is retention: API data and data derived from it
cannot be kept beyond the seven-day transient cache, so a long-term API-based history,
multi-week trends and history-based adaptation are not possible from the API alone.
Whether short-window statistics shown only to the user are allowed depends on 5.4
and needs clarification. The user's own account, offline processing and non-AI
arithmetic do not by themselves resolve this. This supersedes the earlier outline.

### Allowed Project Next Steps

1. Continue core planning, manual training scheduling and synthetic-data tests.
2. Ask Strava for clarification/permission covering this exact private app's
   history, analytics, adaptation, retention and deletion behavior. Record the
   response locally and put only its non-sensitive decision summary in progress.
3. In parallel, present the user with candidate alternative sources. The user decides;
   none is adopted automatically:
   - **Strava bulk export:** policy section 6.6 confirms the athlete's right to
     download their own data. That archive is not API data, but Strava's general
     Terms of Service still apply; check them before choosing this route.
   - **Device files:** FIT/GPX/TCX files taken directly from the watch or from the
     device maker's own export are outside Strava's terms; check that maker's terms.
   - **Manual completion data** entered in the app itself.
   Any chosen source needs a format check against the user's real files (inspected
   locally, never uploaded) and a new milestone entry before implementation.
4. Do not suggest scraping, relabeling API data, importing a stored API archive or
   bypassing retention. Do not assume official MCP supplies the required desktop
   integration or that Gemini browser chat supports it.

The Strava milestone is blocked until an allowed design is documented. This is not
a reason to stop the other milestones or pretend synthetic data is a live connection.

## Official Sources and Recheck Checklist

| Source | Check before coding |
| --- | --- |
| [Getting started](https://developers.strava.com/docs/getting-started/) | Subscription requirement, app registration, single-player eligibility |
| [Authentication](https://developers.strava.com/docs/authentication/) | Scopes, loopback callback, token exchange, rotation, revocation |
| [Rate limits](https://developers.strava.com/docs/rate-limits/) | Current account limits, distinct read/overall headers, 429 |
| [API reference](https://developers.strava.com/docs/reference/) | Actual available fields/endpoints and permissions |
| [Webhooks](https://developers.strava.com/docs/webhooks/) | Deauthorization/deletion requirements and reachable endpoint feasibility |
| [API Agreement](https://www.strava.com/legal/api) | Permitted purpose, termination, permission route |
| [API Policy](https://www.strava.com/legal/api_policy) | AI, analytics, retention, privacy, deletion, attribution |
| [Brand guidelines](https://developers.strava.com/guidelines/) | Connect button, naming, current attribution rules |

The docs currently say app creation needs a Strava subscription. Do not confuse
that with a Gemini subscription. Read actual account limits rather than promise a
particular quota. A local desktop app is not automatically a reachable webhook
receiver; adding hosted infrastructure is outside scope until approved.

## Conditional Integration Design, Not Authorization to Build

Use this section only after G01 permits a specific design. Narrow it to the actual
permission received. Do not implement the whole section just because it is written.

### Authentication and Credentials

- Single authenticated athlete; no social/other-athlete harvesting or write scopes.
- Use the system browser and an ephemeral HTTP callback bound to loopback only.
  Verify current accepted callback host/port rules. Do not bind to all interfaces.
- Generate and verify one-time random OAuth `state`; reject mismatches, replay,
  missing scopes and callbacks at the wrong path. Time out and close the listener.
- Choose minimal read scope. Explain that private activity access needs additional
  permission if currently supported; check what the user actually granted.
- Exchange authorization code locally. Client secret, access/refresh tokens and
  callback code never enter chat, logs, source control or backups.
- A user's own registered-app secret can be entered locally into their OS vault;
  it cannot be made confidential by embedding it in a distributed desktop executable.
- Verify `keyring` uses a suitable Windows credential backend; refuse insecure
  plaintext fallback. Verify rotation persistence and show a reconnect state on error.
- Use `expires_at` with a safety margin; persist the latest refresh token returned.
  Serialize refresh attempts so concurrent requests cannot overwrite newer tokens.
- Handle denied consent, expired/revoked credentials and documented revocation.
  User disconnect removes applicable cache/derivatives and vault entries, provides
  confirmation, and does not erase unrelated personal projects or manual plans.

### Read and Cache Lifecycle

- Model read scope, authorized purpose, account identity and permitted retention
  explicitly. Enforce expiry on access and startup, not just while a timer runs.
- Request only needed fields; route/GPS data is unnecessary for initial summaries.
- Paginate within the authorized operational window; deduplicate by account/source
  ID; account changes cannot merge identities accidentally.
- Stage a sync result and advance its cursor only with a committed successful batch.
  Cancellation/failure must not mark an incomplete response complete.
- Respect read and overall rate-limit headers, 429 reset windows, network timeouts
  and bounded retry for transient server errors. Never retry auth/permission errors
  indefinitely or busy-loop while limited. Display retry status without a GUI freeze.
- Honour source deletions, edits, scope changes and revocation. Absence from a page
  is not proof of deletion. Offline stale data follows the actual permission/expiry.
- Cache, derivative deletion and backups must follow the approved policy. No actual
  Strava records in automatic fixtures, AI prompts or the main long-lived database.

## Provider-Independent Training Model

Implement against synthetic fixtures and explicitly allowed inputs. The following
rules do not grant permission to apply them to restricted provider data.

### Local Setup Inputs

- Goal: general consistency or a user-entered running/cycling event and date.
- Preferred sports, weekly available minutes, permitted days/time windows, fixed
  commitments, rest-only days and maximum session duration by sport.
- Recent baseline entered/confirmed locally, experience and user-selected template.
- User-set weekly volume cap, increase cap, longest-session cap, hard-session cap
  and minimum spacing between hard sessions across both sports.
- Optional manually configured sport-specific HR zones. No guessed maximum HR.

Ask for these during app setup, not in Gemini chat. No single percentage-increase
rule or workload ratio is proven to make training safe for every user. Suggested
defaults need an identified basis and user review; don't disguise arbitrary values
as physiological limits. If no baseline/template exists, offer manual planning
rather than inventing a progression or fitness assessment.

### Normalized Activity Contract

Proposed fields: `source`, `source_id`, `sport`, `started_at_utc`, `local_zone`,
`elapsed_seconds`, optional `moving_seconds`, `distance_m`, `elevation_gain_m`,
`average_hr_bpm`, `maximum_hr_bpm`, optional timestamped HR samples, provenance,
`allowed_purposes`, and optional expiry. Normalize sport variants deliberately.
Unknown sports remain unsupported or unclassified, not automatically running.

Validate nonnegative finite durations/distances and end-after-start. Preserve missing
HR as missing. Do not treat wrist sensor data as a medical measurement. Distinguish
elapsed and moving duration everywhere they affect an analysis or comparison.

### Initial Metrics with Exact Semantics

| Metric | Definition and limit |
| --- | --- |
| Weekly duration | Sum selected duration field within local Monday-to-Sunday boundaries, by sport; show which field |
| Distance/elevation | Sum valid observations by sport; identify missing records rather than implying full coverage |
| Running aggregate pace | Total moving seconds / total metres * 1000, over records with both valid fields and positive distance |
| Cycling aggregate speed | Total metres / total moving seconds * 3.6 over the same valid subset |
| Weekly change | `(current - previous) / previous * 100`; N/A when previous is zero or comparison coverage is inadequate |
| HR summary | Per-activity reported average and coverage; do not invent zone distribution from it |
| HR zone time | Integrate timestamped samples using a documented interpolation and maximum-gap rule; no extrapolation across missing spans |
| Completion | Explicit user-confirmed session/activity association or manual completion; no automatic match by distance alone |

Aggregate pace/speed uses totals, not an average of per-activity values. Running
distance and cycling distance are never one combined fitness load. Duration can be
shown as combined time but must not be called a validated physiological load.

### Fixed Plan Builder

1. Validate inputs, event horizon and availability. Explain contradictions.
2. Produce an unsaved preview from a selected, documented template and the user's
   constraints. Model run and ride sessions together in one schedule.
3. Place fixed commitments/rest days first, then selected key sessions, then easy
   sessions. Enforce the user's hard-session spacing across sports.
4. Bound volumes and session lengths by explicit configured caps. If there is no
   feasible slot, return an unplaced session and reason; never silently exceed caps.
5. Present before/after totals, conflicts and unplaced sessions. Commit only after
   approval. Preserve manually locked sessions and historical completions.

### Adaptation Proposals

Initial rule families: reschedule a user-confirmed missed session if a compatible
slot exists; reduce/remove a future session on a user-entered fatigue/illness/rest
request; revise a future week when availability changes. These manual readiness
inputs are optional and need user consent, not an assumed wearable integration.

Metric-based progression is a later rule family: only after input eligibility,
coverage and the user's chosen template/caps are established. HR anomalies alone
must not trigger more intensity or a readiness diagnosis. Missing/partial sync must
not produce a missed-session penalty or a load increase.

Each proposal includes a UUID, plan/base version, rule version, input references and
coverage, plain-language reason, before/after values, affected future session IDs,
warnings, and status `pending`, `approved`, `rejected`, `stale` or `undone`.

Approval verifies the current plan version and all invariants, then updates sessions,
increments the version and appends an audit event in one transaction. Repeating
approval is idempotent. Reject changes only proposal status. Undo is allowed only if
affected sessions still match the approved result and remain uncompleted; otherwise
offer a new reviewed proposal rather than overwriting later edits.

Do not change past/completed sessions, automatically stack missed sessions, remove
protected rest, escalate through pain/illness warnings or write anything to Strava.
Show limitations and encourage appropriate professional guidance where relevant;
the app is a planning aid, not medical advice or a guarantee of safe training.

## Required Training Cases

- Empty history, missing HR, no power, mixed sports, unsupported activity type.
- Duplicate activity, manual completion, ambiguous match and midnight/DST activity.
- Previous week zero, partial week and partial measurement coverage.
- Impossible availability, event date in past and locked session conflicts.
- Combined hard run/hard ride spacing, rest day and maximum session cap.
- Preview leaves storage unchanged; approval/rejection/undo behaves transactionally.
- Stale proposal, repeat approval, undo after later edit and simulated failed write.
- Disallowed provider provenance rejected before calculations or derivative storage.