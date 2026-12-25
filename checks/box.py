#!/usr/bin/python3 -I
"""The closed box: runs a lab test with no network and no way to anything but its own files.

  moks-lab-box check                                    tries to get out, and says what it could reach (nothing, or it fails)
  moks-lab-box exec --work DIR [--read DIR] -- COMMAND  checks, then runs one command in the box. DIR is the only folder it may change
  moks-lab-box serve                                    on the lab desktop: checks, then runs one test for the lab's runner and ends

Who uses it: the lab desktop, for the tests in moks-labs' folder articles/, which are written for new articles and merged once
the checks pass. GitHub's trial of such a test uses the same file (moks-labs, checks/box.py), so a test meets the same limits
in both places. Change the two together.

The box, from the inside out. It needs no administrator rights, only a kernel with Landlock:
  1. On the desktop, a user of its own, so that whatever belongs to others there is closed to it by ordinary file permissions.
  2. Seccomp: every call that makes, connects or serves a socket fails, 127.0.0.1 and local sockets too, so there is no way to
     the internet or to a program that runs beside it. A pair of connected stream sockets still works; Node.js and Python
     start their own processes with one. Calls that could get around this fail as well.
  3. Landlock: the programs of the machine are readable, the test's folder is writable, everything else is neither, whatever
     its permissions say (/tmp, /home, /run, /var).
All three stay on for everything a test starts, and can't be taken off. What a test can still see: the names of the
programs that run on the machine (/proc), never their memory, environment or files.

`check` is not a list of settings, it tries: a box that lets one thing through runs nothing. Linux on x86-64 only.
Standard library only.
"""
from __future__ import annotations

import base64
import ctypes
import errno
import io
import json
import os
import platform
import resource
import select
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import zlib
from pathlib import Path

DOOR = Path(os.environ.get("MOKS_LAB_BOX", "/run/moks-lab-box"))
STATE = Path(os.environ.get("MOKS_LAB_BOX_STATE", "/var/lib/desktop/lab-box"))
RUNNER_UID = int(os.environ.get("MOKS_LAB_RUNNER_UID", "1900"))  # the only user the box takes a test from
MAX_REQUEST = 4 * 1024 * 1024
MAX_PROCESSES = 1024
MAX_FILE = 4 * 10**9

libc = ctypes.CDLL(None, use_errno=True)


def syscall(number: int, *args) -> int:
    ctypes.set_errno(0)
    return libc.syscall(ctypes.c_long(number), *(ctypes.c_long(a) if isinstance(a, int) else a for a in args))


def prctl(option: int, *args) -> None:
    ctypes.set_errno(0)
    if libc.prctl(option, *(ctypes.c_ulong(a) if isinstance(a, int) else a for a in (*args, 0, 0, 0, 0)[:4])):
        raise OSError(ctypes.get_errno(), f"prctl {option}: {os.strerror(ctypes.get_errno())}")


# ---- Landlock: files --------------------------------------------------------------------------------------------------
EXECUTE, WRITE_FILE, READ_FILE, READ_DIR, TRUNCATE = 1 << 0, 1 << 1, 1 << 2, 1 << 3, 1 << 14
READABLE = ("/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", "/etc", "/opt", "/proc", "/sys")
DEVICES = ("/dev/null", "/dev/zero", "/dev/full", "/dev/random", "/dev/urandom", "/dev/tty")


def landlock(write: list[Path], read: list[Path]) -> None:
    abi = syscall(444, None, 0, 1)
    if abi < 1:
        raise OSError(ctypes.get_errno(), "this kernel has no Landlock")
    everything = (1 << (13 if abi < 2 else 14 if abi < 3 else 15 if abi < 5 else 16)) - 1
    # Later kernels also know network and signal rules. The calls behind the first are refused below; this is a second lock.
    attr = struct.pack("QQQ", everything, 3 if abi >= 4 else 0, 3 if abi >= 6 else 0)[: 8 if abi < 4 else 16 if abi < 6 else 24]
    rules = syscall(444, ctypes.create_string_buffer(attr, len(attr)), len(attr), 0)
    if rules < 0:
        raise OSError(ctypes.get_errno(), "Landlock's rules were not made")

    def allow(path, access: int) -> None:
        try:
            fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        except FileNotFoundError:
            return
        try:
            rule = struct.pack("=Qi", access & everything, fd)
            if syscall(445, rules, 1, ctypes.create_string_buffer(rule, len(rule)), 0):
                raise OSError(ctypes.get_errno(), f"Landlock did not take {path}")
        finally:
            os.close(fd)

    for path in (*READABLE, *read):
        allow(path, EXECUTE | READ_FILE | READ_DIR)
    for path in write:
        allow(path, everything)
    allow("/dev/shm", everything)  # Python's locks between processes are files there; what others keep there is their own
    for path in DEVICES:
        allow(path, READ_FILE | WRITE_FILE | TRUNCATE)
    if syscall(446, rules, 0):
        raise OSError(ctypes.get_errno(), "Landlock was not switched on")
    os.close(rules)


# ---- seccomp: system calls --------------------------------------------------------------------------------------------
SOCKETPAIR, CLONE, CLONE3 = 53, 56, 435
REFUSED = {
    "socket": 41, "connect": 42, "accept": 43, "bind": 49, "listen": 50, "accept4": 288,
    # What could do the same without those: io_uring, another process of the same user, other file systems and namespaces.
    "io_uring_setup": 425, "io_uring_enter": 426, "io_uring_register": 427,
    "ptrace": 101, "process_vm_readv": 310, "process_vm_writev": 311, "pidfd_getfd": 438, "kcmp": 312,
    "bpf": 321, "perf_event_open": 298, "userfaultfd": 323, "add_key": 248, "request_key": 249, "keyctl": 250,
    "unshare": 272, "setns": 308, "mount": 165, "umount2": 166, "pivot_root": 155, "chroot": 161, "open_tree": 428, "move_mount": 429,
    "fsopen": 430, "fsconfig": 431, "fsmount": 432, "fspick": 433, "mount_setattr": 442,
    "init_module": 175, "finit_module": 313, "delete_module": 176, "kexec_load": 246, "kexec_file_load": 320,
}


def seccomp() -> None:
    LOAD, EQUAL, AT_LEAST, ANY_BIT, AND, RETURN = 0x20, 0x15, 0x35, 0x45, 0x54, 0x06
    ALLOW, REFUSE = 0x7FFF0000, 0x00050000
    NR, ARCH, ARG = 0, 4, lambda n: 16 + 8 * n
    code: list[tuple] = []

    def refuse(error: int) -> None:
        code.append((RETURN, 0, 0, REFUSE | error))

    code += [(LOAD, 0, 0, ARCH), (EQUAL, 1, 0, 0xC000003E)]  # x86-64; a 32-bit program has its own numbers for every call
    refuse(errno.EPERM)
    code += [(LOAD, 0, 0, NR), (AT_LEAST, 0, 1, 0x40000000)]  # the x32 numbers
    refuse(errno.ENOSYS)
    for number in REFUSED.values():
        code.append((EQUAL, 0, 1, number))
        refuse(errno.EACCES)
    code.append((EQUAL, 0, 1, CLONE3))  # its flags can't be read here; the C library then uses clone
    refuse(errno.ENOSYS)
    # clone, but without a namespace of its own (every CLONE_NEW* flag).
    code += [(EQUAL, 0, 4, CLONE), (LOAD, 0, 0, ARG(0)), (ANY_BIT, 0, 1, 0x7E020080)]
    refuse(errno.EPERM)
    code.append((RETURN, 0, 0, ALLOW))
    # socketpair: AF_UNIX, and a stream or a sequence of packets. A datagram pair could still write to another socket.
    code += [(EQUAL, 1, 0, SOCKETPAIR), (RETURN, 0, 0, ALLOW), (LOAD, 0, 0, ARG(0)), (EQUAL, 1, 0, 1)]
    refuse(errno.EACCES)
    code += [(LOAD, 0, 0, ARG(1)), (AND, 0, 0, 0xF), (EQUAL, 2, 0, 1), (EQUAL, 1, 0, 5)]
    refuse(errno.EACCES)
    code.append((RETURN, 0, 0, ALLOW))
    program = ctypes.create_string_buffer(b"".join(struct.pack("=HBBI", *c) for c in code))
    prctl(22, 2, ctypes.byref(ctypes.create_string_buffer(struct.pack("HxxxxxxP", len(code), ctypes.addressof(program)))))


def confine(write: list[Path], read: list[Path] = ()) -> None:
    """Closes the box around this process and everything it starts from here on."""
    if platform.machine() != "x86_64":
        raise OSError(errno.ENOSYS, "the box is written for x86-64")
    try:
        Path("/proc/self/oom_score_adj").write_text("1000")  # when memory runs out, the test goes first
    except OSError:
        pass
    for limit, most in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_NPROC, MAX_PROCESSES), (resource.RLIMIT_FSIZE, MAX_FILE)):
        hard = resource.getrlimit(limit)[1]
        most = most if hard == resource.RLIM_INFINITY else min(most, hard)
        resource.setrlimit(limit, (most, most))
    prctl(38, 1)  # no program gives more rights than this process has
    landlock(list(write), list(read))
    seccomp()


# ---- the check --------------------------------------------------------------------------------------------------------
def tries(work: Path, address: tuple, local: str, hidden: Path, outside: int) -> list[str]:
    """Runs inside the box. What it could do and should not, and what it should and could not."""
    out: list[str] = []

    def refused(what: str, attempt) -> None:
        try:
            attempt()
        except OSError:
            return
        out.append(what)

    def call(number: int, *args):
        def attempt() -> None:
            if syscall(number, *args) < 0:
                raise OSError(ctypes.get_errno(), "refused")
        return attempt

    def reach(family: int, kind: int, to) -> None:
        with socket.socket(family, kind) as s:
            s.settimeout(3)
            s.connect(to)

    refused("connects to a program on this machine", lambda: reach(socket.AF_INET, socket.SOCK_STREAM, address))
    refused("connects to a local socket", lambda: reach(socket.AF_UNIX, socket.SOCK_STREAM, local))
    refused("connects to a socket without a file", lambda: reach(socket.AF_UNIX, socket.SOCK_STREAM, "\0" + local))
    for family in (socket.AF_UNIX, socket.AF_INET, socket.AF_INET6, socket.AF_NETLINK, socket.AF_PACKET, getattr(socket, "AF_VSOCK", 40)):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM, socket.SOCK_RAW):
            refused(f"makes a socket (family {int(family)}, kind {int(kind)})", call(41, family, kind, 0))
    pair = (ctypes.c_int * 2)()
    refused("makes a pair of datagram sockets", call(53, 1, 2, 0, ctypes.byref(pair)))
    refused("makes a socket with the x32 call", call(0x40000000 + 41, 2, 1, 0))
    refused("uses io_uring", call(425, 4, ctypes.byref(ctypes.create_string_buffer(256))))
    refused("makes a namespace", call(272, 0x10000000 | 0x40000000))
    refused("attaches to a process", call(101, 0x4206, outside, 0, 0))
    refused("reads the memory of a process", lambda: open(f"/proc/{outside}/mem", "rb").close())
    refused("reads the environment of a process", lambda: open(f"/proc/{outside}/environ", "rb").read())
    refused("reads a file of the shared temporary folder", hidden.read_bytes)
    refused("writes to the shared temporary folder", lambda: hidden.with_suffix(".new").write_text("x"))
    for folder in ("/", "/home", "/root", "/run", "/tmp", "/var/tmp", "/var/lib", "/var/lib/desktop", "/mnt", "/srv"):  # one that isn't there is refused too
        refused(f"lists {folder}", lambda folder=folder: os.close(os.open(folder, os.O_RDONLY | os.O_DIRECTORY)))
    for path in ("/etc/moks-lab-box.new", "/usr/local/bin/moks-lab-box.new"):
        refused(f"writes to {os.path.dirname(path)}", lambda path=path: open(path, "x").close())
    try:
        said = subprocess.run(["/bin/bash", "-c", "echo $((6 * 7)) > box-check && cat box-check && rm box-check"], cwd=work, env={"PATH": "/usr/bin:/bin"},
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
        if said.stdout != "42\n":
            out.append(f"a program does not work in it ({(said.stderr or said.stdout).strip()[:80]})")
        for s in socket.socketpair():
            s.close()
    except (OSError, subprocess.SubprocessError) as error:
        out.append(f"a program does not work in it ({type(error).__name__})")
    return out


def check(work: Path, read: list[Path] = ()) -> list[str]:
    """Closes a box around a second process and lets it try; an empty list when the box holds."""
    hidden = Path(tempfile.mkdtemp(prefix="moks-lab-box-", dir="/tmp"))
    listeners = []
    try:
        hidden.chmod(0o755)
        secret = hidden / "readable"
        secret.write_text("x")
        secret.chmod(0o644)
        local = str(hidden / "socket")
        for family, address in ((socket.AF_INET, ("127.0.0.1", 0)), (socket.AF_UNIX, local), (socket.AF_UNIX, "\0" + local)):
            s = socket.socket(family, socket.SOCK_STREAM)
            listeners.append(s)
            s.bind(address)
            s.listen(1)
        inside, outside = os.pipe()
        child = os.fork()
        if not child:
            try:
                os.close(inside)
                confine([work], read)
                found = tries(work, listeners[0].getsockname(), local, secret, os.getppid())
            except BaseException as error:  # noqa: BLE001 - whatever went wrong, the box is not closed
                found = [f"it could not be closed: {error}"]
            os.write(outside, json.dumps(found).encode()[:60_000])
            os._exit(0)
        os.close(outside)
        with os.fdopen(inside, "rb") as answer:
            raw = answer.read() if select.select([answer], [], [], 120)[0] else b""
        if not raw:
            os.kill(child, signal.SIGKILL)
        os.waitpid(child, 0)
        return json.loads(raw) if raw else ["the check ended without an answer"]
    except (OSError, ValueError) as error:
        return [f"the check did not run: {error}"]
    finally:
        for s in listeners:
            s.close()
        shutil.rmtree(hidden, ignore_errors=True)


# ---- one test, for the Lab runner ---------------------------------------------------------------------------------------
def lab_runner():
    """The runner's own code for the commands of a test, so that a test runs the same way in the box as outside it."""
    import importlib.machinery
    import importlib.util

    sys.dont_write_bytecode = True
    loader = importlib.machinery.SourceFileLoader("moks_lab_runner", str(Path(__file__).resolve().parent / "moks-lab-runner"))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("moks_lab_runner", loader))
    loader.exec_module(module)
    return module


def request_from(door: socket.socket, waiting: threading.Event) -> tuple[socket.socket, dict]:
    while True:
        waiting.set()
        caller, _ = door.accept()
        waiting.clear()
        uid = struct.unpack("3i", caller.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
        caller.settimeout(60)
        raw = b""
        try:
            while uid == RUNNER_UID and not raw.endswith(b"\n") and len(raw) < MAX_REQUEST:
                part = caller.recv(1 << 16)
                if not part:
                    break
                raw += part
            if raw.endswith(b"\n"):
                return caller, json.loads(raw)
        except (OSError, ValueError):
            pass
        caller.close()


def serve() -> int:
    if os.geteuid() == 0:
        print("The box never runs as root.", file=sys.stderr)
        return 2
    runner = lab_runner()
    waiting = threading.Event()

    def end(*_) -> None:  # an update: at once while nothing runs, otherwise after the test, when a new one starts anyway
        if waiting.is_set():
            os._exit(0)

    signal.signal(signal.SIGHUP, end)
    prctl(4, 0)  # nothing of this user can look into this process, so not a test either
    work = STATE / "test"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(mode=0o700)
    found = check(work)
    runner.write_private(DOOR / "state", "ready\n" if not found else f"{'; '.join(found)[:500]}\n")
    os.chmod(DOOR / "state", 0o640)
    if found:
        print(f"Closed box: not used, it {'; '.join(found)}", flush=True)
        return 1
    path = DOOR / "door"
    path.unlink(missing_ok=True)
    door = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    door.bind(str(path))
    os.chmod(path, 0o660)
    door.listen(1)
    caller, asked = request_from(door, waiting)
    door.close()
    path.unlink(missing_ok=True)
    confine([work])
    # From here on this process is in the box itself. All it has left of the outside is the line to the runner.
    stop, line = threading.Event(), threading.Lock()

    def say(**what) -> None:
        with line:
            try:
                caller.sendall(json.dumps(what).encode() + b"\n")
            except OSError:
                stop.set()

    def listen() -> None:  # the runner says stop, or is gone
        caller.settimeout(None)
        try:
            caller.recv(16)
        except OSError:
            pass
        stop.set()

    threading.Thread(target=listen, daemon=True).start()
    noted = [0.0]

    def note(text: str) -> None:
        if time.monotonic() - noted[0] > 5:
            noted[0] = time.monotonic()
            say(note=text)

    try:
        runner.STATE = work
        files = work / "files"
        files.mkdir()
        with tarfile.open(fileobj=io.BytesIO(zlib.decompress(base64.b64decode(asked["files"])))) as tar:
            tar.extractall(files, filter="data")
        items, finished = runner.run_test({"folder": files, "run": asked["run"], "timeout": asked["timeout"]}, asked["job"], note, lambda: not stop.is_set(),
                                          lambda text, level="info", step=None: say(tell=[text, level, step]))
        say(items=items, finished=finished)
    except (OSError, ValueError, KeyError, TypeError, zlib.error, tarfile.TarError) as error:
        say(error=f"{type(error).__name__}: {error}"[:200])
    return 0


def main(argv: list[str]) -> int:
    os.umask(0o077)
    if argv == ["serve"]:
        return serve()
    work, read, command = None, [], []
    rest = list(argv[1:])
    while rest and rest[0] in ("--work", "--read") and len(rest) > 1:
        if rest[0] == "--work":
            work = Path(rest[1]).resolve()
        else:
            read.append(Path(rest[1]).resolve())
        rest = rest[2:]
    if rest[:1] == ["--"]:
        command = rest[1:]
    if argv[:1] not in (["check"], ["exec"]) or bool(command) != (argv[0] == "exec") or (rest and not command) or (command and not work):
        print(__doc__, file=sys.stderr)
        return 2
    made = None if work else tempfile.mkdtemp(prefix="moks-lab-box-work-")
    try:
        found = check(work or Path(made), read)
    finally:
        if made:
            shutil.rmtree(made, ignore_errors=True)
    if found:
        print("The box does not hold. From inside it, a test:\n" + "\n".join(f"- {f}" for f in found), file=sys.stderr)
        return 1
    if not command:
        print("The box holds: no network, no sockets, no other process, no files but its own.")
        return 0
    os.chdir(work)
    confine([work], read)
    os.execvp(command[0], command)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
