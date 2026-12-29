"""swant checker --recover, --only, --without: the true models, the box, the options and the files."""

import numpy as np
import pytest

from swant import cli, config, redraw
from swant.inversion import checker, recovery_test
from swant.plotting import gmt
from swant.step import StepError
from tests import figure_made
from tests.test_joint import configs, finished_inversions


@pytest.fixture(scope="module")
def inverted(tmp_path_factory):
    """A small areal inversion -> (configuration, its output folder)."""
    tmp = tmp_path_factory.mktemp("recovery")
    cfg = configs(tmp, rayleigh=dict(checker=dict(noise=1e-4)))
    finished_inversions(tmp, cfg)
    return cfg, tmp / "out_rayleigh"


def table(path):
    return np.genfromtxt(path, delimiter=",", names=True)


def middle_box(nodes):
    """A box in the middle of the grid whose faces pass through nodes: two longitudes, two latitudes, two depths."""
    lon, lat, depth = (np.unique(np.round(nodes[:, k], 5)) for k in range(3))
    return [float(v) for v in (*lon[2:4], *lat[2:4], *depth[:2])]


def test_the_true_model_at_every_node():
    start = np.repeat([1.0, 2.0, 3.0], 4 * 5).reshape(3, 4, 5)  # 2 x 3 inner nodes at 2 inverted depths
    final = np.arange(12) + 10.0
    inside = np.zeros(12, bool)
    inside[[1, 7]] = True  # the second node of either depth
    for taken, values in (
        (np.ones(12, bool), final),
        (inside, np.r_[1, 11, 1, 1, 1, 1, 2, 17, 2, 2, 2, 2]),
        (~inside, np.r_[10, 1, 12:16, 16, 2, 18:22]),
    ):
        vs = recovery_test.true_model(start, final, taken)
        assert vs[:-1, 1:-1, 1:-1].ravel().tolist() == values.tolist()
        fixed = np.ones(vs.shape, bool)
        fixed[:-1, 1:-1, 1:-1] = False
        assert (vs[fixed] == start[fixed]).all()  # the outer boundary and the half-space
    assert start[0, 1, 1] == 1  # not changed in place


def test_the_box_holds_the_nodes_on_its_faces():
    lon, lat, depth = (v.ravel() for v in np.meshgrid([-1.2, -1.1, -1.0], [35.0, 35.1], [0.0, 0.5], indexing="ij"))
    nodes = np.c_[lon, lat, depth, np.ones(12)]
    inside = recovery_test.in_box(nodes, (-1.2, -1.1, 35.1, 35.3, 0.5, 2))
    assert nodes[inside, :3].tolist() == [[-1.2, 35.1, 0.5], [-1.1, 35.1, 0.5]]
    assert not recovery_test.in_box(nodes, (-1.19, -1.11, 35.0, 35.1, 0, 1)).any()
    for box, seen, message in (
        ((-1.1, -1.2, 35, 35.1, 0, 1), True, "each pair increasing"),
        ((-1.19, -1.11, 35, 35.1, 0, 1), True, "no node .* longitudes -1.20000 to -1.00000, .* depths 0 to 0.5 km"),
        ((-1.2, -1.1, 35.1, 35.3, 0.5, 2), False, "none of the 2 nodes in the box has data"),
    ):
        with pytest.raises(config.ConfigError, match=message):
            recovery_test.check_box(box, nodes, recovery_test.in_box(nodes, box), np.full(12, seen))


def test_the_folder_names_the_kind_and_the_box():
    box = [-117.5, -117.25, 35, 35.125, 0.5, 2]
    assert recovery_test.folder("recover", waves=True) == "5_checker_recover_waves"
    assert recovery_test.folder("only", box) == "5_checker_only_lon-117.5to-117.25_lat35to35.125_0.5to2km"


def test_options_that_exclude_each_other(inverted, capsys):
    cfg, out = inverted
    box = [0, 1, 0, 1, 0, 1]
    for options in ({}, dict(size=3, recover=True), dict(recover=True, only=box), dict(only=box, without=box)):
        with pytest.raises(config.ConfigError, match="give one of --size, --recover, --only and --without"):
            checker.run(cfg, **options)
    for options in (dict(joint=True), dict(flip_depth=1.0)):
        with pytest.raises(config.ConfigError, match="--joint and --flip-depth go with --size only"):
            checker.run(cfg, recover=True, **options)
    for words in ([], ["--size", "3", "--recover"]):
        with pytest.raises(SystemExit):
            cli.main(["checker", "-c", cfg["_file"], *words])
    assert "not allowed with argument --size" in capsys.readouterr().err


def test_the_checkerboard_is_that_of_the_versions_before(inverted):
    """The numbers swant checker gave before the recovery test was added."""
    cfg, out = inverted
    checker.run(cfg, 2.8)
    found = table(out / "5_checker_2.8km" / "data" / "recovery.csv")
    assert found["nodes_with_data"].tolist() == [26, 27, 27]
    np.testing.assert_allclose(found["correlation"], [0.643, 0.771, 0.617], atol=2e-3)
    np.testing.assert_allclose(found["slope"], [0.644, 0.701, 0.579], atol=2e-3)


def test_each_recovery_test_writes_its_model_and_its_box(inverted):
    cfg, out = inverted
    data = out / "4_inv" / "data" / "dsurftomo"
    nodes = np.loadtxt(data / "DSurfTomo.inMeasure.dat")
    box = middle_box(nodes)
    inside = recovery_test.in_box(nodes, box)
    assert inside.sum() == 8
    words = ["%.5f" % v for v in box]
    true = {}
    for kind, options in (("recover", []), ("only", words), ("without", words)):
        assert cli.main(["checker", "-c", cfg["_file"], "--" + kind, *options]) == 0
        folder = out / recovery_test.folder(kind, box if options else None)
        m = table(folder / "data" / "model.csv")
        true[kind] = m["true_dvs_percent"]
        np.testing.assert_allclose(np.c_[m["lon"], m["lat"], m["depth_km"]], nodes[:, :3], atol=1e-6)
        assert table(folder / "data" / "recovery.csv").size == len(np.unique(nodes[:, 2]))
        assert "NOTE: " + recovery_test.NOTES[kind] in (folder / "log.txt").read_text()
        assert not gmt.available() or figure_made(folder / "figures" / "checker.png")
        if options:
            row, used = table(folder / "data" / "box.csv"), inside & (m["dws"] > 0)
            assert (row["nodes"], row["nodes_with_data"]) == (8, used.sum())
            for name, values in (("inversion", true["recover"]), ("true", true[kind]), ("", m["dvs_percent"])):
                assert abs(row[(name + "_dvs_percent").strip("_")] - values[used].mean()) < 2e-3
        else:
            assert not (folder / "data" / "box.csv").exists()
    start = np.loadtxt(data / "MOD", skiprows=1).reshape(-1, 8, 7)[:-1]  # of the test: not the same everywhere
    base, start, final = np.repeat(start[:, 0, 0], 30), start[:, 1:-1, 1:-1].ravel(), nodes[:, 3]
    assert np.abs(final / start - 1).max() > 0.01
    for kind, vs in (
        ("recover", final),
        ("only", np.where(inside, final, start)),
        ("without", np.where(inside, start, final)),
    ):
        np.testing.assert_allclose(true[kind], 100 * (vs / base - 1), atol=3e-3)
    if gmt.available():
        redraw.run(cfg, ["checker"])


def test_a_depth_without_an_anomaly_has_no_correlation():
    nodes = np.c_[np.arange(5), np.zeros(5), np.zeros(5)]
    m = np.c_[nodes, np.full(5, 1e-4 / 3), np.arange(5), np.ones(5)]
    ((_, n, correlation, slope),) = checker.recovery(m)
    assert n == 5 and np.isnan(correlation) and np.isnan(slope)


def test_a_test_of_an_earlier_inversion_is_out_of_date(tmp_path):
    cfg = configs(tmp_path, rayleigh=dict(checker=dict(noise=1e-4)))
    with pytest.raises(StepError, match="run `swant inv` first"):
        checker.run(cfg, recover=True)
    finished_inversions(tmp_path, cfg)
    checker.run(cfg, recover=True)
    record = tmp_path / "out_rayleigh" / "4_inv" / "params.yaml"
    text = record.read_text()
    finished = next(line for line in text.splitlines() if line.startswith("finished:"))
    record.write_text(text.replace(finished, "finished: '2030-01-01T00:00:00.000'"))
    with pytest.raises(StepError, match="`swant inv` ran after `swant checker`"):
        redraw.run(cfg, ["checker"])
