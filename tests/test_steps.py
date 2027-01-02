"""The registry of the steps (swant.steps)."""

import inspect
import os
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

import pytest

from swant import cli, config, redraw, steps
from swant.plotting import clean_figures
from swant.step import FigureError, Step, StepError, _record, need

DOCS = Path(__file__).parents[1] / "docs"


@pytest.fixture
def cfg(tmp_path):
    (tmp_path / "my.yaml").write_text("output_dir: out\n")
    return config.load(str(tmp_path / "my.yaml"))


@pytest.mark.parametrize("name", steps.STEPS)
def test_every_entry_names_functions_that_take_its_options(name):
    info = steps.STEPS[name]
    given = [flag.strip("-").replace("-", "_") for flag, _ in info.options]
    assert list(inspect.signature(steps.function(info.run)).parameters) == ["cfg", *given]
    assert list(inspect.signature(steps.function(info.figures)).parameters) == ["cfg", "step"]


def test_the_chain_is_in_the_order_of_the_folders_and_each_step_follows_the_one_before():
    assert list(steps.CHAIN) == sorted(steps.CHAIN)
    names = list(steps.CHAIN.values())
    assert [steps.STEPS[name].after for name in names] == [None, *names[:-1]]
    assert {info.after for info in steps.STEPS.values()} - {None} <= set(names)


def test_the_step_of_a_folder():
    assert steps.of("4_inv") == "inv" and steps.of("5_checker_joint_6km_flip2km") == "checker"


@pytest.mark.parametrize("page", ["files.md", "files.zh.md"])
def test_the_page_on_the_files_lists_every_folder(page):
    text = (DOCS / page).read_text()
    assert [info.folder for info in steps.STEPS.values() if "\n  %s" % info.folder not in text] == []


def test_a_step_that_dies_while_it_writes_its_settings_leaves_the_earlier_ones(cfg, monkeypatch):
    with Step(cfg, "1_clean", ["data", "clean"]):
        pass
    before = _record(cfg, "1_clean")

    def dump(out, fh, **options):
        fh.write("data:")
        raise MemoryError

    monkeypatch.setattr("swant.step.yaml.safe_dump", dump)
    with pytest.raises(MemoryError):
        Step(cfg, "1_clean", ["data", "clean"])._write_params()
    assert _record(cfg, "1_clean") == before


def test_figures_that_fail_leave_the_results_finished_and_are_drawn_later(cfg, monkeypatch, capsys):
    def clean(cfg):
        with Step(cfg, "1_clean", ["data", "clean"]) as step:
            step.number("days", 3)
            step.draw()

    def broken(cfg, step):
        assert _record(cfg, "1_clean")["status"] == "finished"  # also when the program is killed from here on
        raise KeyError("no such font")

    monkeypatch.setattr("swant.clean.run", clean)
    monkeypatch.setattr(clean_figures, "make", broken)
    assert cli.main(["clean", "-c", cfg["_file"]]) == 3
    said = capsys.readouterr().err
    assert "swant clean: the results are complete, the figures are not (KeyError: 'no such font')" in said
    assert "`swant figures -c CONFIG --steps clean`" in said and "log.txt" in said
    need(cfg, "1_clean")
    log = Path(cfg["output_dir"], "1_clean", "log.txt").read_text()
    assert "days:" in log and "STOPPED" in log and "in broken" in log
    monkeypatch.setattr(clean_figures, "make", lambda cfg, step: Path(step.fig("stations.png")).touch())
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: "PyGMT")
    redraw.run(cfg, ["clean"])
    assert Path(cfg["output_dir"], "1_clean", "figures", "stations.png").exists()


def test_a_figure_that_fails_leaves_the_others_and_is_reported_at_the_end(cfg, monkeypatch, capsys):
    broken = ["map"]

    def make(cfg, step):
        for name in ("map", "curves"):
            with step.figure(name):
                if name in broken:
                    raise ValueError("bad range")
                Path(step.fig(name + ".png")).write_text(name)

    monkeypatch.setattr(clean_figures, "make", make)
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: "PyGMT")
    figures = Path(cfg["output_dir"], "1_clean", "figures")
    with pytest.raises(FigureError, match=r"figures are not \(ValueError: bad range\)"):
        with Step(cfg, "1_clean", ["data", "clean"]) as step:
            step.draw()
    assert "figures/map.png not drawn: ValueError: bad range" in capsys.readouterr().out
    assert os.listdir(figures) == ["curves.png"] and _record(cfg, "1_clean")["status"] == "finished"
    broken[:] = ["curves"]  # drawn again: the old figures stay when one of the new ones fails
    for steps_given in (["clean"], None):
        with pytest.raises(FigureError, match="left as they were"):
            redraw.run(cfg, steps_given)
        assert os.listdir(figures) == ["curves.png"]


def test_maps_are_left_out_without_pygmt(cfg, monkeypatch, capsys):
    def no_map(*args, **kwargs):
        raise ModuleNotFoundError("No module named 'pygmt'")

    monkeypatch.setattr("swant.plotting.maps.station_map", no_map)
    monkeypatch.setattr("swant.stations.read_csv", lambda path: {})
    monkeypatch.setattr("swant.stations.read_table", lambda path: {})
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: "PyGMT")
    with pytest.raises(FigureError, match="No module named"), Step(cfg, "1_clean", ["data", "clean"]) as step:
        step.draw()
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: None)
    with Step(cfg, "1_clean", ["data", "clean"]) as step:
        step.draw()
    assert "figures/stations.png not drawn: GMT is not installed" in capsys.readouterr().out


def test_without_gmt_the_figures_there_are_kept(cfg, monkeypatch):
    with Step(cfg, "1_clean", ["data", "clean"]) as step:
        old = Path(step.fig("stations.png"))
        old.parent.mkdir(exist_ok=True)
        old.write_text("old")
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: None)
    with pytest.raises(StepError, match="GMT is not installed"):
        redraw.run(cfg, ["clean"])
    assert old.read_text() == "old"


def test_a_step_that_fails_before_its_figures_is_not_finished(cfg):
    with pytest.raises(OSError, match="disk full"), Step(cfg, "1_clean", ["data", "clean"]):
        raise OSError("disk full")
    assert _record(cfg, "1_clean")["status"] == "stopped"


def test_a_step_loads_no_package_for_its_version():
    code = "import sys; from swant import step; print(step._environment()['obspy'], 'obspy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split()
    assert out == [version("obspy"), "False"]
