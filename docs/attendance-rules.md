# Attendance and Follow-up Rules

These rules define attendance percentages, absence streaks, and follow-up generation. The same rules must be used by calculations, services, and reports.

**Decision status:** Includes attendance finalization and dated batch transfers  
**Last reviewed:** 2026-11-26

## Applicable sessions

`learners.batch_id` stores the learner's current batch. The `learner_batch_allocations` table stores each dated batch assignment. An allocation includes its `assigned_from` date and excludes its `assigned_to` date, if present.

A session is applicable to a learner only when all of the following are true:

- The learner was allocated to the session's batch on the session date.
- Its session status is `Completed`.
- The session date is before the learner's withdrawal date, if withdrawn.
- Attendance is finalized for the session.

Sessions with status `On Hold` do not count. Sessions with incomplete attendance are excluded until attendance is finalized.

## Attendance status rules

| Attendance status | Counts as attended? | Included in percentage denominator? | Effect on absence streak |
|---|---:|---:|---|
| `Present` | Yes | Yes | Reset to 0 |
| `Absent` | No | Yes | Increment by 1 |
| `Late` | Yes | Yes | Reset to 0 |
| `Excused` | No | No | Leave the existing streak unchanged |
| No record, after session attendance is finalized | No; treat as absent | Yes | Increment by 1 |
| No record, before attendance is finalized | Not applicable yet | No | Leave the existing streak unchanged |

```text
attendance_percentage = (Present sessions + Late sessions) / applicable sessions * 100
```

If there are no applicable sessions, the percentage is `N/A` and the absence streak is `0`.

## Consecutive absences

- The configurable threshold is `ABSENCE_THRESHOLD = 3` sessions.
- Process applicable sessions in chronological order by session date, time, then session ID.
- `Absent` and finalized missing attendance increment the streak.
- `Present` and `Late` reset the streak to `0`.
- `Excused` and sessions whose attendance is not finalized do not change the streak.
- A batch transfer resets the learner's consecutive absence streak. Absences from different batches do not combine.
- A learner reaches the follow-up trigger when the streak is greater than or equal to the threshold.

## Follow-up creation and duplicate handling

- Create one follow-up for an absence streak when it first reaches the threshold, and associate it with that streak.
- While the same streak continues, update its `Pending` follow-up with the current absence count and last-absence date.
- A reset ends the streak; do not reuse its follow-up for a later streak.
- A later streak can create a new follow-up after it reaches the threshold only when the previous follow-up is `Resolved`. Since the schema has no `Closed` status, use `Resolved` to close a follow-up.
- The initial follow-up status is `Pending`.
- When a learner is withdrawn, change any pending follow-up to `Resolved`, add a note such as `Closed due to learner withdrawal`, and retain the record for history.
- Automated messaging or calling is out of scope; staff record manual follow-up activity and notes.

## Withdrawn learners

- Sessions before the withdrawal date remain applicable if they meet the other applicability rules.
- Sessions on or after the withdrawal date are excluded from attendance calculations and absence streaks.
- Withdrawn learners do not appear in active or pending follow-up lists.
- Preserve historical attendance and follow-up records.

## Date format

Store session, attendance, withdrawal, and follow-up dates as `YYYY-MM-DD`.

## Implementation notes for the brief

The brief requires learner and batch management, attendance entry and updates, duplicate learner-session prevention, attendance calculations, absence identification, and batch-wise follow-up lists. Apply these rules when implementing those features:

1. **Batch assignment and transfer:** Use allocation history to validate membership on each session date. A batch transfer closes the old allocation and starts a new one on the effective date. Do not backdate a transfer across recorded session attendance.
2. **Withdrawal:** Store an effective withdrawal date if the configured rule excludes sessions on or after withdrawal. If learners can be reactivated, retain status history or otherwise preserve the effective dates.
3. **Attendance finalization:** A session-level `attendance_finalized` flag tracks completion. Finalization is allowed only for a `Completed` session, fills missing eligible roster entries as `Absent`, and locks attendance changes. Reopen the session to correct entries; then finalize it again. Before finalization, the session is excluded from calculations.
4. **Duplicate and update behavior:** Allow at most one attendance row per learner and session. Manual entry and CSV import must validate learner, session, batch, and attendance status; an update changes the existing row rather than creating a duplicate.
5. **Follow-up identity:** Associate a follow-up with the absence streak that triggered it so an update to one streak cannot be mistaken for a different streak.

## Example outcomes

1. Three consecutive `Absent` records at threshold 3: create one `Pending` follow-up.
2. `Absent`, `Late`, `Absent`: streak becomes 1, resets to 0, then becomes 1; no follow-up.
3. `Absent`, `Excused`, `Absent`: streak becomes 1, remains 1, then becomes 2; no follow-up.
4. Missing attendance for a completed and finalized session: count it as `Absent`; create a follow-up if the threshold is reached.
5. Missing attendance for a session whose attendance is not finalized: exclude it for now and do not change the streak.
6. Three absences, then `Present`, then three more absences: the later streak can create a new follow-up after the earlier one is `Resolved`.
7. No applicable sessions: show `N/A` attendance percentage, keep streak at 0, and create no follow-up.
