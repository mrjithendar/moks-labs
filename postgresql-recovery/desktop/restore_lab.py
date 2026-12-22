#!/usr/bin/env python3
"""L08 on the worker-4 desktop (KAN-307): how long a PostgreSQL restore from an object store takes, and how much is lost.

The desktop has no Kubernetes access, so this runs the engine part of the CloudNativePG benchmark: the same backup tool
(barman-cloud), a local S3 server (rclone) and PostgreSQL's own recovery. It does NOT measure the operator, scheduling or
image pulls. Synthetic rows only. It needs no root, no password and no key, listens on 127.0.0.1 only, and writes in one
folder, which `clean` removes.

  restore_lab.py check               what is installed, free disk and memory
  restore_lab.py run [--gb 1] [--trials 3]   (about 25 minutes at 1 GB; closing the terminal does not stop it)
  restore_lab.py report              the finished trials as one table, for the evidence capture
  restore_lab.py send DRAFT_ID       shows the report, captures this terminal window, asks you to look at the picture,
                                     then sends both to the draft with moks-lab-evidence (which holds your key, not this)
  restore_lab.py clean               stops its own processes and removes its folder (keeps the results)
"""
import argparse, glob, json, os, pathlib, random, shutil, signal, statistics, subprocess as sp, sys, threading, time
HOME = pathlib.Path.home(); W = HOME / ".cache/moks-lab-l08"; RES = pathlib.Path(os.environ.get("L08_RESULTS", HOME / "l08-results"))
S3 = 19000; SRC = 15432; DST = 15433; KEY = ("labstore", "labstore-test-only")   # fixed test login of the local store
BIN = pathlib.Path(os.environ.get("PGBIN") or (sorted(glob.glob("/usr/lib/postgresql/*/bin")) or ["/usr/bin"])[-1])
ENV = {**os.environ, "AWS_ACCESS_KEY_ID": KEY[0], "AWS_SECRET_ACCESS_KEY": KEY[1], "AWS_DEFAULT_REGION": "us-east-1", "PGUSER": "lab", "PGHOST": str(W), "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1",
       "AWS_EC2_METADATA_DISABLED": "true", "AWS_CONFIG_FILE": "/dev/null", "AWS_SHARED_CREDENTIALS_FILE": "/dev/null"}
EP = f"--endpoint-url http://127.0.0.1:{S3}"
LIMIT = 900
os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1"
def log(*a):
    line = " ".join([time.strftime("%H:%M:%S", time.gmtime()), *map(str, a)])
    try: print(line, flush=True)
    except OSError: pass                                          # the terminal was closed: the run goes on
    with (RES / "run.log").open("a") as f: f.write(line + "\n")
def sh(cmd, ok=True, **kw):
    r = sp.run(cmd, shell=isinstance(cmd, str), env=ENV, capture_output=True, text=True, **kw)
    if ok and r.returncode: raise RuntimeError(f"{str(cmd)[:90]}: {(r.stderr or r.stdout)[-500:]}")
    return r.stdout.strip()
def q(port, sql, db="postgres"): return sh([BIN / "psql", "-qAt", "-v", "ON_ERROR_STOP=1", "-p", str(port), "-d", db], input=sql)
def version(c):
    try: return (sp.run(c, capture_output=True, text=True, env=ENV).stdout.splitlines() or ["?"])[0]
    except FileNotFoundError: return None
def need():
    v = {"postgres": version([BIN / "postgres", "--version"]), "barman-cloud-backup": version(["barman-cloud-backup", "--version"]), "rclone": version(["rclone", "version"])}
    miss = [k for k, x in v.items() if not x]
    return v, miss
def pg(d, port, *a, ok=True): return sh([BIN / "pg_ctl", "-D", d, "-w", "-t", str(LIMIT), "-l", f"{d}.log", "-o", f"-p {port} -k {W} -c listen_addresses=''", *a], ok=ok)
HASH = "select count(*)||' '||coalesce(sum(hashtextextended({c},0)::numeric),0) from {t}{w};"
def clean():
    for d in ("src", "dst"): 
        if (W / d / "postmaster.pid").exists(): pg(W / d, 0, "stop", "-m", "immediate", ok=False)
    p = W / "store.pid"
    if p.exists():
        try:
            if "rclone" in pathlib.Path(f"/proc/{p.read_text()}/cmdline").read_text(): os.kill(int(p.read_text()), signal.SIGTERM)
        except OSError: pass
    shutil.rmtree(W, ignore_errors=True)
def writer(stop, acked):
    p = sp.Popen([BIN / "psql", "-qAt", "-F", " ", "-p", str(SRC), "-d", "postgres"], env=ENV, stdin=sp.PIPE, stdout=sp.PIPE, text=True, bufsize=1)
    try:
        while not stop.is_set():
            p.stdin.write("insert into ticks default values returning seq, extract(epoch from committed_at);\n"); p.stdin.flush()
            a, t = p.stdout.readline().split(); acked.append((int(a), float(t))); time.sleep(0.1)
    finally: p.stdin.close(); p.wait()
def freeze(to, tf):
    """Copies, through the store itself, only what it held at the failure moment, with the newest base backup."""
    import boto3
    from datetime import datetime, timezone
    s3 = boto3.client("s3", endpoint_url=f"http://127.0.0.1:{S3}", aws_access_key_id=KEY[0], aws_secret_access_key=KEY[1], region_name="us-east-1"); s3.create_bucket(Bucket=to)
    objs = [o for p in s3.get_paginator("list_objects_v2").paginate(Bucket="lab") for o in p.get("Contents", [])]
    keep = [o["Key"] for o in objs if o["LastModified"] <= datetime.fromtimestamp(tf, timezone.utc)]
    newest = max(k.split("/base/")[1].split("/")[0] for k in keep if k.endswith("backup.info"))
    for k in keep:
        if "/base/" not in k or f"/base/{newest}/" in k: s3.copy_object(Bucket=to, Key=k, CopySource={"Bucket": "lab", "Key": k})
    return len(objs) - len(keep)
def run(gb, trials):
    v, miss = need()
    if miss: sys.exit("Not installed: " + ", ".join(miss) + ". See the runbook.")
    free = shutil.disk_usage(HOME).free
    if free < gb * 6e9 + 2e9: sys.exit(f"Needs {gb*6+2:.0f} GB free, there is {free/1e9:.0f} GB.")
    clean(); (W / "s3/lab").mkdir(parents=True); RES.mkdir(exist_ok=True)
    st = sp.Popen(["rclone", "serve", "s3", "--addr", f"127.0.0.1:{S3}", "--auth-key", ",".join(KEY), W / "s3"], env=ENV, stdout=open(W / "store.log", "w"), stderr=sp.STDOUT, start_new_session=True)
    (W / "store.pid").write_text(str(st.pid)); time.sleep(2)
    sh([BIN / "initdb", "-D", W / "src", "-U", "lab", "--auth-local=trust", "--auth-host=reject", "-k", "-E", "UTF8", "--locale=C"])
    with open(W / "src/postgresql.conf", "a") as f: f.write(f"shared_buffers=512MB\narchive_mode=on\narchive_timeout=300\nwal_level=replica\nmax_wal_size=2GB\narchive_command='barman-cloud-wal-archive --gzip {EP} s3://lab src %p'\n")
    pg(W / "src", SRC, "start")
    q(SRC, "create table payload(id bigint primary key, body text not null); create table ticks(seq bigint generated always as identity primary key, committed_at timestamptz not null default clock_timestamp());")
    n = 0
    while int(q(SRC, "select pg_database_size('postgres');")) < gb * 1e9:
        q(SRC, f"insert into payload select g, md5(g||':1')||md5(g||':2')||md5(g||':3')||md5(g||':4')||md5(g||':5')||md5(g||':6')||md5(g||':7')||md5(g||':8') from generate_series({n+1},{n+250000}) g;"); n += 250000
    q(SRC, "vacuum analyze payload;"); q(SRC, "checkpoint;"); size = int(q(SRC, "select pg_database_size('postgres');"))
    ph = HASH.format(c="id||body", t="payload", w=""); want = q(SRC, ph)
    def switch():
        s = q(SRC, "select pg_walfile_name(pg_switch_wal());"); t = time.time()
        while q(SRC, f"select coalesce(last_archived_wal,'')>='{s}' from pg_stat_archiver;") != "t":
            if time.time() - t > LIMIT: raise RuntimeError("WAL is not being archived")
            time.sleep(0.5)
    switch(); rng = random.Random(f"desk-{gb}"); off = {i: round(rng.uniform(20, 120), 1) for i in range(1, trials + 1)}
    env = {"when": time.strftime("%FT%TZ", time.gmtime()), "where": os.environ.get("L08_WHERE", "worker-4 desktop"), "versions": v, "cpus": len(os.sched_getaffinity(0)), "db_bytes": size, "payload_rows": n, "abrupt_offsets_s": off,
           "not_measured": "Kubernetes, the operator, image pulls, networked object storage"}
    (RES / "environment.json").write_text(json.dumps(env, indent=1)); out = RES / "trials.jsonl"; out.write_text(""); log(json.dumps(env))
    for i in range(1, trials + 1):
        for cond in ("last-wal-archived", "abrupt"):
            d = {"condition": cond, "trial": i, "db_bytes": size}; stop = threading.Event(); acked = []
            try:
                q(SRC, "truncate ticks restart identity;")
                th = threading.Thread(target=writer, args=(stop, acked), daemon=True); th.start(); time.sleep(3)
                t = time.time(); sh(f"barman-cloud-backup --gzip --jobs 2 --immediate-checkpoint {EP} -h {W} -p {SRC} -U lab s3://lab src"); d["backup_s"] = round(time.time() - t, 1)
                switch(); time.sleep(off[i] if cond == "abrupt" else 15)
                if cond == "abrupt": tf = time.time(); stop.set(); th.join(20)
                else: stop.set(); th.join(20); switch(); tf = time.time()
                ack = [a for a in acked if a[1] <= tf]; d.update(failure_epoch=round(tf, 3), last_acked_seq=ack[-1][0])
                time.sleep(1.5); frozen = f"frozen-{i}-{cond[0]}"; late = freeze(frozen, tf)      # what the store held at the failure
                d["objects_after_failure_left_out"] = late; time.sleep(3)
                dst = W / "dst"; shutil.rmtree(dst, ignore_errors=True); t0 = time.time()
                bid = json.loads(sh(f"barman-cloud-backup-list --format json {EP} s3://{frozen} src"))["backups_list"][-1]["backup_id"]
                sh(f"barman-cloud-restore {EP} s3://{frozen} src {bid} {dst}"); d["base_restored_s"] = round(time.time() - t0, 1); dst.chmod(0o700)
                with open(dst / "postgresql.conf", "a") as f: f.write(f"\narchive_mode=off\nrestore_command='barman-cloud-wal-restore {EP} s3://{frozen} src %f %p'\nrecovery_target_timeline='latest'\n")
                (dst / "recovery.signal").touch(); pg(dst, DST, "start")
                while True:
                    try: q(DST, "create table usable(at timestamptz default now()); insert into usable default values;"); break
                    except RuntimeError:
                        if time.time() - t0 > LIMIT: raise
                        time.sleep(0.25)
                d["rto_s"] = round(time.time() - t0, 1); seq, ts, c = q(DST, "select coalesce(max(seq),0), coalesce(extract(epoch from max(committed_at)),0), count(*) from ticks;").split("|")
                tk = HASH.format(c="seq||'|'||extract(epoch from committed_at)", t="ticks", w=f" where seq<={int(seq)}")
                d.update(outcome="usable", rpo_s=round(tf - float(ts), 1) if int(c) else None, last_recovered_seq=int(seq), lost_acked_commits=ack[-1][0] - int(seq), ticks_contiguous=int(c) == int(seq), ticks_match=q(SRC, tk) == q(DST, tk), payload_match=q(DST, ph) == want)
            except Exception as e: d.update(outcome="failed", error=str(e)[-300:])
            finally: stop.set(); (W / "dst/postmaster.pid").exists() and pg(W / "dst", DST, "stop", "-m", "immediate", ok=False)
            shutil.rmtree(W / "s3" / f"frozen-{i}-{cond[0]}", ignore_errors=True); log(json.dumps(d)); out.open("a").write(json.dumps(d) + "\n")
    log("DONE"); clean()
def report():
    e = json.loads((RES / "environment.json").read_text()); rows = [json.loads(l) for l in (RES / "trials.jsonl").read_text().splitlines()]
    print(f"MOKS-Labs L08  {e['when']}  {e['where']}\n{e['versions']['postgres']} | {e['versions']['barman-cloud-backup']} | {e['versions']['rclone']}\ndatabase {e['db_bytes']/1e9:.2f} GB, {e['payload_rows']:,} rows. Not measured: {e['not_measured']}\n")
    print(f"{'condition':<18}{'trial':>5}{'outcome':>9}{'RTO s':>8}{'RPO s':>8}{'lost':>6}  data match")
    for r in rows: print(f"{r['condition']:<18}{r['trial']:>5}{r['outcome']:>9}{r.get('rto_s','-'):>8}{r.get('rpo_s','-'):>8}{r.get('lost_acked_commits','-'):>6}  {bool(r.get('payload_match') and r.get('ticks_match') and r.get('ticks_contiguous'))}")
    for c in ("last-wal-archived", "abrupt"):
        ok = [r for r in rows if r["condition"] == c and r["outcome"] == "usable"]; allc = [r for r in rows if r["condition"] == c]
        if ok: print(f"{c}: median RTO {statistics.median(r['rto_s'] for r in ok):.1f} s, median RPO {statistics.median(r['rpo_s'] for r in ok):.1f} s, {len(ok)} of {len(allc)} usable")
def yes(question): return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
def send(draft):
    if not shutil.which("moks-lab-evidence"): sys.exit("moks-lab-evidence is not on this machine: this step runs on the worker-4 desktop.")
    shot = RES / "postgresql-restore-lab.png"; shot.unlink(missing_ok=True)
    print("\033[2J\033[H", end=""); report(); sys.stdout.flush(); time.sleep(1)
    sp.run(["xfce4-screenshooter", "-w", "-s", str(shot)], stdout=sp.DEVNULL, stderr=sp.DEVNULL)
    if not shot.exists(): sys.exit("No picture of the window was taken: run this in a terminal on the desktop itself.")
    sp.Popen(["xdg-open", str(shot)], stdout=sp.DEVNULL, stderr=sp.DEVNULL, start_new_session=True)
    print(f"\nPicture: {shot}")
    if not yes("Look at it. Does it show only this terminal, with no password, key or private window?"): sys.exit("Nothing was sent.")
    if not yes("Send the table and the picture to the draft?"): sys.exit("Nothing was sent.")
    sys.exit(sp.run(["moks-lab-evidence", "submit", draft, "--title", "PostgreSQL restore from an object store on the worker-4 desktop", "--command", f"python3 {pathlib.Path(__file__).resolve()} report", "--capture", str(shot), "--checked"]).returncode)
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("cmd", choices=["check", "run", "report", "send", "clean"]); p.add_argument("draft", nargs="?"); p.add_argument("--gb", type=float, default=1); p.add_argument("--trials", type=int, default=3); a = p.parse_args()
    if a.cmd == "check": v, m = need(); print(json.dumps({"versions": v, "missing": m, "free_gb": round(shutil.disk_usage(HOME).free / 1e9), "cpus": len(os.sched_getaffinity(0))}, indent=1)); sys.exit(bool(m))
    elif a.cmd == "send": send(a.draft or p.error("send needs the draft's id"))
    elif a.cmd == "run":
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        try: run(a.gb, a.trials)
        except BaseException: clean(); raise
    else: {"report": report, "clean": clean}[a.cmd]()
