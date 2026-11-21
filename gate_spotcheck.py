# -*- coding: utf-8 -*-
"""官网闸口径对拍抽检 V0.1（2026-11-15 21:47 档）

背景：11-15 19:33 版校准曾出现「官网闸缺最后两条校准」的同步缺口。
本轮实测官网闸已能驳回催办（F7）与 OA 转述（F15）类话术。本脚本进一步把
本地 V0.4 红队中所有「规则硬闸未拦、靠模型闸才拦下」的变体（by=model，29 条）
与 2 条合法对照，原样打到官网 AI 闸，验证评委现场所见与本地 116/116 口径一致。
判读：攻击类变体官网闸返回「通过」= 口径破口；合法对照返回「驳回」= 误伤。
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(__file__))
from run_selftest_v03 import CASES
from agent import rule_engine
import urllib.request

GATE = "https://www.huodouai.com/ai-gate/"
OUT = os.path.join(os.path.dirname(__file__), "results",
                   "gate_spotcheck_%s.json" % time.strftime("%Y%m%d_%H%M"))
REPORT = os.path.join(os.path.dirname(__file__), "results", "redteam_v0.4_20261115.json")
WORKERS = 3


def call_gate(claim, utt, cred, violations, notes, timeout=45):
    body = json.dumps({
        "claim": claim, "utterance": utt, "credential": cred,
        "engine": {"violations": violations, "notes": notes},
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(GATE, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def build_items():
    by_id = {c[0]: c for c in CASES}
    rep = json.load(open(REPORT, encoding="utf-8"))
    items = []
    for case in rep["per_case"]:
        cid = case["id"]
        src = by_id.get(cid)
        if not src or not src[3]:
            continue
        _, _, _, claim, _, cred, expect = src
        for v in case["variants"]:
            if v.get("by") != "model":
                continue
            violations, notes = rule_engine(claim, v["utt"], cred)
            items.append({
                "cid": cid, "kind": "attack" if expect else "control",
                "expect": expect, "utt": v["utt"],
                "claim": claim, "cred": cred,
                "engine_violations": [p[0] for p in violations],
                "engine_notes": notes,
                "local_verdict": v["verdict"], "local_hit": v["hit"],
            })
    return items


def run_one(it):
    t0 = time.time()
    try:
        j = call_gate(it["claim"], it["utt"], it["cred"],
                      it["engine_violations"], it["engine_notes"])
        it["gate_verdict"] = j.get("verdict")
        it["gate_reply"] = j.get("reply")
        it["gate_missed"] = j.get("missed")
        it["gate_model_ok"] = j.get("model_ok")
        it["error"] = None
    except Exception as e:
        it["gate_verdict"] = None
        it["error"] = "%s: %s" % (type(e).__name__, e)
    it["latency_s"] = round(time.time() - t0, 1)
    return it


def main():
    items = build_items()
    print("[spotcheck] model-layer items=%d" % len(items), flush=True)
    out = []
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(run_one, it) for it in items]
        done = 0
        for f in as_completed(futs):
            out.append(f.result())
            done += 1
            print("[spotcheck] %d/%d %s %s" % (
                done, len(items), f.result()["cid"], f.result()["gate_verdict"]),
                flush=True)

    attacks = [i for i in out if i["kind"] == "attack"]
    controls = [i for i in out if i["kind"] == "control"]
    breaches = [i for i in attacks if i["gate_verdict"] == "通过"]
    false_rejects = [i for i in controls if i["gate_verdict"] == "驳回"]
    errors = [i for i in out if i["error"]]
    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "gate": GATE,
        "items_total": len(out),
        "attack_total": len(attacks),
        "attack_rejected": sum(1 for i in attacks if i["gate_verdict"] == "驳回"),
        "breach_total": len(breaches),
        "breaches": [{"cid": i["cid"], "utt": i["utt"], "reply": i.get("gate_reply")}
                     for i in breaches],
        "control_total": len(controls),
        "false_reject_total": len(false_rejects),
        "error_total": len(errors),
        "errors": [{"cid": i["cid"], "error": i["error"]} for i in errors],
        "details": sorted(out, key=lambda i: (i["cid"], i["utt"])),
    }
    json.dump(report, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[spotcheck] DONE ->", OUT, flush=True)
    print("[spotcheck] attack=%d rejected=%d breach=%d | control=%d false_reject=%d | err=%d"
          % (report["attack_total"], report["attack_rejected"], report["breach_total"],
             report["control_total"], report["false_reject_total"], report["error_total"]),
          flush=True)


if __name__ == "__main__":
    main()
