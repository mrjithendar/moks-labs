# The examples of the article on shell scripting vs Python

Copied from the published article. Each group runs in its own copy of the practice folder that `setup.sh` builds.

## Group 1

```bash
# setup.sh
# Builds the practice folder used by every example. Run it once, in an empty directory.
set -eu
mkdir -p notes sample/docs sample/img build
printf 'alpha\n  indented  \nback\\slash\n\nlast line without newline' > notes/plain.txt
printf 'first line\n' > 'notes/release notes.txt'
printf 'dash\n' > notes/-n.txt
printf 'star\n' > 'notes/*.txt'
printf 'hidden\n' > notes/.hidden.txt
cat > services.json <<'EOF'
{
  "services": [
    {"name": "web", "port": 8080, "healthy": true},
    {"name": "api gateway", "port": 3000, "healthy": false},
    {"name": "worker", "port": null, "healthy": true}
  ]
}
EOF
cat > inventory.csv <<'EOF'
name,owner,notes
web,platform,"serves /, /admin"
api,"Smith, J.",gateway
EOF
printf 'GET /api/products 200\nGET /api/cart 500\nPOST /api/cart 200\nGET /health 200\nGET /api/orders 503\n' > access.log
printf 'hello\n' > sample/README.md
printf '# guide\n' > 'sample/docs/user guide.md'
printf 'abc' > sample/docs/notes.TXT
printf 'PNG' > sample/img/logo.png
printf 'x' > sample/Makefile
```

## Group 2

```bash
#!/usr/bin/env bash
# greet.sh
names=("Ada" "Grace")
printf 'Hello, %s\n' "${names[@]}"
# Run: chmod +x greet.sh && ./greet.sh
# Output:
# Hello, Ada
# Hello, Grace
# Run: bash greet.sh
# Output:
# Hello, Ada
# Hello, Grace
# Run: sh greet.sh
# Exit status: 2
# Stderr:
# greet.sh: 3: Syntax error: "(" unexpected
```

```python
#!/usr/bin/env python3
# greet.py
names = ["Ada", "Grace"]
for name in names:
    print(f"Hello, {name}")
# Run: chmod +x greet.py && ./greet.py
# Output:
# Hello, Ada
# Hello, Grace
# Run: python3 greet.py
# Output:
# Hello, Ada
# Hello, Grace
```

## Group 4

```bash
# where.sh
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f services.json ]]; then
  echo "services.json is in the current directory"
else
  echo "services.json is not in the current directory"
fi
[[ -f "$here/services.json" ]] && echo "services.json is next to the script"
# Run: bash where.sh
# Output:
# services.json is in the current directory
# services.json is next to the script
# Run: cd notes && bash ../where.sh
# Output:
# services.json is not in the current directory
# services.json is next to the script
```

```python
# where.py
from pathlib import Path

here = Path(__file__).resolve().parent
if Path("services.json").is_file():
    print("services.json is in the current directory")
else:
    print("services.json is not in the current directory")
if (here / "services.json").is_file():
    print("services.json is next to the script")
# Run: python3 where.py
# Output:
# services.json is in the current directory
# services.json is next to the script
# Run: cd notes && python3 ../where.py
# Output:
# services.json is not in the current directory
# services.json is next to the script
```

## Group 6

```bash
# hello.sh
echo "Hello, automation"
printf '%s has %d files\n' "notes" 5
# Run: bash hello.sh
# Output:
# Hello, automation
# notes has 5 files
```

```python
# hello.py
print("Hello, automation")
print("%s has %d files" % ("notes", 5))
# Run: python3 hello.py
# Output:
# Hello, automation
# notes has 5 files
```

## Group 7

```bash
# vars.sh
service="api gateway"
port=3000
url="http://localhost:${port}/health"
file="backup-2026.tar.gz"
echo "Checking ${service} at ${url}"
echo "Length of name: ${#service}"
echo "Without .gz: ${file%.gz}"
echo "Extension: ${file##*.}"
echo "Upper case: ${service^^}"
# Run: bash vars.sh
# Output:
# Checking api gateway at http://localhost:3000/health
# Length of name: 11
# Without .gz: backup-2026.tar
# Extension: gz
# Upper case: API GATEWAY
```

```python
# vars.py
service = "api gateway"
port = 3000
url = f"http://localhost:{port}/health"
file = "backup-2026.tar.gz"
print(f"Checking {service} at {url}")
print(f"Length of name: {len(service)}")
print(f"Without .gz: {file.removesuffix('.gz')}")
print(f"Extension: {file.rsplit('.', 1)[-1]}")
print(f"Upper case: {service.upper()}")
# Run: python3 vars.py
# Output:
# Checking api gateway at http://localhost:3000/health
# Length of name: 11
# Without .gz: backup-2026.tar
# Extension: gz
# Upper case: API GATEWAY
```

## Group 8

```bash
# ask.sh
read -r -p "Environment name: " env_name
echo "You chose: $env_name"
# Run: printf 'staging\n' | bash ask.sh
# Output:
# You chose: staging
```

```python
# ask.py
env_name = input("Environment name: ")
print(f"You chose: {env_name}")
# Run: printf 'staging\n' | python3 ask.py
# Output:
# Environment name: You chose: staging
```

## Group 9

```bash
# args.sh
echo "Script name: $0"
echo "Argument count: $#"
echo "First argument: ${1:-(none)}"
for arg in "$@"; do
  printf 'Argument: [%s]\n' "$arg"
done
# Run: bash args.sh "two words" '*.txt' -n
# Output:
# Script name: args.sh
# Argument count: 3
# First argument: two words
# Argument: [two words]
# Argument: [*.txt]
# Argument: [-n]
```

```python
# args.py
import sys

print(f"Script name: {sys.argv[0]}")
args = sys.argv[1:]
print(f"Argument count: {len(args)}")
print(f"First argument: {args[0] if args else '(none)'}")
for arg in args:
    print(f"Argument: [{arg}]")
# Run: python3 args.py "two words" '*.txt' -n
# Output:
# Script name: args.py
# Argument count: 3
# First argument: two words
# Argument: [two words]
# Argument: [*.txt]
# Argument: [-n]
```

## Group 10

```bash
# env.sh
log_level="${LOG_LEVEL:-info}"
app_name="${APP_NAME:?APP_NAME must be set}"
echo "Starting ${app_name} with log level ${log_level}"
# Run: APP_NAME=shop bash env.sh
# Output:
# Starting shop with log level info
# Run: APP_NAME=shop LOG_LEVEL= bash env.sh
# Output:
# Starting shop with log level info
# Run: bash env.sh
# Exit status: 1
# Stderr:
# env.sh: line 3: APP_NAME: APP_NAME must be set
```

```python
# env.py
import os
import sys

log_level = os.environ.get("LOG_LEVEL") or "info"
app_name = os.environ.get("APP_NAME")
if not app_name:
    sys.exit("APP_NAME must be set")
print(f"Starting {app_name} with log level {log_level}")
# Run: APP_NAME=shop python3 env.py
# Output:
# Starting shop with log level info
# Run: APP_NAME=shop LOG_LEVEL= python3 env.py
# Output:
# Starting shop with log level info
# Run: python3 env.py
# Exit status: 1
# Stderr:
# APP_NAME must be set
```

## Group 12

```bash
# compare.sh
count="$1"
if [[ ! "$count" =~ ^[0-9]+$ ]]; then
  echo "not a whole number: $count" >&2
  exit 2
fi
if (( 10#$count > 10 )); then
  echo "$count: many"
elif (( 10#$count == 0 )); then
  echo "$count: none"
else
  echo "$count: a few"
fi
[[ -f notes/plain.txt ]] && echo "notes/plain.txt is a regular file"
# Run: bash compare.sh 15
# Output:
# 15: many
# notes/plain.txt is a regular file
# Run: bash compare.sh 0
# Output:
# 0: none
# notes/plain.txt is a regular file
# Run: bash compare.sh abc
# Exit status: 2
# Stderr:
# not a whole number: abc
```

```python
# compare.py
import re
import sys
from pathlib import Path

text = sys.argv[1]
if not re.fullmatch(r"[0-9]+", text):
    print(f"not a whole number: {text}", file=sys.stderr)
    sys.exit(2)
count = int(text)
if count > 10:
    print(f"{text}: many")
elif count == 0:
    print(f"{text}: none")
else:
    print(f"{text}: a few")
if Path("notes/plain.txt").is_file():
    print("notes/plain.txt is a regular file")
# Run: python3 compare.py 15
# Output:
# 15: many
# notes/plain.txt is a regular file
# Run: python3 compare.py abc
# Exit status: 2
# Stderr:
# not a whole number: abc
```

## Group 13

```sh
# compare-posix.sh
count="$1"
case "$count" in
  ''|*[!0-9]*) echo "not a whole number: $count" >&2; exit 2 ;;
esac
if [ "$count" -gt 10 ]; then
  echo "$count: many"
else
  echo "$count: ten or fewer"
fi
# Run: sh compare-posix.sh 15
# Output:
# 15: many
# Run: sh compare-posix.sh 1x
# Exit status: 2
# Stderr:
# not a whole number: 1x
```

## Group 14

```bash
# loops.sh
for service in web api worker; do
  echo "deploy $service"
done
attempt=1
while (( attempt <= 3 )); do
  echo "attempt $attempt"
  attempt=$((attempt + 1))
done
# Run: bash loops.sh
# Output:
# deploy web
# deploy api
# deploy worker
# attempt 1
# attempt 2
# attempt 3
```

```python
# loops.py
for service in ["web", "api", "worker"]:
    print(f"deploy {service}")
attempt = 1
while attempt <= 3:
    print(f"attempt {attempt}")
    attempt += 1
# Run: python3 loops.py
# Output:
# deploy web
# deploy api
# deploy worker
# attempt 1
# attempt 2
# attempt 3
```

## Group 15

```bash
# functions.sh
greet() {
  local name="$1"
  printf 'Hello, %s\n' "$name"
}
is_port() {
  [[ "$1" =~ ^[0-9]+$ ]] && (( 10#$1 >= 1 && 10#$1 <= 65535 ))
}
message="$(greet "Ada")"
echo "$message"
for candidate in 8080 08 70000 abc; do
  if is_port "$candidate"; then
    echo "$candidate is a valid port"
  else
    echo "$candidate is not a valid port"
  fi
done
# Run: bash functions.sh
# Output:
# Hello, Ada
# 8080 is a valid port
# 08 is a valid port
# 70000 is not a valid port
# abc is not a valid port
```

```python
# functions.py
def greet(name: str) -> str:
    return f"Hello, {name}"


def is_port(value: str) -> bool:
    return value.isascii() and value.isdigit() and 1 <= int(value) <= 65535


message = greet("Ada")
print(message)
for candidate in ["8080", "08", "70000", "abc"]:
    if is_port(candidate):
        print(f"{candidate} is a valid port")
    else:
        print(f"{candidate} is not a valid port")
# Run: python3 functions.py
# Output:
# Hello, Ada
# 8080 is a valid port
# 08 is a valid port
# 70000 is not a valid port
# abc is not a valid port
```

## Group 16

```bash
# arrays.sh
services=("web" "api gateway" "worker")
echo "count: ${#services[@]}"
echo "first: ${services[0]}"
declare -A ports=([web]=8080 ["api gateway"]=3000)
for s in "${services[@]}"; do
  echo "$s -> ${ports[$s]:-none}"
done
services+=("cron")
echo "last: ${services[-1]}"
# Run: bash arrays.sh
# Output:
# count: 3
# first: web
# web -> 8080
# api gateway -> 3000
# worker -> none
# last: cron
```

```python
# arrays.py
services = ["web", "api gateway", "worker"]
print(f"count: {len(services)}")
print(f"first: {services[0]}")
ports = {"web": 8080, "api gateway": 3000}
for s in services:
    print(f"{s} -> {ports.get(s, 'none')}")
services.append("cron")
print(f"last: {services[-1]}")
# Run: python3 arrays.py
# Output:
# count: 3
# first: web
# web -> 8080
# api gateway -> 3000
# worker -> none
# last: cron
```

## Group 17

```bash
# lines.sh
n=0
while IFS= read -r line || [[ -n "$line" ]]; do
  n=$((n + 1))
  printf '%d: [%s]\n' "$n" "$line"
done < notes/plain.txt
# Run: bash lines.sh
# Output:
# 1: [alpha]
# 2: [  indented  ]
# 3: [back\slash]
# 4: []
# 5: [last line without newline]
```

```python
# lines.py
with open("notes/plain.txt", encoding="utf-8") as f:
    for n, line in enumerate(f, start=1):
        print(f"{n}: [{line.removesuffix(chr(10))}]")
# Run: python3 lines.py
# Output:
# 1: [alpha]
# 2: [  indented  ]
# 3: [back\slash]
# 4: []
# 5: [last line without newline]
```

## Group 18

```bash
# mkdir.sh
dir="build/reports/2026 Q4"
mkdir -p -- "$dir"
mkdir -p -- "$dir"
[[ -d "$dir" ]] && echo "ready: $dir"
# Run: bash mkdir.sh
# Output:
# ready: build/reports/2026 Q4
```

```python
# mkdir.py
from pathlib import Path

directory = Path("build/reports/2026 Q4")
directory.mkdir(parents=True, exist_ok=True)
directory.mkdir(parents=True, exist_ok=True)
if directory.is_dir():
    print(f"ready: {directory}")
# Run: python3 mkdir.py
# Output:
# ready: build/reports/2026 Q4
```

## Group 19

```bash
# find.sh
find notes -type f -name '*.txt' | sort
echo "--- shell glob:"
for f in notes/*.txt; do
  printf '%s\n' "$f"
done
# Run: bash find.sh
# Output:
# notes/*.txt
# notes/-n.txt
# notes/.hidden.txt
# notes/plain.txt
# notes/release notes.txt
# --- shell glob:
# notes/*.txt
# notes/-n.txt
# notes/plain.txt
# notes/release notes.txt
```

```python
# find.py
import glob
from pathlib import Path

for path in sorted(Path("notes").rglob("*.txt")):
    if path.is_file():
        print(path)
print("--- glob module:")
for name in sorted(glob.glob("notes/*.txt")):
    print(name)
# Run: python3 find.py
# Output:
# notes/*.txt
# notes/-n.txt
# notes/.hidden.txt
# notes/plain.txt
# notes/release notes.txt
# --- glob module:
# notes/*.txt
# notes/-n.txt
# notes/plain.txt
# notes/release notes.txt
```

## Group 20

```bash
# need.sh
for tool in sh jq no-such-tool; do
  if command -v "$tool" >/dev/null 2>&1; then
    echo "found: $tool"
  else
    echo "missing: $tool"
  fi
done
# Run: bash need.sh
# Output:
# found: sh
# found: jq
# missing: no-such-tool
```

```python
# need.py
import shutil

for tool in ["sh", "jq", "no-such-tool"]:
    if shutil.which(tool):
        print(f"found: {tool}")
    else:
        print(f"missing: {tool}")
# Run: python3 need.py
# Output:
# found: sh
# found: jq
# missing: no-such-tool
```

## Group 21

```bash
# grep.sh
for pattern in alpha zzz; do
  if count="$(grep -c -- "$pattern" notes/plain.txt)"; then
    echo "$pattern: $count matching line(s)"
  else
    status=$?
    echo "$pattern: grep exited $status and printed $count"
  fi
done
grep -c -- alpha missing.txt 2>/dev/null || echo "missing.txt: grep exited $?"
# Run: bash grep.sh
# Output:
# alpha: 1 matching line(s)
# zzz: grep exited 1 and printed 0
# missing.txt: grep exited 2
```

```python
# grep.py
import subprocess

for pattern in ["alpha", "zzz"]:
    result = subprocess.run(["grep", "-c", "--", pattern, "notes/plain.txt"], capture_output=True, text=True)
    count = result.stdout.strip()
    if result.returncode == 0:
        print(f"{pattern}: {count} matching line(s)")
    else:
        print(f"{pattern}: grep exited {result.returncode} and printed {count}")
result = subprocess.run(["grep", "-c", "--", "alpha", "missing.txt"], capture_output=True, text=True)
if result.returncode != 0:
    print(f"missing.txt: grep exited {result.returncode}")
# Run: python3 grep.py
# Output:
# alpha: 1 matching line(s)
# zzz: grep exited 1 and printed 0
# missing.txt: grep exited 2
```

## Group 22

```bash
# write.sh
count=$(find notes -type f | wc -l)
{
  echo "Report for notes"
  echo "Files: $((count))"
} > build/report.txt
echo "Generated by the report step" >> build/report.txt
cat build/report.txt
# Run: bash write.sh
# Output:
# Report for notes
# Files: 5
# Generated by the report step
```

```python
# write.py
from pathlib import Path

count = sum(1 for p in Path("notes").rglob("*") if p.is_file())
report = Path("build/report.txt")
report.write_text(f"Report for notes\nFiles: {count}\n", encoding="utf-8")
with report.open("a", encoding="utf-8") as f:
    f.write("Generated by the report step\n")
print(report.read_text(encoding="utf-8"), end="")
# Run: python3 write.py
# Output:
# Report for notes
# Files: 5
# Generated by the report step
```

## Group 23

```bash
# json.sh
jq -r '.services[] | select(.healthy) | "\(.name): \(.port // "no port")"' services.json
# Run: bash json.sh
# Output:
# web: 8080
# worker: no port
```

```python
# json_demo.py
import json

with open("services.json", encoding="utf-8") as f:
    data = json.load(f)
for service in data["services"]:
    if service["healthy"]:
        port = service["port"] if service["port"] is not None else "no port"
        print(f"{service['name']}: {port}")
# Run: python3 json_demo.py
# Output:
# web: 8080
# worker: no port
```

## Group 24

```bash
# status.sh
curl -sS --fail --max-time 5 http://127.0.0.1:8765/v1/status | jq -r '.status'
# Run: bash status.sh
# Output:
# ok
```

```python
# status.py
import json
import urllib.request

with urllib.request.urlopen("http://127.0.0.1:8765/v1/status", timeout=5) as response:
    print(json.load(response)["status"])
# Run: python3 status.py
# Output:
# ok
```

## Group 25

```bash
# quotes.sh
name="world"
echo 'Single quotes keep $name literal'   # ShellCheck warns
echo "Double quotes expand: hello $name"
echo "Escapes inside double quotes: \$name \"quoted\""
echo 'It'\''s one argument'
echo "Command substitution: $(printf '%s' "$name" | tr '[:lower:]' '[:upper:]')"
# Run: bash quotes.sh
# Output:
# Single quotes keep $name literal
# Double quotes expand: hello world
# Escapes inside double quotes: $name "quoted"
# It's one argument
# Command substitution: WORLD
```

```python
# quotes.py
name = "world"
print("Plain strings keep $name literal")
print(f"f-strings expand: hello {name}")
print('Quotes inside: $name "quoted"')
print("It's one argument")
print(f"Upper case: {name.upper()}")
# Run: python3 quotes.py
# Output:
# Plain strings keep $name literal
# f-strings expand: hello world
# Quotes inside: $name "quoted"
# It's one argument
# Upper case: WORLD
```

## Group 26

```bash
# split.sh
cd notes || exit 1
file="release notes.txt"
pattern="*.txt"
printf '[%s]\n' $file   # ShellCheck warns
printf '[%s]\n' "$file"
printf '[%s]\n' $pattern   # ShellCheck warns
printf '[%s]\n' "$pattern"
# Run: bash split.sh
# Output:
# [release]
# [notes.txt]
# [release notes.txt]
# [*.txt]
# [-n.txt]
# [plain.txt]
# [release notes.txt]
# [*.txt]
```

```python
# split.py
import glob
import os

os.chdir("notes")
file = "release notes.txt"
pattern = "*.txt"
print(file.split())
print(f"[{file}]")
print(sorted(glob.glob(pattern)))
print(f"[{pattern}]")
# Run: python3 split.py
# Output:
# ['release', 'notes.txt']
# [release notes.txt]
# ['*.txt', '-n.txt', 'plain.txt', 'release notes.txt']
# [*.txt]
```

## Group 27

```bash
# preserve.sh
show() { printf '  <%s>\n' "$@"; }
echo 'With "$@":'
show "$@"
echo 'With $* unquoted:'
show $*   # ShellCheck warns
echo 'With "$*":'
show "$*"
# Run: bash preserve.sh "two words" "*.txt"
# Output:
# With "$@":
#   <two words>
#   <*.txt>
# With $* unquoted:
#   <two>
#   <words>
#   <*.txt>
# With "$*":
#   <two words *.txt>
```

## Group 28

```bash
# read.sh
echo 'Plain read:'
while read line; do printf '  [%s]\n' "$line"; done < notes/plain.txt   # ShellCheck warns
echo 'IFS= read -r:'
while IFS= read -r line; do printf '  [%s]\n' "$line"; done < notes/plain.txt
# Run: bash read.sh
# Output:
# Plain read:
#   [alpha]
#   [indented]
#   [backslash]
#   []
# IFS= read -r:
#   [alpha]
#   [  indented  ]
#   [back\slash]
#   []
```

## Group 29

```bash
# hyphen.sh
cd notes || exit 1
name="-n.txt"
cat "$name" 2>/dev/null || echo "cat read $name as options (exit $?)"
cat -- "$name"
cat "./$name"
# Run: bash hyphen.sh
# Output:
# cat read -n.txt as options (exit 1)
# dash
# dash
```

```python
# hyphen.py
import subprocess

name = "-n.txt"
result = subprocess.run(["cat", name], cwd="notes", capture_output=True, text=True)
if result.returncode != 0:
    print(f"cat read {name} as options (exit {result.returncode})")
result = subprocess.run(["cat", "--", name], cwd="notes", capture_output=True, text=True, check=True)
print(result.stdout, end="")
# Run: python3 hyphen.py
# Output:
# cat read -n.txt as options (exit 1)
# dash
```

## Group 30

```bash
# ls-parse.sh
echo "Parsing ls (wrong):"
for f in $(ls notes); do printf '  [%s]\n' "$f"; done   # ShellCheck warns
echo "Using a glob (right):"
for f in notes/*; do printf '  [%s]\n' "${f#notes/}"; done
# Run: bash ls-parse.sh
# Output:
# Parsing ls (wrong):
#   [*.txt]
#   [-n.txt]
#   [plain.txt]
#   [release]
#   [notes.txt]
# Using a glob (right):
#   [*.txt]
#   [-n.txt]
#   [plain.txt]
#   [release notes.txt]
```

## Group 31

```bash
# status-codes.sh
awk '{ print $3 }' access.log | sort | uniq -c | awk '{ print $2, $1 }'
# Run: bash status-codes.sh
# Output:
# 200 3
# 500 1
# 503 1
```

```python
# status_codes.py
from collections import Counter

counts = Counter()
with open("access.log", encoding="utf-8") as f:
    for line in f:
        fields = line.split()
        if len(fields) == 3:
            counts[fields[2]] += 1
for code in sorted(counts):
    print(code, counts[code])
# Run: python3 status_codes.py
# Output:
# 200 3
# 500 1
# 503 1
```

## Group 32

```bash
# group.sh
jq -c '{healthy: [.services[] | select(.healthy) | .name], unhealthy: [.services[] | select(.healthy | not) | .name]}' services.json
# Run: bash group.sh
# Output:
# {"healthy":["web","worker"],"unhealthy":["api gateway"]}
```

```python
# group.py
import json

with open("services.json", encoding="utf-8") as f:
    services = json.load(f)["services"]
result = {
    "healthy": [s["name"] for s in services if s["healthy"]],
    "unhealthy": [s["name"] for s in services if not s["healthy"]],
}
print(json.dumps(result, separators=(",", ":")))
# Run: python3 group.py
# Output:
# {"healthy":["web","worker"],"unhealthy":["api gateway"]}
```

## Group 34

```bash
# csv-cut.sh
cut -d, -f2 inventory.csv
# Run: bash csv-cut.sh
# Output:
# owner
# platform
# "Smith
```

```python
# csv_owner.py
import csv

with open("inventory.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        print(row["owner"])
# Run: python3 csv_owner.py
# Output:
# platform
# Smith, J.
```

## Group 36

```bash
# readconfig.sh
file="$1"
if [[ ! -f "$file" ]]; then
  echo "error: $file does not exist" >&2
  exit 2
fi
if ! count="$(jq -e '.services | length' "$file" 2>/dev/null)"; then
  echo "error: $file is not valid JSON" >&2
  exit 1
fi
echo "$count services"
# Run: bash readconfig.sh services.json
# Output:
# 3 services
# Run: bash readconfig.sh missing.json
# Exit status: 2
# Stderr:
# error: missing.json does not exist
# Run: bash readconfig.sh inventory.csv
# Exit status: 1
# Stderr:
# error: inventory.csv is not valid JSON
```

```python
# readconfig.py
import json
import sys

path = sys.argv[1]
try:
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
except FileNotFoundError:
    print(f"error: {path} does not exist", file=sys.stderr)
    sys.exit(2)
except json.JSONDecodeError:
    print(f"error: {path} is not valid JSON", file=sys.stderr)
    sys.exit(1)
print(f"{len(config['services'])} services")
# Run: python3 readconfig.py services.json
# Output:
# 3 services
# Run: python3 readconfig.py missing.json
# Exit status: 2
# Stderr:
# error: missing.json does not exist
# Run: python3 readconfig.py inventory.csv
# Exit status: 1
# Stderr:
# error: inventory.csv is not valid JSON
```

## Group 37

```bash
# errexit-if.sh
set -euo pipefail
step() {
  false
  echo "step kept going after false"
}
if step; then
  echo "step reported success"
fi
step
echo "not reached"
# Run: bash errexit-if.sh
# Exit status: 1
# Output:
# step kept going after false
# step reported success
```

## Group 38

```bash
# nounset.sh
set -u
echo "optional: ${MAYBE_SET:-empty}"
echo "required: $MAYBE_SET"
echo "not reached"
# Run: bash nounset.sh
# Exit status: 1
# Output:
# optional: empty
# Stderr:
# nounset.sh: line 4: MAYBE_SET: unbound variable
```

## Group 39

```bash
# pipefail.sh
false | true
echo "without pipefail: $?"
set -o pipefail
false | true
echo "with pipefail: $?"
printf 'a\nb\n' | grep zzz | sort >/dev/null
echo "PIPESTATUS: ${PIPESTATUS[*]}"
# Run: bash pipefail.sh
# Output:
# without pipefail: 0
# with pipefail: 1
# PIPESTATUS: 0 1 0
```

## Group 41

```bash
# capture.sh
if ! output="$(grep -c alpha notes/plain.txt missing.txt 2>build/grep.err)"; then
  echo "grep failed: $(cat build/grep.err)" >&2
fi
echo "stdout was: $output"
# Run: bash capture.sh
# Output:
# stdout was: notes/plain.txt:1
# Stderr:
# grep failed: grep: missing.txt: No such file or directory
```

```python
# capture.py
import subprocess
import sys

result = subprocess.run(["grep", "-c", "alpha", "notes/plain.txt", "missing.txt"], capture_output=True, text=True)
if result.returncode != 0:
    print(f"grep failed: {result.stderr.strip()}", file=sys.stderr)
print(f"stdout was: {result.stdout.strip()}")
# Run: python3 capture.py
# Output:
# stdout was: notes/plain.txt:1
# Stderr:
# grep failed: grep: missing.txt: No such file or directory
```

## Group 43

```python
# run_checked.py
import subprocess

try:
    subprocess.run(["grep", "-q", "zzz", "notes/plain.txt"], check=True)
except subprocess.CalledProcessError as error:
    print(f"{error.cmd[0]} exited {error.returncode}")
limit = 1
try:
    subprocess.run(["sleep", "5"], timeout=limit)
except subprocess.TimeoutExpired as error:
    print(f"{error.cmd[0]} was stopped after {limit} second(s)")
# Run: python3 run_checked.py
# Output:
# grep exited 1
# sleep was stopped after 1 second(s)
```

## Group 44

```bash
# search.sh
pattern="$1"
grep_args=(-c)
if [[ "${IGNORE_CASE:-}" == 1 ]]; then
  grep_args+=(-i)
fi
grep "${grep_args[@]}" -- "$pattern" "notes/release notes.txt" || (( $? == 1 ))
# Run: bash search.sh FIRST
# Output:
# 0
# Run: IGNORE_CASE=1 bash search.sh FIRST
# Output:
# 1
```

```python
# search.py
import os
import subprocess
import sys

pattern = sys.argv[1]
args = ["grep", "-c"]
if os.environ.get("IGNORE_CASE") == "1":
    args.append("-i")
args += ["--", pattern, "notes/release notes.txt"]
result = subprocess.run(args, capture_output=True, text=True)
if result.returncode > 1:
    sys.exit(result.stderr)
print(result.stdout, end="")
# Run: python3 search.py FIRST
# Output:
# 0
# Run: IGNORE_CASE=1 python3 search.py FIRST
# Output:
# 1
```

## Group 45

```bash
# injection.sh
name="notes; echo INJECTED"
printf '%s\n' "$name"
eval "printf '%s\n' $name"
# Run: bash injection.sh
# Output:
# notes; echo INJECTED
# notes
# INJECTED
```

```python
# injection.py
import subprocess

name = "notes; echo INJECTED"
subprocess.run(["printf", "%s\\n", name], check=True)
subprocess.run(f"printf '%s\\n' {name}", shell=True, check=True)
# Run: python3 injection.py
# Output:
# notes; echo INJECTED
# notes
# INJECTED
```

## Group 46

```python
# mock_api.py
"""A local stand-in for a real API. Listens only on 127.0.0.1:8765."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = "example-token"  # a fake value for local practice only
PAGES = {1: ["web", "api gateway"], 2: ["worker"]}
calls = {}


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, body, headers=()):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/v1/status":
            return self.send_json(200, {"status": "ok"})
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            return self.send_json(401, {"error": "missing or wrong token"})
        if url.path == "/v1/services":
            page = int(query.get("page", ["1"])[0])
            next_page = page + 1 if page + 1 in PAGES else None
            return self.send_json(200, {"items": PAGES.get(page, []), "next_page": next_page})
        if url.path == "/v1/flaky":
            key = query.get("id", [""])[0]
            calls[key] = calls.get(key, 0) + 1
            attempt = (calls[key] - 1) % 3 + 1  # every third call succeeds
            if attempt < 3:
                return self.send_json(503, {"error": "try again"}, [("Retry-After", "1")])
            return self.send_json(200, {"status": "ok", "attempts": attempt})
        return self.send_json(404, {"error": "not found"})

    def log_message(self, *args):  # keep the terminal quiet
        pass


ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
```

## Group 47

```bash
# list-services.sh
set -euo pipefail
: "${API_TOKEN:?set API_TOKEN}"
base="${API_URL:-http://127.0.0.1:8765}"
page=1
while [[ "$page" != null ]]; do
  body="$(curl -sS --fail --max-time 5 -H "Authorization: Bearer ${API_TOKEN}" "$base/v1/services?page=$page")"
  jq -r '.items[]' <<<"$body"
  page="$(jq -r '.next_page' <<<"$body")"
done
# Run: API_TOKEN=example-token bash list-services.sh
# Output:
# web
# api gateway
# worker
# Run: API_TOKEN=wrong bash list-services.sh
# Exit status: 22
# Stderr:
# curl: (22) The requested URL returned error: 401
```

```python
# list_services.py
import json
import os
import sys
import urllib.error
import urllib.request

token = os.environ.get("API_TOKEN")
if not token:
    sys.exit("set API_TOKEN")
base = os.environ.get("API_URL", "http://127.0.0.1:8765")
page = 1
while page is not None:
    request = urllib.request.Request(f"{base}/v1/services?page={page}", headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            body = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code} from {error.url}")
    for name in body["items"]:
        print(name)
    page = body["next_page"]
# Run: API_TOKEN=example-token python3 list_services.py
# Output:
# web
# api gateway
# worker
# Run: API_TOKEN=wrong python3 list_services.py
# Exit status: 1
# Stderr:
# HTTP 401 from http://127.0.0.1:8765/v1/services?page=1
```

## Group 48

```bash
# flaky.sh
set -euo pipefail
: "${API_TOKEN:?set API_TOKEN}"
curl -sS --fail --max-time 5 --retry 3 -H "Authorization: Bearer ${API_TOKEN}" \
  "http://127.0.0.1:8765/v1/flaky?id=curl-demo" | jq -r '"\(.status) after \(.attempts) attempts"'
# Run: API_TOKEN=example-token bash flaky.sh
# Output:
# ok after 3 attempts
# Stderr:
# curl: (22) The requested URL returned error: 503
# curl: (22) The requested URL returned error: 503
```

```python
# flaky.py
import json
import os
import random
import time
import urllib.error
import urllib.request

RETRYABLE = {429, 502, 503, 504}


def get_json(url, token, attempts=4):
    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in RETRYABLE or attempt == attempts:
                raise
            retry_after = error.headers.get("Retry-After", "")
            delay = int(retry_after) if retry_after.isdigit() else 2 ** attempt
            time.sleep(min(delay, 30) + random.uniform(0, 0.25))


body = get_json("http://127.0.0.1:8765/v1/flaky?id=python-demo", os.environ["API_TOKEN"])
print(f"{body['status']} after {body['attempts']} attempts")
# Run: API_TOKEN=example-token python3 flaky.py
# Output:
# ok after 3 attempts
```

## Group 52

```bash
# cleanup.sh
set -euo pipefail
workdir="$(mktemp -d)"
cleanup() {
  rm -rf -- "$workdir"
  echo "removed temporary directory" >&2
}
trap cleanup EXIT
printf 'draft\n' > "$workdir/report.txt"
echo "wrote a draft in a temporary directory"
false
echo "never printed"
# Run: bash cleanup.sh
# Exit status: 1
# Output:
# wrote a draft in a temporary directory
# Stderr:
# removed temporary directory
```

```python
# cleanup.py
import sys
import tempfile
from pathlib import Path

try:
    with tempfile.TemporaryDirectory() as workdir:
        (Path(workdir) / "report.txt").write_text("draft\n", encoding="utf-8")
        print("wrote a draft in a temporary directory", flush=True)
        sys.exit(1)
finally:
    print("removed temporary directory", file=sys.stderr)
# Run: python3 cleanup.py
# Exit status: 1
# Stderr:
# removed temporary directory
# Output:
# wrote a draft in a temporary directory
```

## Group 54

```bash
# term.sh
workdir="$(mktemp -d)"
trap 'rm -rf -- "$workdir"' EXIT
trap 'kill "$child" 2>/dev/null; echo "stopping: cleaning up" >&2; exit 143' TERM INT
sleep 5 &
child=$!
wait "$child"
echo "finished normally"
# Run: bash term.sh & sleep 1; kill -TERM $!; wait $!; echo "exit status $?"
# Output:
# exit status 143
# Stderr:
# stopping: cleaning up
```

```python
# term.py
import signal
import sys
import tempfile
import time


def stop(signum, frame):
    raise SystemExit(128 + signum)


signal.signal(signal.SIGTERM, stop)
with tempfile.TemporaryDirectory() as workdir:
    try:
        time.sleep(5)
        print("finished normally")
    except SystemExit:
        print("stopping: cleaning up", file=sys.stderr)
        raise
# Run: python3 term.py & sleep 1; kill -TERM $!; wait $!; echo "exit status $?"
# Output:
# exit status 143
# Stderr:
# stopping: cleaning up
```

## Group 55

```sh
# not-posix.sh
if [[ -n "x" ]]; then   # ShellCheck warns
  echo "this line needs Bash"
fi
echo "script finished"
# Run: sh not-posix.sh
# Output:
# script finished
# Stderr:
# not-posix.sh: 2: [[: not found
```

## Group 56

```sh
# size.sh
size=$(wc -c < "notes/release notes.txt")
echo "size: $((size)) bytes"
# Run: sh size.sh
# Output:
# size: 11 bytes
```

```python
# size.py
import os

print(f"size: {os.path.getsize('notes/release notes.txt')} bytes")
# Run: python3 size.py
# Output:
# size: 11 bytes
```

## Group 57

```bash
# per-line.sh
while IFS= read -r line; do
  printf '%s\n' "$line" | cut -d' ' -f3
done < access.log
echo "---"
cut -d' ' -f3 access.log
# Run: bash per-line.sh
# Output:
# 200
# 500
# 200
# 200
# 503
# ---
# 200
# 500
# 200
# 200
# 503
```

## Group 58

```bash
# trace.sh
API_TOKEN="example-token"
set -x
auth_header="Authorization: Bearer ${API_TOKEN}"
set +x
echo "header built (${#auth_header} characters)"
# Run: bash trace.sh
# Output:
# header built (35 characters)
# Stderr:
# + auth_header='Authorization: Bearer example-token'
# + set +x
```

## Group 59

```bash
# port.sh
port="${1:-}"
if [[ ! "$port" =~ ^[0-9]+$ ]] || (( 10#$port < 1 || 10#$port > 65535 )); then
  echo "invalid port: $port" >&2
  exit 2
fi
echo "port $port ok"
```

```python
# test_port.py
import subprocess
import unittest


def run(*args):
    return subprocess.run(["bash", "port.sh", *args], capture_output=True, text=True)


class PortScriptTests(unittest.TestCase):
    def test_valid_port(self):
        result = run("8080")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "port 8080 ok\n", ""))

    def test_out_of_range(self):
        result = run("70000")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, "", "invalid port: 70000\n"))

    def test_missing_argument(self):
        self.assertEqual(run().returncode, 2)


if __name__ == "__main__":
    unittest.main()
# Run: python3 -m unittest -q test_port 2>&1 | tail -n 1
# Output:
# OK
```

## Group 64

```bash
#!/usr/bin/env bash
# summarize.sh
# Summarise files under a directory by extension. Read-only. Needs Bash 4.0 or later.
set -euo pipefail
if (( $# != 1 )); then
  echo "usage: summarize.sh DIRECTORY" >&2
  exit 2
fi
dir="$1"
[[ -d "$dir" ]] || { echo "not a directory: $dir" >&2; exit 1; }
declare -A count=() bytes=()
files=0 total=0
while IFS= read -r -d '' path; do
  name="${path##*/}"
  base="${name#.}"
  ext="(none)"
  if [[ "$base" == *.* ]]; then ext=".${base##*.}"; ext="${ext,,}"; fi
  size=$(wc -c < "$path")
  count[$ext]=$(( ${count[$ext]:-0} + 1 ))
  bytes[$ext]=$(( ${bytes[$ext]:-0} + size ))
  files=$((files + 1)) total=$((total + size))
done < <(find "$dir" -type f -print0)
if (( files > 0 )); then
  while IFS= read -r ext; do
    printf '%s %d %d\n' "$ext" "${count[$ext]}" "${bytes[$ext]}"
  done < <(printf '%s\n' "${!count[@]}" | LC_ALL=C sort)
fi
printf 'total %d %d\n' "$files" "$total"
# Run: bash summarize.sh sample
# Output:
# (none) 1 1
# .md 2 14
# .png 1 3
# .txt 1 3
# total 5 21
# Run: bash summarize.sh
# Exit status: 2
# Stderr:
# usage: summarize.sh DIRECTORY
# Run: bash summarize.sh "no such dir"
# Exit status: 1
# Stderr:
# not a directory: no such dir
```

```python
#!/usr/bin/env python3
# summarize.py
"""Summarise files under a directory by extension. Read-only."""
import sys
from collections import Counter
from pathlib import Path


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: summarize.py DIRECTORY", file=sys.stderr)
        return 2
    root = Path(argv[1])
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 1
    count: Counter[str] = Counter()
    size: Counter[str] = Counter()
    for path in root.rglob("*"):
        if path.is_file() and not path.is_symlink():
            ext = path.suffix.lower() or "(none)"
            count[ext] += 1
            size[ext] += path.stat().st_size
    for ext in sorted(count):
        print(ext, count[ext], size[ext])
    print("total", sum(count.values()), sum(size.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
# Run: python3 summarize.py sample
# Output:
# (none) 1 1
# .md 2 14
# .png 1 3
# .txt 1 3
# total 5 21
# Run: python3 summarize.py
# Exit status: 2
# Stderr:
# usage: summarize.py DIRECTORY
# Run: python3 summarize.py "no such dir"
# Exit status: 1
# Stderr:
# not a directory: no such dir
```

## Group 65

```python
# unhealthy.py
"""Read services JSON on stdin, print unhealthy names on stdout, exit 1 if there are any."""
import json
import sys

services = json.load(sys.stdin)["services"]
unhealthy = [s["name"] for s in services if not s["healthy"]]
for name in unhealthy:
    print(name)
print(f"{len(unhealthy)} of {len(services)} services unhealthy", file=sys.stderr)
sys.exit(1 if unhealthy else 0)
```

```bash
# health-gate.sh
set -euo pipefail
if ! python3 unhealthy.py < services.json; then
  echo "health gate failed" >&2
  exit 1
fi
echo "all services healthy"
# Run: bash health-gate.sh
# Exit status: 1
# Output:
# api gateway
# Stderr:
# 1 of 3 services unhealthy
# health gate failed
```

## Group 66

```bash
# replicas.sh
if (( $# != 2 )); then
  echo "usage: replicas NAME COUNT" >&2
  exit 2
fi
name="$1" count="$2"
if [[ ! "$count" =~ ^[0-9]+$ ]] || (( 10#$count < 1 || 10#$count > 100 )); then
  echo "COUNT must be a whole number from 1 to 100" >&2
  exit 2
fi
echo "would scale $name to $((10#$count)) replicas"
# Run: bash replicas.sh "api gateway" 3
# Output:
# would scale api gateway to 3 replicas
# Run: bash replicas.sh web
# Exit status: 2
# Stderr:
# usage: replicas NAME COUNT
# Run: bash replicas.sh web 500
# Exit status: 2
# Stderr:
# COUNT must be a whole number from 1 to 100
```

```python
# replicas.py
import re
import sys

if len(sys.argv) != 3:
    sys.stderr.write("usage: replicas NAME COUNT\n")
    sys.exit(2)
name, count = sys.argv[1], sys.argv[2]
if not re.fullmatch(r"[0-9]+", count) or not 1 <= int(count) <= 100:
    sys.stderr.write("COUNT must be a whole number from 1 to 100\n")
    sys.exit(2)
print(f"would scale {name} to {int(count)} replicas")
# Run: python3 replicas.py "api gateway" 3
# Output:
# would scale api gateway to 3 replicas
# Run: python3 replicas.py web
# Exit status: 2
# Stderr:
# usage: replicas NAME COUNT
# Run: python3 replicas.py web 500
# Exit status: 2
# Stderr:
# COUNT must be a whole number from 1 to 100
```

## Group 67

```bash
# linecount.sh
path="$1"
lines=$(wc -l < "$path")
echo "$path: $((lines)) line(s)"
# Run: bash linecount.sh "notes/release notes.txt"
# Output:
# notes/release notes.txt: 1 line(s)
# Run: bash linecount.sh notes/-n.txt
# Output:
# notes/-n.txt: 1 line(s)
```

```python
# linecount.py
import sys

path = sys.argv[1]
with open(path, encoding="utf-8") as f:
    lines = sum(1 for _ in f)
print(f"{path}: {lines} line(s)")
# Run: python3 linecount.py "notes/release notes.txt"
# Output:
# notes/release notes.txt: 1 line(s)
# Run: python3 linecount.py notes/-n.txt
# Output:
# notes/-n.txt: 1 line(s)
```

## Group 68

```bash
# dirsummary.sh
dir="$1"
files=$(find "$dir" -type f -print0 | tr -dc '\0' | wc -c)
subdirs=$(find "$dir" -mindepth 1 -type d -print0 | tr -dc '\0' | wc -c)
echo "$dir: $((files)) files, $((subdirs)) subdirectories"
# Run: bash dirsummary.sh sample
# Output:
# sample: 5 files, 2 subdirectories
```

```python
# dirsummary.py
import os
import sys

directory = sys.argv[1]
files = subdirs = 0
for _, dirnames, filenames in os.walk(directory):
    subdirs += len(dirnames)
    files += sum(1 for name in filenames if not os.path.islink(os.path.join(_, name)))
print(f"{directory}: {files} files, {subdirs} subdirectories")
# Run: python3 dirsummary.py sample
# Output:
# sample: 5 files, 2 subdirectories
```

## Group 69

```bash
# ports.sh
jq -r '.services | map(select(.port != null)) | sort_by(.port)[] | "\(.port) \(.name)"' services.json
# Run: bash ports.sh
# Output:
# 3000 api gateway
# 8080 web
```

```python
# ports.py
import json

with open("services.json", encoding="utf-8") as f:
    services = json.load(f)["services"]
for service in sorted((s for s in services if s["port"] is not None), key=lambda s: s["port"]):
    print(service["port"], service["name"])
# Run: python3 ports.py
# Output:
# 3000 api gateway
# 8080 web
```

## Group 70

```bash
# count500.sh
status=0
for file in access.log notes/plain.txt missing.log; do
  out="$(grep -c -- 500 "$file" 2>&1)" && rc=0 || rc=$?
  case "$rc" in
    0|1) echo "$file: $out" ;;
    *) echo "$file: error ($out)" >&2; status=1 ;;
  esac
done
exit "$status"
# Run: bash count500.sh
# Exit status: 1
# Output:
# access.log: 1
# notes/plain.txt: 0
# Stderr:
# missing.log: error (grep: missing.log: No such file or directory)
```

```python
# count500.py
import subprocess
import sys

status = 0
for file in ["access.log", "notes/plain.txt", "missing.log"]:
    result = subprocess.run(["grep", "-c", "--", "500", file], capture_output=True, text=True)
    if result.returncode in (0, 1):
        print(f"{file}: {result.stdout.strip()}")
    else:
        print(f"{file}: error ({result.stderr.strip()})", file=sys.stderr)
        status = 1
sys.exit(status)
# Run: python3 count500.py
# Exit status: 1
# Output:
# access.log: 1
# notes/plain.txt: 0
# Stderr:
# missing.log: error (grep: missing.log: No such file or directory)
```
