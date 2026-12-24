import unittest
import sys
from pathlib import Path
sys.path.insert(0,"skills/feedback-trace/scripts")
from auto import infer,rank
from interpret import bind


class AutoTests(unittest.TestCase):
    def setUp(self):
        self.cfg,self.audit,self.v=infer(Path("demo/choices.csv"))

    def test_types(self):
        self.assertIn("原因",self.cfg["multi"])
        self.assertIn("评分",self.cfg["scales"])
        self.assertNotIn("编号",self.v)

    def test_small_groups(self):
        self.assertFalse(rank(self.cfg,self.v))
        self.assertAlmostEqual(rank(self.cfg,self.v,minimum=1)[0]["V"],0.5774)

    def test_evidence(self):
        with self.assertRaises(KeyError):
            bind({"groups":{"R1":{"早":[1,2]}}},[dict(rank=1,groups=["晚"])])
