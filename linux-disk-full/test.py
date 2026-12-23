"""Runs the four checks of the article on a full Linux disk against files made for it, as an ordinary user.

It never fills a disk: running out of blocks or inodes for real needs a filesystem of its own, and mounting one needs
root. What is checked is what each command shows about files whose size and number are known.
"""
import os
import subprocess
import sys
import tempfile
import time

MB = 1024 * 1024
failed = 0


def run(*command):
    r = subprocess.run(command, capture_output=True, text=True, timeout=120)
    return r.stdout


def check(words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {words}" + ("" if ok else f"\n        seen: {str(seen)[:500]!r}"))


def write(path, megabytes):
    with open(path, "wb") as f:
        for _ in range(megabytes):
            f.write(os.urandom(MB))
        f.flush()
        os.fsync(f.fileno())


def used_mb(path):
    return int(run("du", "-sxm", path).split()[0])


top = tempfile.mkdtemp(dir=".")
for name in ("many", "few", "big"):
    os.mkdir(f"{top}/{name}")
print(run("df", "--version").splitlines()[0])

target = run("df", "--output=target", top).split()[-1]
check("df with a path reports the filesystem that holds it", os.path.realpath(top).startswith(target), target)
inodes = run("df", "-i", top).splitlines()
check("df -i shows inodes instead of blocks", "Inodes" in inodes[0] and "IUse%" in inodes[0], inodes)

for i in range(3000):
    open(f"{top}/many/{i}", "w").close()
for i in range(5):
    open(f"{top}/few/{i}", "w").close()
write(f"{top}/big/data", 60)
write(f"{top}/few/data", 10)

listed = run("du", "--inodes", "-x", "--threshold=2000", top)
check("du --inodes --threshold lists the folder with 3000 empty files, not the one with 5", "/many" in listed and "/few" not in listed and "/big" not in listed, listed)
check("those 3000 files take almost no blocks", used_mb(f"{top}/many") < 5, used_mb(f"{top}/many"))
order = subprocess.run(f"du -xh --max-depth=1 {top} | sort -h", shell=True, capture_output=True, text=True).stdout.splitlines()
check("du -xh --max-depth=1 | sort -h puts the largest last", len(order) == 4 and order[-1].endswith(top) and order[-2].endswith("/big"), order)

before = used_mb(top)
os.link(f"{top}/big/data", f"{top}/big/same")
check("du counts two hard links to one file once", abs(used_mb(top) - before) <= 1, (before, used_mb(top)))
with open(f"{top}/few/sparse", "wb") as f:
    f.truncate(500 * MB)
apparent = int(run("du", "-m", "--apparent-size", f"{top}/few/sparse").split()[0])
check("a sparse file of 500 MB shows its size only with --apparent-size", apparent == 500 and used_mb(f"{top}/few/sparse") < 5, (apparent, used_mb(f"{top}/few/sparse")))

held = os.path.realpath(f"{top}/big/held")
write(held, 200)
holder = subprocess.Popen([sys.executable, "-c", "import sys, time; f = open(sys.argv[1]); print('open', flush=True); time.sleep(120)", held], stdout=subprocess.PIPE, text=True)
holder.stdout.readline()
with_name = used_mb(top)
free = os.statvfs(top)
free_with = free.f_bavail * free.f_frsize // MB
os.remove(held)
check("after rm, du no longer sees the 200 MB", with_name - used_mb(top) >= 199, (with_name, used_mb(top)))
rows = [r for r in run("lsof", "+L1", "-p", str(holder.pid)).splitlines() if held in r]
check("lsof +L1 lists the deleted file under the process that holds it", len(rows) == 1 and str(holder.pid) in rows[0] and "deleted" in rows[0], rows)
if rows:
    print("        " + " ".join(rows[0].replace(os.path.realpath("."), ".").split()))
now = os.statvfs(top)
print(f"        free space changed by {now.f_bavail * now.f_frsize // MB - free_with} MB after rm (other programs write to this disk too)")
holder.kill()
holder.wait()
time.sleep(1)
end = os.statvfs(top)
print(f"        free space changed by {end.f_bavail * end.f_frsize // MB - free_with} MB after the process ended")
check("once the process ends, lsof +L1 lists it no more", held not in run("lsof", "+L1"), "")

print(f"\n{failed} of the checks differ" if failed else "\nEvery check matches")
print("Not tested: a filesystem that really runs out of blocks or inodes.")
sys.exit(bool(failed))
