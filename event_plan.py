"""Plan per-course attendance impact from fictional or manually confirmed counts.

No college account, policy, averaging, or automatic leave credit is involved.
"""
from __future__ import annotations

import argparse
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from attendance import Attendance, percentage_target, _write_cli_output


EVENTS = {"attended", "missed", "cancelled", "pending_leave"}
COURSE_FIELDS = {"name", "attended", "held", "events", "remaining_after_events"}


def _whole(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a non-negative whole number")
    return value


def _target(value):
    if isinstance(value, Decimal):
        value = str(value)
    elif type(value) is int:
        value = str(value)
    return percentage_target(value)


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f"invalid JSON number: {value}")


def _state(state: Attendance, target: Fraction) -> dict:
    result = state.receipt()
    result["target_met"] = None if state.fraction is None else state.fraction >= target
    return result


def _ceil(value: Fraction) -> int:
    return -(-value.numerator // value.denominator)


def plan_course(course: dict, target: Fraction) -> dict:
    """Calculate exact per-course event impact and best possible endpoint."""
    if not isinstance(course, dict) or set(course) != COURSE_FIELDS:
        raise ValueError("each course must contain exactly: " + ", ".join(sorted(COURSE_FIELDS)))
    name = course["name"]
    if (not isinstance(name, str) or not name.strip() or len(name.strip()) > 120
            or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in name)):
        raise ValueError("course name must be nonempty text (1–120 characters)")
    name = name.strip()
    try:
        baseline = Attendance(_whole(course["attended"], "attended"), _whole(course["held"], "held"))
        remaining = _whole(course["remaining_after_events"], "remaining_after_events")
        events = course["events"]
        if not isinstance(events, list) or not all(isinstance(e, str) and e in EVENTS for e in events):
            raise ValueError("events must be a list of attended, missed, cancelled, or pending_leave")
    except ValueError as exc:
        raise ValueError(f"{name}: {exc}") from None

    state = baseline
    timeline = []
    for index, event in enumerate(events, 1):
        # A pending leave request is assumed to be a held, missed period.
        # It never changes the confirmed baseline or supplies attendance credit.
        if event != "cancelled":
            state = Attendance(state.attended + int(event == "attended"), state.total + 1)
        timeline.append({"period": index, "event": event, "after": _state(state, target)})

    best = Attendance(state.attended + remaining, state.total + remaining)
    worst = Attendance(state.attended, state.total + remaining)
    if best.fraction is None:
        required = None
        status = "undefined"
        max_misses = None
    else:
        # Fixed end-of-schedule denominator, not the consecutive-attends denominator.
        required = max(0, _ceil(target * best.total - state.attended))
        status = "reachable" if required <= remaining else "unreachable"
        max_misses = remaining - required if status == "reachable" else None
        assert (status == "reachable") == (best.fraction >= target)
    return {
        "name": name,
        "baseline": _state(baseline, target),
        "event_timeline": timeline,
        "pending_leave_periods_assumed_missed": events.count("pending_leave"),
        "after_events": _state(state, target),
        "remaining_after_events": remaining,
        "minimum_consecutive_attends_to_reach_target": state.minimum_attends(target),
        "best_case_end": _state(best, target),
        "worst_case_end": _state(worst, target),
        "required_attends_to_finish_at_target": required,
        "maximum_remaining_misses_to_finish_at_target": max_misses,
        "end_target_status": status,
    }


def plan_document(document: dict, target_override: str | None = None) -> dict:
    if not isinstance(document, dict) or set(document) != {"target_percent", "courses"}:
        raise ValueError("plan must contain exactly target_percent and courses")
    target = _target(document["target_percent"] if target_override is None else target_override)
    courses = document["courses"]
    if not isinstance(courses, list) or not courses:
        raise ValueError("courses must be a nonempty list")
    results = []
    seen = set()
    for course in courses:
        result = plan_course(course, target)
        key = result["name"].casefold()
        if key in seen:
            raise ValueError(f"duplicate course name: {result['name']}")
        seen.add(key)
        results.append(result)
    return {
        "format": "attendance-event-plan", "version": 1,
        "target_fraction": str(target),
        "basis": "manual confirmed counts; upcoming pending leave assumed missed; cancelled periods not held; no official eligibility determination",
        "courses": results,
    }


def _description(state):
    result = f"{state['attended']}/{state['total']}"
    if state["percent_approx"] is None:
        return result + " (percentage undefined)"
    mark = "meets exact target" if state["target_met"] else "below exact target"
    return f"{result} ({state['percent_approx']}% rounded; {mark})"


def text_report(plan):
    lines = [
        f"Per-course event plan — exact target fraction {plan['target_fraction']}",
        "Manual counts only. Pending leave is assumed missed until counts are confirmed.",
        "Remaining periods are held periods AFTER the listed event periods.",
        "Planning arithmetic only; not official attendance, leave approval or exam eligibility.",
    ]
    for row in plan["courses"]:
        lines += [
            "",
            row["name"],
            f"  Confirmed: {_description(row['baseline'])}",
        ]
        for event in row["event_timeline"]:
            name = event["event"].replace("_", " ")
            if event["event"] == "pending_leave":
                name += " (assumed missed)"
            lines.append(f"  Event period {event['period']} — {name}: {_description(event['after'])}")
        lines += [
            f"  After events: {_description(row['after_events'])}",
            f"  Remaining held periods: {row['remaining_after_events']}",
            f"  All attended: {_description(row['best_case_end'])}",
            f"  All missed: {_description(row['worst_case_end'])}",
        ]
        status = row["end_target_status"]
        n = row["minimum_consecutive_attends_to_reach_target"]
        if n is None:
            lines.append("  Even unlimited consecutive attendance cannot reach this exact target.")
        else:
            lines.append(f"  Consecutive attends to reach target: {n} (not the same as finishing the schedule)")
        if status == "undefined":
            lines.append("  End target: undefined (no held periods).")
        elif status == "unreachable":
            required = row["required_attends_to_finish_at_target"]
            lines.append(f"  End target: UNREACHABLE; would need {required} attends among {row['remaining_after_events']} remaining periods.")
        else:
            lines.append(f"  End target: REACHABLE; attend at least {row['required_attends_to_finish_at_target']} of the remaining periods; may miss at most {row['maximum_remaining_misses_to_finish_at_target']}.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="local JSON file containing confirmed counts and upcoming periods")
    parser.add_argument("--target", help="override file target with an exact decimal percentage")
    parser.add_argument("--json", action="store_true", help="machine-readable per-course receipt")
    args = parser.parse_args(argv)
    try:
        document = json.loads(args.plan.read_text(encoding="utf-8-sig"), parse_float=Decimal,
                              parse_constant=_invalid_constant, object_pairs_hook=_unique_pairs)
        plan = plan_document(document, args.target)
    except (OSError, ValueError, RecursionError, ArithmeticError) as exc:
        parser.error(str(exc))
    _write_cli_output(json.dumps(plan, ensure_ascii=False, indent=2) if args.json else text_report(plan),
                      machine=args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
