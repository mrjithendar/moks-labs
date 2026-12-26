import os, re, subprocess, sys, tempfile, json

TMP = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))
HOME = os.path.join(TMP, 'home')
os.makedirs(HOME)
fails = []


def check(ok, what, seen=''):
    if ok:
        print('ok     ' + what)
    else:
        print('NOT OK ' + what + ('  -- seen: ' + seen if seen else ''))
        fails.append(what)


ENV = dict(os.environ, HOME=HOME, GIT_AUTHOR_NAME='t', GIT_COMMITTER_NAME='t',
           GIT_AUTHOR_EMAIL='t@example.com', GIT_COMMITTER_EMAIL='t@example.com',
           GIT_CONFIG_NOSYSTEM='1')


def run(cmd, cwd=None, env=None, timeout=60):
    return subprocess.run(cmd, cwd=cwd, env=env or ENV, capture_output=True, text=True, timeout=timeout)


for c in (['git', '--version'], ['actionlint', '-version'], ['jq', '--version'], ['bash', '--version']):
    r = run(c)
    print((r.stdout or r.stderr).splitlines()[0])

WF1 = r'''name: checks

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

# A new push to a pull request cancels the checks of the old one.
# On main, every commit gets a group of its own, so every commit is checked.
concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.number || github.run_id }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v7
      - run: ./test.sh            # your tests
'''

WF2 = r'''name: deploy

on:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v7
      - run: ./test.sh            # your tests

  deploy:
    needs: test
    runs-on: ubuntu-latest
    timeout-minutes: 15           # a hung deploy blocks the group until it ends
    environment: production
    concurrency:
      group: deploy-production    # the same name in every workflow that touches production
      cancel-in-progress: false   # never stop a deploy half way
    steps:
      - uses: actions/checkout@v7
      - name: Is this still the newest commit?
        id: newest
        shell: bash
        run: |
          tip="$(git ls-remote origin "$GITHUB_REF" | cut -f1)"
          if [ "$tip" = "$GITHUB_SHA" ]; then
            echo "deploy=true" >> "$GITHUB_OUTPUT"
          else
            echo "deploy=false" >> "$GITHUB_OUTPUT"
            echo "::notice::Skipped: $GITHUB_REF has moved on to $tip"
          fi
      - name: Deploy
        if: steps.newest.outputs.deploy == 'true'
        run: ./deploy.sh          # must apply the whole state, not only this commit's change
'''

WF3 = r'''name: publish changes

on:
  push:
    branches: [main]

permissions:
  contents: read

# Each run handles only the files of its own push, so none may be dropped.
concurrency:
  group: publish-changes
  queue: max                      # up to 100 runs wait their turn

jobs:
  publish:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - name: Publish the files of this push
        env:
          BEFORE: ${{ github.event.before }}
        run: |
          git diff --name-only --diff-filter=AM "$BEFORE" "$GITHUB_SHA" -- content/ > changed.txt
          ./publish.sh changed.txt   # your script
'''

WF4 = r'''name: deploy by hand

on:
  workflow_dispatch:
    inputs:
      environment:
        description: Where to deploy
        type: choice
        options: [staging, production]
        required: true

permissions:
  contents: read

jobs:
  deploy:
    strategy:
      fail-fast: false            # one region's failure must not cancel the other
      matrix:
        region: [eu, us]
    runs-on: ubuntu-latest
    timeout-minutes: 15
    environment: ${{ inputs.environment }}
    concurrency:
      group: deploy-${{ inputs.environment }}-${{ matrix.region }}
      cancel-in-progress: false
    steps:
      - uses: actions/checkout@v7
      - run: ./deploy.sh "$TARGET" "$REGION"
        env:
          TARGET: ${{ inputs.environment }}
          REGION: ${{ matrix.region }}
'''

LOST = r'''#!/usr/bin/env bash
# Lists the cancelled runs of a workflow that never started a job.
# Usage: lost-runs.sh OWNER/REPO WORKFLOW-FILE      (needs gh, signed in; it only reads)
set -euo pipefail
repo="$1" workflow="$2"
gh api "repos/$repo/actions/workflows/$workflow/runs?status=cancelled&per_page=50" \
  --jq '.workflow_runs[] | [.id, .created_at, .updated_at, .head_sha[0:7], .event] | @tsv' |
while IFS=$'\t' read -r id created ended sha event; do
  jobs="$(gh api "repos/$repo/actions/runs/$id/jobs" --jq .total_count < /dev/null)"
  if [ "$jobs" = 0 ]; then echo "$created  $ended  $sha  $event  run $id"; fi
done
'''

wf = os.path.join(TMP, 'wf')
os.makedirs(wf)
for n, t in (('wf1.yml', WF1), ('wf2.yml', WF2), ('wf3.yml', WF3), ('wf4.yml', WF4)):
    with open(os.path.join(wf, n), 'w') as f:
        f.write(t)

# ---- actionlint ----
for n, num in (('wf1.yml', 1), ('wf2.yml', 2), ('wf4.yml', 4)):
    r = run(['actionlint', '-no-color', os.path.join(wf, n)])
    check(r.returncode == 0, 'actionlint accepts workflow file %d' % num,
          (r.stdout + r.stderr).strip()[:400])

r = run(['actionlint', '-no-color', os.path.join(wf, 'wf3.yml')])
out = r.stdout + r.stderr
msg = 'unexpected key "queue" for "concurrency" section. expected one of "cancel-in-progress", "group"'
errs = [l for l in out.splitlines() if re.match(r'^\S+:\d+:\d+:', l)]
check(r.returncode != 0, 'actionlint rejects workflow file 3', 'exit %d' % r.returncode)
check(msg in out, 'actionlint message for queue is: ' + msg, out.strip()[:400])
check(len(errs) == 1, 'in file 3 actionlint rejects only the queue key (one error)', '%d errors: %s' % (len(errs), errs))

# ---- the newest-commit step ----
lines = WF2.splitlines()
i = next(k for k, l in enumerate(lines) if 'id: newest' in l)
j = next(k for k in range(i, len(lines)) if lines[k].strip() == 'run: |')
ind = len(lines[j]) - len(lines[j].lstrip())
body = []
for l in lines[j + 1:]:
    if l.strip() and (len(l) - len(l.lstrip())) <= ind:
        break
    body.append(l[ind + 2:])
step = os.path.join(TMP, 'step.sh')
with open(step, 'w') as f:
    f.write('\n'.join(body) + '\n')

origin = os.path.join(TMP, 'origin.git')
work = os.path.join(TMP, 'work')
os.makedirs(work)
run(['git', 'init', '-q', '--bare', origin])
run(['git', 'init', '-q', '-b', 'main'], cwd=work)
run(['git', 'commit', '-q', '--allow-empty', '-m', 'one'], cwd=work)
c1 = run(['git', 'rev-parse', 'HEAD'], cwd=work).stdout.strip()
run(['git', 'commit', '-q', '--allow-empty', '-m', 'two'], cwd=work)
c2 = run(['git', 'rev-parse', 'HEAD'], cwd=work).stdout.strip()
run(['git', 'remote', 'add', 'origin', origin], cwd=work)
p = run(['git', 'push', '-q', 'origin', 'main'], cwd=work)
print('setup push exit', p.returncode, p.stderr.strip()[:200])


def step_run(sha, tag):
    outf = os.path.join(TMP, 'gh_output_' + tag)
    open(outf, 'w').close()
    env = dict(ENV, GITHUB_REF='refs/heads/main', GITHUB_SHA=sha, GITHUB_OUTPUT=outf)
    r = run(['bash', '--noprofile', '--norc', '-eo', 'pipefail', step], cwd=work, env=env)
    return r, open(outf).read()


r, o = step_run(c2, 'new')
check(r.returncode == 0 and o == 'deploy=true\n', 'newest commit: step writes deploy=true',
      'exit %d output %r stderr %r' % (r.returncode, o, r.stderr[:200]))

r, o = step_run(c1, 'old')
check(r.returncode == 0 and o == 'deploy=false\n', 'older commit: step writes deploy=false',
      'exit %d output %r stderr %r' % (r.returncode, o, r.stderr[:200]))
exp = '::notice::Skipped: refs/heads/main has moved on to ' + c2
check(exp in r.stdout.splitlines(), 'older commit: step prints the notice that the ref has moved on',
      r.stdout.strip()[:300])

run(['git', 'remote', 'set-url', 'origin', os.path.join(TMP, 'missing.git')], cwd=work)
r, o = step_run(c2, 'gone')
check(r.returncode != 0 and 'deploy=true' not in o,
      'unreachable remote: step stops with an error and does not allow the deploy',
      'exit %d output %r' % (r.returncode, o))

# ---- lost-runs.sh with a fake gh that serves made-up data ----
fake = os.path.join(TMP, 'fake')
bindir = os.path.join(fake, 'bin')
os.makedirs(bindir)
runs = {'workflow_runs': [
    {'id': 111, 'created_at': '2026-12-23T01:55:58Z', 'updated_at': '2026-12-23T01:56:21Z', 'head_sha': 'aaaaaaa1111111111', 'event': 'push'},
    {'id': 222, 'created_at': '2026-12-20T10:00:00Z', 'updated_at': '2026-12-20T10:03:00Z', 'head_sha': 'bbbbbbb2222222222', 'event': 'push'},
    {'id': 333, 'created_at': '2026-12-14T05:55:57Z', 'updated_at': '2026-12-14T06:01:37Z', 'head_sha': 'ccccccc3333333333', 'event': 'push'},
    {'id': 444, 'created_at': '2026-12-13T18:47:39Z', 'updated_at': '2026-12-13T18:48:00Z', 'head_sha': 'ddddddd4444444444', 'event': 'push'},
]}
with open(os.path.join(fake, 'runs.json'), 'w') as f:
    json.dump(runs, f)
for rid, n in ((111, 0), (222, 2), (333, 0), (444, 0)):
    with open(os.path.join(fake, 'jobs-%d.json' % rid), 'w') as f:
        json.dump({'total_count': n, 'jobs': []}, f)
ghp = os.path.join(bindir, 'gh')
with open(ghp, 'w') as f:
    f.write('''#!/usr/bin/env bash
# fake gh: gh api PATH --jq EXPR, answers from local json files
path="$2"; expr="$4"
case "$path" in
  */jobs) id="${path%/jobs}"; id="${id##*/}"; data="$FAKE_DIR/jobs-$id.json" ;;
  */runs\\?*) data="$FAKE_DIR/runs.json" ;;
  *) echo "unexpected $path" >&2; exit 1 ;;
esac
jq -r "$expr" "$data"
''')
os.chmod(ghp, 0o755)
lostp = os.path.join(TMP, 'lost-runs.sh')
with open(lostp, 'w') as f:
    f.write(LOST)
env = dict(ENV, FAKE_DIR=fake, PATH=bindir + os.pathsep + ENV['PATH'])
r = run(['bash', lostp, 'owner/repo', 'deploy.yml'], env=env)
expected = [
    '2026-12-23T01:55:58Z  2026-12-23T01:56:21Z  aaaaaaa  push  run 111',
    '2026-12-14T05:55:57Z  2026-12-14T06:01:37Z  ccccccc  push  run 333',
    '2026-12-13T18:47:39Z  2026-12-13T18:48:00Z  ddddddd  push  run 444',
]
check(r.returncode == 0 and r.stdout.splitlines() == expected,
      'lost-runs.sh lists cancelled runs without jobs (start, end, 7-char commit, event, run id; two spaces apart)',
      'exit %d stdout %r stderr %r' % (r.returncode, r.stdout, r.stderr[:200]))
check('run 222' not in r.stdout, 'lost-runs.sh skips a cancelled run that did start jobs', r.stdout)

print()
if fails:
    print('%d statement(s) NOT OK' % len(fails))
    sys.exit(1)
print('all statements ok')
