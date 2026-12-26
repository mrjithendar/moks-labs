"""An investigation as a LangGraph state machine.

    triage -+-> plan <-> act -+-> report
            |    |            |
            +----+-> rules ---+

The model only proposes the next calls. Without a model, or when it fails, the run takes `rules`, so a report always comes
out. The graph decides what happens next and nothing else: limits, checks and evidence live in the Executor.
"""
from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from tools import Executor

MAX_ROUNDS = 4
Planner = Callable[[str, dict, list[str]], Awaitable[str]]  # question, evidence, refused calls -> JSON


class State(TypedDict, total=False):
    """Only what routing needs. There is no message list: the evidence is in the Executor."""
    namespace: str
    round: int
    calls: list[dict]
    use_rules: bool
    finished: bool
    report: dict


def verified(claims: Any, evidence: dict) -> list[dict]:
    """Keeps a claim only if it names evidence that this run collected. That shows where it came from, not that it's true."""
    kept = []
    for claim in claims if isinstance(claims, list) else []:
        refs = [r for r in claim.get("evidence", []) if r in evidence] if isinstance(claim, dict) else []
        if refs and claim.get("text"):
            kept.append({"text": str(claim["text"]), "evidence": refs})
    return kept


def build(executor: Executor, question: str, planner: Planner | None):
    notes: list[str] = []
    claims: list[Any] = []

    async def triage(state: State) -> dict:
        await executor.call("list_pods", {"namespace": state["namespace"]}, "what is affected")
        return {}

    async def plan(state: State) -> dict:
        number = state.get("round", 0) + 1
        if number > MAX_ROUNDS:
            return {"calls": [], "finished": True}
        try:
            decided = json.loads(await planner(question, executor.evidence, executor.rejected))
            calls = [c for c in decided.get("tool_calls", []) if isinstance(c, dict)]
        except Exception as exc:  # a model that fails or answers nonsense ends the planning, not the run
            notes.append(f"planning stopped: {type(exc).__name__}; fixed rules took over")
            return {"use_rules": True}
        claims[:] = decided.get("claims") or claims
        return {"round": number, "calls": calls, "finished": not calls or decided.get("done") is True}

    async def act(state: State) -> dict:
        new = [await executor.call(str(c.get("tool")), c.get("args") if isinstance(c.get("args"), dict) else {}, c.get("purpose")) for c in state["calls"]]
        return {"finished": state.get("finished", False) or not any(new)}  # nothing new: another round won't help

    async def rules(state: State) -> dict:
        namespace = state["namespace"]
        pods = next((e["data"] for e in executor.evidence.values() if e["tool"] == "list_pods"), [])
        for pod in (p for p in pods if p["status"] != "Running"):
            await executor.call("pod_logs", {"namespace": namespace, "pod": pod["name"]}, "why it stops")
        await executor.call("recent_changes", {"namespace": namespace}, "what changed")
        return {}

    async def report(state: State) -> dict:
        return {"report": {"question": question, "mode": "rules" if state.get("use_rules") or planner is None else "model",
                           "claims": verified(claims, executor.evidence), "evidence": executor.evidence, "refused": executor.rejected, "notes": notes}}

    graph = StateGraph(State)
    for name, node in (("triage", triage), ("plan", plan), ("act", act), ("rules", rules), ("report", report)):
        graph.add_node(name, node)
    graph.add_edge(START, "triage")
    graph.add_conditional_edges("triage", lambda s: "plan" if planner else "rules", ["plan", "rules"])
    graph.add_conditional_edges("plan", lambda s: "rules" if s.get("use_rules") else "act" if s.get("calls") else "report", ["rules", "act", "report"])
    graph.add_conditional_edges("act", lambda s: "report" if s.get("finished") else "plan", ["report", "plan"])
    graph.add_edge("rules", "report")
    graph.add_edge("report", END)
    return graph.compile()


async def investigate(question: str, namespace: str, planner: Planner | None = None, executor: Executor | None = None) -> dict:
    compiled = build(executor or Executor({namespace}), question, planner)
    # plan and MAX_ROUNDS already bound every path. This only catches a mistake in the graph.
    out = await compiled.ainvoke({"namespace": namespace}, {"recursion_limit": 2 * MAX_ROUNDS + 8})
    return out["report"]
