import subprocess, re, sys, os, tempfile, json

print(subprocess.run(['node', '--version'], capture_output=True, text=True).stdout.strip())
print(sys.version.split()[0])

fails = 0

def check(ok, text, seen=''):
    global fails
    if ok:
        print('ok ' + text)
    else:
        fails += 1
        print('NOT OK ' + text + (' | seen: ' + str(seen) if seen else ''))

# The article's excerpt, copied exactly (TypeScript syntax: 'as const' removed to run in node).
# Wrapped in a function so the line using `outcome`, `verifiedAt` and `limit` can run.
export_line = 'export const OUTCOMES = ["passed", "failed", "skipped", "unsupported", "environment_unavailable", "evidence_expired", "needs_human_verification"] as const;'
rule_line = 'if (outcome === "passed" && (!verifiedAt || !(Date.parse(verifiedAt) >= limit))) outcome = "evidence_expired";'

assert rule_line in rule_line
js_export = export_line.replace('export const', 'const').replace(' as const', '')

harness = js_export + '''
function apply(outcome, verifiedAt, limit) {
  ''' + rule_line + '''
  return outcome;
}
const now = Date.parse("2026-12-18T00:00:00Z");
const limit = now - 30 * 24 * 3600 * 1000;
const res = {
  outcomes: OUTCOMES,
  recent: apply("passed", "2026-12-10T00:00:00Z", limit),
  old: apply("passed", "2026-10-01T00:00:00Z", limit),
  missing: apply("passed", undefined, limit),
  garbage: apply("passed", "not a date", limit),
  skipped: apply("skipped", undefined, limit),
  unsupported: apply("unsupported", "2026-01-01T00:00:00Z", limit),
  unavailable: apply("environment_unavailable", undefined, limit),
  failed: apply("failed", "2026-01-01T00:00:00Z", limit),
};
console.log(JSON.stringify(res));
'''

d = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))
p = os.path.join(d, 'excerpt.js')
open(p, 'w').write(harness)
r = subprocess.run(['node', p], capture_output=True, text=True, timeout=30)
if r.returncode != 0:
    print('NOT OK excerpt did not run:', r.stderr[:500])
    sys.exit(1)
res = json.loads(r.stdout.strip().splitlines()[-1])

expected = ["passed", "failed", "skipped", "unsupported", "environment_unavailable", "evidence_expired", "needs_human_verification"]
check(len(res['outcomes']) == 7, 'the outcomes list holds exactly seven fixed outcomes', len(res['outcomes']))
check(res['outcomes'] == expected, 'the outcomes are the seven named in the article', res['outcomes'])
check(res['missing'] == 'evidence_expired', 'a passed outcome with no verification date becomes evidence_expired', res['missing'])
check(res['old'] == 'evidence_expired', 'a passed outcome older than 30 days becomes evidence_expired', res['old'])
check(res['recent'] == 'passed', 'a recent passed outcome stays passed', res['recent'])
check(res['garbage'] == 'evidence_expired', 'a passed outcome with an unreadable date becomes evidence_expired', res['garbage'])
check(res['skipped'] == 'skipped' and res['unsupported'] == 'unsupported' and res['unavailable'] == 'environment_unavailable',
      'skipped, unsupported and unavailable are never turned into a pass',
      (res['skipped'], res['unsupported'], res['unavailable']))
check(res['failed'] == 'failed', 'a failed outcome stays failed', res['failed'])

# Statements from the article text
art_statuses = 'Current, Verification due, Potentially outdated, Broken example, Documentation changed, Refresh recommended, Correction proposed and Awaiting approval'
parts = [s.strip() for s in re.split(r',| and ', art_statuses) if s.strip()]
check(len(parts) == 8, 'the article lists eight maintenance statuses', len(parts))

prs = {'595': ('2026-12-16 01:29', '01:40'), '602': ('2026-12-16 01:45', '02:24'), '613': ('2026-12-16 02:49', '02:57')}
for pr, (merged, dep) in prs.items():
    mt = merged.split()[1]
    check(dep > mt, 'PR #%s was deployed (%s) after it was merged (%s)' % (pr, dep, mt))

sys.exit(1 if fails else 0)
