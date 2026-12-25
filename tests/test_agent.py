import json
import unittest
from types import SimpleNamespace

from pr_bug_checker.agent import ReviewAgent
from pr_bug_checker.patch import PatchStore

DIFF = """diff --git a/calc.py b/calc.py
--- a/calc.py
+++ b/calc.py
@@ -1,2 +1,2 @@
 def mean(values):
-    return sum(values) / len(values)
+    return sum(values) // len(values)
"""


def call(name, arguments, call_id):
    return SimpleNamespace(type="function_call", name=name,
                           arguments=json.dumps(arguments), call_id=call_id)


class FakeResponses:
    def __init__(self, final_report):
        self.requests = []
        self.results = [
            SimpleNamespace(status="completed", output=[call("list_changed_files", {}, "c1")], output_text=""),
            SimpleNamespace(status="completed", output=[call("read_patch", {"path": "calc.py", "start": 0}, "c2")], output_text=""),
            SimpleNamespace(status="completed", output=[], output_text=final_report),
        ]

    def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.results.pop(0)


class ReviewAgentTests(unittest.TestCase):
    def test_passes_tool_results_back_to_model(self):
        responses = FakeResponses("## Findings\n- **P2** `calc.py:2` — floor division changes fractional averages.\n## Review limits\nOnly the diff was reviewed.")
        report = ReviewAgent(SimpleNamespace(responses=responses), PatchStore(DIFF)).review()
        self.assertIn("floor division", report)
        third_input = responses.requests[2]["input"]
        outputs = [item for item in third_input if isinstance(item, dict) and item.get("type") == "function_call_output"]
        self.assertEqual(len(outputs), 2)
        self.assertIn("calc.py", outputs[0]["output"])
        self.assertIn("new:2", outputs[1]["output"])

    def test_rejects_a_citation_outside_added_lines(self):
        responses = FakeResponses("## Findings\n- **P2** `calc.py:99` — invented.\n## Review limits\nOnly the diff was reviewed.")
        with self.assertRaisesRegex(RuntimeError, "absent from the added diff"):
            ReviewAgent(SimpleNamespace(responses=responses), PatchStore(DIFF)).review()

    def test_tool_call_limit_stops_review(self):
        responses = FakeResponses("## Findings\nNo high-confidence bugs found in the supplied diff.\n## Review limits\nOnly the diff was reviewed.")
        with self.assertRaisesRegex(RuntimeError, "tool-call limit"):
            ReviewAgent(SimpleNamespace(responses=responses), PatchStore(DIFF), max_tool_calls=1).review()

    def test_rejects_uncited_finding(self):
        responses = FakeResponses("## Findings\n- **P2** calc.py — invented.\n## Review limits\nOnly the diff was reviewed.")
        with self.assertRaisesRegex(RuntimeError, "valid path:line"):
            ReviewAgent(SimpleNamespace(responses=responses), PatchStore(DIFF)).review()


if __name__ == "__main__":
    unittest.main()
