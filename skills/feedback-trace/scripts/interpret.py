"""Attach agent-authored interpretations to validated group references."""
import json
import sys
from pathlib import Path
from choices import md
from visual_report import render


def bind(data, notes):
    cards=[]
    for item in notes:
        label=list(data["groups"])[item["rank"]-1]
        if item["rank"]<1 or not item["groups"]:
            raise ValueError("missing evidence")
        evidence=[]
        for name in item["groups"]:
            hit,base=data["groups"][label][name]
            evidence.append(f"{name} {hit}/{base}（{hit/base:.2%}）")
        cards.append(dict(title=item["title"],text=item["text"],
                          evidence=label.split("　")[0]+"　"+" · ".join(evidence)))
    return cards


if __name__=="__main__":
    folder=Path(sys.argv[1])
    def load(path):
        return path.read_text(encoding="utf-8-sig")
    data=json.loads(load(folder/"summary.json"))
    cfg=json.loads(load(folder/"config.json"))
    data["insights"]=bind(data,json.loads(load(Path(sys.argv[2]))))
    body="# AI 分析结论\n\n"+data["method"]+"\n\n"
    for card in data["insights"]:
        body+="## {title}\n\n{text}\n\n{evidence}\n\n".format(**card)
    (folder/"report.html").write_text(render(data,cfg),encoding="utf8")
    (folder/"report.md").write_text(body+md(data),encoding="utf8")
