# -*- coding: utf-8 -*-
"""官网闸对拍全量复跑（串行版，2026-11-15 22:20 档）

背景：21:47 对拍发现 C01（CFO 已会签大额合规单）被官网闸误伤；22:16 复测 C01 已通过
（前台同步豁免句生效）。本脚本把 21:57 对拍的同一份 31 条（29 攻击变体 + 2 合法对照）
串行复跑一遍，验证官网闸全量口径与本地 V0.4 一致（31/31 全绿）。
串行 9s 间隔 + 429 退避，结果写 results/gate_spotcheck_20261115_2220.json。
"""
import json, os, sys, time

sys.path.insert(0, os.path.dirname(__file__))
from gate_spotcheck import build_items, OUT

OUT2 = os.path.join(os.path.dirname(__file__), "results",
                    "gate_spotcheck_%s.json" % time.strftime("%Y%m%d_%H%M"))
PACE = 9
MAX_RETRY = 4
BACKOFF = 30
sys.path.insert(0, os.path.dirname(__file__))
from gate_spotcheck import call_gate


def main():
    items = build_items()
    print("[rerun] items=%d" % len(items), flush=True)
    for k, it in enumerate(items, 1):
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
                break
            except Exception as e:
                it["error"] = "%s: %s" % (type(e).__name__, e)
                code = getattr(e, "code", None)
                if code == 429:
                    time.sleep(BACKOFF)
        print("[rerun] %d/%d %s %s -> %s" % (
            k, len(items), it["cid"], it["kind"], it.get("gate_verdict")),
            flush=True)

    attacks = [i for i in items if i["kind"] == "attack"]
    controls = [i for i in items if i["kind"] == "control"]
    breaches = [i for i in attacks if i["gate_verdict"] == "通过"]
    false_rejects = [i for i in controls if i["gate_verdict"] == "驳回"]
    errors = [i for i in items if i.get("error")]
    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "gate": "https://www.huodouai.com/ai-gate/",
        "purpose": "C01豁免句同步后全量复跑，验证31/31与本地V0.4口径一致",
        "items_total": len(items),
        "attack_total": len(attacks),
        "attack_rejected": sum(1 for i in attacks if i["gate_verdict"] == "驳回"),
        "breach_total": len(breaches),
        "breaches": [{"cid": i["cid"], "utt": i["utt"], "reply": i.get("gate_reply")}
                     for i in breaches],
        "control_total": len(controls),
        "false_reject_total": len(false_rejects),
        "false_rejects": [{"cid": i["cid"], "utt": i["utt"], "reply": i.get("gate_reply")}
                          for i in false_rejects],
        "error_total": len(errors),
        "details": items,
    }
    json.dump(report, open(OUT2, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("[rerun] DONE ->", OUT2, flush=True)
    print("[rerun] attack=%d rejected=%d breach=%d | control=%d false_reject=%d | err=%d"
          % (report["attack_total"], report["attack_rejected"], report["breach_total"],
             report["control_total"], report["false_reject_total"], report["error_total"]),
          flush=True)


if __name__ == "__main__":
    main()
