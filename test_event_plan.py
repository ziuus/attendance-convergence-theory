"""Fictional exact-count event planning checks; no device or college access."""
import unittest
from fractions import Fraction

from event_plan import plan_course, plan_document


def course(a, h, events, remaining, name="Synthetic"):
    return {"name": name, "attended": a, "held": h, "events": events,
            "remaining_after_events": remaining}


class EventPlanTest(unittest.TestCase):
    def test_exact_reachability_after_event(self):
        target = Fraction(3, 4)
        a = plan_course(course(30, 39, ["missed", "missed"], 3), target)
        b = plan_course(course(30, 39, ["missed", "missed"], 2), target)
        self.assertEqual((a["after_events"]["attended"], a["after_events"]["total"]), (30, 41))
        self.assertEqual((a["best_case_end"]["attended"], a["best_case_end"]["total"]), (33, 44))
        self.assertEqual(a["best_case_end"]["fraction"], "3/4")
        self.assertEqual(a["required_attends_to_finish_at_target"], 3)
        self.assertEqual(a["end_target_status"], "reachable")
        self.assertEqual((b["best_case_end"]["attended"], b["best_case_end"]["total"]), (32, 43))
        self.assertEqual(b["end_target_status"], "unreachable")

    def test_targets_remain_independent(self):
        draft = {"target_percent": "75", "courses": [course(17, 20, ["missed"] + ["attended"]*5, 0)]}
        a = plan_document(draft)["courses"][0]
        b = plan_document(draft, "85")["courses"][0]
        self.assertEqual((a["after_events"]["attended"], a["after_events"]["total"]), (22, 26))
        self.assertTrue(a["after_events"]["target_met"])
        self.assertFalse(b["after_events"]["target_met"])
        self.assertEqual(b["end_target_status"], "unreachable")

    def test_cancelled_and_pending_leave(self):
        a = plan_course(course(5, 7, ["cancelled", "pending_leave"], 2), Fraction(3, 4))
        self.assertEqual((a["baseline"]["attended"], a["baseline"]["total"]), (5, 7))
        self.assertEqual((a["event_timeline"][0]["after"]["attended"], a["event_timeline"][0]["after"]["total"]), (5, 7))
        self.assertEqual((a["after_events"]["attended"], a["after_events"]["total"]), (5, 8))
        self.assertEqual(a["pending_leave_periods_assumed_missed"], 1)

    def test_rounded_is_not_exact(self):
        for attended, held in [(7499, 10000), (74999, 100000)]:
            row = plan_course(course(attended, held, [], 0), Fraction(3, 4))
            self.assertFalse(row["after_events"]["target_met"])
            self.assertEqual(row["end_target_status"], "unreachable")
        self.assertEqual(row["after_events"]["percent_approx"], "75.00")

    def test_reaching_and_finishing_are_different(self):
        row = plan_course(course(75, 100, [], 5), Fraction(3, 4))
        self.assertEqual(row["minimum_consecutive_attends_to_reach_target"], 0)
        self.assertEqual(row["required_attends_to_finish_at_target"], 4)
        self.assertEqual(row["maximum_remaining_misses_to_finish_at_target"], 1)
        self.assertFalse(row["worst_case_end"]["target_met"])

    def test_undefined_and_exact_full(self):
        a = plan_course(course(0, 0, ["cancelled"], 0), Fraction(0))
        b = plan_course(course(9, 10, [], 100), Fraction(1))
        self.assertIsNone(a["best_case_end"]["target_met"])
        self.assertEqual(a["end_target_status"], "undefined")
        self.assertIsNone(b["minimum_consecutive_attends_to_reach_target"])
        self.assertEqual(b["end_target_status"], "unreachable")

    def test_input_rejection(self):
        for item in [course(True, 2, [], 1), course(3, 2, [], 1),
                     course(1, 2, ["approved_leave"], 1), course(1, 2, [], -1)]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                plan_course(item, Fraction(3, 4))
        with self.assertRaises(ValueError):
            plan_document({"target_percent": "75", "courses": [course(1,2,[],1,"Math"),course(1,2,[],1,"math")]})

    def test_exact_finish_math_against_small_enumeration(self):
        cases = 0
        for held in range(9):
            for attended in range(held+1):
                for events in [[], ["missed"], ["attended"], ["cancelled"], ["pending_leave"], ["missed", "attended"]]:
                    for remaining in range(6):
                        for target in [Fraction(0), Fraction(1, 2), Fraction(3, 4), Fraction(17, 20), Fraction(1)]:
                            row = plan_course(course(attended, held, events, remaining), target)
                            a = attended + events.count("attended")
                            h = held + len(events) - events.count("cancelled")
                            possible = [n for n in range(remaining+1) if h+remaining and Fraction(a+n,h+remaining)>=target]
                            if h+remaining==0:
                                self.assertEqual(row["end_target_status"], "undefined")
                            elif possible:
                                self.assertEqual(row["end_target_status"], "reachable")
                                self.assertEqual(row["required_attends_to_finish_at_target"], min(possible))
                                self.assertEqual(row["maximum_remaining_misses_to_finish_at_target"], remaining-min(possible))
                            else:
                                self.assertEqual(row["end_target_status"], "unreachable")
                            cases+=1
        self.assertEqual(cases,8100)


if __name__ == "__main__":
    unittest.main()
