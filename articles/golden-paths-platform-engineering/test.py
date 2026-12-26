import os, subprocess, sys, tempfile

tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR', '/tmp'))
env = dict(os.environ)
for k in ('HELM_CACHE_HOME', 'HELM_CONFIG_HOME', 'HELM_DATA_HOME'):
    env[k] = os.path.join(tmp, k.lower())

GUARD = '''{{- if not (has $selected (list "all" "foundation" "database" "migrate" "api" "worker" "executor" "terminal" "reranker" "routing" "backup" "crewai")) -}}
{{- fail (printf "resourceGroup %q is not a resource group; see docs/ARGOCD_APP_SPLIT.md" $selected) -}}
{{- end -}}
'''

# The article shows only an excerpt; $selected, the define wrapper and the
# ConfigMap template are our own scaffolding so the excerpt can run.
def make_chart(name, guard):
    d = os.path.join(tmp, name)
    os.makedirs(os.path.join(d, 'templates'))
    open(os.path.join(d, 'Chart.yaml'), 'w').write('apiVersion: v2\nname: %s\nversion: 0.1.0\n' % name)
    open(os.path.join(d, 'values.yaml'), 'w').write('resourceGroup: all\n')
    helpers = '{{- define "moks.validate" -}}\n{{- $selected := .Values.resourceGroup | default "all" -}}\n'
    if guard:
        helpers += GUARD
    helpers += '{{- end -}}\n'
    open(os.path.join(d, 'templates', '_helpers.tpl'), 'w').write(helpers)
    open(os.path.join(d, 'templates', 'cm.yaml'), 'w').write(
        '{{- $sel := .Values.resourceGroup | default "all" }}\n'
        '{{- include "moks.validate" . }}\n'
        '{{- if or (eq $sel "all") (eq $sel "api") }}\n'
        'apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: api\n'
        '{{- end }}\n')
    return d

def render(chart, group):
    p = subprocess.run(['helm', 'template', 'rel', chart, '--set', 'resourceGroup=' + group],
                       capture_output=True, text=True, env=env, timeout=60)
    return p.returncode, p.stdout, p.stderr

fails = 0
def check(ok, text, seen=''):
    global fails
    if not ok:
        fails += 1
    print(('ok' if ok else 'NOT OK') + ': ' + text + ('' if ok else ' | seen: ' + seen))

print(subprocess.run(['helm', 'version', '--short'], capture_output=True, text=True, env=env).stdout.strip())

guarded = make_chart('guarded', True)
unguarded = make_chart('unguarded', False)

groups = 'all foundation database migrate api worker executor terminal reranker routing backup crewai'.split()
bad = []
for g in groups:
    rc, out, err = render(guarded, g)
    if rc != 0:
        bad.append(g + ': ' + err.strip()[:150])
check(not bad, 'every listed group name (and all) is accepted by the helper', '; '.join(bad))

rc, out, err = render(guarded, 'api')
check(rc == 0 and out.count('kind: ConfigMap') == 1, 'a valid group (api) renders its object', out + err)

rc, out, err = render(guarded, 'apii')
msg = 'resourceGroup "apii" is not a resource group; see docs/ARGOCD_APP_SPLIT.md'
check(rc != 0, 'a typo in resourceGroup makes the render fail', 'exit %d, out=%r' % (rc, out[:100]))
check(msg in err, 'the error message names the typo and points at docs/ARGOCD_APP_SPLIT.md', err.strip()[:300])

rc, out, err = render(guarded, 'API')
check(rc != 0, 'a wrong-case name (API) is also refused', 'exit %d' % rc)

rc, out, err = render(unguarded, 'apii')
check(rc == 0 and out.count('kind:') == 0, 'without the fail, a typo renders zero objects and no error', 'exit %d, out=%r, err=%r' % (rc, out[:100], err[:100]))

print('failures:', fails)
sys.exit(1 if fails else 0)
