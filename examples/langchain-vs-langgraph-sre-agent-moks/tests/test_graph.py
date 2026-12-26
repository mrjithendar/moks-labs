"""Run: python -m unittest discover -s tests"""
import asyncio
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from graph import MAX_ROUNDS, investigate  # noqa: E402
from planner import broken, scripted  # noqa: E402
from tools import Executor  # noqa: E402


def run(planner, executor=None):
    return asyncio.run(investigate("Why does payments keep restarting?", "shop", planner, executor))


class Investigation(unittest.TestCase):
    def test_a_claim_without_evidence_is_dropped(self):
        report = run(scripted)
        self.assertEqual([c["evidence"] for c in report["claims"]], [["E2"], ["E3"]])

    def test_a_namespace_out_of_scope_is_refused(self):
        report = run(scripted)
        self.assertEqual(report["refused"], ["pod_logs: namespace kube-system is out of scope"])
        self.assertNotIn("kube-system", json.dumps(report["evidence"]))

    def test_a_model_that_fails_still_gives_a_report(self):
        report = run(broken)
        self.assertEqual(report["mode"], "rules")
        self.assertIn("PAYMENT_MODE", json.dumps(report["evidence"]))

    def test_it_works_without_a_model(self):
        self.assertEqual([e["tool"] for e in run(None)["evidence"].values()], ["list_pods", "pod_logs", "recent_changes"])

    def test_a_model_that_never_stops_is_stopped(self):
        rounds = []

        async def endless(question, evidence, rejected):
            rounds.append(1)
            return json.dumps({"tool_calls": [{"tool": "pod_logs", "args": {"namespace": "shop", "pod": f"pod-{len(rounds)}"}}]})

        run(endless, Executor({"shop"}, max_calls=100))
        self.assertEqual(len(rounds), MAX_ROUNDS)

    def test_bad_arguments_never_reach_a_tool(self):
        executor = Executor({"shop"})
        self.assertIsNone(asyncio.run(executor.call("pod_logs", {"namespace": "shop", "pod": "a", "command": "rm"})))
        self.assertEqual((executor.evidence, executor.rejected), ({}, ["pod_logs: extra_forbidden"]))


if __name__ == "__main__":
    unittest.main()
