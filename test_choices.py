import unittest,json,sys
from pathlib import Path
sys.path.insert(0,"skills/feedback-trace/scripts")
from choices import analyze,clean,md


class ChoiceTests(unittest.TestCase):
    def setUp(self):
        self.cfg=json.loads(Path("demo/config.json").read_text(encoding="utf-8-sig"))
        self.a=analyze(Path("demo/choices.csv"),self.cfg)

    def test_normalize(self):
        self.assertEqual(clean(22),clean(" 22 "))
        self.assertEqual(self.a["ids"],3)

    def test_branch(self):
        self.assertEqual(self.a["branches"]["原因"],dict(eligible=3,absent=1,unexpected=0))

    def test_multi(self):
        self.cfg.pop("multi")
        q=analyze(Path("demo/choices.csv"),self.cfg)["questions"]["原因"]
        self.assertEqual(q["counts"],{"慢":2,"贵":1})
        self.assertEqual((q["duplicates"],q["valid"],q["skipped"],q["missing"]),(1,2,1,1))

    def test_cross(self):
        self.assertEqual(self.a["groups"]["分场次差评率"],{"早":[2,2],"晚":[1,2]})
        self.assertIn("50.00%",md(self.a))

    def test_scale(self):
        self.assertEqual(self.a["questions"]["评分"]["mean"],2)

    def test_html(self):
        from visual_report import render
        self.cfg["title"]="<script>bad()</script>"
        html=render(self.a,self.cfg)
        self.assertNotIn("<script>bad()",html)
        self.assertIn("50.00%",html)
        self.assertIn("100.00%",html)
