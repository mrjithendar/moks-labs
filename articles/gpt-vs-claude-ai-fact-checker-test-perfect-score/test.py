import subprocess, sys, os, tempfile

fails = 0


def check(ok, msg, detail=""):
    global fails
    print(("ok" if ok else "NOT OK"), msg, ("" if ok else "- " + detail))
    if not ok:
        fails += 1


print(sys.version.split()[0], "python3")

# The article's script, copied as it stands.
SCRIPT = r'''def hidden_miss_rate(cases, confidence=0.95):
    """The highest miss rate that a perfect score on `cases` independent cases still allows."""
    return 1 - (1 - confidence) ** (1 / cases)


for n in (10, 20, 30, 59, 100, 300):
    print(f"{n:>4} of {n:<4} caught: the real miss rate could still be {hidden_miss_rate(n):.1%}")
'''

EXPECTED = [
    "  10 of 10   caught: the real miss rate could still be 25.9%",
    "  20 of 20   caught: the real miss rate could still be 13.9%",
    "  30 of 30   caught: the real miss rate could still be 9.5%",
    "  59 of 59   caught: the real miss rate could still be 5.0%",
    " 100 of 100  caught: the real miss rate could still be 3.0%",
    " 300 of 300  caught: the real miss rate could still be 1.0%",
]

d = tempfile.mkdtemp(dir=os.environ.get("TMPDIR", "/tmp"))
p = os.path.join(d, "hidden.py")
with open(p, "w") as f:
    f.write(SCRIPT)
r = subprocess.run([sys.executable, p], capture_output=True, text=True, timeout=30)
got = r.stdout.split("\n")
if got and got[-1] == "":
    got = got[:-1]
check(r.returncode == 0, "the script runs without error", r.stderr)
check(len(got) == len(EXPECTED), "the script prints six lines", "got %d lines" % len(got))
for i, e in enumerate(EXPECTED):
    g = got[i] if i < len(got) else "<missing>"
    check(g == e, "output line %d matches the article: %r" % (i + 1, e), "saw %r" % g)


def miss(n, c=0.95):
    return 1 - (1 - c) ** (1 / n)


check(abs(miss(10) - 0.26) < 0.005, "10 of 10 caught allows a miss rate up to about 26%", "computed %.4f" % miss(10))
check(round(miss(59), 3) <= 0.05, "59 of 59 caught gives at most a 5% miss rate", "computed %.4f" % miss(59))
# 'about 3/n' for more than 30 cases: allow 5% relative difference
for n in (59, 100, 300):
    rel = abs(miss(n) - 3 / n) / (3 / n)
    check(rel < 0.05, "rule of 3: miss rate for n=%d is about 3/n" % n, "%.4f vs %.4f" % (miss(n), 3 / n))

# counting claims
check(18 * 2 == 36, "18 true sentences checked twice give 36 checks")
check(10 + 18 == 28, "10 planted mistakes + 18 true sentences = 28 labelled sentences")
check(5 * 2 * 2 == 20, "5 excerpts x 2 rounds x 2 models = 20 reviews per run, 40 over two runs")

# cost claims from the results table
S1, G1, S2, G2 = 0.092, 0.019, 0.084, 0.041
r1 = G1 / S1
r2 = G2 / S2
check(0.15 <= r1 <= 0.25, "GPT cost per review in run 1 is about a fifth of Sonnet's", "ratio %.3f" % r1)
check(0.4 <= r2 <= 0.6, "GPT cost per review in run 2 is about half of Sonnet's", "ratio %.3f" % r2)
check(1.8 <= G2 / G1 <= 2.4, "GPT cost per review roughly doubled from run 1 to run 2", "ratio %.3f" % (G2 / G1))
total = 10 * (S1 + G1 + S2 + G2)
check(abs(total - 2.35) <= 0.05, "the 40 reviews cost about $2.35 in total", "table implies $%.3f" % total)
check(abs(0.36 / 0.06 - 6) < 0.01, "a 36 cent budget against 6 cents per review is six times larger")
sys.exit(1 if fails else 0)
