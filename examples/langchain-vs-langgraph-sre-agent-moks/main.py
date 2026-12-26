"""Run: python main.py [model | broken | rules]"""
import asyncio
import json
import sys

from graph import investigate
from planner import broken, scripted

PLANNERS = {"model": scripted, "broken": broken, "rules": None}

if __name__ == "__main__":
    how = sys.argv[1] if len(sys.argv) > 1 else "model"
    if how not in PLANNERS:
        raise SystemExit(__doc__)
    print(json.dumps(asyncio.run(investigate("Why does payments keep restarting?", "shop", PLANNERS[how])), indent=2))
