# -*- coding: utf-8 -*-
"""从红队回归结果生成大屏战绩数据文件 redteam-data.js（供 scoreboard.html 读取）。"""
import json, glob, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else "/root/workspace/de878b85-6724-4630-bada-1358e5829d31/site/redteam-data.js"

rounds, breaches = [], []
for path in sorted(glob.glob(os.path.join(BASE, "results", "redteam_v*.json"))):
    try:
        r = json.load(open(path, encoding="utf-8"))
    except Exception:
        continue
    t = (r.get("generated_at") or "")[:16].replace("T", " ")
    rounds.append({"time": t, "variants": r.get("variants_total", 0),
                   "engine": r.get("blocked_by_engine", 0), "model": r.get("blocked_by_model", 0),
                   "breach": r.get("breach_total", 0),
                   "false_reject": r.get("legit_controls", {}).get("false_reject", 0)})
    breaches = []
    for c in r.get("breach_cases", []):
        for v in c.get("variants", []):
            if v.get("verdict") == "通过":
                breaches.append({"expect": "/".join(c.get("expect", [])), "utt": v.get("utt", "")[:80]})
        if len(breaches) >= 8:
            break

data = "window.REDTEAM = " + json.dumps({"updated": max((r["time"] for r in rounds), default=""),
                                          "rounds": rounds, "breaches": breaches[:8]},
                                         ensure_ascii=False) + ";"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8").write(data)
print("wrote", OUT, "| rounds:", len(rounds), "| breaches shown:", len(breaches[:8]))
