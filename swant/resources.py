"""Cores and memory of a step.

cores: auto takes 80 % of the CPUs the machine leaves idle, max(1, floor(0.8 x (CPUs - 1-minute load average))), so
that a shared machine keeps room for others; a number in the configuration is used as given.  Work that runs in
parallel is also limited so that its estimated memory stays within half of the available memory.
"""

import contextlib
import ctypes
import functools
import math
import os
import re
import signal
import subprocess
import sys
import time
from multiprocessing import connection
from multiprocessing.context import ForkContext, ForkProcess
from threading import Thread

CORE_FRACTION = 0.8
MEMORY_FRACTION = 0.5
PR_SET_PDEATHSIG = 1  # linux/prctl.h


def usable_cpus():
    n = os.cpu_count() or 1
    try:
        n = min(n, len(os.sched_getaffinity(0)))
    except (AttributeError, OSError):
        pass
    return n


def cores(value="auto"):
    """-> (number of cores, how it was chosen)."""
    if value != "auto":
        n = int(value)
        if n < 1:
            raise ValueError("cores must be auto or a positive number")
        return n, "as configured"
    cpus = usable_cpus()
    try:
        load = os.getloadavg()[0]
    except OSError:
        load = 0.0
    n = max(1, int(math.floor(CORE_FRACTION * (cpus - load))))
    return n, "auto: 80 %% of the idle CPUs (%d CPUs, load %.1f)" % (cpus, load)


def remaining_time(elapsed, done, total):
    """Estimate seconds remaining from the completed share of the work."""
    if done == total:
        return "0.0 s"
    return "%.1f s" % (elapsed * (total - done) / done) if done else "unknown"


def available_memory():
    """Available memory in bytes (None when unknown)."""
    if sys.platform == "darwin":
        # vm_stat reports speculative pages separately from free pages. Like
        # psutil on macOS, count free (including speculative) and inactive pages.
        try:
            stats = subprocess.check_output(["/usr/bin/vm_stat"], text=True)
            page_size = re.search(r"page size of (\d+) bytes", stats)
            pages = [
                re.search(r"^Pages %s:\s+(\d+)\." % key, stats, re.M) for key in ("free", "inactive", "speculative")
            ]
            if page_size and all(pages):
                return int(page_size[1]) * sum(int(page[1]) for page in pages)
        except (OSError, subprocess.CalledProcessError):
            pass
        return None
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except OSError:
        pass
    return None


def parallel(n_tasks, n_cores, bytes_per_task=None):
    """How many tasks run at once: at most the cores and the tasks, and within MEMORY_FRACTION of the memory."""
    n = max(1, min(n_tasks, n_cores))
    mem = available_memory()
    if bytes_per_task and mem:
        n = max(1, min(n, int(MEMORY_FRACTION * mem // bytes_per_task)))
    return n


def limit_threads(n=1):
    """Worker processes: BLAS and OpenMP libraries use n threads each (the processes share the cores).  Through
    threadpoolctl: a forked worker has inherited the libraries already loaded, and they no longer read the environment
    (OPENBLAS_NUM_THREADS set in the worker left a matrix product on 26 of 40 cores).  Numba's thread count is set
    with numba.set_num_threads."""
    from threadpoolctl import threadpool_limits

    threadpool_limits(n)


def one_blas_thread(function):
    """Decorator: the BLAS libraries run on one thread during the call.  They are looked up at every call;
    threadpool_limits.wrap looks once, at import, and misses those loaded later (scipy from PyPI brings its own)."""

    @functools.wraps(function)
    def limited(*args, **kwargs):
        from threadpoolctl import threadpool_limits

        with threadpool_limits(1, "blas"):
            return function(*args, **kwargs)

    return limited


def _worker_start(initializer, initargs):
    """A worker leaves interrupts to the main process, which stops the workers (processes)."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    if initializer is not None:
        initializer(*initargs)


def _watch_parent(parent_pid):
    """On macOS, a worker is reparented when its parent dies. Check even while the worker is busy."""
    while os.getppid() == parent_pid:
        time.sleep(0.1)
    os.kill(os.getpid(), signal.SIGKILL)


class WorkerProcess(ForkProcess):
    """Remember whether the worker had already exited before pool cleanup killed its peers.  SIGTERM is blocked over the
    fork until the worker has the default handler: with the handler of the command line, inherited from the main
    process, a worker terminated right after its start did not exit, and the main process waited for it.  The kernel
    kills the worker when the main process ends on Linux (prctl(2), PR_SET_PDEATHSIG); on macOS a watchdog checks
    the parent PID. One left behind by kill -9 would keep the folder of the step locked (swant.lock)."""

    failed_exitcode = None
    stopped = False

    def start(self):
        mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})
        try:
            super().start()
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, mask)

    def run(self):
        if sys.platform == "linux":
            ctypes.CDLL(None).prctl(PR_SET_PDEATHSIG, signal.SIGKILL)
        if os.getppid() != self._parent_pid:  # it ended before that
            os._exit(1)
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
        if sys.platform == "darwin":
            Thread(target=_watch_parent, args=(self._parent_pid,), daemon=True).start()
        super().run()

    def terminate(self):
        if not self.stopped:  # the pool terminates twice: at the second call a peer has the exit code of the first
            if connection.wait([self.sentinel], timeout=0):  # exiting by itself: its exit code comes a moment later
                self.join()
            self.failed_exitcode, self.stopped = self.exitcode, True
        super().terminate()


class WorkerContext(ForkContext):
    Process = WorkerProcess


@contextlib.contextmanager
def processes(n, initializer=None, initargs=(), describe=None):
    """n worker processes (concurrent.futures).  A worker that dies (killed, out of memory) raises BrokenProcessPool
    in the main process, where multiprocessing.Pool waits for its task for ever; when the step stops (an error, an
    interrupt) the workers are stopped at once instead of finishing their tasks."""
    from concurrent.futures import ProcessPoolExecutor
    from concurrent.futures.process import BrokenProcessPool

    ex = ProcessPoolExecutor(n, mp_context=WorkerContext(), initializer=_worker_start, initargs=(initializer, initargs))
    try:
        yield ex
    except BaseException as exc:
        workers = list(ex._processes.values())
        if isinstance(exc, BrokenProcessPool):
            ex.shutdown(wait=True, cancel_futures=True)
            failures = []
            for proc in workers:
                code = proc.failed_exitcode
                if code is None:  # alive at the cleanup, or still exiting: then its own exit code stands
                    if proc.exitcode in (None, -signal.SIGTERM):
                        continue
                    code = proc.exitcode
                why = "signal %s (%d)" % (signal.Signals(-code).name, -code) if code < 0 else "exit code %d" % code
                if code == -signal.SIGKILL:
                    why += " (the kernel kills this way when memory runs out: check with dmesg, reduce cores if so)"
                task = describe(proc.pid) if describe else ""
                failures.append("PID %d: %s%s" % (proc.pid, why, ", " + task if task else ""))
            raise RuntimeError("a worker process died: " + ("; ".join(failures) or "exit status unavailable")) from exc
        for proc in workers:  # Python < 3.14 has no terminate_workers()
            proc.terminate()
        ex.shutdown(wait=False, cancel_futures=True)
        raise
    ex.shutdown()
