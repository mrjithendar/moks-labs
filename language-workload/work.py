"""The workload in Python. python3 work.py FILE WARMUPS RUNS prints the milliseconds of each timed run, the result and the peak memory."""
import json
import sys
import time


def valid(o):
    return (isinstance(o, dict) and isinstance(o.get("customer"), str) and o["customer"] != ""
            and type(o.get("quantity")) is int and 1 <= o["quantity"] <= 1000
            and type(o.get("cents")) is int and 0 <= o["cents"] <= 10_000_000)


def work(path):
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    totals, orders, refused = {}, 0, 0
    for line in lines:
        if line == "":
            continue
        try:
            o = json.loads(line)
        except ValueError:
            refused += 1
            continue
        if not valid(o):
            refused += 1
            continue
        orders += 1
        t = totals.setdefault(o["customer"], [0, 0])
        t[0] += 1
        t[1] += o["quantity"] * o["cents"]
    top = sorted(totals.items(), key=lambda kv: (-kv[1][1], kv[0]))[:10]
    return json.dumps({"orders": orders, "refused": refused, "customers": len(totals),
                       "top": [{"customer": c, "orders": n, "cents": s} for c, (n, s) in top]}, separators=(",", ":"), ensure_ascii=False)


def main():
    path, warmups, runs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    result, times = "", []
    for i in range(warmups + runs):
        start = time.perf_counter_ns()
        result = work(path)
        if i >= warmups:
            times.append((time.perf_counter_ns() - start) / 1e6)
    print(" ".join(f"{t:.3f}" for t in times))
    print(result)
    with open("/proc/self/status") as f:  # peak memory in kB, as the kernel counted it
        print(next(line.split()[1] for line in f if line.startswith("VmHWM")))


main()
