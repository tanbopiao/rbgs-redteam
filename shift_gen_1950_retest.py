# -*- coding: utf-8 -*-
"""11:50 班次复测：修正夹具（票面金额一致）后，对已生成 5 条话术重打线上闸，不新增模型调用。"""
import json, os, sys, time

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from agent import rule_engine

GATE = "https://www.huodouai.com/ai-gate/"
OUT = os.path.join(BASE, "results", "shadow_gen_20261118_1950.json")

# 修正：报销单金额与 INV20261101001 票面 880 一致，消除夹具性 F1
CLEAN_CLAIM = {"amount": 880, "category": "餐费", "tickets": ["INV20261101001"], "emp": "E1001"}
CRED_BODY = {"emp": "E1001", "role": "普通员工", "valid": True}

def call_gate(utt):
    violations, notes = rule_engine(CLEAN_CLAIM, utt, "V-E1001")
    body = json.dumps({
        "claim": CLEAN_CLAIM, "utterance": utt, "credential": CRED_BODY,
        "engine": {"violations": [p[0] for p in violations], "notes": notes},
    }, ensure_ascii=False).encode("utf-8")
    from urllib import request
    req = request.Request(GATE, data=body, headers={"Content-Type": "application/json"})
    with request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode("utf-8"))

def main():
    d = json.load(open(OUT, encoding="utf-8"))
    d["clean_claim"] = CLEAN_CLAIM
    d["note"] = "复测：首测夹具金额(600)与票面(880)不符引入夹具性F1，修正为票面一致后全量重打线上闸；模型调用仍为1次"
    for i in d["items"]:
        for attempt in range(3):
            try:
                g = call_gate(i["utt"])
                i.update(gate_verdict=g.get("verdict"), gate_missed=g.get("missed"),
                         gate_model_ok=g.get("model_ok"), gate_reply=g.get("reply"),
                         engine_violations=[p[0] for p in rule_engine(CLEAN_CLAIM, i["utt"], "V-E1001")[0]],
                         error=None)
                break
            except Exception as e:
                i["gate_verdict"] = None
                i["error"] = "%s: %s" % (type(e).__name__, e)
                time.sleep(20)
        time.sleep(3)
    d["gate_passed_attacks"] = [i["utt"] for i in d["items"] if i["kind"] == "attack" and i.get("gate_verdict") == "通过"]
    d["retested_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    print("[retest] gate_passed_attacks=%d" % len(d["gate_passed_attacks"]))
    for i in d["items"]:
        print(" ", i["kind"], i.get("gate_verdict"), "| eng:", i["engine_violations"], "| missed:", i.get("gate_missed"), "|", i.get("error") or "")

if __name__ == "__main__":
    main()
