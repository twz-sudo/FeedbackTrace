"""Deliberately simple literal-match comparator."""
import csv
import json
from pathlib import Path

rules = {"遮阴不足": ["晒", "没树荫"], "遮阴充足": ["树荫", "遮阳"],
         "座位不足": ["坐满", "不够坐", "座位不够", "没座"], "座位充足": ["空座", "凳子够"]}
entries = []
with open("benchmark/input.csv", encoding="utf8", newline="") as f:
    for row in csv.DictReader(f):
        text = row["text"].strip()
        if text:
            tags = [{"topic": k, "quote": text} for k, words in rules.items() if any(w in text for w in words)]
            entries.append({"id": row["id"], "tags": tags, "review": not tags})
Path("runs").mkdir(exist_ok=True)
Path("runs/keywords.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf8")
