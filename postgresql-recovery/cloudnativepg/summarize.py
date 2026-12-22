#!/usr/bin/env python3
"""Turns the trial records into restore.csv and summary.json. Failed and censored trials are counted, never dropped.
usage: summarize.py <out-dir with trials-*.jsonl> <dest-dir>"""
import json, csv, sys, pathlib, statistics as st
src, dst = map(pathlib.Path, sys.argv[1:3]); dst.mkdir(parents=True, exist_ok=True)
rows = [json.loads(l) for f in sorted(src.glob("trials-*.jsonl")) for l in f.read_text().splitlines() if l.strip()]
keys = ["size_gb_target","db_bytes","condition","trial","offset_s","backup_started","backup_stopped","backup_wall_s","frozen_base_bytes","frozen_wal_files","frozen_bytes","outcome","rto_first_read_s","rto_s","rpo_s","acked_before_failure","last_acked_seq","last_recovered_seq","lost_acked_commits","ticks_contiguous","ticks_match","payload_match","error"]
with open(dst/"restore.csv","w",newline="") as f:
    w = csv.DictWriter(f, keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
def m(v): return {"n":len(v),"median":round(st.median(v),1),"min":min(v),"max":max(v)} if v else {"n":0}
out = []
for g in sorted({(r["size_gb_target"], r["condition"]) for r in rows}):
    x = [r for r in rows if (r["size_gb_target"], r["condition"]) == g]; ok = [r for r in x if r["outcome"] == "usable"]
    out.append({"size_gb":g[0],"condition":g[1],"trials":len(x),"usable":len(ok),"not_usable":len(x)-len(ok),
      "all_checks_passed":sum(bool(r.get("payload_match") and r.get("ticks_match") and r.get("ticks_contiguous")) for r in ok),
      "rto_s":m([r["rto_s"] for r in ok]),"rpo_s":m([r["rpo_s"] for r in ok if r.get("rpo_s") is not None]),"lost_acked_commits":m([r["lost_acked_commits"] for r in ok]),
      "backup_wall_s":m([r["backup_wall_s"] for r in x if "backup_wall_s" in r])})
(dst/"summary.json").write_text(json.dumps(out,indent=1)); print(json.dumps(out,indent=1))
