"""Infer a survey configuration, rank exploratory splits, and render aggregate evidence."""
import argparse
from collections import Counter
import json
import math
import re
from pathlib import Path

from choices import analyze, clean, md, read
from visual_report import render

SKIP = {"", "(跳过)", "（跳过）"}
PRIVATE = r"姓名|位置|照片|电话|手机|邮箱|住址|地址|姓名|性别|年龄|身高|体重|家乡|时间|微信|身份证|编号|序号|来源|总分|备注|建议|描述|意见|name|email|phone|address|ip地址|来自ip|^id$"
NEGATIVE = {"勉强可接受","不可接受","不满意","非常不满意","差","很差","否","不推荐"}


def infer(path):
    stream = read(path)
    headers = [clean(h) for h in next(stream)]
    rows = [list(map(clean,row)) for row in stream if any(map(clean,row))]
    if not rows or len(set(headers))!=len(headers) or any(len(r)!=len(headers) for r in rows):
        raise ValueError("请检查空表、重名列或行宽")
    cfg = dict(columns={},multi={},scales={},branches=[],cross=[])
    audit = {}
    vectors = {}
    prev = None
    numbered = any(re.match(r"^\d+、",h) for h in headers)
    for h,vec in zip(headers,zip(*rows)):
        vals=set(vec)-SKIP
        if h.casefold() in ("用户id","user_id","respondent_id"):
            cfg["columns"]["id"]=h
            audit[h]="仅统计不同 ID 数"
            continue
        if not h or (numbered and not re.match(r"^\d+、",h)) or re.search(PRIVATE,re.sub(r"所处位置的(?=日照|风速|温度|湿度|光照)","",h),re.I):
            audit[h]="排除 · 元数据、个人字段或需单独处理"
            prev=None
            continue
        sep=next((x for x in ("┋","┇","；",";","|") if any(x in v for v in vals)),None)
        opts={s.strip() for v in vals for s in (v.split(sep) if sep else [v])}
        if not opts or len(opts)>32 or any(len(x)>42 or re.search(r"https?://|@|\d{9}",x) for x in opts):
            audit[h]="待复核 · 高基数、空列或疑似自由文本"
            prev=None
            continue
        cfg["columns"][h]=h
        vectors[h]=vec
        if sep:
            cfg["multi"][h]=sep
            audit[h]="多选 · 分隔符 "+sep
        elif vals=={"非常不满意","非常满意","2","3","4","5","6"}:
            cfg["scales"][h]={v:i for i,v in enumerate("非常不满意 2 3 4 5 6 非常满意".split(),1)}
            audit[h]="量表 · 假定两端为 1 和 7"
        elif re.search("打分|评分|score",h,re.I) and all(x.isdigit() and int(x)<=10 for x in vals):
            cfg["scales"][h]={v:int(v) for v in vals}
            audit[h]="量表 · 数字评分"
        else:
            audit[h]="单选 · 有限类别，未检测到多选分隔符"
        if prev and "上一题" in h:
            triggers=[v for v in re.findall("「([^」]+)」",h) if v in vectors[prev]]
            if triggers:
                cfg["branches"].append(dict(when=prev,target=h,values=triggers))
        prev=h
    return cfg,audit,vectors


def rank(cfg,vectors,target=None,events=None,minimum=30):
    eligible=[h for h in vectors if h not in cfg["multi"] and 2<=len(set(vectors[h])-SKIP)<=12]
    if not target:
        possible=[h for h in eligible if NEGATIVE.intersection(vectors[h])]
        if not possible:
            return []
        target=max(possible,key=lambda h:("接受" in h or "满意" in h or "评价" in h,len(NEGATIVE.intersection(vectors[h]))))
    if target not in eligible:
        raise ValueError("目标需为可用单选或量表列")
    events=events or sorted(NEGATIVE.intersection(vectors[target]))
    if not events or not set(events)<=set(vectors[target])-SKIP:
        raise ValueError("请指定存在的目标选项")
    ranked=[]
    for h in eligible:
        if h==target or h in cfg["scales"]:
            continue
        pairs=[(x,y in events) for x,y in zip(vectors[h],vectors[target]) if x not in SKIP and y not in SKIP]
        n=Counter(x for x,y in pairs)
        hit=Counter(x for x,y in pairs if y)
        if len(n)<2 or min(n.values())<minimum:
            continue
        p=sum(hit.values())/len(pairs)
        if not 0<p<1:
            continue
        v=math.sqrt(sum(n[x]*(hit[x]/n[x]-p)**2 for x in n)/(len(pairs)*p*(1-p)))
        ranked.append(dict(by=h,target=target,values=events,V=round(v,4),smallest=min(n.values())))
    ranked.sort(key=lambda x:-x["V"])
    for i,item in enumerate(ranked[:3],1):
        item["label"]=f'R{i}　{item["by"]}　·　V = {item["V"]:.3f}'
        cfg["cross"].append(item)
    cfg["focus"]=[target]+list(cfg["multi"])[:1]+list(cfg["scales"])
    return ranked


def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--target")
    p.add_argument("--events",nargs="+")
    p.add_argument("--min-group",type=int,default=30)
    p.add_argument("--title",default="问卷探索报告")
    args=p.parse_args()
    cfg,audit,vectors=infer(args.source)
    cfg["title"]=args.title
    ranked=rank(cfg,vectors,args.target,args.events,args.min_group)
    data=analyze(args.source,cfg)
    if ranked:
        rule=ranked[0]
        data["method"]=f'目标为「{rule["target"]}」中选择「{"、".join(rule["values"])}」的比例。按 Cramér’s V 从高到低展示最多三项，每组至少 {args.min_group} 条。V 衡量关联强度，不能说明因果。'
    else:
        data["method"]="未找到符合条件的分组。可指定目标、选项或调整最小组数。"
    audit_text="# 字段检查与分析口径\n\n"+data["method"]+"\n\n"+"\n".join(f"- {h}　{t}" for h,t in audit.items())
    args.output.mkdir(exist_ok=True,parents=True)
    for name,obj in {"summary.json":data,"config.json":cfg,"ranking.json":ranked,"fields.md":audit_text,"report.md":md(data),"report.html":render(data,cfg)}.items():
        dest=args.output/name
        if dest.resolve()==args.source.resolve():
            raise ValueError("输出与输入冲突")
        dest.write_text(obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    main()

