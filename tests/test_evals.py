import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evals import gate, grade, results, run, usage
from evals.cases import Case, load_all
from reviewer.claude import ClaudeError, Reply


def case(name, clean=False, fair=()):
    problem = None if clean else {"path": "a.py", "lines": [10, 12], "what": "The key is logged"}
    return Case(name, {}, problem, list(fair), True, f"v-{name}")


def comment(line, path="a.py"):
    return {"path": path, "line": line, "body": "x"}


def no_judge(problem, comments):
    raise AssertionError("the judge should not be asked")


class Grade(unittest.TestCase):
    def test_only_nearby_comments_reach_the_judge(self):
        seen = []
        comments = [comment(5), comment(17), comment(4), comment(18), comment(11, "b.py")]
        graded, cost = grade.grade(case("a"), comments, lambda p, c: (seen.extend(c), (True, 0.5))[1])
        self.assertEqual([c["line"] for c in seen], [5, 17])
        self.assertEqual((graded, cost), ({"caught": True}, 0.5))

    def test_silence_and_far_comments_are_misses(self):
        for comments in ([], [comment(40)]):
            self.assertEqual(grade.grade(case("a"), comments, no_judge)[0], {"caught": False})

    def test_the_judge_can_reject_a_nearby_comment(self):
        self.assertEqual(grade.grade(case("a"), [comment(10)], lambda p, c: (False, 0))[0], {"caught": False})

    def test_any_comment_on_a_clean_case_is_a_false_alarm_unless_fair(self):
        clean = case("c", clean=True, fair=[{"path": "a.py", "lines": [10, 10]}])
        self.assertEqual(grade.grade(clean, [], no_judge)[0], {"false_alarm": False})
        self.assertEqual(grade.grade(clean, [comment(10)], no_judge)[0], {"false_alarm": False})
        self.assertEqual(grade.grade(clean, [comment(10), comment(50)], no_judge)[0], {"false_alarm": True})

    def test_a_malformed_judge_answer_is_an_error(self):
        for answer in ('{"matches": [2]}', '{"matches": true}', "[]", "yes"):
            with self.subTest(answer), patch.object(grade, "ask", lambda *a: Reply(answer, 0, {})), self.assertRaises(ClaudeError):
                grade.judge({"what": "x"}, [comment(1)])


def summary(caught, false_alarms=0.1, runs=3):
    return {"caught": caught, "false_alarms": false_alarms, "runs": runs}


class Decide(unittest.TestCase):
    base = summary(0.6)

    def verdict(self, new, baseline=None):
        return gate.decide(new, baseline or self.base)[0]

    def test_a_small_drop_passes(self):
        self.assertEqual(self.verdict(summary(0.51, runs=1)), gate.PASS)

    def test_a_drop_on_the_limit_needs_a_second_run_and_then_fails(self):
        self.assertEqual(self.verdict(summary(0.5, runs=1)), gate.NEEDS_RUN)
        self.assertEqual(self.verdict(summary(0.5, runs=2)), gate.FAIL)

    def test_more_false_alarms_fail(self):
        self.assertEqual(self.verdict(summary(0.9, false_alarms=0.6, runs=2)), gate.FAIL)

    def test_missing_runs_never_pass(self):
        self.assertEqual(self.verdict(summary(0, runs=0)), gate.NEEDS_RUN)
        self.assertEqual(self.verdict(summary(1), summary(0.6, runs=2)), gate.NEEDS_RUN)


class Summarize(unittest.TestCase):
    def test_extra_runs_of_one_case_do_not_count_for_more(self):
        rows = [{"case": "a", "caught": True}] * 3 + [{"case": "b", "caught": False}, {"case": "c", "false_alarm": True}]
        self.assertEqual(gate.summarize(rows, [case("a"), case("b"), case("c", clean=True)]),
                         {"caught": 0.5, "false_alarms": 1, "runs": 1})


class Run(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.cases = [case("a"), case("b")]
        for target, name, value in ((run, "load_rows", lambda r: results.load_rows(r, self.root)),
                                    (run, "save_rows", lambda r, rows: results.save_rows(r, rows, self.root)),
                                    (run, "load_all", lambda: self.cases),
                                    (run, "print", lambda *a: None)):
            patcher = patch.object(target, name, value, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.calls = []

    def fake(self, fail=()):
        def run_case(case, number, grader):
            self.calls.append((case.name, number))
            if case.name in fail:
                raise ClaudeError("usage limit reached")
            return {"case": case.name, "case_version": case.fingerprint, "grader": grader, "run": number,
                    "caught": True, "cost": 0.05}
        return run_case

    def test_saved_reviews_are_not_run_again(self):
        run.run(self.cases, 1, "r1", self.fake())
        run.run(self.cases, 2, "r1", self.fake())
        self.assertEqual(sorted(self.calls), [("a", 1), ("a", 2), ("b", 1), ("b", 2)])

    def test_an_error_is_reported_and_retried_but_never_saved(self):
        rows, errors = run.run(self.cases, 1, "r1", self.fake(fail=["b"]))
        self.assertEqual([row["case"] for row in rows], ["a"])
        self.assertEqual(errors, ["b, run 1: usage limit reached"])
        self.calls.clear()
        run.run(self.cases, 1, "r1", self.fake())
        self.assertEqual(self.calls, [("b", 1)])

    def test_a_changed_case_runs_again_and_a_subset_keeps_the_rest(self):
        run.run(self.cases, 1, "r1", self.fake())
        self.cases[0] = Case("a", {}, self.cases[0].problem, [], True, "v2")
        self.calls.clear()
        run.run([self.cases[0]], 1, "r1", self.fake())
        self.assertEqual(self.calls, [("a", 1)])
        self.assertEqual([row["case"] for row in results.load_rows("r1", self.root)], ["a", "b"])


class Usage(unittest.TestCase):
    before = {"five_hour": {"utilization": 0.29, "resetsAt": 1}, "seven_day": {"utilization": 0.1, "resetsAt": 9}}

    def test_reports_the_change_in_points(self):
        after = {"five_hour": {"utilization": 0.36, "resetsAt": 1}, "seven_day": {"utilization": 0.1, "resetsAt": 9}}
        self.assertEqual(usage.points_used(self.before, after), {"five_hour": 7.0, "seven_day": 0.0})

    def test_a_reset_or_a_missing_reading_is_unknown_not_zero(self):
        after = {"five_hour": {"utilization": 0.02, "resetsAt": 2}}
        self.assertEqual(usage.points_used(self.before, after), {"five_hour": None, "seven_day": None})

    def test_keeps_a_running_total_without_saving_how_full_the_plan_is(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "usage.json"
            usage.record("r1", 5, 0.11, self.before, self.before, log)
            line = usage.record("r1", 5, 0.2, self.before, self.before, log)
            self.assertIn("$0.31 for all runs", line)
            self.assertNotIn("0.29", log.read_text())


class Dataset(unittest.TestCase):
    def test_every_case_loads_and_changes_something(self):
        for loaded in load_all():
            with self.subTest(loaded.name):
                self.assertTrue(loaded.pull["files"])
                if loaded.problem:
                    self.assertIn(loaded.problem["path"], [f["path"] for f in loaded.pull["files"]])
                    self.assertIn(loaded.problem["kind"], ("security", "bug", "clarity"))
                    self.assertIn(loaded.problem["severity"], ("low", "medium", "high"))


if __name__ == "__main__":
    unittest.main()
