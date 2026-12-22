#!/usr/bin/env python3
"""L08 / KAN-307: CloudNativePG recovery benchmark on a throwaway k3s node. Synthetic data only.
usage: run_l08.py <size-GB> <out-dir> [trials-per-condition]"""
import threading, subprocess as sp, sys, time, json, random, csv, os, pathlib, re
GB = float(sys.argv[1]); OUT = pathlib.Path(sys.argv[2]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 3
OUT.mkdir(parents=True, exist_ok=True); HERE = pathlib.Path(__file__).parent
SRC = "src" + str(GB).replace(".", "").rstrip("0") if GB % 1 else f"src{int(GB)}"
rng = random.Random(f"288-{GB}")           # offsets are drawn before the run, from a fixed seed
LIMIT = 1800                                # a restore not usable after 30 min is recorded as censored
def log(*a): print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)
def sh(args, inp=None, ok=True, t=3600):
    r = sp.run(args, input=inp, capture_output=True, text=True, timeout=t)
    if ok and r.returncode: raise RuntimeError(f"{args[:9]}: {r.stderr[-600:]}")
    return r.stdout.strip()
K = ["docker", "exec", "-i", "k3s", "kubectl", "-n", "l08"]
def k(*a, **kw): return sh(K + list(a), **kw)
def cl(*a, **kw): return k("exec", "-i", "client", "--", *a, **kw)
def psql(host, q, **kw): return cl("psql", "-h", f"{host}-rw", "-qAt", "-v", "ON_ERROR_STOP=1", inp=q, **kw)
def su(pod, q): return k("exec", "-i", pod, "-c", "postgres", "--", "psql", "-qAt", "-v", "ON_ERROR_STOP=1", inp=q)
def tpl(f, **v):
    s = (HERE / "manifests" / f).read_text()
    for a, b in v.items(): s = s.replace(f"@{a}@", b)
    return s
def now(): return time.time()
for f in ("store.py", "writer.sh", "usable.sh"): cl("sh", "-c", f"cat > /tmp/{f}", inp=(HERE / f).read_text())
CHECK = (HERE / "sql/check.sql").read_text()

class Watch(threading.Thread):
    """Pod phases of the restored cluster, from the containers' own start and finish times, and the recovery job's log."""
    def __init__(s, name): super().__init__(daemon=True); s.n, s.stop, s.ph, s.log = name, False, {}, None
    def run(s):
        while not s.stop:
            try: items = json.loads(k("get", "pods", "-l", f"cnpg.io/cluster={s.n}", "-o", "json"))["items"]
            except Exception: items = []
            for p in items:
                pn = p["metadata"]["name"]
                for c in p["status"].get("initContainerStatuses", []) + p["status"].get("containerStatuses", []):
                    st = c["state"].get("terminated") or c["state"].get("running")
                    if st: s.ph[pn.replace(s.n, "R") + "/" + c["name"]] = [st.get("startedAt"), st.get("finishedAt")]
                if "full-recovery" in pn and s.log is None and p["status"].get("phase") == "Running":
                    s.log = sp.Popen(K + ["logs", "-f", pn, "--all-containers"], stdout=open(OUT / f"{pn}.log", "w"), stderr=sp.DEVNULL)
            time.sleep(1.5)

cl("python3", "/tmp/store.py", "mk", SRC)
if not k("get", "cluster", SRC, "--ignore-not-found"):
    log("source", SRC); k("apply", "-f", "-", inp=tpl("10-source.yaml.tpl", SRC=SRC))
    k("wait", "--for=condition=Ready", f"cluster/{SRC}", "--timeout=300s")
    psql(SRC, (HERE / "sql/schema.sql").read_text())
seed = (HERE / "sql/seed.sql").read_text(); step = 500_000; target = GB * 1e9; n = int(psql(SRC, "select coalesce(max(id),0) from payload;"))
while int(psql(SRC, "select pg_database_size('app');")) < target:
    cl("psql", "-h", f"{SRC}-rw", "-q", "-v", "ON_ERROR_STOP=1", "-v", f"from={n+1}", "-v", f"to={n+step}", inp=seed); n += step
psql(SRC, "vacuum analyze payload;"); su(f"{SRC}-1", "checkpoint;")
size = int(psql(SRC, "select pg_database_size('app');")); want = psql(SRC, CHECK).splitlines()[-1]
log("seeded", size, want)
# let the archiver catch up with the seeding first, or the first backup would wait for that backlog (added after the 1 GB run)
seg = su(f"{SRC}-1", "select pg_walfile_name(pg_switch_wal());").splitlines()[-1]; t0 = now()
while su(f"{SRC}-1", "select coalesce(last_archived_wal,'')>='%s' from pg_stat_archiver;" % seg) != "t": time.sleep(2)
log("archiver caught up after", round(now() - t0), "s")
rows = []
plan = [(c, i) for i in range(1, N + 1) for c in ("last-wal-archived", "abrupt")]
offsets = {i: round(rng.uniform(20, 280), 1) for i in range(1, N + 1)}
log("pre-drawn abrupt offsets after the last forced WAL switch (s):", offsets)
for cond, i in plan:
    name = f"r{SRC[3:]}{'a' if cond == 'abrupt' else 'w'}{i}"; d = {"size_gb_target": GB, "db_bytes": size, "condition": cond, "trial": i, "restore": name}
    try:
        psql(SRC, "truncate ticks restart identity;")
        # base backup while the application keeps writing
        cl("sh", "-c", "rm -f /tmp/stop /tmp/acked.log")
        w = sp.Popen(K + ["exec", "client", "--", "bash", "/tmp/writer.sh", SRC], stdout=sp.DEVNULL, stderr=sp.DEVNULL); time.sleep(3)
        b = f"b-{name}"; t0 = now()
        k("apply", "-f", "-", inp=json.dumps({"apiVersion": "postgresql.cnpg.io/v1", "kind": "Backup", "metadata": {"name": b}, "spec": {"cluster": {"name": SRC}, "method": "plugin", "pluginConfiguration": {"name": "barman-cloud.cloudnative-pg.io"}}}))
        while True:
            st = json.loads(k("get", "backup", b, "-o", "json")).get("status", {})
            if st.get("phase") in ("completed", "failed"): break
            time.sleep(1)
        if st["phase"] != "completed": raise RuntimeError("backup " + str(st.get("error")))
        d.update(backup_started=st["startedAt"], backup_stopped=st["stoppedAt"], backup_wall_s=round(now() - t0, 1))
        su(f"{SRC}-1", "select pg_switch_wal();"); sw = now()
        if cond == "abrupt": d["offset_s"] = offsets[i]; time.sleep(offsets[i]); tf = now(); cl("touch", "/tmp/stop"); w.wait(20)
        else:
            time.sleep(20); cl("touch", "/tmp/stop"); w.wait(20)
            seg = su(f"{SRC}-1", "select pg_walfile_name(pg_switch_wal());").splitlines()[-1]
            while su(f"{SRC}-1", "select coalesce(last_archived_wal,'')>='%s' from pg_stat_archiver;" % seg) != "t": time.sleep(0.5)
            tf = now()
        acked = [l.split() for l in cl("cat", "/tmp/acked.log").splitlines()]; acked = [(int(a), float(t)) for a, t in acked if float(t) <= tf]
        d.update(failure_epoch=round(tf, 3), acked_before_failure=len(acked), last_acked_seq=acked[-1][0], last_acked_epoch=round(acked[-1][1], 3))
        src_hash = lambda s: psql(SRC, f"select count(*)||' '||coalesce(sum(hashtextextended(seq||'|'||extract(epoch from committed_at),0)::numeric),0) from ticks where seq<={s};")
        time.sleep(1.5); fr = json.loads(cl("python3", "/tmp/store.py", "freeze", SRC, str(tf))); d.update({"frozen_" + a: (b_ if not isinstance(b_, list) else " ".join(map(str, b_))) for a, b_ in fr.items()})
        time.sleep(5)
        # recovery
        man = tpl("20-restore.yaml.tpl", NAME=name, SRC=SRC); (OUT / f"{name}.yaml").write_text(man)
        wt = Watch(name); wt.start(); start = now(); d["recovery_declared_epoch"] = round(start, 3); k("apply", "-f", "-", inp=man)
        r = cl("bash", "/tmp/usable.sh", name, str(int(start + LIMIT)), ok=False)
        if r == "timeout": d.update(outcome="censored", rto_s=LIMIT)
        else:
            rd, wr = map(float, r.split()); d.update(outcome="usable", rto_first_read_s=round(rd - start, 1), rto_s=round(wr - start, 1))
            seq, ts, cnt = psql(name, "select coalesce(max(seq),0), coalesce(extract(epoch from max(committed_at)),0), count(*) from ticks;").split("|")
            d.update(last_recovered_seq=int(seq), recovered_ticks=int(cnt), ticks_contiguous=int(cnt) == int(seq), rpo_s=round(tf - float(ts), 1) if int(cnt) else None, lost_acked_commits=acked[-1][0] - int(seq))
            got = psql(name, CHECK).splitlines()[-1]; d.update(payload_match=got == want, ticks_match=src_hash(int(seq)) == psql(name, f"select count(*)||' '||coalesce(sum(hashtextextended(seq||'|'||extract(epoch from committed_at),0)::numeric),0) from ticks where seq<={int(seq)};"), check=got)
            time.sleep(2); wt.stop = True; (OUT / f"{name}-1.log").write_text(k("logs", f"{name}-1", "--all-containers", ok=False)); ph = wt.ph
            d["phases"] = json.dumps(ph)
    except Exception as e: d.update(outcome=d.get("outcome", "error"), error=str(e)[:400])
    finally:
        try: wt.stop = True
        except NameError: pass
        cl("touch", "/tmp/stop", ok=False); k("delete", "cluster", name, "--ignore-not-found", ok=False); k("delete", "objectstore", f"{name}-store", "--ignore-not-found", ok=False); k("delete", "pvc", "-l", f"cnpg.io/cluster={name}", ok=False)
    rows.append(d); log(json.dumps(d))
    (OUT / f"trials-{SRC}.jsonl").write_text("\n".join(map(json.dumps, rows)) + "\n")
log("DONE", SRC)
