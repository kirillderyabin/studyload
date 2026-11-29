import unittest

from studyload import plan, render_report


def task(identifier, minutes, deadline="2026-12-02", priority=1):
    return {
        "id": identifier,
        "title": identifier,
        "minutes": minutes,
        "deadline": deadline,
        "priority": priority,
    }


class StudyPlanTests(unittest.TestCase):
    def test_earlier_deadline_takes_precedence_over_priority(self):
        result = plan({
            "capacity": {"2026-12-02": 30, "2026-12-01": 30},
            "assignments": [
                task("later", 30, priority=10),
                task("urgent", 30, deadline="2026-12-01"),
            ],
        })
        self.assertEqual([day["sessions"][0]["id"] for day in result["schedule"]], ["urgent", "later"])

    def test_priority_and_id_break_deadline_ties(self):
        result = plan({
            "capacity": {"2026-12-01": 20},
            "assignments": [task("low", 10), task("b", 10, priority=2), task("a", 10, priority=2)],
        })
        self.assertEqual([session["id"] for session in result["schedule"][0]["sessions"]], ["a", "b"])
        self.assertEqual(result["risks"][0]["id"], "low")

    def test_splits_task_and_never_schedules_after_deadline(self):
        result = plan({
            "capacity": {"2026-12-01": 20, "2026-12-02": 0, "2026-12-03": 80},
            "assignments": [task("partial", 35)],
        })
        self.assertEqual([day["planned"] for day in result["schedule"]], [20, 0, 0])
        self.assertEqual(result["risks"][0]["missing_minutes"], 15)

    def test_accepts_empty_assignments(self):
        result = plan({"capacity": {"2026-12-01": 30}, "assignments": []})
        self.assertEqual(result["planned_minutes"], 0)
        self.assertEqual(result["risks"], [])

    def test_rejects_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            plan({"capacity": {"2026-12-01": 30}, "assignments": [task("x", 10), task("x", 20)]})

    def test_rejects_boolean_budget_and_noncanonical_date(self):
        for day, budget, message in [("2026-12-01", True, "integer"), ("20261201", 30, "YYYY-MM-DD")]:
            with self.subTest(day=day, budget=budget), self.assertRaisesRegex(ValueError, message):
                plan({"capacity": {day: budget}, "assignments": []})

    def test_escapes_markdown_title(self):
        result = plan({
            "capacity": {"2026-12-01": 30},
            "assignments": [task("<b>&|", 40)],
        })
        self.assertIn(r"\<b\>\&\|", render_report(result))
