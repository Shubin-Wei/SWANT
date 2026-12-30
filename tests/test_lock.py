"""Two runs on the same results: refused while the first one lives, possible as soon as it has ended, however it did."""

import os
import re
import signal
import subprocess
import sys
import time

import pytest
import yaml

from swant import config, redraw
from swant.plotting import clean_figures
from swant.step import Step, StepError, need

SECTIONS = ["data", "correlations", "clean", "cc", "disp", "inv"]


def _holder(pid):
    return r".*\(PID %d\)" % pid if sys.platform == "linux" else r".*holder PID unavailable"


def _config(tmp_path, name="out", **sections):
    path = tmp_path / (name + ".yaml")
    path.write_text(yaml.safe_dump(dict(output_dir=name, **sections)))
    return config.load(str(path))


def _finish(cfg, *folders):
    for folder in folders:
        with Step(cfg, folder, SECTIONS):
            pass


def test_a_step_holds_its_folder_alone_and_those_it_reads_with_others(tmp_path):
    cfg = _config(tmp_path)
    _finish(cfg, "1_clean", "2_cc", "3_disp", "4_inv")
    figure = tmp_path / "out" / "5_checker_2km" / "figures" / "checker.png"
    with Step(cfg, "5_checker_2km", SECTIONS):
        figure.touch()
        log = (tmp_path / "out" / "5_checker_2km" / "log.txt").read_text()
        with pytest.raises(StepError, match="5_checker_2km is in use by another run: " + _holder(os.getpid())):
            _finish(cfg, "5_checker_2km")
        assert figure.exists()  # the refused run touches nothing
        assert (tmp_path / "out" / "5_checker_2km" / "log.txt").read_text() == log
        with Step(cfg, "5_checker_5km", SECTIONS):  # another size, the same inversion
            with pytest.raises(StepError, match="4_inv is in use by another run"):
                _finish(cfg, "4_inv")
    _finish(cfg, "4_inv", "5_checker_2km")
    with Step(cfg, "2_cc", SECTIONS):
        with pytest.raises(StepError, match=r"`swant cc` is still running: .*PID"):
            need(cfg, "3_disp")
        with pytest.raises(StepError, match="2_cc is in use by another run"):
            _finish(cfg, "3_disp")


def test_figures_are_drawn_again_by_one_run_at_a_time_and_not_beside_the_step(tmp_path, monkeypatch):
    cfg = _config(tmp_path)
    _finish(cfg, "1_clean")
    drawn = []

    def make(cfg, step):
        for other in (lambda: redraw.run(cfg, ["clean"]), lambda: _finish(cfg, "1_clean")):
            with pytest.raises(StepError, match="1_clean is in use by another run: " + _holder(os.getpid())):
                other()
        open(step.fig("stations.png"), "w").close()
        drawn.append(step.folder)

    monkeypatch.setattr(clean_figures, "make", make)
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: "PyGMT")
    redraw.run(cfg, ["clean"])
    with Step(cfg, "2_cc", SECTIONS):  # it only reads the same results
        redraw.run(cfg, ["clean"])
    assert len(drawn) == 2 and os.listdir(tmp_path / "out" / "1_clean" / "figures") == ["stations.png"]
    with Step(cfg, "1_clean", SECTIONS) as step:
        step.draw()  # finished, but its figures are not
    assert len(drawn) == 3


def test_a_joint_step_holds_the_results_of_both_waves(tmp_path):
    cfg, love = _config(tmp_path), _config(tmp_path, "love", data=dict(wave="love"))
    for c in (cfg, love):
        _finish(c, "1_clean", "2_cc", "3_disp", "4_inv")
    with Step(cfg, "5_joint", SECTIONS, love):
        with pytest.raises(StepError, match="love/4_inv is in use by another run"):
            _finish(love, "4_inv")
    _finish(love, "4_inv")


def test_a_file_system_without_locks_is_named_and_the_step_runs(tmp_path, monkeypatch):
    from swant import lock

    def none(*args):
        raise OSError(38, "Function not implemented")

    monkeypatch.setattr(lock.fcntl, "flock", none)
    _finish(_config(tmp_path), "1_clean")
    log = (tmp_path / "out" / "1_clean" / "log.txt").read_text()
    assert "no locks on this file system (Function not implemented)" in log and "done in" in log


def test_without_proc_lock_still_refuses_another_run(tmp_path, monkeypatch):
    from swant import lock

    def no_proc(path, *args, **kwargs):
        if os.fspath(path).startswith("/proc/"):
            raise FileNotFoundError(path)
        return open(path, *args, **kwargs)

    monkeypatch.setattr(lock, "open", no_proc, raising=False)
    cfg = _config(tmp_path)
    _finish(cfg, "1_clean")
    path = tmp_path / "out" / "1_clean" / "log.txt"
    with Step(cfg, "1_clean", SECTIONS):
        assert lock.holders(path) == "another process (holder PID unavailable)"
        with pytest.raises(StepError, match="1_clean is in use by another run: .*holder PID unavailable"):
            _finish(cfg, "1_clean")
        with pytest.raises(StepError, match="still running: .*holder PID unavailable"):
            need(cfg, "1_clean")
    assert lock.holders(path) == ""


RUN = """
import os, sys, time
from swant import config, resources
from swant.step import Step
if sys.argv[2] == "True":
    from types import SimpleNamespace
    resources.sys = SimpleNamespace(platform="darwin")
    resources.ctypes = SimpleNamespace()  # no prctl
def work(k):
    print(os.getpid(), flush=True)
    time.sleep(600)
with Step(config.load(sys.argv[1]), "2_cc", ["data"]):
    with resources.processes(2) as ex:
        list(ex.map(work, range(2)))
"""


@pytest.mark.parametrize(
    "simulate_mac",
    [
        False,
        pytest.param(
            True, marks=pytest.mark.skipif(sys.platform != "linux", reason="macOS runs the watchdog directly")
        ),
    ],
)
def test_after_kill_9_the_workers_are_gone_and_the_step_runs_again(tmp_path, simulate_mac):
    cfg = _config(tmp_path)
    run = subprocess.Popen(
        [sys.executable, "-c", RUN, cfg["_file"], str(simulate_mac)], stdout=subprocess.PIPE, text=True
    )
    workers = []
    while len(workers) < 2:
        line = run.stdout.readline()
        assert line, "the run ended by itself"
        workers += [int(line)] if re.fullmatch(r"\d+\n", line) else []
    with pytest.raises(StepError, match="2_cc is in use by another run: " + _holder(run.pid)):
        _finish(cfg, "2_cc")
    run.send_signal(signal.SIGKILL)
    run.wait()
    end = time.time() + 20
    while any(_alive(pid) for pid in workers):
        assert time.time() < end, "a worker process outlived the main process"
        time.sleep(0.05)
    _finish(cfg, "2_cc")


def _alive(pid):
    """Whether process pid runs; a zombie, not yet collected by its new parent, does not and holds nothing."""
    if sys.platform == "darwin":
        state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
        return bool(state) and not state.startswith("Z")
    try:
        with open("/proc/%d/stat" % pid) as fh:
            return fh.read().rsplit(")", 1)[1].split()[0] != "Z"
    except (FileNotFoundError, ProcessLookupError):  # gone before the file was opened, or before it was read
        return False
