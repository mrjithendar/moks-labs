"""Checks what one article says about Python error handling, with a made-up tea shop. See README.md."""
import asyncio
import os
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

wrong = 0


def check(what, ok, seen=""):
    global wrong
    wrong += not ok
    print("ok" if ok else "NOT OK", what, "" if ok else f"| seen: {seen!r}"[:400])


def raised(call):
    """The exception that a call ends with, or None."""
    try:
        call()
    except BaseException as e:
        return e


print("python", sys.version.split()[0])

# ---- raise from exc, and from None
LETTER = """
class OrderError(Exception): pass
try:
    int("two cups")
except ValueError as exc:
    raise OrderError("that is not a number of cups") from {}
"""


def traceback_of(source):
    return subprocess.run([sys.executable, "-c", source], capture_output=True, text=True, timeout=60).stderr


kept, hidden = traceback_of(LETTER.format("exc")), traceback_of(LETTER.format("None"))
check("from exc: the traceback shows both errors", "ValueError" in kept and "OrderError" in kept, kept)
check("from exc: it calls the first one the direct cause", "The above exception was the direct cause of the following exception:" in kept, kept)
check("from None: only the last error is left", "ValueError" not in hidden and "OrderError: that is not a number of cups" in hidden, hidden)


# ---- retries. A shop answers with a number, like an HTTP status
class Refused(Exception):
    def __init__(self, status, wait=None):
        super().__init__(f"the shop said {status}")
        self.status, self.wait = status, wait


class NoRetriesLeft(Exception):
    pass


class Purse:
    """The retries that one whole job may spend."""

    def __init__(self, coins):
        self.coins = coins


def pause(turn, shop_wait=None, luck=0.5):
    if shop_wait is not None and 0 <= shop_wait <= 30:
        return shop_wait
    return min(8, min(8, 0.5 * 2**turn) * (0.8 + 0.4 * luck))


def worth_repeating(problem, may_have_worked):
    if isinstance(problem, Refused) and problem.status == 429:
        return True
    passing = isinstance(problem, TimeoutError) or getattr(problem, "status", None) in (408, 409, 500, 502, 503, 504)
    return passing and not may_have_worked


def order(shop, *, tries=3, may_have_worked=False, purse=None, waits=None):
    turn = 1
    while True:
        try:
            return shop()
        except Exception as problem:
            if turn == tries or not worth_repeating(problem, may_have_worked):
                raise
            if purse is not None:
                if purse.coins == 0:
                    raise NoRetriesLeft from problem
                purse.coins -= 1
            if waits is not None:
                waits.append(pause(turn, getattr(problem, "wait", None)))
            turn += 1


class Shop:
    """Gives the planned answers in turn, the last one for ever."""

    def __init__(self, *plan):
        self.plan, self.visits = list(plan), 0

    def __call__(self):
        answer = self.plan[min(self.visits, len(self.plan) - 1)]
        self.visits += 1
        if isinstance(answer, BaseException):
            raise answer
        return answer


shop = Shop(Refused(503), Refused(503), "tea")
check("two answers of 503 and then a good one: the third attempt succeeds", order(shop) == "tea" and shop.visits == 3, shop.visits)
last = Refused(503)
shop = Shop(Refused(503), Refused(503), last, "too late")
check("503 for ever: three attempts in total, and the last error is raised as it is", raised(lambda: order(shop)) is last and shop.visits == 3, shop.visits)
shop = Shop(Refused(400))
check("a 400 is sent once", raised(lambda: order(shop)).status == 400 and shop.visits == 1, shop.visits)
shop = Shop(TimeoutError("no answer"))
check("a timeout is sent again when a second call does no harm", isinstance(raised(lambda: order(shop)), TimeoutError) and shop.visits == 3, shop.visits)
shop = Shop(TimeoutError("no answer"))
check("a timeout is sent once when the first call may have worked", isinstance(raised(lambda: order(shop, may_have_worked=True)), TimeoutError) and shop.visits == 1, shop.visits)
shop = Shop(Refused(429), "tea")
check("a 429 is sent again also then: it was refused before any work was done", order(shop, may_have_worked=True) == "tea", shop.visits)

middle = [pause(n) for n in range(1, 7)]
check("the wait doubles and stops at eight seconds: 1, 2, 4, 8, 8, 8", [round(w, 6) for w in middle] == [1, 2, 4, 8, 8, 8], middle)
check("jitter spreads a wait of 2 s from 1.6 to 2.4 s", (round(pause(2, luck=0), 6), round(pause(2, luck=1), 6)) == (1.6, 2.4), (pause(2, luck=0), pause(2, luck=1)))
waits = []
order(Shop(Refused(429, wait=2), Refused(429, wait=86400), "tea"), waits=waits)
check("Retry-After of 2 s wins, and one of a day is ignored", waits == [2, pause(2)], waits)

shop = Shop(Refused(503))
for _ in range(10):
    raised(lambda: order(shop))
check("ten calls to a dead shop without a budget: 30 requests", shop.visits == 30, shop.visits)
shop, purse = Shop(Refused(503)), Purse(3)


def job():
    for _ in range(10):
        try:
            order(shop, purse=purse)
        except Refused:
            pass  # this cup failed, the job goes on


end = raised(job)
check("the same job with three retries in all: 5 requests, then it ends", isinstance(end, NoRetriesLeft) and shop.visits == 5, (end, shop.visits))


# ---- a circuit breaker
class Closed(Exception):
    """The shutter is down: nobody was sent to the shop."""


class Shutter:
    now = 0.0  # a clock that the test moves by hand

    def __init__(self, limit=5, rest=60):
        self.limit, self.rest, self.bad, self.down_since, self.scout = limit, rest, 0, None, False

    async def send(self, errand):
        scouting = self.down_since is not None
        if scouting and (self.scout or self.now < self.down_since + self.rest):
            raise Closed
        self.scout = scouting
        try:
            answer = await errand()
        except Exception as problem:
            if worth_repeating(problem, False):
                self.bad += 1
                if scouting or self.bad >= self.limit:
                    self.down_since = self.now
            else:
                self.bad, self.down_since = 0, None  # a shop that says no is open
            raise
        else:
            self.bad, self.down_since = 0, None
            return answer
        finally:
            if scouting:
                self.scout = False


async def ends_with(work):
    try:
        await work
    except BaseException as e:
        return type(e).__name__
    return "fine"


async def circuit():
    sent = []

    def errand(answer):
        async def go():
            sent.append(1)
            await asyncio.sleep(0)
            if isinstance(answer, BaseException):
                raise answer
            return answer
        return go

    dead, good = errand(Refused(503)), errand("tea")
    s = Shutter()
    seen = [await ends_with(s.send(dead)) for _ in range(6)]
    check("five failures open the circuit, and the sixth call is not sent", seen == ["Refused"] * 5 + ["Closed"] and len(sent) == 5, (seen, len(sent)))
    s.now = 59
    check("after 59 seconds still nothing is sent", await ends_with(s.send(good)) == "Closed" and len(sent) == 5, len(sent))
    s.now = 60
    both = await asyncio.gather(ends_with(s.send(dead)), ends_with(s.send(good)))
    check("after 60 seconds exactly one probe is sent", sorted(both) == ["Closed", "Refused"] and len(sent) == 6, (both, len(sent)))
    s.now = 119
    check("a failed probe opens the circuit for another 60 seconds", await ends_with(s.send(good)) == "Closed", len(sent))
    s.now = 120
    again = [await ends_with(s.send(good)) for _ in range(3)]
    check("a good probe closes it", again == ["fine"] * 3, again)

    s = Shutter()
    for answer in (dead, dead, dead, dead, errand(Refused(400)), dead, dead):
        await ends_with(s.send(answer))
    check("a 400 counts as a sign of life: four failures, a 400 and two failures leave it closed", s.down_since is None, s.bad)

    s = Shutter(limit=1)
    await ends_with(s.send(dead))
    s.now = 60
    probe = asyncio.create_task(s.send(lambda: asyncio.sleep(30)))
    await asyncio.sleep(0)
    probe.cancel()
    first = await ends_with(probe)
    check("a cancelled probe doesn't block the circuit", (first, await ends_with(s.send(good))) == ("CancelledError", "fine"), first)


asyncio.run(circuit())


# ---- whose TimeoutError is it?
async def guess(brew, limit):
    try:
        await asyncio.wait_for(brew(), limit)
    except TimeoutError:
        return "the job's limit"


async def ask(brew, limit):
    try:
        async with asyncio.timeout(limit) as clock:
            await brew()
    except TimeoutError:
        return "the job's limit" if clock.expired() else "the step itself"


async def slow_brew():
    await asyncio.sleep(30)


async def impatient_brew():
    await asyncio.wait_for(asyncio.sleep(30), 0.05)


async def timeouts():
    return [await way(brew, 0.5) for way in (guess, ask) for brew in (slow_brew, impatient_brew)]


async def bare_wait_for():
    await asyncio.wait_for(asyncio.sleep(30), 0.01)


check("asyncio.wait_for() raises the built-in TimeoutError", type(raised(lambda: asyncio.run(bare_wait_for()))) is TimeoutError)
seen = asyncio.run(timeouts())
check("wait_for and except TimeoutError blame the job's limit for a step that gave up after 0.05 s", seen[:2] == ["the job's limit"] * 2, seen)
check("asyncio.timeout() and expired() tell the two apart", seen[2:] == ["the job's limit", "the step itself"], seen)

# ---- what except Exception does not see
check("CancelledError is a direct subclass of BaseException", asyncio.CancelledError.__bases__ == (BaseException,), asyncio.CancelledError.__bases__)
diary = []


async def waiter():
    try:
        await asyncio.sleep(30)
    except Exception:
        diary.append("except Exception")
    finally:
        diary.append("finally")


async def cancel_waiter():
    task = asyncio.create_task(waiter())
    await asyncio.sleep(0)
    task.cancel()
    return await ends_with(task)


end = asyncio.run(cancel_waiter())
check("a cancel passes except Exception, and finally still runs", (end, diary) == ("CancelledError", ["finally"]), (end, diary))


class CloseShop(Exception):
    pass


class FireAlarm(BaseException):
    pass


def serve(signal):
    try:
        raise signal
    except Exception:
        return "served something else"


check("a stop that is an Exception ends in the step's fallback", serve(CloseShop()) == "served something else")
check("a stop that is a BaseException gets through", isinstance(raised(lambda: serve(FireAlarm())), FireAlarm))

with warnings.catch_warnings(record=True) as told:
    warnings.simplefilter("always")
    space = {}
    exec(compile("def lost():\n    try:\n        raise ValueError\n    finally:\n        return 'nothing happened'\n", "lost.py", "exec"), space)
check("a return in finally throws the exception away", space["lost"]() == "nothing happened")
if sys.version_info >= (3, 14):
    check("from Python 3.14 the compiler warns about it", any(issubclass(w.category, SyntaxWarning) for w in told), [str(w.message) for w in told])
else:
    print("not checked: the compiler's warning about it needs Python 3.14")


# ---- the whole file or no file
def pour_in_place(menu, lines):
    with open(menu, "wb") as f:
        for line in lines:
            f.write(line)


def pour_beside(menu, lines):
    handle, beside = tempfile.mkstemp(dir=menu.parent)
    try:
        with open(handle, "wb") as f:
            for line in lines:
                f.write(line)
    except BaseException:
        os.unlink(beside)
        raise
    os.replace(beside, menu)


def torn(how):
    yield b"green tea, "
    raise how


for how in (ConnectionError(), KeyboardInterrupt(), asyncio.CancelledError()):
    name = type(how).__name__
    for write, expected in ((pour_in_place, b"green tea, "), (pour_beside, b"the old menu")):
        with tempfile.TemporaryDirectory() as folder:
            menu = Path(folder, "menu.txt")
            menu.write_bytes(b"the old menu")
            end = raised(lambda: write(menu, torn(how)))
            state = (end is how, menu.read_bytes(), len(os.listdir(folder)))
        said = "half a file is left" if write is pour_in_place else "the old file is whole, and nothing else is left"
        check(f"{write.__name__}, cut by {name}: {said}", state == (True, expected, 1), state)


# ---- several calls at once: two fail, one is slow
async def together():
    done = []

    async def cup(name, seconds, problem=None):
        await asyncio.sleep(seconds)
        if problem:
            raise problem
        done.append(name)
        return name

    def three():
        return cup("a", 0.01, ConnectionError("a")), cup("b", 0.02, ValueError("b")), cup("c", 0.2)

    first = None
    try:
        await asyncio.gather(*three())
    except Exception as e:
        first = type(e).__name__
    early = list(done)
    await asyncio.sleep(0.4)
    check("gather() shows the first error only, and the slow call runs on", (first, early, done) == ("ConnectionError", [], ["c"]), (first, early, done))

    done.clear()
    everything = await asyncio.gather(*three(), return_exceptions=True)
    check("gather(return_exceptions=True) gives all results and errors in one list", [type(x).__name__ for x in everything] == ["ConnectionError", "ValueError", "str"], everything)

    done.clear()
    lists = {}

    async def failing(problem):
        raise problem

    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(failing(ConnectionError("a")))
            group.create_task(failing(ValueError("b")))
            group.create_task(cup("c", 0.2))
    except* ConnectionError as e:
        lists["connection"] = len(e.exceptions)
    except* ValueError as e:
        lists["value"] = len(e.exceptions)
    await asyncio.sleep(0.4)
    check("TaskGroup with except* sorts the errors by type, and the slow call is cancelled", (lists, done) == ({"connection": 1, "value": 1}, []), (lists, done))


asyncio.run(together())

print("all statements hold" if not wrong else f"{wrong} statements don't hold")
sys.exit(1 if wrong else 0)
