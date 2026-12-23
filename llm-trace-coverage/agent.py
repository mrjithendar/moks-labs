"""One run of a small agent with a pretend model, traced with the OpenTelemetry SDK. test.py starts it.

python3 agent.py RECORDING PROCESSOR FAILURE FOLDER

The model itself writes each call to calls.jsonl before it answers. That list, and not the tracing, says how many calls
there were. The spans go to spans.jsonl. Nothing leaves the machine.
"""
import contextvars
import json
import os
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIBRARY = os.environ.get("MOKS_LAB_OTEL", "/opt/moks-lab/opentelemetry-sdk-1.45.2")
sys.path.insert(0, LIBRARY)

from opentelemetry import trace  # noqa: E402 - the library's folder is known only now
from opentelemetry.sdk.trace import TracerProvider  # noqa: E402
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor, SpanExporter, SpanExportResult  # noqa: E402

STEPS, FAILS_AT, KILLED_AT = 10, (4, 8), 7
recording, processor, failure, folder = sys.argv[1:5]
folder = Path(folder)
threads = recording.startswith("threads")
model_calls = 0
counting = threading.Lock()


def append(name, record):
    """One write per line, straight to the file, so that a killed process loses none."""
    fd = os.open(folder / name, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, (json.dumps(record, separators=(",", ":")) + "\n").encode())
    finally:
        os.close(fd)


class ToFile(SpanExporter):
    def export(self, spans):
        for s in spans:
            append("spans.jsonl", {"name": s.name, "trace": format(s.context.trace_id, "032x"), "status": s.status.status_code.name, "attributes": dict(s.attributes or {})})
        return SpanExportResult.SUCCESS


class ToolError(Exception):
    pass


def model(call_id, step, attempt):
    """The pretend model: a fixed answer and fixed token counts, 10 milliseconds later."""
    global model_calls
    with counting:
        model_calls += 1
        last = failure == "killed" and model_calls == KILLED_AT
    late = failure == "timeout" and step in FAILS_AT and attempt == 1
    tokens = {"input": 100 + step, "output": 0 if late or last else 20 + step}
    append("calls.jsonl", {"id": call_id, "failed": late, **tokens})
    if last:
        os.kill(os.getpid(), signal.SIGKILL)
    time.sleep(0.01)
    if late:
        raise TimeoutError("the model did not answer in time")
    if failure == "malformed" and step in FAILS_AT and attempt == 1:
        return "not JSON", tokens
    return json.dumps({"tool": "look_up", "step": step}), tokens


def tool(step, attempt):
    if failure == "tool-error" and step in FAILS_AT and attempt == 1:
        raise ToolError("the tool failed")


def attributes(call_id, tokens=None):
    out = {"lab.call_id": call_id, "gen_ai.operation.name": "chat", "gen_ai.request.model": "pretend-model"}
    if tokens:
        out |= {"gen_ai.usage.input_tokens": tokens["input"], "gen_ai.usage.output_tokens": tokens["output"]}
    return out


def ask(tracer, step, attempt):
    """One model call, recorded in one of the ways that are compared, and its answer parsed."""
    call_id = f"step-{step:02d}-try-{attempt}"
    if recording == "after-parsing":  # the span is made once there is a usable answer
        start = time.time_ns()
        text, tokens = model(call_id, step, attempt)
        answer = json.loads(text)
        tracer.start_span("chat pretend-model", start_time=start, attributes=attributes(call_id, tokens)).end()
        return answer
    with tracer.start_as_current_span("chat pretend-model", attributes=attributes(call_id)) as span:  # around the call
        text, tokens = model(call_id, step, attempt)
        span.set_attributes(attributes(call_id, tokens))
    return json.loads(text)


def one_step(tracer, step):
    for attempt in (1, 2):
        try:
            ask(tracer, step, attempt)
            tool(step, attempt)
            return True
        except (TimeoutError, ValueError, ToolError):
            continue
    return False


provider = TracerProvider()  # it flushes at a normal exit by itself, which is the SDK's default
provider.add_span_processor((SimpleSpanProcessor if processor == "simple" else BatchSpanProcessor)(ToFile()))
tracer = provider.get_tracer("lab")
with tracer.start_as_current_span("agent run") as root:
    append("run.json", {"trace": format(root.get_span_context().trace_id, "032x")})
    if threads:
        with ThreadPoolExecutor(max_workers=4) as pool:
            work = []
            for step in range(1, STEPS + 1):
                if recording == "threads-context":  # hands the current span on to the thread
                    work.append(pool.submit(contextvars.copy_context().run, one_step, tracer, step))
                else:
                    work.append(pool.submit(one_step, tracer, step))
            done = sum(w.result() for w in work)
    else:
        done = sum(one_step(tracer, step) for step in range(1, STEPS + 1))
append("done.json", {"steps": done})
