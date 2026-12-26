import asyncio
import contextvars
import re
import sys
import threading
from types import SimpleNamespace

print("python", sys.version.split()[0])
fails = 0


def check(ok, text, seen=""):
    global fails
    if ok:
        print("ok     ", text)
    else:
        fails += 1
        print("NOT OK ", text, "| seen:", seen)


# Stand-in for OpenTelemetry's current-span context variable (OTel keeps it in a contextvar).
current_span = contextvars.ContextVar("current_span", default=None)


class Crew:
    def kickoff(self):
        # runs in the worker thread; reports which span it sees as parent and which thread it is on
        return (current_span.get(), threading.current_thread() is not threading.main_thread())


crew = Crew()


async def main():
    loop = asyncio.get_running_loop()
    token = current_span.set("crew-span")
    try:
        # article: fut = loop.run_in_executor(None, crew.kickoff)
        fut = loop.run_in_executor(None, crew.kickoff)
        r1 = await asyncio.wait_for(fut, 20)

        r2 = await asyncio.wait_for(asyncio.to_thread(crew.kickoff), 20)

        # article: ctx = contextvars.copy_context(); fut = loop.run_in_executor(None, ctx.run, crew.kickoff)
        ctx = contextvars.copy_context()
        fut = loop.run_in_executor(None, ctx.run, crew.kickoff)
        r3 = await asyncio.wait_for(fut, 20)
    finally:
        current_span.reset(token)
    return r1, r2, r3


r1, r2, r3 = asyncio.run(main())
check(r1[1] and r1[0] is None, "run_in_executor does not copy contextvars: the worker thread sees no current span", r1)
check(r2[1] and r2[0] == "crew-span", "asyncio.to_thread copies the context into the worker thread", r2)
check(r3[1] and r3[0] == "crew-span", "copy_context() + run_in_executor(None, ctx.run, crew.kickoff) carries the span into the worker", r3)

# Token snippet, copied from the article with stand-in objects.
spec = SimpleNamespace(model="alias-model")
usage = SimpleNamespace(model="real-model", input_tokens=100, cache_read_tokens=40,
                        cache_write_tokens=10, output_tokens=25)
agent = "researcher"
genai = {
    "gen_ai.operation.name": "chat",
    "gen_ai.request.model": spec.model,
    "gen_ai.response.model": usage.model,
    "gen_ai.usage.input_tokens": (usage.input_tokens + usage.cache_read_tokens
                                  + usage.cache_write_tokens),
    "gen_ai.usage.output_tokens": usage.output_tokens,
    "gen_ai.usage.cache_read.input_tokens": usage.cache_read_tokens,
    "gen_ai.usage.cache_write.input_tokens": usage.cache_write_tokens,
    "gen_ai.agent.name": agent,
}
check(genai["gen_ai.usage.input_tokens"] == 150, "input_tokens includes cache-read and cache-write tokens", genai["gen_ai.usage.input_tokens"])
check(genai["gen_ai.usage.cache_read.input_tokens"] == 40 and genai["gen_ai.usage.cache_write.input_tokens"] == 10,
      "cache read/write counts are still recorded separately")

# Redaction filter: drop any key containing prompt, messages or response.
words = ("prompt", "messages", "response")


def kept(attrs):
    return {k: v for k, v in attrs.items() if not any(w in k for w in words)}


after = kept(genai)
check("gen_ai.response.model" not in after, "a key-word filter (prompt/messages/response) drops gen_ai.response.model", sorted(after))
check("gen_ai.input.messages" not in kept({"gen_ai.input.messages": "x"}), "the same filter drops gen_ai.input.messages")
check("gen_ai.usage.input_tokens" in after and "gen_ai.request.model" in after, "the other GenAI metadata keys survive the filter")

# Collector regex: OTTL string "^gen_ai\\.(prompt|completion)\\.[0-9]+\\..*" unescapes to this.
pat = re.compile(r"^gen_ai\.(prompt|completion)\.[0-9]+\..*")
yes = ["gen_ai.prompt.0.content", "gen_ai.completion.12.role", "gen_ai.prompt.3.role"]
no = ["gen_ai.prompt", "gen_ai.usage.input_tokens", "gen_ai.input.messages", "gen_ai.prompt.x.content", "x.gen_ai.prompt.0.content"]
bad_yes = [k for k in yes if not pat.match(k)]
bad_no = [k for k in no if pat.match(k)]
check(not bad_yes and not bad_no, "the delete_matching_keys regex matches numbered gen_ai.prompt/completion keys only", (bad_yes, bad_no))

sys.exit(1 if fails else 0)
