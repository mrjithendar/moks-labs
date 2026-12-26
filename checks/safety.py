"""Stops what must never reach this public repository or the lab desktop. Run it from the top: python3 checks/safety.py

Everywhere: keys and tokens, email addresses, internet addresses of machines, private host names.
In a folder with a lab.json: administrator commands, installs, and web addresses outside the test itself. Only the shared
files may download, as exact copies of the ones in checks/, which name every file with its SHA-256.
It finds mistakes, not tricks: whoever merges a pull request still reads the test.
"""
import ipaddress
import json
import re
import subprocess
import sys
from pathlib import Path

SECRETS = {
    "a private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "an AWS access key": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "a GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})",
    "an API key": r"\b(?:sk-[A-Za-z0-9_-]{20,}|AIza[A-Za-z0-9_-]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|glpat-[A-Za-z0-9_-]{20,})",
    "a signed token": r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.",
    "a password in an address": r"\b[a-z][a-z0-9+]*://[^\s/:@\"'<>${}]+:[^\s/@\"'<>${}]+@",
}
EMAIL = re.compile(r"\b[\w.+-]+@([\w-]+(?:\.[\w-]+)*\.[a-z]{2,})\b", re.I)
IPV4 = re.compile(r"(?<![\w.-])(\d{1,3}(?:\.\d{1,3}){3})(?![\w-]|\.\d)")
PRIVATE_HOST = re.compile(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:internal|lan|corp|ts\.net)\b", re.I)
EXAMPLE = re.compile(r"(?:^|\.)(?:example(?:\.(?:com|org|net))?|test|invalid|localhost)$", re.I)

ADMIN = re.compile(r"(?:^|[\s\"'`;&|(\[])(sudo|doas|pkexec|setcap|chroot|unshare|nsenter|mount|mkfs(?:\.\w+)?|systemctl)(?=$|[\s\"'`;&|)\],])")
INSTALL = re.compile(r"\b(?:pip3?|npm|pnpm|yarn|apt|apt-get|gem|cargo|go|brew|uv|pipx)[\"',\s]+(?:install|add|ci|get)\b|\b(?:npx|uvx)\b|\bgit[\"',\s]+clone\b")
SHARED = {name: Path(__file__).with_name(name) for name in ("programs.py", "cluster.py", "nodes.py", "steps.py")}
WEB = re.compile(r"\bhttps?://([^\s/:\"'<>`)?#]+)", re.I)


def machine(address):
    """True for an address on the internet; private ranges, loopback and documentation addresses name no real machine."""
    try:
        return ipaddress.ip_address(address).is_global
    except ValueError:
        return False


def problems(path, text, in_test):
    for number, line in enumerate(text.splitlines(), 1):
        found = [name for name, pattern in SECRETS.items() if re.search(pattern, line)]
        found += ["an email address" for m in EMAIL.finditer(line) if not EXAMPLE.search(m[1])]
        found += ["the internet address of a machine" for m in IPV4.finditer(line) if machine(m[1])]
        found += ["a private host name" for _ in PRIVATE_HOST.finditer(line)]
        if in_test and path.name != "README.md":
            comment = line.lstrip().startswith(("#", "//")) and not line.lstrip().startswith("# Run:")
            if not comment:
                found += [f"an administrator command, {m[1]}" for m in ADMIN.finditer(line)]
                found += ["an install or download" for _ in INSTALL.finditer(line)]
            found += [f"a web address outside the test, {m[1]}" for m in WEB.finditer(line)
                      if m[1] not in ("127.0.0.1", "localhost") and not EXAMPLE.search(m[1])]
        for what in dict.fromkeys(found):
            yield f"{path}:{number}: {what}"


def shared(path, text):
    """A shared file, unchanged. A copy with any other word in it is checked like the rest of the test."""
    return path.name in SHARED and text == SHARED[path.name].read_text()


def lab(path, ids):
    test = json.loads(path.read_text())
    known = {"id", "title", "articles", "needs", "minutes", "timeout_minutes", "min_free_gb", "run"}
    if set(test) != known:
        yield f"{path}: has {sorted(set(test) ^ known)} too many or too few"
        return
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,59}", test["id"]) or test["id"] in ids:
        yield f"{path}: the id is taken or not made of a-z, 0-9 and -"
    ids.add(test["id"])
    if not test["title"] or not 0 < test["minutes"] <= test["timeout_minutes"] <= 240:
        yield f"{path}: title or time"
    if not test["articles"] or not all(re.fullmatch(r"[a-z0-9-]+", a) for a in test["articles"]):
        yield f"{path}: the articles must be slugs"
    if not 1 <= len(test["run"]) <= 20:
        yield f"{path}: between 1 and 20 commands"
    for command in test["run"]:
        if not command or not all(isinstance(part, str) for part in command):
            yield f"{path}: every command is a list of words"
            continue
        if "-c" in command[:2] or "-e" in command[:2]:
            yield f"{path}: put the code in a file, not in the command, so that it can be read"
        for part in command:
            if ".." in Path(part).parts:
                yield f"{path}: {part} is outside the test's folder"
            if part.endswith((".py", ".sh", ".mjs", ".js")) and not (path.parent / part).is_file():
                yield f"{path}: {part} is missing"


def main():
    files = [Path(p) for p in subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True).stdout.split("\0") if p]
    labs = [f for f in files if f.name == "lab.json"]
    tests = {f.parent for f in labs}
    found, ids = [], set()
    for f in files:
        if f.is_symlink():
            found.append(f"{f}: a link, which could point outside the test")
            continue
        if f == Path("checks/test_safety.py"):  # holds made-up examples of everything above
            continue
        try:
            text = f.read_text()
        except UnicodeDecodeError:
            found += [f"{f}: not text, so it can't be read before the merge"] if f.suffix not in (".png", ".jpg", ".webp") else []
            continue
        found += problems(f, text, any(t in f.parents for t in tests) and not shared(f, text))
    for f in labs:
        found += lab(f, ids)
    print("\n".join(found) if found else f"{len(files)} files and {len(labs)} tests, nothing found")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
