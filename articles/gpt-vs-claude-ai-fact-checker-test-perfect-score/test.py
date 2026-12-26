import os, subprocess, sys, tempfile

fails = 0


def check(ok, text, seen=""):
    global fails
    if ok:
        print("ok " + text)
    else:
        fails += 1
        print("NOT OK " + text + (" | seen: " + seen if seen else ""))


print(sys.version.split()[0], "python")

# The article's script, copied as it stands.
ARTICLE_CODE = '''def hidden_miss_rate(cases, confidence=0.95):
    """The highest miss rate that a perfect score on `cases` independent cases still allows."""
    return 1 - (1 - confidence) ** (1 / cases)


for n in (10, 20, 30, 59, 100, 300):
    print(f"{n:>4} of {n:<4} caught: the real miss rate could still be {hidden_miss_rate(n):.1%}")
'''

# The output as printed in the article.
ARTICLE_OUTPUT = '''  10 of 10   caught: the real miss rate could still be 25.9%
  20 of 20   caught: the real miss rate could still be 13.9%
  30 of 30   caught: the real miss rate could still be 9.5%
  59 of 59   caught: the real miss rate could still be 5.0%
 100 of 100  caught: the real miss rate could still be 3.0%
 300 of 300  caught: the real miss rate could still be 1.0%
'''

tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
path = os.path.join(tmp, "article_script.py")
with open(path, "w") as f:
    f.write(ARTICLE_CODE)
res = subprocess.run([sys.executable, path], capture_output=True, text=True, timeout=30)
check(res.returncode == 0, "the article script runs without error", res.stderr[-300:])
actual = res.stdout.splitlines()
expected = ARTICLE_OUTPUT.splitlines()
check(len(actual) == len(expected), "the script prints six lines", str(len(actual)))
for i, exp in enumerate(expected):
    act = actual[i] if i < len(actual) else "<missing>"
    check(act.rstrip() == exp.rstrip(), "output line %d matches the article: %s" % (i + 1, exp.strip()), repr(act))

ns = {}
exec(ARTICLE_CODE.split("\n\nfor n in")[0], ns)
h = ns["hidden_miss_rate"]

check(round(h(10) * 100) == 26, "10 of 10 caught allows a miss rate of up to about 26%", "%.2f%%" % (h(10) * 100))
check(round(h(59) * 100, 1) == 5.0, "59 of 59 caught gives at most 5% at 95% confidence", "%.2f%%" % (h(59) * 100))

# One in four could pass
p = 0.75 ** 10
check(p > 0.05, "a reviewer missing 1 in 4 would pass 10 of 10 with probability above 5%", "p=%.4f" % p)
check(h(10) >= 0.25, "the 10-case bound is at least 25%", "%.4f" % h(10))

# Rule of three for more than 30 cases: a head-calculation approximation,
# so accept a relative error of up to 10%.
for n in (31, 59, 100, 300):
    approx = 3 / n
    rel = abs(approx - h(n)) / h(n)
    check(rel < 0.10, "3/%d approximates the exact bound (within 10 percent relative)" % n,
          "3/n=%.2f%% exact=%.2f%% rel=%.1f%%" % (approx * 100, h(n) * 100, rel * 100))

# Counts
check(10 + 18 == 28, "10 planted mistakes plus 18 true sentences make 28 sentences")
check(18 * 2 == 36, "18 true sentences checked twice give 36 checks")
check(5 * 2 * 2 == 20, "5 excerpts x 2 models x 2 rounds give 20 reviews per run (10 per model)")

# Cost claims
r1 = 0.019 / 0.092
r2 = 0.041 / 0.084
check(abs(r1 - 0.2) < 0.02, "run 1: GPT cost is about one fifth of Sonnet", "ratio %.3f" % r1)
check(abs(r2 - 0.5) < 0.05, "run 2: GPT cost is about half of Sonnet", "ratio %.3f" % r2)
check(abs(36 / 6 - 6) < 1e-9, "36 cent budget is six times the 6 cent measured cost")

print("failures:", fails)
sys.exit(1 if fails else 0)
