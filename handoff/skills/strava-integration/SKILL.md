---
name: strava-integration
description: "Use when reviewing Strava API eligibility, permitted analytics, OAuth, Windows credential storage, refresh tokens, cache retention, deletion or read-only sync."
---

# Strava Integration Gate and Workflow

Portable skill document, explicitly uploaded/read in Gemini browser chat. This
skill does not authorize API use or establish an exemption from provider terms.

## Mandatory First Gate

Read the current official API Agreement and API Policy and the uploaded provider
specification. The review dated 2026-11-11 found clear persistent-storage limits in
5.5, a seven-day cache limit in 6.2 and broad AI restrictions in 5.3; the analytics
clause 5.4 is ambiguous and needs clarification. G01 is BLOCKED by default for
API-backed long-term history and history-based adaptation. Local arithmetic and
personal use do not clear it.

If current documents or written permission for the exact purpose are unavailable,
stop provider implementation and continue only unrelated core work or independently
invented synthetic domain tests. Do not replace Strava with another source without
the user's approval. Do not upload real or anonymized API data into AI context.

## Conditional Procedure After Clearance

1. Record permitted purpose, fields, retention, deletion, subscription/access tier,
   account capacity and event notification requirements. Identify what remains out
   of scope. Resolve desktop webhook feasibility; no unapproved hosting.
2. Define a narrow read-only adapter, source permissions and expiring cache. Exclude
   cache and derivatives from long-lived backups. Enforce expiry on startup/access.
3. Use system-browser OAuth, loopback-only listener, one-time checked state, timeout,
   exact callback path and verified granted scopes. No pasted tokens in chat.
4. Use a verified secure Windows credential backend. Do not ship a shared client
   secret or fall back to plaintext. Serialize token refresh and persist rotation.
5. Implement finite requests, documented pagination and account-scoped deduplication.
   Observe read/overall limits; back off on 429; distinguish 401, 403 and transient
   server failures. Commit batches/cursors consistently and handle cancellation.
6. Enforce consent withdrawal, source edits/deletions and revocation promptly under
   applicable rules. Clear credentials/cache as required, retain unrelated personal
   data, and report successful deletion without leaking records.
7. Test only with fabricated HTTP responses and an ephemeral credential stub. Check
   mismatch/replay, denial, rotation races, network failure, expiry and backup exclusion.
8. Ask the user to perform authorized live checks locally without returning secret
   output. Record that fake tests and live consent checks prove different things.

## Stop Conditions

Unclear analytics rights, unsupported retention, inaccessible required webhooks,
insecure vault, missing required consent, unapproved source substitution or any
request to scrape/bypass limits. Explain the specific blocker and allowed next step.