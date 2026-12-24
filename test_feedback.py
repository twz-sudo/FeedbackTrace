import json
import tempfile
import unittest
from pathlib import Path
from evaluate import report, score


class TestTrace(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"output.json"
        self.data = json.loads(Path("demo/codes.json").read_text(encoding="utf8"))

    def run_check(self):
        self.path.write_text(json.dumps(self.data), encoding="utf8")
        return report("demo/feedback.csv", self.path)

    def test_counts(self):
        self.assertIn("遮阴不足（3/4）", self.run_check())
        self.assertIn("座位不足（2/4）", self.run_check())

    def test_duplicate(self):
        self.data.append(self.data[0])
        self.assertRaises(ValueError, self.run_check)

    def test_missing(self):
        self.data.pop()
        self.assertRaises(ValueError, self.run_check)

    def test_quote(self):
        self.data[0]["tags"][0]["quote"] = "不存在"
        self.assertRaises(ValueError, self.run_check)

    def test_repeat_topic(self):
        self.data[0]["tags"] *= 2
        self.assertRaises(ValueError, self.run_check)

    def test_all_pending(self):
        for entry in self.data:
            entry["review"] = True
        self.assertIn("纳入统计 0 条", self.run_check())

    def test_score(self):
        result = score({"01":["座位不足"], "02":[]}, self.data[:2])
        self.assertEqual(result["micro_F1"], 0.5)
        self.assertEqual(result["应复核却放行"], 1)

    def test_semantic_failure(self):
        self.data[0]["tags"][0]["topic"] = "遮阴充足"
        self.run_check()
        self.assertEqual(score({"01":["遮阴不足","座位不足"]},self.data[:1])["micro_F1"],0.5)
