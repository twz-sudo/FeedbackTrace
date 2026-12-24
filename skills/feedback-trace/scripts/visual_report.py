"""Offline HTML from aggregate counts only."""
from html import escape as esc

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f3f6f6;color:#142f3b;font:15px/1.65 'Microsoft YaHei',sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1120px;margin:auto;padding:36px 24px}header{background:#103344;color:white;padding:30px 36px;border-radius:18px}
small{font:600 12px Arial;letter-spacing:2px;color:#79dfcb}h1{font-size:clamp(24px,4vw,34px);margin:8px 0}p{margin:8px 0;color:#516b75}
header p{color:#c2dade}.stats,.grid{display:grid;gap:16px;grid-template-columns:repeat(2,minmax(0,1fr))}.stats{grid-template-columns:repeat(auto-fit,minmax(120px,1fr));margin-top:24px}
strong{display:block;font:600 29px Arial;color:#fff}header span{color:#b4d2d5;font-size:13px}
article{background:white;border:1px solid #dce5e6;border-radius:16px;padding:23px;break-inside:avoid;overflow-wrap:anywhere}
h2{font-size:21px;margin:28px 0 13px}h3{margin:0;font-size:18px}em{font:13px sans-serif;color:#057067;float:right}
.row{display:grid;grid-template-columns:26% 1fr 72px 65px;gap:9px;align-items:center;margin:13px 0;font-size:14px}
.row span,.row b{text-align:right}.row span{color:#59717c}i{height:12px;background:#edf2f3;border-radius:3px;overflow:hidden}
u{display:block;height:100%;background:#128477}.cross u{background:#4175aa}.cross .row:first-of-type u{background:#bb5a35}
.note{padding:13px 16px;background:#e2f4ef;border-radius:9px;color:#125952;margin:13px 0}
nav{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px}select,button{font:inherit;background:white;color:#143b48;border:1px solid #b5cbcd;padding:8px 12px;border-radius:8px;max-width:100%}
button{cursor:pointer;margin-left:auto}.grid{align-items:start}.wide{grid-column:1/-1}footer{margin:24px 0;color:#516b75}
@media(max-width:850px){.grid{grid-template-columns:1fr}main{padding:14px}header,article{padding:16px}.row{grid-template-columns:26% 1fr 60px 57px;font-size:12px;gap:5px}}
@media print{nav{display:none}header{print-color-adjust:exact}*{-webkit-print-color-adjust:exact}.grid{display:block}article,article[hidden]{display:block;margin-bottom:10px}main{padding:0}.row{margin:5px 0}}
"""


def bar(label, count, total, fraction=False):
    pct = count / total
    value = f"{count}/{total}" if fraction else f"{count:,}"
    return f'<div class="row">{esc(label)}<i><u style="width:{pct:.5%}"></u></i><span>{value}</span><b>{pct:.2%}</b></div>'


def render(data, cfg):
    title = esc(cfg.get("title", "问卷分析报告"))
    qs = data["questions"]
    stats = [("答卷记录",data["rows"])]
    if "ids" in data:
        stats.append(("不同 ID",data["ids"]))
    stats.append(("分析题目",len(qs)))
    for k,q in qs.items():
        if "mean" in q:
            stats.append(("评分均值" if "、" in k else esc(k)+"均分",round(q["mean"],3)))
    parts = [f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title><style>{STYLE}</style><main><header><small>FEEDBACKTRACE　 /　 V0.4</small><h1>{title}</h1><p>按答卷统计，同一 ID 可以多次作答。下列差异仅描述本批记录。</p><div class="stats">']
    parts += [f'<span>{k}<strong>{v:,}</strong></span>' for k,v in stats]
    parts.append('</div></header>')
    if "method" in data:
        parts.append('<p>'+esc(data["method"])+'</p>')
    if data.get("insights"):
        parts.append('<h2>AI 分析结论</h2><article>')
        for entry in data["insights"]:
            parts.append('<h3>'+esc(entry["title"])+'</h3><p>'+esc(entry["text"])+'</p><div class="note">'+esc(entry["evidence"])+'</div>')
        parts.append('</article>')
    for label,groups in data["groups"].items():
        if not groups:
            continue
        ranked=sorted(groups,key=lambda v:groups[v][0]/groups[v][1],reverse=True)
        parts.append(f'<h2>分组对比</h2><article class="cross"><h3>{esc(label)}</h3><p>右侧为符合条件的记录数 / 组内有效记录数，条形满格为 100%。</p>')
        parts.extend(bar(v,*groups[v],True) for v in ranked)
        hi,lo=ranked[0],ranked[-1]
        diff=groups[hi][0]/groups[hi][1]-groups[lo][0]/groups[lo][1]
        if diff:
            parts.append(f'<div class="note">{esc(hi)}组比{esc(lo)}组高 {100*diff:.2f} 个百分点。两组分别有 {groups[hi][1]} 和 {groups[lo][1]} 条记录，比较时需考虑样本量差异。</div>')
        parts.append('</article>')
    for k,d in data["branches"].items():
        parts.append(f'<p>「{esc(k)}」跳题核查　应答 {d["eligible"]} 条，漏答 {d["absent"]} 条，意外填写 {d["unexpected"]} 条。</p>')
    order=list(dict.fromkeys([k for k in cfg.get("focus",[]) if k in qs]+list(qs)))
    parts.append('<h2>逐题分布</h2><nav><select aria-label="选择题目" onchange="document.querySelectorAll(sectionSelector).forEach((el,i)=>el.hidden=this.value!==&quot;&quot; &amp;&amp; i!=this.value)"><option value="">查看全部题目</option>')
    parts.extend(f'<option value="{i}">{esc(k)}</option>' for i,k in enumerate(order))
    parts.append('</select><button onclick="window.print()">打印全部 / 保存 PDF</button></nav><div class="grid">')
    for k in order:
        q=qs[k]
        items=list(q["counts"])
        if k in cfg.get("scales",{}):
            items.sort(key=cfg["scales"][k].get)
        cls="wide" if len(items)>10 else ""
        parts.append(f'<article class="{cls}"><em>{q["kind"]}</em><h3>{esc(k)}</h3><p>有效 {q["valid"]:,}　跳过 {q["skipped"]:,}　空白 {q["missing"]:,}</p>')
        parts.extend(bar(v,q["counts"][v],q["valid"]) for v in items)
        if q["kind"]=="多选":
            parts.append('<p>按有效答卷计算，可多选，比例之和可超过 100%。</p>')
        if "mean" in q:
            mapping=cfg["scales"][k]
            parts.append('<p>赋分　'+esc('、'.join(f'{v}={n}' for v,n in mapping.items() if v!=str(n)))+f'　均分 {q["mean"]:.3f}</p>')
        parts.append('</article>')
    parts.append("""</div><footer>分母不含跳过和空白。同一条答卷内重复勾选只计一次。分组对比仅纳入两题都有效的记录。</footer></main><script>const sectionSelector='.grid article'</script></html>""")
    return ''.join(parts)
