"""Runs the scripts of the article on Bash error handling and compares what they do with what the article says.

"article": the article states it. "open": the article leaves it to the reader to test, and this run answers it.
"""
import os
import subprocess
import sys
import tempfile

failed = 0


def bash(script, *args, cwd=None):
    r = subprocess.run(["bash", "-c", script, "script", *args], cwd=cwd, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr


def check(kind, words, ok, seen=""):
    global failed
    failed += not ok
    print(f"{'ok    ' if ok else 'NOT OK'}  {kind:<8} {words}" + ("" if ok else f"\n        seen: {seen!r}"))


def empty():
    return tempfile.mkdtemp()


print(bash("bash --version | head -n 1")[1].strip())

one = """set -e; check() { false; echo "check kept going after false"; }; if check; then echo "if: check passed"; fi; false && echo never; echo "after && list: still running"; false; echo "never printed\""""
code, out, err = bash(one)
check("article", "set -e is ignored in an if test and an && list, and stops at a plain failure",
      code == 1 and out == "check kept going after false\nif: check passed\nafter && list: still running\n", (code, out, err))

code, out, _ = bash("set -e; false | cat; echo on")
check("article", "without pipefail a failing producer goes unnoticed", (code, out) == (0, "on\n"), (code, out))
code, out, _ = bash("set -eo pipefail; false | cat; echo on")
check("article", "with pipefail the same pipeline stops the script", code != 0 and out == "", (code, out))

explicit = r'''set -uo pipefail
if ! tar -czf "$1.tar.gz" "$1"; then
  echo "tar failed for $1" >&2
  exit 1
fi
grep -q ready status.txt || { echo "not ready" >&2; exit 1; }'''
d = empty()
code, _, err = bash(explicit, "missing", cwd=d)
check("article", "explicit-status.sh reports a failed tar and exits 1", code == 1 and "tar failed for missing" in err, (code, err))
os.mkdir(f"{d}/data")
open(f"{d}/status.txt", "w").write("starting\n")
code, _, err = bash(explicit, "data", cwd=d)
check("article", "explicit-status.sh says not ready and exits 1", code == 1 and "not ready" in err, (code, err))
open(f"{d}/status.txt", "w").write("ready\n")
code, _, err = bash(explicit, "data", cwd=d)
check("article", "explicit-status.sh ends with 0 when both steps work", code == 0, (code, err))

code, _, err = bash('readonly E_USAGE=2\nif [[ $# -lt 1 ]]; then echo "usage: $0 OUTPUT_DIR" >&2; exit "$E_USAGE"; fi')
check("article", "exit-codes.sh gives the caller its own code, 2", code == 2 and "usage:" in err, (code, err))

cleanup = r'''set -euo pipefail
workdir="$(mktemp -d -p .)"
cleanup() { rm -rf "$workdir"; echo "cleaned up" >&2; }
trap cleanup EXIT
printf 'scratch\n' > "$workdir/data.txt"
cat "$workdir/data.txt"
'''
d = empty()
code, out, err = bash(cleanup, cwd=d)
check("article", "cleanup.sh leaves no folder behind", (code, out, err) == (0, "scratch\n", "cleaned up\n") and not os.listdir(d), (code, out, err, os.listdir(d)))
code, _, err = bash(cleanup + "false\necho no", cwd=d)
check("open", "the EXIT trap also runs when set -e stops the script", code == 1 and err == "cleaned up\n" and not os.listdir(d), (code, err, os.listdir(d)))
code, *_ = bash("trap 'exit 7' EXIT; exit 3")
kept, *_ = bash("trap 'false' EXIT; exit 3")
check("open", "exit inside the EXIT trap replaces the status; a failing command in it does not", (code, kept) == (7, 3), (code, kept))

partial = r'''set -Eeuo pipefail
FILE="$1/example.sql.gz"; ok=0
cleanup() { if [[ "$ok" -ne 1 ]]; then rm -f "$FILE"; fi; }
trap cleanup EXIT
"$2" | gzip > "$FILE"
ok=1'''
d = empty()
code, *_ = bash(partial, d, "false")
check("article", "partial-output.sh removes the half-written file when the producer fails", code != 0 and not os.listdir(d), (code, os.listdir(d)))
code, *_ = bash(partial, d, "date")
check("article", "partial-output.sh keeps the file when it worked", code == 0 and os.listdir(d) == ["example.sql.gz"], (code, os.listdir(d)))

err_trap = r'''on_error() { local status=$?; echo "error: command failed with status $status at line $1: $2" >&2; }
trap 'on_error "$LINENO" "$BASH_COMMAND"' ERR
step_one() {
  grep -q needle /dev/null
}
step_one
echo "not reached"'''
code, out, err = bash("set -Eeuo pipefail\n" + err_trap)
check("article", "err-trap.sh names the failing command and stops", code != 0 and "grep -q needle /dev/null" in err and out == "", (code, out, err))
code, out, err = bash("set -euo pipefail\n" + err_trap)
check("open", "without -E the ERR trap stays silent for a failure inside a function", code != 0 and err == "" and out == "", (code, out, err))
code, out, err = bash("set -Ee; trap 'echo trapped' ERR; if false; then :; fi; false && :; ! true; echo end")
check("open", "the ERR trap does not fire in an if test, an && list or after !", (code, out) == (0, "end\n"), (code, out, err))

retry = r'''set -euo pipefail
retry() {
  local attempts="$1" delay="$2" n=1
  shift 2
  until "$@"; do
    if (( n >= attempts )); then echo "giving up after $n attempts: $*" >&2; return 1; fi
    echo "attempt $n failed, retrying in ${delay}s" >&2
    sleep "$delay"
    n=$((n + 1))
  done
}
flaky() {
  local count
  count=$(( $(cat count.txt 2>/dev/null || echo 0) + 1 ))
  echo "$count" > count.txt
  [ "$count" -ge "$need" ]
}
need="$1"
retry 5 0.1 flaky
echo "succeeded"'''
code, out, err = bash(retry, "3", cwd=empty())
check("article", "retry.sh fails twice, then succeeds", (code, out) == (0, "succeeded\n") and err.count("retrying in") == 2, (code, out, err))
code, out, err = bash(retry, "99", cwd=empty())
check("article", "retry.sh stops the script after its last attempt", code == 1 and out == "" and "giving up after 5 attempts" in err, (code, out, err))

code, out, _ = bash("set -e; f() { local x=$(false); echo hidden; }; f")
check("open", "local x=$(cmd) hides the failure from set -e", (code, out) == (0, "hidden\n"), (code, out))
code, out, _ = bash("set -e; f() { local x; x=$(false); echo hidden; }; f")
check("open", "x=$(cmd) on a line of its own stops the script", code == 1 and out == "", (code, out))

print(f"\n{failed} of the checks differ" if failed else "\nEvery check matches")
sys.exit(bool(failed))
