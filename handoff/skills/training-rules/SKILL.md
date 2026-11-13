---
name: training-rules
description: "Use when implementing running/cycling metrics, fixed training schedules, availability constraints, adaptation proposals, approval/rejection/undo or their tests."
---

# Explainable Training Rules

Portable skill for explicit Gemini browser upload. Use the product/training
specification and current code. Do not infer sensor data, medical status or provider
permissions from a user's enthusiasm for a feature.

## Procedure

1. Verify source eligibility before processing. G01 blocks real Strava analytics
   unless resolved. Development fixtures must be independently invented, not derived
   from real API records. No runtime AI coaching is part of this project.
2. State the rule, exact units, missing-data policy and expected numerical output.
   Write a pure test first. Separate run and ride distance/pace; don't create a
   combined physiological load from unlike units.
3. Use totals-based pace/speed, zero-baseline N/A and explicit metric coverage.
   Summary HR cannot produce zone time. No power, HRV or readiness data is assumed.
4. Validate goals, availability, fixed commitments, rest days, locked/completed
   sessions and user-confirmed caps. No baseline/template means no invented
   progression. Return conflicts/unplaced sessions when constraints cannot fit.
5. Produce an unsaved fixed-plan preview before any commits. Combined sport
   scheduling must respect hard-session spacing across running and cycling.
6. For adaptation, construct a versioned proposal with inputs/coverage, reason,
   before/after sessions, uncertainties and rule version. Require explicit approval;
   never treat lack of a synced activity as a confirmed missed session.
7. Approve in one transaction after rechecking versions and invariants. Test
   idempotence, rollback and stale proposals. Reject must not alter sessions.
   Undo must refuse to overwrite later edits or completed sessions.
8. Present the explanation and relevant limitations. Do not promise injury
   prevention, diagnose fatigue from HR alone or escalate training through a
   user-entered illness/pain/rest request.

## Minimum Focused Tests

Empty/partial history; missing HR; previous volume zero; uneven-length runs/rides
for weighted aggregation; impossible availability; protected rest; locked sessions;
hard run and hard ride spacing; preview with no writes; stale/repeated approval;
rejection; failed write rollback; unsafe undo; disallowed source rejected.

## Output Contract

Small domain-first changes, one focused test command, synthetic numerical examples,
explicit configurable thresholds and their stated basis, and honest status of any
real-data integration. Request local results before reporting a rule as verified.