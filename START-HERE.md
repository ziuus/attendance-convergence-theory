# Attendance Planner — portable CLI (development candidate)

This offline calculator uses integer class counts and exact rational targets. It is not a school policy checker, official record system, behavioral predictor or novel theorem. You need Python 3.10+ and no other packages. Only Python 3.12 has been checked so far; this bundle is not a published release.

## Optional local installation

The development wheel installs two console commands in a clean Python environment (no runtime dependencies). Use the wheel obtained from a reviewed local build, not a registry lookup:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --no-deps /path/to/attendance_convergence_planner-0.1.0.dev0-py3-none-any.whl
attendance-planner --help
attendance-event-plan --help
```

To use the event example, extract the matching source archive and pass the explicit path to its fictional `examples/event-plan.json`. The installed commands do not contain or infer real attendance records. Building from source requires local setuptools 77+; no published package or official policy checker is implied.

## Direct source usage

1. Extract the ZIP and open the folder in a terminal.
2. Project a pattern (A = attend, M = miss):
   ```sh
   python3 attendance.py project --attended 61 --total 90 --pattern AAMAA --cycles 1
   ```
3. Check a target you supply:
   ```sh
   python3 attendance.py target --attended 65 --total 95 --percent 75
   ```
4. Use --json for exact receipt fields; optionally redirect output to a file you choose:
   ```sh
   python3 attendance.py project --attended 65 --total 95 --pattern AAAAA --cycles 1 --json > my-receipt.json
   ```

The program deliberately does not maintain a persistent record, sync, know your timetable or store your data. After each real class update, use your corrected attended/total counts next time. A saved JSON receipt is a projection, not evidence that classes occurred; copy final counts into the next CLI invocation only when those outcomes are confirmed. Empty history has undefined attendance. Exact 100% is unreachable after a historical miss. Invalid commands return an explanation and nonzero exit. Display percentages are rounded; target comparison uses exact fractions.

The CLI is the exact code from the candidate patch listed in SOURCE.json. Original project MIT license included. Full notebook, mathematical docs, tests, installation compatibility and release checks belong to the separate source checkout.
