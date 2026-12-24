"""Validate evidence and count reviewed-by-rule response IDs. Python 3.9+."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def report(source, codes):
    rows = {}
    with open(source, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        require({"id", "text"} <= set(reader.fieldnames or []), "缺少 id 或 text 列")
        for row in reader:
            key = (row["id"] or "").strip()
            require(key and key not in rows and row["text"] is not None, f"空白或重复 ID、缺列 {key}")
            rows[key] = row["text"]
    valid = {k for k, v in rows.items() if v.strip()}
    entries = json.loads(Path(codes).read_text(encoding="utf-8-sig"))
    require(isinstance(entries, list), "编码必须为数组")
    seen, pending, groups = set(), [], defaultdict(list)
    for entry in entries:
        key = entry["id"]
        require(key in valid and key not in seen, f"未知、空白或重复回答 {key}")
        seen.add(key)
        review, tags = entry["review"], entry["tags"]
        require(type(review) is bool and isinstance(tags, list) and (review or tags), f"检查复核状态 {key}")
        if review:
            pending.append(key)
        topics = set()
        for tag in tags:
            topic, quote = tag["topic"].strip(), tag["quote"]
            require(topic and topic not in topics, f"空白或重复主题 {key}")
            topics.add(topic)
            require(quote.strip() and quote in rows[key], f"引文不匹配 {key}")
            if not review:
                groups[topic].append((key, quote))
    require(valid == seen, f"漏编 {sorted(valid - seen)}")
    n = len(valid) - len(pending)
    lines = ["# 反馈证据清单", "", f"共 {len(rows)} 条，空白 {len(rows)-len(valid)} 条，待复核 {len(pending)} 条，纳入统计 {n} 条。",
             "每条回答可包含多个主题。待复核 ID 为 " + ("、".join(pending) or "无")]
    for topic, items in sorted(groups.items(), key=lambda pair: -len(pair[1])):
        lines.extend(["", f"## {topic}（{len(items)}/{n}）", ""])
        lines.extend(f"- {key}　「{quote}」" for key, quote in items)
    return chr(10).join(lines)


if __name__ == "__main__":
    print(report(*sys.argv[1:]))
