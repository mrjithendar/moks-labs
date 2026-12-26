import json, os, subprocess, sys, tempfile

print('python', sys.version.split()[0])
D = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
FAILS = 0


def check(ok, what, seen=''):
    global FAILS
    if ok:
        print('ok', what)
    else:
        FAILS += 1
        print('NOT OK', what, '| seen:', seen)


# compare.py copied exactly from the article
COMPARE = r'''import json
import sys


def load(path):
    with open(path) as f:
        return json.load(f)


def call_model(cfg, question):
    # Your provider call: use cfg["model"], cfg["max_tokens"] and cfg["prompt"], return the answer text.
    raise NotImplementedError


def score(cfg, questions):
    return {
        q["id"]: q["expected"].lower() in call_model(cfg, q["question"]).lower()
        for q in questions
    }


def main():
    base, cand = load(sys.argv[1]), load(sys.argv[2])
    questions = load("questions.json")
    b, c = score(base, questions), score(cand, questions)
    regressions = [i for i in b if b[i] and not c[i]]
    print(f"{base['version']}: {sum(b.values())}/{len(b)}  {cand['version']}: {sum(c.values())}/{len(c)}")
    if regressions:
        print("BLOCK: regressions on", ", ".join(regressions))
        sys.exit(1)
    print("ALLOW")


if __name__ == "__main__":
    main()
'''

QUESTIONS = '''[
  {"id": "q1", "question": "Which command lists pods in a namespace?", "expected": "kubectl get pods"},
  {"id": "q2", "question": "Which command shows why a pod is pending?", "expected": "kubectl describe pod"},
  {"id": "q3", "question": "Which command streams a pod's logs?", "expected": "kubectl logs -f"},
  {"id": "q4", "question": "Which command restarts a deployment?", "expected": "kubectl rollout restart"},
  {"id": "q5", "question": "Which command scales a deployment?", "expected": "kubectl scale"},
  {"id": "q6", "question": "Which command lists nodes?", "expected": "kubectl get nodes"}
]
'''

V1 = '''{
  "version": "v1",
  "provider": "provider-a",
  "model": "model-a",
  "max_tokens": 64,
  "prompt": "Answer the Kubernetes question briefly."
}
'''

# Stub runner: replaces call_model by answers from stub.json (the only change needed to run offline)
RUNNER = '''import json, sys
import compare
STUB = json.load(open("stub.json"))
def call_model(cfg, question):
    return STUB[cfg["version"]][question]
compare.call_model = call_model
compare.main()
'''

with open(os.path.join(D, 'compare.py'), 'w') as f:
    f.write(COMPARE)
with open(os.path.join(D, 'questions.json'), 'w') as f:
    f.write(QUESTIONS)
with open(os.path.join(D, 'runner.py'), 'w') as f:
    f.write(RUNNER)

qs = json.loads(QUESTIONS)
check(len(qs) == 6, 'question set has six questions', len(qs))
base_cfg = json.loads(V1)

for v in ['v1', 'v2', 'v3', 'v4', 'v5']:
    c = dict(base_cfg)
    c['version'] = v
    with open(os.path.join(D, v + '.json'), 'w') as f:
        json.dump(c, f)


def answers(passing, override=None):
    out = {}
    for q in qs:
        out[q['question']] = q['expected'] if q['id'] in passing else "I do not know"
    for k, val in (override or {}).items():
        out[[q['question'] for q in qs if q['id'] == k][0]] = val
    return out


def run(args, stub=None, runner=True):
    if stub is not None:
        with open(os.path.join(D, 'stub.json'), 'w') as f:
            json.dump(stub, f)
    script = 'runner.py' if runner else 'compare.py'
    p = subprocess.run([sys.executable, script] + args, cwd=D, capture_output=True, text=True, timeout=30)
    return p.returncode, p.stdout, p.stderr


# 1. article example
stub = {
    'v1': answers({'q1', 'q2', 'q3', 'q4', 'q5'}),
    'v2': answers({'q1', 'q2', 'q3', 'q6'}),
}
rc, out, err = run(['v1.json', 'v2.json'], stub)
check(out == 'v1: 5/6  v2: 4/6\nBLOCK: regressions on q4, q5\n', 'v1 vs v2 prints the totals and the BLOCK line for q4, q5', repr(out) + err[-200:])
check(rc == 1, 'v1 vs v2 exits with status 1', rc)
check('q6' not in out.split('BLOCK')[-1], 'q6 (fixed by v2) is not listed as a regression', out)

# 2. allow case
stub['v3'] = answers({'q1', 'q2', 'q3', 'q4', 'q5', 'q6'})
rc, out, err = run(['v1.json', 'v3.json'], stub)
check(out == 'v1: 5/6  v3: 6/6\nALLOW\n' and rc == 0, 'candidate with no regressions prints ALLOW and exits 0', (rc, out, err[-200:]))

rc, out, err = run(['v1.json', 'v1.json'], stub)
check(out == 'v1: 5/6  v1: 5/6\nALLOW\n' and rc == 0, 'identical versions are allowed', (rc, out))

# 3. same total, different behaviour
stub['v5'] = answers({'q1', 'q2', 'q3', 'q4', 'q6'})
rc, out, err = run(['v1.json', 'v5.json'], stub)
check(out == 'v1: 5/6  v5: 5/6\nBLOCK: regressions on q5\n' and rc == 1, 'gain one, lose one: same total but still blocked', (rc, out))

# 4. substring, case-insensitive
stub['v4'] = answers({'q1', 'q2', 'q3', 'q4', 'q5'}, {'q1': 'Use KUBECTL GET PODS -n demo', 'q6': 'kubectl get nodes'})
rc, out, err = run(['v1.json', 'v4.json'], stub)
check(out == 'v1: 5/6  v4: 6/6\nALLOW\n' and rc == 0, "check accepts 'kubectl get pods -n demo' for 'kubectl get pods', ignoring case", (rc, out))

# 5. unmodified call_model
rc, out, err = run(['v1.json', 'v2.json'], runner=False)
check(rc != 0 and 'NotImplementedError' in err, 'unmodified call_model raises NotImplementedError', (rc, err[-200:]))

print('failures:', FAILS)
sys.exit(1 if FAILS else 0)
