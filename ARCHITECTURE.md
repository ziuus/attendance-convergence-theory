# Offline attendance planner architecture

This diagram covers the optional calculator and event planner in the local development package, not a college system or a new mathematical theorem.

```mermaid
flowchart TD
    A["Manual counts, pattern or decimal target"] --> P["attendance-planner<br/>attendance.main"]
    J["Explicit local JSON file + optional target override"] --> E["attendance-event-plan<br/>event_plan.main"]
    P --> PV["argparse and count/pattern/target validation"]
    E --> EV["JSON decode: Decimal; reject duplicate keys/constants"]
    EV --> D["plan_document: validate fields, target and unique course names"]
    D --> C["plan_course: validate counts; process each listed event"]
    PV --> M["Attendance: immutable integer counts + Fraction"]
    C --> M
    M --> T["project / minimum_attends / receipt"]
    M --> S["Per-course timeline, best/worst end, finite-schedule target arithmetic"]
    T --> H["Text or JSON on stdout"]
    S --> H
    H --> O["Optional user-chosen output redirection"]
```

| Boundary | Implementation |
|---|---|
| Package entrypoints | `pyproject.toml` maps `attendance-planner` to `attendance:main` and `attendance-event-plan` to `event_plan:main`. The same modules can be executed directly. |
| Single-scenario calculator | `attendance.py` validates counts and patterns, uses exact fractions and integer arithmetic, projects repeated patterns without allocating every step, and computes minimum consecutive attended periods. |
| Multi-course planner | `event_plan.py` reads the explicitly selected JSON file, rejects invalid structure and duplicate course names, and evaluates each course independently. A cancelled period does not change counts; a pending leave is conservatively counted as a held, missed period. |
| Shared numeric model | The immutable `Attendance` value object has integer counts and an exact `Fraction` (or undefined for zero held). Rounded display percentages are not used to decide exact target comparisons. |
| Results | Both entrypoints emit human-readable text or JSON to stdout. The event planner records the hypothetical timeline and best/worst end states. There is no automatic save operation. |

The calculator has no database, background process, account, provider, network request, official policy, timetable inference or automatic action. Its runtime dependency list is empty. A real user must supply accurate baseline counts and an explicitly chosen scenario; outputs are planning arithmetic only, not official eligibility, approval or records.

The event planner performs work proportional to the number of courses and explicitly listed events, and emits a timeline entry for each event. This is a source-code observation, not a performance guarantee. See the [installed CLI benchmark](BENCHMARK.md) for measured process wall time.
