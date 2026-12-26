import json, os, subprocess, sys, tempfile

bad = 0


def report(ok, what, seen=None):
    global bad
    if ok:
        print('ok     ' + what)
    else:
        bad += 1
        print('NOT OK ' + what + ('  | seen: ' + repr(seen) if seen is not None else ''))


print(subprocess.run(['bash', '--version'], capture_output=True, text=True).stdout.splitlines()[0])
print(subprocess.run(['jq', '--version'], capture_output=True, text=True).stdout.strip())

tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))

# docker is replaced by a shell function that prints a made-up manifest for the given ref
# (no docker, no registry here). The check itself is the article's snippet, unchanged.
CHECK = r'''
docker() {
  local ref="${@: -1}"
  cat "$FIXDIR/$(echo "$ref" | tr '/:' '__').json"
}
failed=0
for ref in $REFS; do
platforms="$(docker buildx imagetools inspect --format '{{json .Manifest}}' "$ref" |
  jq -r '[.manifests[]?.platform | select(. != null and .os != "unknown") | "\(.os)/\(.architecture)"] | sort | join(" ")')"
echo "$ref: ${platforms:-none}"
if [[ "$platforms" != "linux/amd64 linux/arm64" ]]; then
  echo "::error::$ref holds '${platforms:-no platform list}', not linux/amd64 and linux/arm64"
  failed=1
fi
done
echo failed=$failed
'''
open(os.path.join(tmp, 'check.sh'), 'w').write(CHECK)


def plat(arch, os_='linux'):
    return {'platform': {'architecture': arch, 'os': os_}}


att = {'platform': {'architecture': 'unknown', 'os': 'unknown'},
       'annotations': {'vnd.docker.reference.type': 'attestation-manifest'}}

cases = {
    'good': {'manifests': [plat('arm64'), plat('amd64')]},
    'attested': {'manifests': [plat('arm64'), att, plat('amd64'), att, {'digest': 'sha256:00'}]},
    'armonly': {'manifests': [plat('arm64'), att]},
    'plain': {'schemaVersion': 2, 'config': {'digest': 'sha256:11'}},
    'three': {'manifests': [plat('arm64'), plat('amd64'), plat('riscv64')]},
}
for name, doc in cases.items():
    ref = 'example.com/app:' + name
    fn = ref.replace('/', '_').replace(':', '_') + '.json'
    json.dump(doc, open(os.path.join(tmp, fn), 'w'))


def run(name):
    env = dict(os.environ, FIXDIR=tmp, REFS='example.com/app:' + name)
    p = subprocess.run(['bash', os.path.join(tmp, 'check.sh')], env=env, capture_output=True, text=True, timeout=30)
    return p.stdout.splitlines(), p.stderr


ref = lambda n: 'example.com/app:' + n
GOOD = 'linux/amd64 linux/arm64'

out, err = run('good')
report(out == [ref('good') + ': ' + GOOD, 'failed=0'],
       'index with arm64 and amd64 prints "linux/amd64 linux/arm64" and does not fail', out)

out, err = run('attested')
report(out == [ref('attested') + ': ' + GOOD, 'failed=0'],
       'unknown/unknown attestation entries and entries without platform are not counted', out)

out, err = run('armonly')
exp = [ref('armonly') + ': linux/arm64',
       "::error::" + ref('armonly') + " holds 'linux/arm64', not linux/amd64 and linux/arm64",
       'failed=1']
report(out == exp, 'arm64-only index (plus attestation) fails the check with the error message', out)

out, err = run('plain')
exp = [ref('plain') + ': none',
       "::error::" + ref('plain') + " holds 'no platform list', not linux/amd64 and linux/arm64",
       'failed=1']
report(out == exp, 'plain image manifest (no platform list) prints none and fails with "no platform list"', out)

out, err = run('three')
report(out and out[-1] == 'failed=1' and out[0] == ref('three') + ': linux/amd64 linux/arm64 linux/riscv64',
       'an index with a third platform also fails: platforms must be exactly the two', out)

# the publish job's join commands, with docker replaced by a function that logs its arguments
JOIN = r'''
docker() { printf '%s\n' "$*" >> "$LOG"; }
REGISTRY_IMAGE=example.com/moks-cms
PR_TAG=pr-242
docker buildx imagetools create -t "$REGISTRY_IMAGE:$PR_TAG" "$REGISTRY_IMAGE:$PR_TAG-arm64" "$REGISTRY_IMAGE:$PR_TAG-amd64"
docker buildx imagetools create -t "$REGISTRY_IMAGE:latest" "$REGISTRY_IMAGE:$PR_TAG"
'''
open(os.path.join(tmp, 'join.sh'), 'w').write(JOIN)
log = os.path.join(tmp, 'join.log')
subprocess.run(['bash', os.path.join(tmp, 'join.sh')], env=dict(os.environ, LOG=log), timeout=30)
lines = open(log).read().splitlines()
exp = ['buildx imagetools create -t example.com/moks-cms:pr-242 example.com/moks-cms:pr-242-arm64 example.com/moks-cms:pr-242-amd64',
       'buildx imagetools create -t example.com/moks-cms:latest example.com/moks-cms:pr-242']
report(lines == exp, 'publish joins pr-N-arm64 and pr-N-amd64 under pr-N, then points latest at pr-N', lines)

print('failures:', bad)
sys.exit(1 if bad else 0)
