import os, re, subprocess, sys, tempfile, json, random, shutil

T = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))
BIN = os.path.join(T, 'bin'); os.makedirs(BIN)
fails = 0

def check(ok, what, seen=''):
    global fails
    if not ok:
        fails += 1
    print(('ok     ' if ok else 'NOT OK ') + what + ('' if ok or not seen else '  -> saw: ' + str(seen)))

print(subprocess.run(['bash', '--version'], capture_output=True, text=True).stdout.splitlines()[0])
print(sys.version.split()[0])
print(subprocess.run(['gzip', '--version'], capture_output=True, text=True).stdout.splitlines()[0])

# stub docker: no real docker here; it returns made-up sizes
with open(os.path.join(BIN, 'docker'), 'w') as f:
    f.write('#!/bin/sh\ncase "$1 $2" in\n"image inspect") echo "$FAKE_SIZE";;\n"save "*) cat "$FAKE_FILE";;\nesac\n')
os.chmod(os.path.join(BIN, 'docker'), 0o755)
data = os.path.join(T, 'image.tar')
with open(data, 'wb') as f:
    f.write(random.Random(1).randbytes(100000) + b'a' * 100000)

# The measurement lines and the comparison loop are copied from the article.
# Glue the article does not show (argument handling, baseline reading with python,
# mib helper, status, exit) is written here by me.
SCRIPT = r'''#!/usr/bin/env bash
set -u
IMAGE="$1"; BASELINE="$2"
mib() { awk -v b="$1" 'BEGIN { printf "%.1f MiB", b/1048576 }'; }
uncompressed="$(docker image inspect --format '{{.Size}}' "$IMAGE")"
compressor="$(command -v pigz >/dev/null 2>&1 && echo pigz || echo gzip)"
compressed="$(docker save "$IMAGE" | "$compressor" -c | wc -c | tr -d ' ')"
read -r base_u base_c < <(python3 - "$BASELINE" <<'PY'
import json,sys
try:
    d=json.load(open(sys.argv[1]))
except Exception:
    d={}
def g(k):
    v=d.get(k) if isinstance(d,dict) else 0
    return int(v) if isinstance(v,(int,float)) else 0
print(g("uncompressed_bytes"),g("compressed_bytes"))
PY
)
status=0
MAX_GROWTH="${MAX_GROWTH:-0.15}"
SUMMARY="${GITHUB_STEP_SUMMARY:-/dev/stdout}"
{
for kind in uncompressed compressed; do
  now="${!kind}"
  base="$([[ $kind == uncompressed ]] && echo "$base_u" || echo "$base_c")"
  if [[ "$base" -gt 0 ]]; then
    change="$(awk -v n="$now" -v b="$base" 'BEGIN { printf "%+.1f %%", (n - b) * 100 / b }')"
    over="$(awk -v n="$now" -v b="$base" -v g="$MAX_GROWTH" 'BEGIN { print (n > b * (1 + g)) ? 1 : 0 }')"
    [[ "$over" == 1 ]] && status=1
    echo "| $kind | $(mib "$now") ($now B) | $(mib "$base") | $change |"
  else
    echo "| $kind | $(mib "$now") ($now B) | none recorded | n/a |"
  fi
done
} >> "$SUMMARY"
exit $status
'''
sp = os.path.join(T, 'image-size.sh')
open(sp, 'w').write(SCRIPT)
os.chmod(sp, 0o755)

# expected compressed size: the stream read from stdin (as in the article's pipe), not a
# named file, because gzip stores the file name in its header. The script uses pigz where
# it is installed, and the two don't give the same number of bytes, so this does too.
compressor = 'pigz' if shutil.which('pigz') else 'gzip'
print('compressor:', compressor)
with open(data, 'rb') as fh:
    ref_c = len(subprocess.run([compressor, '-c'], stdin=fh, capture_output=True).stdout)

def run(bu, bc, size, extra=None, shell='bash'):
    bp = os.path.join(T, 'b.json')
    json.dump({'uncompressed_bytes': bu, 'compressed_bytes': bc}, open(bp, 'w'))
    env = dict(os.environ, PATH=BIN + ':' + os.environ['PATH'], FAKE_SIZE=str(size), FAKE_FILE=data)
    env.pop('GITHUB_STEP_SUMMARY', None)
    env.update(extra or {})
    r = subprocess.run([shell, sp, 'img:test', bp], capture_output=True, text=True, env=env, timeout=60)
    return r

def cell(out, kind):
    m = re.search(r'\| ' + kind + r' \| (\S+) MiB \((\d+) B\) \| (.*?) \| (.*?) \|', out)
    return m.groups() if m else None

# --- measurement ---
r = run(1, 1, 12345)
u = cell(r.stdout, 'uncompressed'); c = cell(r.stdout, 'compressed')
check(u is not None and u[1] == '12345', 'uncompressed size is taken from docker image inspect .Size', r.stdout + r.stderr)
check(c is not None and int(c[1]) == ref_c, 'compressed size is the byte count of docker save piped through pigz or gzip', (c, ref_c))

# --- article's numbers ---
bu, bc = 1981543239, 480937987
check(bu * 115 // 100 == 2278774724, 'seo-agent limit unpacked is 2,278,774,724 bytes', bu * 115 // 100)
check(bc * 115 // 100 == 553078685, 'seo-agent limit compressed is 553,078,685 bytes', bc * 115 // 100)
check(round(bu / 1048576, 1) == 1889.7, 'baseline unpacked is 1,889.7 MiB', bu / 1048576)
check(round(bc / 1048576, 1) == 458.7, 'baseline compressed is 458.7 MiB', bc / 1048576)
check(round(bu / 1e9, 2) == 1.98 and round(bc / 1e6) == 481, 'about 1.98 GB unpacked and about 481 MB compressed', (bu / 1e9, bc / 1e6))
old, new = 381485288, 491626546
check(round((new - old) / 1048576) == 105 and round((new - old) * 100 / old, 1) == 28.9, 'LanceDB growth is +105 MiB, +28.9%', ((new - old) / 1048576, (new - old) * 100 / old))
check(round((480937987 - 489574089) * 100 / 489574089, 1) == -1.8, 'compressed number changed -1.8% across the runner change', (480937987 - 489574089) * 100 / 489574089)
check(3.9 < 1981543239 / 491626546 < 4.1, 'unpacked size is about four times the earlier one', 1981543239 / 491626546)

# --- gate behaviour with the article's own baseline ---
r = run(2278774724, ref_c, 2278774724)
check(r.returncode == 0, 'unpacked size exactly at 2,278,774,724 passes', (r.returncode, r.stdout))
r2 = run(bu, ref_c, 2278774725)
check(r2.returncode == 1, 'unpacked size of 2,278,774,725 against the 1,981,543,239 baseline fails (exit 1)', (r2.returncode, r2.stdout))
r = run(1000000, ref_c, 1149000)
check(r.returncode == 0, '+14.9% passes', r.stdout)
r = run(1000000, ref_c, 1151000)
check(r.returncode == 1, '+15.1% fails with exit 1', (r.returncode, r.stdout))
r = run(1000000, ref_c, 500000)
u = cell(r.stdout, 'uncompressed')
check(r.returncode == 0 and u and u[3].startswith('-50.0'), 'a smaller image prints a negative change and passes', (r.returncode, r.stdout))

# either size can fail
r = run(1000000, 1, 1000000)
u = cell(r.stdout, 'uncompressed'); c = cell(r.stdout, 'compressed')
check(r.returncode == 1 and u and u[3].startswith('+0.0'), 'compressed size alone over the limit fails the gate', (r.returncode, r.stdout))
r = run(1000, ref_c, 2000)
check(r.returncode == 1, 'uncompressed size alone over the limit fails the gate', (r.returncode, r.stdout))

# Verify-it-works section
r = run(1, 1, 5000)
u = cell(r.stdout, 'uncompressed')
check(r.returncode == 1 and u and u[3].startswith('+') and float(u[3].split()[0]) > 1000, 'baseline of 1 byte prints a huge positive change and exits 1', (r.returncode, r.stdout))
r = run(5000, ref_c, 5000)
check(r.returncode == 0, 'baseline set to the printed numbers exits 0', (r.returncode, r.stdout))

# null baseline
bp = os.path.join(T, 'null.json')
open(bp, 'w').write('{"uncompressed_bytes": null, "compressed_bytes": null}')
env = dict(os.environ, PATH=BIN + ':' + os.environ['PATH'], FAKE_SIZE='5000', FAKE_FILE=data)
env.pop('GITHUB_STEP_SUMMARY', None)
r = subprocess.run(['bash', sp, 'img:test', bp], capture_output=True, text=True, env=env, timeout=60)
check(r.returncode == 0 and r.stdout.count('none recorded') == 2, 'null baseline reports sizes and skips the gate', (r.returncode, r.stdout))

# MAX_GROWTH override
r = run(381485288, ref_c, 491626546, {'MAX_GROWTH': '0.5'})
check(r.returncode == 0, 'MAX_GROWTH=0.5 lets +28.9% pass', (r.returncode, r.stdout))
r = run(381485288, ref_c, 491626546)
check(r.returncode == 1, 'default 0.15 fails +28.9%', (r.returncode, r.stdout))

# summary file
sf = os.path.join(T, 'summary.md')
r = run(1, 1, 5000, {'GITHUB_STEP_SUMMARY': sf})
check(os.path.exists(sf) and 'uncompressed' in open(sf).read() and r.stdout == '', 'table goes to GITHUB_STEP_SUMMARY when set, to stdout otherwise')

# dash
r = run(5000, ref_c, 5000, shell='dash')
check(r.returncode != 0, 'script does not work under sh/dash (needs Bash)', (r.returncode, r.stderr[:200]))

shutil.rmtree(T, ignore_errors=True)
print('failures:', fails)
sys.exit(1 if fails else 0)
