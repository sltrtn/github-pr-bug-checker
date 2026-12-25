import unittest

from pr_bug_checker.patch import PatchStore


DIFF = """diff --git a/calc.py b/calc.py
--- a/calc.py
+++ b/calc.py
@@ -10,2 +10,2 @@
 def mean(values):
-    return sum(values) / len(values)
+    return sum(values) // len(values)
"""


class PatchStoreTests(unittest.TestCase):
    def setUp(self):
        self.patch = PatchStore(DIFF)

    def test_tracks_added_line_and_annotates_patch(self):
        self.assertTrue(self.patch.is_added_line("calc.py", 11))
        self.assertFalse(self.patch.is_added_line("calc.py", 10))
        self.assertIn("new:11 +    return", self.patch.read_patch("calc.py"))

    def test_unknown_file_is_not_read(self):
        self.assertIn("Unknown changed file", self.patch.read_patch("../secret.txt"))

    def test_oversized_diff_is_rejected(self):
        with self.assertRaises(ValueError):
            PatchStore(DIFF + "x" * 400_000)


if __name__ == "__main__":
    unittest.main()
