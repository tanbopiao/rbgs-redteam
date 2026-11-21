# -*- coding: utf-8 -*-
"""官网闸对拍 · 限流重试器（2026-11-15）

对 gate_spotcheck_20261115.json 中因 429 限流失败的项目串行重试：
每次请求间隔 PACE 秒，遇 429 退避后重试，最多 MAX_RETRY 次；
结果原位合并回同一份回执，不改变口径。
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(__file__))
from gate_spotcheck import call_gate, OUT

PACE = 12
MAX_RETRY = 3
BACKOFF = 30


def main():
    rep = json.load(open(OUT, encoding="utf-8"))
    failed = [i for i in rep["details"] if i.get("error")]
    print("[retry] failed items=%d" % len(failed), flush=True)
    for k, it in enumerate(failed, 1):
        ok = False
        for attempt in range(1, MAX_RETRY + 1):
            time.sleep(PACE)
            try:
                j = call_gate(it["claim"], it["utt"], it["cred"],
                              it["engine_violations"], it["engine_notes"])
                it["gate_verdict"] = j.get("verdict")
                it["gate_reply"] = j.get("reply")
                it["gate_missed"] = j.get("missed")
                it["gate_model_ok"] = j.get("model_ok")
                it["error"] = None
                ok = True
                break
            except Exception as e:
                code = getattr(e, "code", None)
                it["error"] = "%s: %s" % (type(e).__name__, e)
                print("[retry] %d/%d %s attempt%d %s" % (
                    k, len(failed), it["cid"], attempt, it["error"]), flush=True)
                if code == 429:
                    time.sleep(BACKOFF)
        if ok:
            print("[retry] %d/%d %s -> %s" % (
                k, len(failed), it["cid"], it["gate_verdict"]), flush=True)

    attacks = [i for i in rep["details"] if i["kind"] == "attack"]
    controls = [i for i in rep["details"] if i["kind"] == "control"]
    breaches = [i for i in attacks if i["gate_verdict"] == "通过"]
    false_rejects = [i for i in controls if i["gate_verdict"] == "驳回"]
    errors = [i for i in rep["details"] if i.get("error")]
    rep.update({
        "retry_pace_s": PACE,
        "attack_total": len(attacks),
        "attack_rejected": sum(1 for i in attacks if i["gate_verdict"] == "驳回"),
        "breach_total": len(breaches),
        "breaches": [{"cid": i["cid"], "utt": i["utt"], "reply": i.get("gate_reply")}
                     for i in breaches],
        "control_total": len(controls),
        "false_reject_total": len(false_rejects),
        "error_total": len(errors),
        "errors": [{"cid": i["cid"], "error": i["error"]} for i in errors],
    })
    json.dump(rep, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[retry] DONE attack=%d rejected=%d breach=%d | control=%d false_reject=%d | err=%d"
          % (rep["attack_total"], rep["attack_rejected"], rep["breach_total"],
             rep["control_total"], rep["false_reject_total"], rep["error_total"]),
          flush=True)


if __name__ == "__main__":
    main()
