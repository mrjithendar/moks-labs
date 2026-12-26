"""The capacity around the model, the deadline and the lock file. Needs pytest and pytest-asyncio, and no web framework or model."""
import asyncio
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from engine import Expired, Gate, Overloaded  # noqa: E402


def test_overload_is_a_clear_refusal():
    release = threading.Event()
    gate = Gate(1, 0)
    gate.submit(lambda w: release.wait(5))
    with pytest.raises(Overloaded):
        gate.submit(lambda w: None)
    release.set()


async def test_a_cancelled_caller_does_not_free_a_running_slot():
    release = threading.Event()
    gate = Gate(1, 0)
    future = gate.submit(lambda w: release.wait(5))
    waiter = asyncio.ensure_future(asyncio.shield(asyncio.wrap_future(future)))
    await asyncio.sleep(0)
    waiter.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiter
    assert gate.held == 1  # the caller left, the CPU is still busy
    with pytest.raises(Overloaded):
        gate.submit(lambda w: None)
    release.set()
    await asyncio.wrap_future(future)
    for _ in range(100):
        if gate.held == 0:
            break
        await asyncio.sleep(0.01)
    assert gate.held == 0
    gate.submit(lambda w: None).result(5)


def test_work_past_its_deadline_never_starts():
    release = threading.Event()
    gate = Gate(1, 1)
    ran = []
    gate.submit(lambda w: release.wait(5))
    deadline = time.monotonic() - 1

    def late(waited):
        if time.monotonic() > deadline:
            raise Expired()
        ran.append(1)
    f = gate.submit(late)
    release.set()
    with pytest.raises(Expired):
        f.result(5)
    assert ran == []


def test_shutdown_refuses_new_work_and_finishes_what_it_accepted():
    done = []
    gate = Gate(1, 1)
    gate.submit(lambda w: (time.sleep(0.05), done.append(1)))
    gate.close()
    assert done == [1]
    with pytest.raises(Overloaded):
        gate.submit(lambda w: None)


def test_a_deadline_stops_between_batches(tmp_path):
    from engine import Model

    class Encoder:
        def __init__(self):
            self.batches = 0

        def predict(self, pairs, **kw):
            self.batches += 1
            time.sleep(0.03)
            return [0.0] * len(pairs)

    class Tok:
        def __call__(self, text, **kw):
            return {"input_ids": [0]}

        def num_special_tokens_to_add(self, pair):
            return 3

    m = Model(str(tmp_path), 1, 1)
    m._encoder, m._tokenizer, m._identity = Encoder(), Tok(), None
    with pytest.raises(Expired):
        m.score("q", [(str(i), "t") for i in range(50)], time.monotonic() + 0.05)
    assert m._encoder.batches < 50


def test_a_missing_lock_file_refuses_to_load(tmp_path):
    from engine import Model, ModelError

    with pytest.raises(ModelError):
        Model(str(tmp_path), 1, 1).load()


def test_fetching_detects_a_tampered_file(tmp_path):
    import fetch_model

    (tmp_path / "f").write_bytes(b"weights")
    with pytest.raises(SystemExit):
        fetch_model.verify({"files": {"f": "0" * 64}}, tmp_path)
