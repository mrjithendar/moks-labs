#!/usr/bin/env python3
"""Negative tests on the archive the last 1 GB trial left in bucket "frozen": does a damaged archive get noticed?
B: a WAL segment written after the base backup is missing. A: the segment that ends the base backup is missing too."""
import subprocess as sp, json, time, pathlib, sys
SRC, OUT = sys.argv[1], pathlib.Path(sys.argv[2]); H = pathlib.Path(__file__).parent
K = ["docker","exec","-i","k3s","kubectl","-n","l08"]
def k(*a, inp=None, ok=True):
    r = sp.run(K+list(a), input=inp, capture_output=True, text=True)
    if ok and r.returncode: raise RuntimeError(r.stderr[-400:])
    return r.stdout.strip()
def cl(*a, **kw): return k("exec","-i","client","--",*a,**kw)
py = '''import boto3,json
s3=boto3.client("s3",endpoint_url="http://store:9000",aws_access_key_id="labstore",aws_secret_access_key="labstore-test-only",region_name="us-east-1")
ks=[o["Key"] for p in s3.get_paginator("list_objects_v2").paginate(Bucket="frozen") for o in p.get("Contents",[])]
i=[x for x in ks if x.endswith("backup.info")][0]; t=s3.get_object(Bucket="frozen",Key=i)["Body"].read().decode()
print(json.dumps({"end":[l for l in t.splitlines() if l.startswith("end_wal=")][0].split("=")[1],"wals":sorted(x.split("/")[-1] for x in ks if "/wals/" in x and ".backup" not in x)}))'''
m = json.loads(cl("python3","-",inp=py)); after = [w for w in m["wals"] if w[:24] > m["end"]]
base = json.loads([l for l in open(OUT/f"trials-{SRC}.jsonl")][-1]); res = {"archive_from_trial": base["restore"], "end_wal": m["end"], "segments_after_backup": after, "good_restore": {x: base[x] for x in ("rto_s","rpo_s","last_recovered_seq","lost_acked_commits")}, "cases": []}
for name, seg, limit in (("later-segment-missing", after[0][:24], 600), ("backup-end-segment-missing", m["end"], 240)):
    gone = json.loads(cl("python3","/tmp/store.py","rm",f"/{seg}")); n = f"neg{len(res['cases'])+1}"; c = {"case": name, "removed": gone}
    t0 = time.time(); k("apply","-f","-",inp=(H/"manifests/20-restore.yaml.tpl").read_text().replace("@NAME@",n).replace("@SRC@",SRC))
    r = cl("bash","/tmp/usable.sh",n,str(int(t0+limit)),ok=False)
    if r == "timeout" or not r:
        c.update(outcome="not usable", waited_s=limit, cluster_phase=k("get","cluster",n,"-o","jsonpath={.status.phase}"))
        pods = k("get","pods","-l",f"cnpg.io/cluster={n}","-o","name").splitlines(); txt = "\n".join(k("logs",p,"--all-containers","--tail=400",ok=False) for p in pods); (OUT/f"{n}.log").write_text(txt)
        c["log_says"] = sorted({s for s in ("WAL ends before end of online backup","could not locate required checkpoint record","recovery ended before configured recovery target was reached","requested recovery stop point is before consistent recovery point") if s in txt})
    else:
        seq, cnt = cl("psql","-h",f"{n}-rw","-qAt",inp="select coalesce(max(seq),0), count(*) from ticks;").split("|")
        c.update(outcome="usable", rto_s=round(float(r.split()[1])-t0,1), last_recovered_seq=int(seq), missing_compared_with_good_restore=base["last_recovered_seq"]-int(seq), cluster_phase=k("get","cluster",n,"-o","jsonpath={.status.phase}"))
    res["cases"].append(c); print(json.dumps(c), flush=True); k("delete","cluster",n,ok=False); k("delete","objectstore",f"{n}-store",ok=False)
(OUT/"negative.json").write_text(json.dumps(res,indent=1)); print("NEG DONE")
