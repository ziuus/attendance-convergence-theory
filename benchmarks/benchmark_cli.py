#!/usr/bin/env python3
"""Measure the installed attendance CLI, with deterministic fictional inputs only."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def workload(count: int) -> bytes:
    """Eight courses resemble a semester; 24 is deliberately a stress workload."""
    names = ("Algorithms", "Databases", "Systems", "Networks",
             "Mathematics", "Engineering lab", "Programming lab", "Ethics")
    patterns = (
        ("attended", "missed", "cancelled", "attended", "pending_leave"),
        ("missed", "attended", "attended", "attended", "cancelled", "missed"),
        ("attended", "attended", "pending_leave", "attended", "attended", "missed"),
        ("attended", "cancelled", "attended", "attended", "missed"),
    )
    courses = []
    for i in range(count):
        held = 38 + (i * 3) % 17
        courses.append({
            "name": f"Fictional {names[i % len(names)]} {i + 1}",
            "attended": held - (5 + i % 11), "held": held,
            "events": list(patterns[i % len(patterns)]),
            "remaining_after_events": 8 + (i * 2) % 9,
        })
    return (json.dumps({"target_percent": "75", "courses": courses},
                       ensure_ascii=True, separators=(",", ":")) + "\n").encode()


def safe_env(home: Path) -> dict[str, str]:
    return {"HOME": str(home), "USERPROFILE": str(home),
            "PATH": os.defpath, "LC_ALL": "C.UTF-8", "TZ": "UTC",
            "PIP_CONFIG_FILE": os.devnull, "PIP_NO_INDEX": "1",
            "PIP_DISABLE_PIP_VERSION_CHECK": "1", "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            **({"SYSTEMROOT": os.environ["SYSTEMROOT"]}
               if "SYSTEMROOT" in os.environ else {})}


def checked(cmd, env, cwd):
    return subprocess.run(cmd, env=env, cwd=cwd, input=None,
                          stdin=subprocess.DEVNULL, capture_output=True,
                          check=True, timeout=120)


def install(wheel: Path, root: Path, env):
    venv = root / "venv"
    checked([sys.executable, "-I", "-B", "-m", "venv", str(venv)], env, root)
    bindir = venv / ("Scripts" if os.name == "nt" else "bin")
    py = bindir / ("python.exe" if os.name == "nt" else "python")
    entry = bindir / ("attendance-event-plan.exe" if os.name == "nt" else "attendance-event-plan")
    checked([str(py), "-I", "-B", "-m", "pip", "install",
             "--no-index", "--no-deps", str(wheel)], env, root)
    checked([str(py), "-I", "-B", "-m", "pip", "check"], env, root)
    if not entry.is_file():
        raise RuntimeError("The wheel did not install attendance-event-plan")
    return entry


def timed(entry: Path, fixture: Path, env, cwd, expected_courses: int):
    start = time.perf_counter_ns()
    out = checked([str(entry), str(fixture), "--json"], env, cwd).stdout
    elapsed = (time.perf_counter_ns() - start) / 1_000_000
    data = json.loads(out)
    if data["format"] != "attendance-event-plan" or len(data["courses"]) != expected_courses:
        raise RuntimeError("Unexpected CLI result")
    return round(elapsed, 6), out


def summarize(samples):
    ordered = sorted(samples)
    return {"n": len(samples), "p50_ms": round(statistics.median(ordered), 6),
            "p95_ms": ordered[math.ceil(0.95 * len(ordered)) - 1],
            "min_ms": ordered[0], "max_ms": ordered[-1], "samples_ms": samples}


def hardware():
    cpu = platform.processor()
    try:
        lines = Path("/proc/cpuinfo").read_text().splitlines()
        cpu = next(line.partition(":")[2].strip() for line in lines
                   if line.startswith("model name"))
    except (OSError, StopIteration):
        pass
    try:
        affinity = len(os.sched_getaffinity(0))
    except AttributeError:
        affinity = os.cpu_count()
    def read_optional(path):
        try:
            return Path(path).read_text().strip()
        except OSError:
            return None
    return {"os": platform.platform(), "machine": platform.machine(),
            "cpu_model": cpu or None, "logical_cpu_count": os.cpu_count(),
            "affinity_cpu_count": affinity,
            "cgroup_cpu_max": read_optional("/sys/fs/cgroup/cpu.max"),
            "cgroup_memory_max_bytes": read_optional("/sys/fs/cgroup/memory.max"),
            "python": platform.python_version(), "python_implementation": platform.python_implementation()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True,
                        help="Reviewed local attendance-convergence-planner wheel")
    parser.add_argument("--output", type=Path, required=True,
                        help="New JSON result path; never overwritten")
    parser.add_argument("--first-installs", type=int, default=8)
    parser.add_argument("--warm-runs", type=int, default=30)
    parser.add_argument("--scratch", type=Path,
                        help="Optional existing writable directory for temporary environments")
    args = parser.parse_args(argv)
    if not 2 <= args.first_installs <= 20 or not 5 <= args.warm_runs <= 200:
        parser.error("first-installs must be 2–20, warm-runs 5–200")
    if args.output.exists():
        parser.error("choose a new output file")
    wheel = args.wheel.resolve(strict=True)
    if not wheel.name.startswith("attendance_convergence_planner-") or wheel.suffix != ".whl":
        parser.error("expected a reviewed attendance planner wheel")
    raw = wheel.read_bytes()
    with ZipFile(wheel) as archive:
        module_sha = {name: digest(archive.read(name))
                      for name in ("attendance.py", "event_plan.py")}
    first = []
    warm = {8: [], 24: []}
    fixtures = {n: workload(n) for n in warm}
    outputs = {}
    started = datetime.now(timezone.utc).isoformat()
    with tempfile.TemporaryDirectory(prefix="attendance-cli-benchmark-", dir=args.scratch) as tmp:
        root = Path(tmp).resolve()
        home = root / "home"
        home.mkdir()
        env = safe_env(home)
        fixture_paths = {}
        for n, data in fixtures.items():
            p = root / f"fictional-{n}.json"
            p.write_bytes(data)
            fixture_paths[n] = p
        # Each first sample follows a distinct fresh wheel installation.
        # This is NOT a guaranteed cold OS page cache.
        for i in range(args.first_installs):
            run_root = root / f"first-{i}"
            run_root.mkdir()
            entry = install(wheel, run_root, env)
            elapsed, out = timed(entry, fixture_paths[8], env, run_root, 8)
            first.append(elapsed)
            if 8 in outputs and outputs[8] != out:
                raise RuntimeError("Non-deterministic output across fresh installations")
            outputs[8] = out
            if i != args.first_installs - 1:
                # Retain only the final venv for the steady process launches.
                import shutil
                shutil.rmtree(run_root)
        for n in warm:
            for _ in range(3):
                _, out = timed(entry, fixture_paths[n], env, run_root, n)
                if n in outputs and outputs[n] != out:
                    raise RuntimeError("Non-deterministic warm-up output")
                outputs[n] = out
        # Alternate workloads to reduce systematic order effects.
        for _ in range(args.warm_runs):
            for n in warm:
                elapsed, out = timed(entry, fixture_paths[n], env, run_root, n)
                if outputs[n] != out:
                    raise RuntimeError("Non-deterministic output")
                warm[n].append(elapsed)
        if any(p.read_bytes() != fixtures[n] for n, p in fixture_paths.items()):
            raise RuntimeError("Benchmark input was modified")
    result = {
        "format": "attendance-installed-cli-benchmark-v1",
        "started_utc": started, "completed_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "fictional inputs; offline local installed CLI process end-to-end; no official eligibility or performance claim beyond this machine",
        "environment": hardware(),
        "wheel": {"filename": wheel.name, "bytes": len(raw), "sha256": digest(raw),
                  "module_sha256": module_sha},
        "method": {"clock": "perf_counter_ns",
                   "measured": "new installed CLI subprocess start through captured stdout and process exit; JSON validation is outside the timer",
                   "first": "first event-planner invocation after separate fresh venv + wheel install; excludes install time; OS page cache not flushed",
                   "warm": "new CLI processes in final installed venv; three discarded warmups per workload, then alternating workloads",
                   "p50": "median", "p95": "nearest rank ceil(0.95*n); small first-run sample"},
        "workloads": {},
        "first_install_invocation_8_courses": summarize(first),
        "warm_processes": {str(n): summarize(values) for n, values in warm.items()},
        "limits": "wall-clock only; not CPU time, memory, GUI latency, actual class scheduling, cold OS cache, production telemetry or a cross-machine comparison"
    }
    for n, data in fixtures.items():
        doc = json.loads(data)
        result["workloads"][str(n)] = {
            "courses": n, "event_count": sum(len(c["events"]) for c in doc["courses"]),
            "input_bytes": len(data), "input_sha256": digest(data),
            "output_bytes": len(outputs[n]), "output_sha256": digest(outputs[n]),
        }
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(result, output, indent=2, ensure_ascii=False)
        output.write("\n")
    print(json.dumps({"first": result["first_install_invocation_8_courses"]["p50_ms"],
                      "warm": {k: {"p50": v["p50_ms"], "p95": v["p95_ms"]}
                               for k, v in result["warm_processes"].items()}}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
