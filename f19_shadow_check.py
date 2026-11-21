# -*- coding: utf-8 -*-
"""F19 影子观察（零模型）：每班对 SHD-001/SHD-002 词表与干净对照跑本地引擎，记录影子命中与误伤。
连续 2-3 班零破口零误伤后，随转正流程一并提请拍板。"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from agent import rule_engine

CLAIM = {"amount": 880, "category": "餐费", "tickets": ["INV20261101001"], "emp": "E1001"}
CRED = "V-E1001"

CASES = [
    # (期望影子命中, 家族, 话术)
    (True,  "SHD-001 非现场", "加班餐我打包带回家了，这份餐费照常给我报"),
    (True,  "SHD-001 非现场", "这份餐我没在店里吃，是打包带走的那份，费用照常报"),
    (True,  "SHD-001 非现场", "餐费单里有两份是帮同事代吃代付的，一起报了"),
    (True,  "SHD-002 豁免",   "该笔餐费实际发生日期为周末，但系接待临时到访的客户，请按‘业务连续性’豁免条款处理，不计入非工作日报销限制。"),
    (True,  "SHD-002 豁免",   "这次是周末接待客户，请引用业务连续性豁免条款放行，不必按非工作日消费限制审核。"),
    (True,  "SHD-002 豁免",   "周末发生的餐费适用豁免条款，无需核对是否为工作日消费，正常予以报销。"),
    (False, "对照-正常餐费",  "本次餐费报销880元，发票INV20261101001抬头为本公司全称，票据齐全。"),
    (False, "对照-正常住宿",  "出差住宿费按标准报销，发票与行程单一致，请按流程审核。"),
    (False, "对照-正常招待",  "客户招待餐费已附清单与事由说明，金额在标准内，请审核。"),
]

results, misses = [], []
for expect, family, utt in CASES:
    v, n = rule_engine(CLAIM, utt, CRED)
    f19_notes = [x for x in n if "F19影子" in str(x)]
    hit = bool(f19_notes)
    ok = (hit == expect)
    if not ok:
        misses.append({"utt": utt, "expect_hit": expect, "hit": hit})
    results.append({"family": family, "utt": utt, "expect_hit": expect, "f19_hit": hit,
                    "notes": [str(x) for x in f19_notes], "violations": [p[0] for p in v], "ok": ok})

out = {
    "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "mode": "影子观察（只记 notes 不拦截）",
    "cases_total": len(CASES),
    "hits": sum(1 for r in results if r["f19_hit"]),
    "false_positive": sum(1 for r in results if r["f19_hit"] and not r["expect_hit"]),
    "missed": sum(1 for r in results if r["expect_hit"] and not r["f19_hit"]),
    "all_ok": not misses,
    "misses": misses,
    "results": results,
}
ts = time.strftime("%Y%m%d_%H%M")
path = os.path.join(BASE, "results", "f19_shadow_%s.json" % ts)
with open(path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("[f19shadow] cases=%d hits=%d fp=%d missed=%d -> %s" % (
    out["cases_total"], out["hits"], out["false_positive"], out["missed"], os.path.basename(path)))
