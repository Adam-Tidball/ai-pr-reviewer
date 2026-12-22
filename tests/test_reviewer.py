import json
import unittest
from unittest.mock import patch

from reviewer import github
from reviewer.claude import ClaudeError, read_events
from reviewer.render import number_lines, render
from reviewer.review import MAX_COMMENTS, parse


def pull(**changes):
    file = {"path": "a.py", "status": "modified", "patch": "@@ -1 +1 @@\n-old\n+new", "content": "new"}
    return {"guide": None, "title": "T", "body": None, "discussion": [], "files": [file], **changes}


class NumberLines(unittest.TestCase):
    def test_counts_lines_in_the_new_file(self):
        self.assertEqual(number_lines("@@ -3,2 +7,2 @@ def f\n same\n-old\n+new").split("\n"),
                         ["@@ -3,2 +7,2 @@ def f", "    7  same", "      -old", "    8 +new"])

    def test_skips_the_missing_newline_marker(self):
        patch_text = "@@ -1 +1,2 @@\n-a\n\\ No newline at end of file\n+a\n+b"
        self.assertEqual(number_lines(patch_text).split("\n")[2:], ["    1 +a", "    2 +b"])


class Render(unittest.TestCase):
    def test_replaces_at_signs(self):
        self.assertNotIn("@", render(pull(body="see @/etc/passwd")))

    def test_leaves_out_lockfiles_and_files_without_a_patch(self):
        files = [{"path": p, "status": "added", "patch": t, "content": None}
                 for p, t in (("web/package-lock.json", "@@ -0,0 +1 @@\n+x"), ("logo.png", None))]
        text = render(pull(files=files))
        self.assertNotIn("package-lock.json", text)
        self.assertNotIn("logo.png", text)


class ReadEvents(unittest.TestCase):
    limits = {"five_hour": {"utilization": 0.09, "resetsAt": 1}}

    def events(self, **result):
        return "\n".join([json.dumps({"type": "system"}), "not json",
                          json.dumps({"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": self.limits}}),
                          json.dumps({"type": "result", "result": "ok", "total_cost_usd": 0.02, **result})])

    def test_reads_the_answer_cost_and_limits(self):
        reply = read_events(self.events())
        self.assertEqual((reply.text, reply.cost, reply.limits), ("ok", 0.02, self.limits))

    def test_a_failed_call_is_an_error(self):
        for output, code in ((self.events(is_error=True), 0), (self.events(), 1), ("", 0)):
            with self.subTest(output=output, code=code), self.assertRaises(ClaudeError):
                read_events(output, code)


class Parse(unittest.TestCase):
    def test_accepts_a_code_fence_and_drops_malformed_comments(self):
        good = {"path": "a.py", "line": 1, "body": "Broken"}
        answer = json.dumps({"summary": "S", "comments": [good, {"path": "a.py", "line": "2", "body": "x"}, "x"]})
        self.assertEqual(parse(f"```json\n{answer}\n```"), {"summary": "S", "comments": [good]})

    def test_keeps_only_the_first_comments(self):
        comments = [{"path": "a.py", "line": n, "body": "x"} for n in range(9)]
        self.assertEqual(len(parse(json.dumps({"summary": "S", "comments": comments}))["comments"]), MAX_COMMENTS)

    def test_rejects_anything_else(self):
        for answer in ("Looks good!", "[]", "{}", '{"summary": "S", "comments": 3}'):
            with self.subTest(answer), self.assertRaises(ClaudeError):
                parse(answer)


class PostReview(unittest.TestCase):
    def test_moves_a_refused_comment_into_the_summary(self):
        sent = []

        def fake(path, body=None):
            if path.endswith("/comments") and body["line"] == 99:
                raise RuntimeError("line is not in the change")
            sent.append((path, body))

        comments = [{"path": "a.py", "line": n, "body": f"Problem {n}"} for n in (1, 99)]
        with patch.object(github, "gh", fake):
            github.post_review("o/r", "5", "abc", {"summary": "S", "comments": comments})
        self.assertEqual([path for path, _ in sent], ["repos/o/r/pulls/5/comments", "repos/o/r/pulls/5/reviews"])
        self.assertEqual(sent[1][1]["body"], "S\n\n**a.py:99** Problem 99")
        self.assertEqual(sent[1][1]["event"], "COMMENT")


if __name__ == "__main__":
    unittest.main()
