"""The registry of the steps (swant.steps)."""

import inspect
from pathlib import Path

import pytest

from swant import config, steps
from swant.step import Step, _record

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
