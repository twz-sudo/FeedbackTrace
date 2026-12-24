"""FeedbackTrace v0.3. Explicit column allowlist; no raw rows in reports."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def clean(v):
    return "" if v is None else str(v).strip()


def read(path):
    if path.suffix.lower() == ".xlsx":
        import openpyxl
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            yield from book.worksheets[0].values
        finally:
            book.close()
    else:
        with path.open(encoding="utf-8-sig", newline="") as f:
            yield from csv.reader(f)


def analyze(source, cfg):
    it = read(source)
    header = list(map(clean, next(it)))
    columns = cfg["columns"]
    if any(header.count(col) != 1 for col in columns.values()):
        raise ValueError("所选列缺失或重名，请检查列映射")
    ix = {k: header.index(v) for k, v in columns.items()}
    rows = [{k: clean(row[i]) for k, i in ix.items()} for row in it if any(map(clean,row))]
    skip = set(cfg.get("skip", ["(跳过)", "（跳过）"]))
    def valid(v):
        return bool(v) and v not in skip
    out = dict(rows=len(rows), questions={}, groups={}, branches={})
    if "id" in columns:
        ids = [r["id"] for r in rows if valid(r["id"])]
        out.update(ids=len(set(ids)), missing_ids=len(rows)-len(ids))
    for k in columns:
        if k == "id":
            continue
        vals = [r[k] for r in rows if valid(r[k])]
        sep = cfg.get("multi", {}).get(k)
        if not sep:
            sep = next((s for s in ["┋","┇"] if any(s in v for v in vals)), None)
        counts = Counter()
        duplicate = 0
        scale = cfg.get("scales",{}).get(k)
        for v in vals:
            parts = [a.strip() for a in v.split(sep)] if sep else [v]
            if not all(parts):
                raise ValueError("空选项，请检查分隔符 "+k)
            duplicate += int(len(parts)!=len(set(parts)))
            counts.update(dict.fromkeys(parts,1))
        q = dict(kind="多选" if sep else "量表" if scale else "单选", valid=len(vals),
                 skipped=sum(r[k] in skip for r in rows), missing=sum(not r[k] for r in rows),
                 duplicates=duplicate, counts=dict(counts.most_common()))
        if scale and vals:
            q["mean"] = sum(scale[v] for v in vals)/len(vals)
        out["questions"][k]=q
    for rule in cfg.get("branches",[]):
        k=rule["target"]
        expected=[r[rule["when"]] in rule["values"] for r in rows]
        out["branches"][k]=dict(eligible=sum(expected),
            absent=sum(b and not valid(r[k]) for r,b in zip(rows,expected)),
            unexpected=sum(not b and valid(r[k]) for r,b in zip(rows,expected)))
    for rule in cfg.get("cross",[]):
        a,b=rule["by"],rule["target"]
        base=Counter()
        hits=Counter()
        for r in rows:
            if valid(r[a]) and valid(r[b]):
                base[r[a]]+=1
                hits[r[a]]+=int(r[b] in rule["values"])
        out["groups"][rule["label"]]={v:[hits[v],n] for v,n in base.items()}
    return out


def md(data):
    lines=["# 选择题分析报告","",f"共 {data['rows']} 条记录。按答卷计数，同一 ID 可重复出现。"]
    if "ids" in data:
        lines.append(f"不同非空 ID 共 {data['ids']} 个，缺失 ID 共 {data['missing_ids']} 条。")
    lines+=["","多选按有效回答计比例，每条内相同选项只计一次。跳过和空白分开统计。交叉分析只计两列均有效的记录。"]
    for k,d in data["branches"].items():
        lines.extend(["",f"**{k} 跳题核查**　应答 {d['eligible']}，应答未答 {d['absent']}，不应答却填写 {d['unexpected']}。"])
    for label,g in data["groups"].items():
        lines+=["","## "+label,"","| 分组 | 命中 / 有效 | 比例 |","|---|---:|---:|"]
        for v,(h,n) in g.items():
            lines.append(f"| {v} | {h} / {n} | {h/n:.2%} |")
    for k,q in data["questions"].items():
        lines+=["",f"## {k} · {q['kind']}","",f"有效 {q['valid']}，跳过 {q['skipped']}，空白 {q['missing']}，重复选项行 {q['duplicates']}。"]
        if "mean" in q:
            lines.append(f"按配置赋分的均值为 {q['mean']:.3f}。")
        lines+=["","| 选项 | 记录数 | 占有效回答 |","|---|---:|---:|"]
        for v,n in q["counts"].items():
            lines.append(f"| {v} | {n} | {n/q['valid']:.2%} |")
    return chr(10).join(lines)


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    for arg in ["source","config","output"]:
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    from visual_report import render
    cfg=json.loads(a.config.read_text(encoding='utf-8-sig'))
    data=analyze(a.source,cfg)
    a.output.mkdir(parents=True,exist_ok=True)
    for name,content in [("summary.json",json.dumps(data,ensure_ascii=False,indent=2)),("report.md",md(data)),("report.html",render(data,cfg))]:
        dest=a.output/name
        if dest.resolve() in (a.source.resolve(),a.config.resolve()):
            raise ValueError("输出与输入冲突")
        dest.write_text(content,encoding="utf8")
