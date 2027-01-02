# Multi-course event impact planner

This is a small offline addition to the existing exact-count attendance CLI. It
does not connect to a college system, infer a policy, grant leave, or decide
eligibility. All example courses, counts and schedules are fictional.

## Start

Requires only Python 3.10+ and the local files `attendance.py` and
`event_plan.py`. No package install, account, API, or internet access.

```bash
python3 event_plan.py examples/event-plan.json
python3 event_plan.py examples/event-plan.json --target 85
python3 event_plan.py examples/event-plan.json --json > my-scenario-receipt.json
python3 -m unittest -v test_event_plan.py
```

The previous `attendance.py project` and `attendance.py target` commands are
unchanged. The event planner reads UTF-8 JSON, with or without a leading
UTF-8 byte order mark (BOM); it never
automatically creates or updates a profile or source counts. Redirect JSON to
a file yourself if you want to retain a receipt. Redirected reports and JSON
are emitted as UTF-8 bytes so multilingual course names are preserved. On an
interactive terminal whose encoding cannot display a character, the human
report shows an explicit Unicode escape. A shell may apply its own
redirection transcoding; read saved receipts as UTF-8.

## Input

Make a local copy of `examples/event-plan.json` and replace the example values.
Each course is separate. There is deliberately **no average across courses**.

```json
{
  "target_percent": "75",
  "courses": [
    {
      "name": "Course A",
      "attended": 30,
      "held": 39,
      "events": ["missed", "missed"],
      "remaining_after_events": 3
    }
  ]
}
```

- **attended / held**: the confirmed starting attendance counts (never
  include planned future periods here).
- **events**: upcoming periods in chronological order for that course.
  `attended` adds one attend and one held; `missed` adds one held;
  `cancelled` adds nothing; `pending_leave` is conservatively counted as a
  held, missed period, never attendance credit. Once leave is officially
  reflected in confirmed counts, start a new scenario from those updated
  counts. Do not double-count the already-recorded periods.
- **remaining_after_events**: number of *additional held periods after the
  listed events*, not including those events. If exact remaining periods
  are unknown, enter a known planning scenario and label it as such.
- **target_percent**: a decimal percentage from 0 to 100, preferably a string
  such as `"75"` or `"85.5"`. `--target` lets you reuse the input with a
  different exact target. No target is automatically chosen from a college policy.

A cancellation means an upcoming period will not be held; a pending absence
means conservatively treating it as held and missed. If the college records
attendance differently, update the manually confirmed baseline accordingly.
An uncertain future cancellation or leave is not a confirmed cancellation.

## Interpretation

- **Confirmed**: exact baseline as entered.
- **After events**: hypothetical counts for the listed periods.
- **All attended / all missed**: best and worst endpoint among the explicitly
  remaining held periods.
- **Consecutive attends to reach target**: minimum additional consecutive
  attended periods from after the events, irrespective of how many remain.
- **Attends needed to finish at target**: minimum attends among all remaining
  held periods, given that the rest would be missed. This can be larger than
  the consecutive-attendance number, because the latter can stop early.
- **Unreachable** means even attending every remaining period fails the exact
  selected target. **Undefined** means there would be zero held periods.
- Displayed percentages are rounded to two decimals only for readability;
  exact fractions, not rounded labels, determine each course's status.

Example at a user-selected 75%: 30/39 plus two misses is 30/41.
With three remaining attends, the best endpoint is 33/44 (exactly 75%).
With only two, the best endpoint is 32/43 and remains below 75%.
17/20 plus a miss and five attends is 22/26: above 75%, below 85%.
These are illustrative calculations, not real attendance or eligibility.

No actual data is supplied or inferred. Keep personal receipts private.
