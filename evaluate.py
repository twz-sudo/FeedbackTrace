"""Run from the repository root. No external packages."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "skills/feedback-trace/scripts"))
from check import report


def score(gold, entries):
    pred = {e["id"]: set() if e["review"] else {t["topic"] for t in e["tags"]} for e in entries}
    if pred.keys() != gold.keys():
        raise ValueError("参考答案与预测 ID 不一致")
    tp = fp = fn = missed = extra = 0
    errors = {}
    for key, topics in gold.items():
        expected, actual = set(topics), pred[key]
        tp += len(expected & actual)
        fp += len(actual - expected)
        fn += len(expected - actual)
        missed += int(not expected and bool(actual))
        extra += int(bool(expected) and not actual)
        if expected != actual:
            errors[key] = {"漏标": sorted(expected-actual), "错标": sorted(actual-expected)}
    def ratio(a, b):
        return round(a/b, 4) if b else None
    return {"有效行": len(gold), "精确率": ratio(tp,tp+fp), "召回率": ratio(tp,tp+fn),
            "micro_F1": ratio(2*tp,2*tp+fp+fn), "整行完全匹配率": ratio(len(gold)-len(errors),len(gold)),
            "应复核却放行": missed, "不必复核却拦截": extra, "错误明细": errors}


if __name__ == "__main__":
    path = Path(sys.argv[1])
    report("benchmark/input.csv", path)
    gold = json.loads(Path("benchmark/gold.json").read_text(encoding="utf8"))
    print(json.dumps(score(gold, json.loads(path.read_text(encoding="utf-8-sig"))), ensure_ascii=False, indent=2))
