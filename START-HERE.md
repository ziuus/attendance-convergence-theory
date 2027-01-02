# Attendance Planner — portable CLI (development candidate)

This offline calculator uses integer class counts and exact rational targets. It is not a school policy checker, official record system, behavioral predictor or novel theorem. You need Python 3.10+ and no other packages. Only native Linux/Python 3.12 has been checked so far; this bundle is not a published release.

## Optional local installation

The development wheel installs two console commands in a clean Python environment (no runtime dependencies). Use the wheel obtained from a reviewed local build and verify its independently supplied SHA-256, not a registry lookup. Do not run generic `pip install attendance`; it is not this project's distribution name (`attendance-convergence-planner`).

### Linux / macOS (POSIX shell)

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps /path/to/attendance_convergence_planner-0.1.0.dev0-py3-none-any.whl
.venv/bin/attendance-planner --help
.venv/bin/attendance-event-plan --help
```

### Windows (PowerShell, proposed commands; not validated on Windows)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --no-deps "C:\path\to\attendance_convergence_planner-0.1.0.dev0-py3-none-any.whl"
.\.venv\Scripts\attendance-planner.exe --help
.\.venv\Scripts\attendance-event-plan.exe --help
```

If the Windows Python launcher `py` is unavailable, use your installed Python 3.10+ interpreter to create the venv instead. These commands do not require shell activation. Compare `Get-FileHash -Algorithm SHA256 "C:\path\to\...whl"` (Windows) or `sha256sum /path/to/...whl` (Linux; `shasum -a 256 /path/to/...whl` on macOS) with the reviewed wheel's separately supplied digest before install; the developer smoke command below also verifies the digest. Linux/Python 3.12 tested; Windows, macOS and other Python versions remain untested.

For the event example, extract the matching source archive and pass its fictional `examples/event-plan.json` explicitly:

```sh
.venv/bin/attendance-event-plan examples/event-plan.json --json
```

On Windows use `.\.venv\Scripts\attendance-event-plan.exe .\examples\event-plan.json --json`. The installed commands do not contain or infer real attendance records. Building from source requires local setuptools 77+; no published package or official policy checker is implied.

### Developer installation smoke (offline)

From the current source checkout:

```sh
python3 scripts/install_smoke.py --wheel /path/to/attendance_convergence_planner-0.1.0.dev0-py3-none-any.whl --sha256 REVIEWED_SHA256
```

Use your actual reviewed local wheel and digest, not the example placeholder. On Windows the invocation would be `py -3 scripts/install_smoke.py --wheel "C:\path\to\attendance_convergence_planner-0.1.0.dev0-py3-none-any.whl" --sha256 REVIEWED_SHA256`. The smoke harness checks the exact reviewed CLI modules/license/entrypoints and wheel RECORD, then installs into a new temporary venv with no registry or dependencies, tests both real console commands with fictional counts and closes/removes the environment. Optional `--scratch` chooses a writable temp directory. It is not a benchmark, and passing it on Linux does not validate Windows or macOS.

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

Both commands emit redirected receipts as UTF-8, regardless of the process locale. JSON is always UTF-8; interactive human-readable text escapes characters a legacy terminal cannot display. Native Windows/macOS have not been tested. Shells may apply their own transcoding.

The program deliberately does not maintain a persistent record, sync, know your timetable or store your data. After each real class update, use your corrected attended/total counts next time. A saved JSON receipt is a projection, not evidence that classes occurred; copy final counts into the next CLI invocation only when those outcomes are confirmed. Empty history has undefined attendance. Exact 100% is unreachable after a historical miss. Invalid commands return an explanation and nonzero exit. Display percentages are rounded; target comparison uses exact fractions.

The matching source archive includes SOURCE.json, which separates the original historical recovery hashes from the reviewed source commit and SHA-256 digests for the current CLI modules and license. These source digests are not a wheel signature. Original project MIT license included. Full notebook, mathematical docs, tests, installation compatibility and release checks belong to the separate source checkout.
