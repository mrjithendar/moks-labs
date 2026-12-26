import re, sys

print('python', sys.version.split()[0])

# Copied exactly from the article.
NUMBER = re.compile(r"(?<![\w.#/-])(\d+(?:[.,]\d+)*\s?(?:%|percent|ms|s\b|x\b|GB|GiB|MB|TB|vCPU|CPU|nodes?|users?|requests?|hours?|days?|minutes?|seconds?)?)(?![\w.])", re.I)
TRIVIAL_NUMBERS = {"0", "1", "2", "3", "one", "two"}


def _supported(token: str, corpus: str, corpus_digits: str) -> bool:
    t = token.lower()
    # Whole-token match: "10" must not be supported by "2010", nor "1.2" by "1.2.3" or "v11.2".
    if re.search(rf"(?<![\w.]){re.escape(t)}(?![\w]|\.\d)", corpus):
        return True
    digits = re.sub(r"[^\d.]", "", t)
    if digits and re.search(rf"(?<![\d.]){re.escape(digits)}(?!\d|\.\d)", corpus_digits):
        return True
    if token == "":  # stand-in: the article elides the DATE branch with '...'; not testable
        ...
    return False


# The article does not show CVE, DATE or VERSION, so only the NUMBER part of
# critical_tokens is reproduced here (same loop body as in the article).
def numbers(sentence):
    out = set()
    for m in NUMBER.findall(sentence):
        num = re.match(r"\d+(?:[.,]\d+)*", m)
        if num and num.group(0) not in TRIVIAL_NUMBERS:
            out.add(num.group(0))
    return out


def sup(token, source):
    corpus = source.lower()
    # Assumption: corpus_digits is the corpus with thousands separators removed.
    corpus_digits = re.sub(r"(?<=\d),(?=\d{3})", "", corpus)
    return _supported(token, corpus, corpus_digits)


fails = 0


def check(desc, cond, seen=""):
    global fails
    if cond:
        print("ok", desc)
    else:
        fails += 1
        print("NOT OK", desc, "| seen:", seen)


# Extraction
r = numbers("The release cuts restart time by 80%.")
check("'80%' yields the token 80", r == {"80"}, r)
r1, r2 = numbers("Latency is 80 ms now."), numbers("Share is 80 % now.")
check("'80 ms' and '80 %' both reduce to 80", r1 == {"80"} and r2 == {"80"}, (r1, r2))
r = numbers("We run 2 clusters and 3 nodes and 0 regressions.")
check("numbers 0 to 3 are skipped as trivial", r == set(), r)
r = numbers("It fixes 17 bugs and 2 crashes.")
check("17 is kept while 2 is skipped", r == {"17"}, r)
r = numbers("The project now has 10 maintainers.")
check("'10 maintainers' yields token 10", r == {"10"}, r)
r = numbers("It served 1,200 users.")
check("'1,200 users' yields token 1,200", r == {"1,200"}, r)

# Whole-token matching
s = "Released in 2010 with 4 maintainers."
check("10 is not supported by 'Released in 2010 with 4 maintainers.'", not sup("10", s), sup("10", s))
s = "It has 10 maintainers."
check("10 is supported by 'It has 10 maintainers.'", sup("10", s), sup("10", s))
s = "Version 1.35 is out."
check("1.3 is not supported by 'Version 1.35 is out.'", not sup("1.3", s), sup("1.3", s))
s = "Version 1.2.3 is out."
check("1.2 is not supported by 1.2.3", not sup("1.2", s), sup("1.2", s))
s = "Upgrade from v11.2 today."
check("1.2 is not supported by v11.2", not sup("1.2", s), sup("1.2", s))
s = "Version 1.3 is out."
check("1.3 is supported by a standalone 1.3", sup("1.3", s), sup("1.3", s))

# Digits-only second pattern
s = "The service handled 1200 requests."
check("'1,200' in the draft is supported by '1200' in the source", sup("1,200", s), sup("1,200", s))

# Common problems
s = "The company has 1,500,000 users."
check("'1.5' is not supported by '1,500,000'", not sup("1.5", s), sup("1.5", s))
s = "Half of the users switched."
check("'50' is not supported by 'half'", not sup("50", s), sup("50", s))
s = "The project started long ago."
check("'Since 2019' fails when no source says 2019", not sup("2019", s), sup("2019", s))
s = "The project started in 2019."
check("'Since 2019' passes when a source says 2019", sup("2019", s), sup("2019", s))

print("failures:", fails)
sys.exit(1 if fails else 0)
