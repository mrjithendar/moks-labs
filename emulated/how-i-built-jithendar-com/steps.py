"""Runs the steps of steps.json on an emulated Kubernetes and checks what each one gives: python3 steps.py

A test for a new article that needs a cluster has no program of its own. It is a list of kubectl commands with what the
article says about each, and plain manifests beside it. This file is the same in every such test, so whoever wrote the
steps can start nothing else on the machine. nodes.py is the cluster: a real control plane, nodes and pods that only play
their part. `problems` says what a folder may not hold; checks/new_tests.py asks it too.

  {"nodes": 2, "steps": [
     {"say": "...", "kind": "article", "run": ["kubectl", "get", "pods", "-o", "name"], "within": 30, "expect": {"contains": ["pod/web"]}}]}

kind      "article": the article states it. "open": the article leaves it open. Without a kind, the step only prepares.
expect    exit (0 if left out), contains, absent, equals, same_as and differs_from (the name of a kept output)
within    seconds in which a command that only reads is asked again until it gives that. 20 if left out.
after     seconds to wait first, for "this does not happen"
keep      a name for this output, for a later same_as or differs_from. A word of run, contains or absent that is only
          "$name" stands for that output, such as the name of one pod
stop      or start, in place of run: "kube-scheduler" or "kube-controller-manager"
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SHARED = ("programs.py", "cluster.py", "nodes.py", "steps.py")
PARTS = ("kube-scheduler", "kube-controller-manager")
READS = {"get", "describe", "auth", "events", "explain", "api-resources", "version"}
VERBS = READS | {"apply", "create", "delete", "scale", "rollout", "set", "patch", "label", "annotate", "cordon", "uncordon", "drain", "taint", "wait", "autoscale", "expose"}
# Every flag that a step may use. What is missing here could name another server, another file or an address.
FLAGS = set("""-n --namespace -A --all-namespaces -l --selector --field-selector -o --output -f --filename --dry-run --server-side --force-conflicts --field-manager
  --image --replicas --current-replicas --grace-period --force --now --ignore-daemonsets --delete-emptydir-data --disable-eviction --pod-selector --timeout --for --as --as-group
  --list --type -p --patch --overwrite --sort-by --no-headers --show-labels --min --max --cpu-percent --cpu --memory --port --target-port --protocol --name --to-revision --revision
  --from-literal --cascade --wait --watch=false --recursive --ignore-not-found --subresource --types --api-group --namespaced --verb --resource --resource-name --role --clusterrole
  --user --group --serviceaccount --all --limits --requests --containers -c --schedule --class --rule --min-available --max-unavailable --value --hard --no-exclude --show-kind -L --label-columns""".split())
FILES = {"-f", "--filename"}
OUTPUT = re.compile(r"json|yaml|wide|name|(?:jsonpath|custom-columns|jsonpath-as-json)=.+", re.S)
# The API server would call these addresses itself, so no test may add one. Without a backslash, no word can hide.
KEPT = re.compile(r"\$([a-z][a-z0-9_]*)")
WORD = re.compile(r"[a-z0-9][a-z0-9.-]*")  # what may take the place of a word: a name or an address, never a flag
CALLS = re.compile(r"webhook|clientconfig|apiservice|conversion", re.I)
STEP = {"say", "kind", "run", "expect", "within", "after", "keep", "stop", "start"}
EXPECT = {"exit", "contains", "absent", "equals", "same_as", "differs_from"}


def command(words, files):
    """What is wrong with this kubectl command."""
    if not (isinstance(words, list) and 2 <= len(words) <= 40 and all(isinstance(w, str) and 0 < len(w) <= 2000 and "\0" not in w for w in words)):
        yield "run is a list of 2 to 40 words"
        return
    if words[0] != "kubectl" or words[1] not in VERBS:
        yield f"{' '.join(words[:2])}: only kubectl, with one of {', '.join(sorted(VERBS))}"
    before = ""
    for w in words[2:]:
        flag, _, value = w.partition("=")
        if before in FILES or (flag in FILES and value):
            name = w if before in FILES else value
            if name not in files:
                yield f"{name}: only a manifest of this folder"
        elif before in ("-o", "--output") or (flag in ("-o", "--output") and value):
            if not OUTPUT.fullmatch(w if before in ("-o", "--output") else value):
                yield f"{w}: not an output that a step may ask for"
        elif w.startswith("-") and not before_takes(before) and flag not in FLAGS and w not in FLAGS:
            yield f"{w}: not a flag that a step may use"
        elif "://" in w or w.startswith(("/", "~", "@")) or "../" in w:
            yield f"{w}: an address or a path outside this folder"
        if CALLS.search(w) or ("\\" in w and not OUTPUT.fullmatch(w.partition("=")[2] if w.startswith("--output=") else w)):
            yield f"{w[:80]}: something that the API server would call, or a backslash"
        before = "" if before_takes(before) else w


def before_takes(flag):
    """A value may start with a dash only behind -p, --patch and --from-literal, which take text."""
    return flag in ("-p", "--patch", "--from-literal")


def problems(folder):
    """What is wrong with a folder of steps. Nothing is started before this is empty."""
    manifests = {}
    for f in sorted(folder.iterdir()):
        if f.name in SHARED or f.name in ("lab.json", "steps.json", "README.md", "__pycache__"):
            continue
        if f.suffix not in (".yaml", ".yml"):
            yield f"{f.name}: a test of steps holds only manifests, steps.json and the shared files"
            continue
        manifests[f.name] = text = f.read_text()
        if CALLS.search(text) or "\\" in text:
            yield f"{f.name}: names something that the API server would call, or has a backslash"
    try:
        plan = json.loads((folder / "steps.json").read_text())
    except (OSError, ValueError) as error:
        yield f"steps.json: {error}"
        return
    if not isinstance(plan, dict) or set(plan) - {"nodes", "steps"} or not isinstance(plan.get("steps"), list):
        yield "steps.json: an object with nodes and steps"
        return
    nodes = plan.get("nodes", 2)
    if type(nodes) is not int or not 1 <= nodes <= 6:
        yield "steps.json: between 1 and 6 nodes"
    if not 2 <= len(plan["steps"]) <= 60:
        yield "steps.json: between 2 and 60 steps"
    kept = set()
    for number, step in enumerate(plan["steps"], 1):
        yield from (f"step {number}: {p}" for p in one(step, manifests, kept))
    if not any(isinstance(s, dict) and s.get("kind") == "article" for s in plan["steps"]):
        yield "steps.json: no step checks something that the article states"


def one(step, manifests, kept):
    if not isinstance(step, dict) or set(step) - STEP:
        yield f"only {', '.join(sorted(STEP))}"
        return
    if not isinstance(step.get("say"), str) or not 0 < len(step["say"]) <= 200 or "\n" in step["say"]:
        yield "say is one line"
    if step.get("kind") not in (None, "article", "open"):
        yield 'kind is "article" or "open"'
    for key, most in (("within", 120), ("after", 60)):
        if type(step.get(key, 0)) is not int or not 0 <= step.get(key, 0) <= most:
            yield f"{key} is between 0 and {most} seconds"
    acts = [k for k in ("run", "stop", "start") if k in step]
    if len(acts) != 1:
        yield "one of run, stop and start"
        return
    if acts != ["run"]:
        if step[acts[0]] not in PARTS:
            yield f"{acts[0]} is one of {', '.join(PARTS)}"
        if "expect" in step or "keep" in step or step.get("kind"):
            yield "stopping or starting a part has nothing to check"
        return
    yield from command(step["run"], manifests)
    expect = step.get("expect", {})
    if not isinstance(expect, dict) or set(expect) - EXPECT:
        yield f"expect holds only {', '.join(sorted(EXPECT))}"
        return
    if step.get("kind") and not expect:
        yield "a check says what it expects"
    if type(expect.get("exit", 0)) is not int:
        yield "exit is a number"
    for key in ("contains", "absent"):
        if not (isinstance(expect.get(key, []), list) and all(isinstance(t, str) and t for t in expect.get(key, []))):
            yield f"{key} is a list of texts"
            return
    for word in [*(step["run"] if isinstance(step["run"], list) else []), *expect.get("contains", []), *expect.get("absent", [])]:
        if isinstance(word, str) and (m := KEPT.fullmatch(word)) and m[1] not in kept:
            yield f"{word}: no earlier step kept this"
    if not isinstance(expect.get("equals", ""), str):
        yield "equals is a text"
    for key in ("same_as", "differs_from"):
        if key in expect and expect[key] not in kept:
            yield f"{key}: no earlier step kept {expect[key]!r}"
    if "keep" in step:
        if not isinstance(step["keep"], str) or not KEPT.fullmatch(f"${step['keep']}"):
            yield "keep is a name of small letters, digits and _"
        else:
            kept.add(step["keep"])


def filled(words, kept):
    """The words with each kept output in its place."""
    for w in words:
        if m := KEPT.fullmatch(w):
            if not WORD.fullmatch(kept[m[1]]):
                sys.exit(f"{w} is not one name: {kept[m[1]][:200]!r}")
            w = kept[m[1]]
        yield w


def fits(expect, code, out, kept):
    return (code == expect.get("exit", 0) and all(t in out for t in filled(expect.get("contains", []), kept)) and not any(t in out for t in filled(expect.get("absent", []), kept))
            and ("equals" not in expect or out == expect["equals"].strip()) and ("same_as" not in expect or out == kept[expect["same_as"]])
            and ("differs_from" not in expect or out != kept[expect["differs_from"]]))


def shorter(out, lines=14, width=170):
    all_lines = [line if len(line) <= width else line[:width] + " ..." for line in out.splitlines()]
    return all_lines if len(all_lines) <= lines else [*all_lines[:lines], f"... {len(all_lines) - lines} more lines"]


def run(cluster, steps):
    from cluster import check, show  # beside this file in a test's folder, and not where `problems` alone is used
    kept = {}
    for step in steps:
        time.sleep(step.get("after", 0))
        cluster.running()
        if "run" not in step:
            (cluster.stop_part if "stop" in step else cluster.start_part)(step.get("stop") or step["start"])
            print(f"        {step['say']}", flush=True)
            continue
        expect, end = step.get("expect", {}), time.monotonic() + step.get("within", 20)
        words = list(filled(step["run"], kept))
        while True:
            try:
                code, out = cluster.command(*words)
            except subprocess.TimeoutExpired:
                code, out = 124, "the command did not end in 120 seconds"
            good = fits(expect, code, out, kept)
            if good or step["run"][1] not in READS or time.monotonic() > end:
                break
            time.sleep(0.5)
        if "keep" in step:
            kept[step["keep"]] = out
        show("$ " + " ".join(w if re.fullmatch(r"[\w./:=,@%+-]+", w) else f"'{w}'" for w in words), *shorter(out))
        if step.get("kind"):
            check(step["kind"], step["say"], good, f"exit {code}: {out}")
        elif not good:
            sys.exit(f"A step that prepares the test did not work: {step['say']}\nexit {code}: {out[-1500:]}")
        else:
            print(f"        {step['say']}", flush=True)


def main():
    here = Path(__file__).resolve().parent
    if found := list(problems(here)):
        sys.exit("\n".join(found))
    from cluster import finish
    from nodes import Nodes
    plan = json.loads((here / "steps.json").read_text())
    with Nodes(*(f"worker-{n}" for n in range(1, plan.get("nodes", 2) + 1))) as cluster:
        run(cluster, plan["steps"])
    finish("anything inside a container, and what the kubelet, the network and storage do. The nodes and pods only play their part.")


if __name__ == "__main__":
    main()
