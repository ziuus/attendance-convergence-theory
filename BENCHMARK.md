# Installed CLI benchmark

Measured **January 1, 2027**, on the native development machine using the locally built `attendance-convergence-planner 0.1.0.dev0` wheel. The measurements cover an actual installed command, not a mathematical loop microbenchmark. All course names, counts, future periods and the 75% target are fictional; nothing here determines official eligibility.

## Observed wall-clock timing

| Scenario | Samples | p50 (ms) | p95 (ms) | Min–max (ms) |
|---|---:|---:|---:|---:|
| First invocation after fresh installation, 8 courses | 8 | 67.28 | 115.07 | 52.79–115.07 |
| Repeated fresh processes, 8 courses | 30 | 72.71 | 118.46 | 49.43–138.01 |
| Repeated fresh processes, 24-course stress workload | 30 | 83.57 | 131.22 | 47.73–133.83 |

| Fictional workload | Upcoming period events | Input bytes | JSON output bytes |
|---|---:|---:|---:|
| 8-course semester-like scenario | 44 | 1301 | 20253 |
| 24-course stress scenario (not a normal student workload) | 132 | 3846 | 60360 |

The measured wheel is 9,086 bytes, SHA-256 `0ec8d8401842ad11ca73c355f83d862228efe39cc772a55b7febf9364ef12c4f`. Its two CLI module hashes match the package source at commit `741809bfbf8363da1b4756863bc063b39c815074` before the benchmark documentation was added. Runtime dependencies: zero. JSON outputs were byte-identical across repeated launches of each workload, and input files were unchanged.

## Environment and method

- AMD EPYC 9V74 80-Core Processor, 9 logical CPUs visible to the process (not the processor's physical core count).
- Linux-6.18.64-x86_64-with-glibc2.41, CPython 3.12.16. Shared development environment; host scheduling, resource contention and power/frequency were not controlled.
- Eight separate fresh venvs and offline wheel installs. Each first sample measures the first event-planner invocation after installation, **not** package install time or a guaranteed cold OS page cache.
- Repeated samples use the final venv, with three discarded warmups per workload followed by 30 alternating new CLI processes per workload. These are short-lived processes, not repeated calls in a warmed Python process.
- `perf_counter_ns` spans subprocess start to captured stdout and process exit; JSON sanity checks run after the timer. p50 is median; p95 is nearest rank. With only eight first-run samples, p95 is the maximum and should not be overinterpreted.

The first-invocation median was lower than the repeated-process median in this run. No evidence of a warmup speedup is claimed. Results are descriptive, not CPU-only time, memory usage, GUI latency, production telemetry, regression thresholds or cross-machine comparisons. See [raw samples and fixture hashes](benchmarks/results-2027-01-01.json).

## Reproduce

Use a reviewed local wheel, not a package registry lookup. Build it from a source checkout with setuptools 77+ and wheel already available locally, or use the corresponding private development package. The benchmark itself requires only Python's standard library and locally available venv/ensurepip.

```bash
python3 benchmarks/benchmark_cli.py \
  --wheel /path/to/attendance_convergence_planner-0.1.0.dev0-py3-none-any.whl \
  --output /path/to/new-benchmark-result.json \
  --first-installs 8 --warm-runs 30
```

Choose a new output filename. The harness uses deterministic fictional fixtures, private temporary venvs, offline `pip install --no-index --no-deps`, and checks that installed command results remain stable. It does not read a real timetable or user records. Add `--scratch /path/to/writable/temp-directory` if the default temp directory is unsuitable.
