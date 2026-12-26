"""Tools that read a made-up cluster, and the one path by which anything may call them."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

CLUSTER = {
    "shop": {
        "pods": [{"name": "payments-7d9c", "status": "CrashLoopBackOff", "restarts": 14}, {"name": "cart-5b7f", "status": "Running", "restarts": 0}],
        "logs": {"payments-7d9c": "fatal: invalid PAYMENT_MODE=lve (expected live or sandbox)", "cart-5b7f": "ready"},
        "changes": [{"what": "ConfigMap payments", "when": "12 minutes ago"}],
    }
}


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")
    namespace: str = Field(pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")


class PodArgs(Args):
    pod: str = Field(pattern=r"^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$")


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    args: type[Args]
    handler: Callable[[Any], Any]


SPECS = [
    ToolSpec("list_pods", "Pods of a namespace with their status and restarts.", Args, lambda a: CLUSTER[a.namespace]["pods"]),
    ToolSpec("pod_logs", "The last lines that a pod wrote.", PodArgs, lambda a: CLUSTER[a.namespace]["logs"].get(a.pod, "no such pod")),
    ToolSpec("recent_changes", "What changed in a namespace lately.", Args, lambda a: CLUSTER[a.namespace]["changes"]),
]


class Executor:
    """Every call goes through here: the allowed namespaces, the arguments, the budget and the record of what was asked.
    What it returns gets a number, and a report may state only what one of those numbers holds."""

    def __init__(self, allowed: set[str], max_calls: int = 8):
        self.allowed, self.max_calls = allowed, max_calls
        self.specs = {s.name: s for s in SPECS}
        self.evidence: dict[str, dict] = {}
        self.rejected: list[str] = []
        self._seen: set[str] = set()

    async def call(self, name: str, args: dict[str, Any], purpose: str | None = None) -> str | None:
        """The number of the new evidence, or None when the call was refused or brought nothing new."""
        spec = self.specs.get(name)
        if spec is None:
            return self._refuse(f"{name}: no such tool")
        if len(self.evidence) >= self.max_calls:
            return self._refuse(f"{name}: the budget is used up")
        try:
            checked = spec.args(**args)
        except ValidationError as exc:
            return self._refuse(f"{name}: {exc.errors()[0]['type']}")
        if checked.namespace not in self.allowed:
            return self._refuse(f"{name}: namespace {checked.namespace} is out of scope")
        key = f"{name} {checked.model_dump_json()}"
        if key in self._seen:
            return None
        self._seen.add(key)
        ref = f"E{len(self.evidence) + 1}"
        self.evidence[ref] = {"tool": name, "args": checked.model_dump(), "purpose": purpose, "data": spec.handler(checked)}
        return ref

    def _refuse(self, why: str) -> None:
        self.rejected.append(why)


def as_langchain_tools(call: Callable[[str, dict[str, Any], str | None], Awaitable[Any]]) -> dict[str, Any]:
    """The same tools for LangChain. The schema is plain JSON Schema on purpose: LangChain then passes the arguments on
    untouched, so the Executor stays the only one that checks them, and a bad call still reaches its record."""
    from langchain_core.tools import StructuredTool

    def wrap(spec: ToolSpec) -> StructuredTool:
        async def run(**args: Any) -> Any:
            return await call(spec.name, args, None)

        schema = spec.args.model_json_schema()
        schema["title"] = spec.name
        return StructuredTool.from_function(coroutine=run, name=spec.name, description=spec.description, args_schema=schema)

    return {s.name: wrap(s) for s in SPECS}
