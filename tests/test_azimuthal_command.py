"""The command, the isotropic null test and its interpretation and figures."""

from itertools import combinations
from pathlib import Path

import numpy as np
import pytest
import yaml

from swant import api, cli, config, redraw
from swant.inversion import dsurf_input, dsurf_kernels
from swant.inversion.azimuthal import gc_gs_from_amp_phi
from swant.inversion.azimuthal_run import (
    FOLDER,
    forward_period_azim,
    interpret,
    residual_spread,
    write_periods,
    write_tables,
)
from swant.step import Step, StepError
from tests import figure_made
from tests.test_azimuthal import _write_uniform_azim_project


@pytest.mark.parametrize(
    "section,key,value,setting",
    [
        ("data", "wave", "love", "data.wave: rayleigh"),
        ("data", "array", "line", "data.array: areal"),
        ("inv", "data", "group", "inv.data: phase"),
        ("inv", "data", "both", "inv.data: phase"),
        ("inv", "travel_times", "waves", "inv.travel_times: rays"),
        ("azimuthal", "weight", -1, "azimuthal.weight"),
        ("azimuthal", "damping", -1, "azimuthal.damping"),
    ],
)
def test_unsupported_settings(tmp_path, capsys, section, key, value, setting):
    cfg = {"output_dir": str(tmp_path / "output"), section: {key: value}}
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(cfg))
    assert cli.main(["azimuthal", "-c", str(path)]) == 1
    assert setting in capsys.readouterr().err
    assert not (tmp_path / "output").exists()


def test_period_projection_uniform(tmp_path):
    folder, _, _ = _write_uniform_azim_project(tmp_path / "uniform")
    project = dsurf_input.read_project(folder)
    periods = np.array([0.3, 0.5, 0.8])
    gc, gs = gc_gs_from_amp_phi(0.01, 30)
    cosine, sine = (np.full_like(project.vs, q) for q in (gc, gs))
    phase, strength, direction = forward_period_azim(project.depths, project.vs, cosine, sine, periods, 3)
    kernels = dsurf_kernels.depth_kernels(project.depths, project.vs, periods, 3, azim="ratio", interior_only=False)
    expected = 2 * kernels.azim[:, 1:-1, 1:-1, :-1].sum(axis=-1) / phase
    np.testing.assert_allclose(strength, expected, rtol=1e-6)
    assert np.all((strength > 0.7) & (strength < 1.3))
    np.testing.assert_allclose(direction, 30, atol=1e-5)
    _, zero, _ = forward_period_azim(project.depths, project.vs, cosine * 0, sine * 0, periods, 3)
    assert not zero.any()


def test_residual_spread_and_decision():
    observed = np.array([3, 5, 7, 7, 8, 9], float)
    sigma = residual_spread(observed, np.ones(6), np.array([1, 1, 1, 2, 2, 2]), 2)
    np.testing.assert_allclose(sigma, [2 * 1.4826, 1.4826])
    amp = np.array([[[3, 2, 100]], [[1, 1, 100]], [[3, 3, 3]]], float)
    noise = np.ones_like(amp)
    noise[0, 0, 2] = 100  # an uncovered false signal is excluded from the percentile
    bins = np.array([[[11, 12, 10]], [[11, 12, 10]], [[10, 0, 10]]])
    median, threshold, share, low, valid = interpret(amp, noise, bins)
    np.testing.assert_allclose(median, [2.5, 1, np.nan])
    np.testing.assert_allclose(threshold, [1, 1, np.nan])
    np.testing.assert_allclose(share, [100, 0, np.nan])
    assert low[1, 0, 0] and valid.sum() == 2
    assert valid[0, 0].tolist() == [True, True, False]


def small_data(tmp_path, periods=(6, 10, 16)):
    sta = tmp_path / "stations.csv"
    sta.write_text("station,lon,lat\nA,0,0\nB,2,0\nC,0,2\nD,2,2\n")
    data = tmp_path / "dispersion.csv"
    data.write_text(
        "sta1,sta2,period_s,c_kms\n"
        + "".join("%s,%s,%g,3.2\n" % (a, b, t) for a, b in combinations("ABCD", 2) for t in periods)
    )
    start = tmp_path / "start.csv"
    start.write_text("0,3.5\n20,3.5\n50,3.5\n150,3.5\n")
    path = tmp_path / "config.yaml"
    path.write_text(
        yaml.safe_dump(
            dict(
                output_dir=str(tmp_path / "output"),
                data=dict(station_file=str(sta), velocity_range_kms=[2, 5]),
                dispersion=dict(file=str(data)),
                inv=dict(grid_km=100, depths_km=[0, 20, 50, 150], start_model_file=str(start), iterations=1),
                plots=dict(relief=None, dpi=72),
                cores=1,
            )
        )
    )
    return path


@pytest.mark.parametrize("periods", [(0.3, 0.5, 0.8), (3, 6, 10)])
def test_periods_of_near_surface_arrays_are_refused(tmp_path, capsys, periods):
    path = small_data(tmp_path, periods)
    cfg = config.load(path)
    api.run("disp", cfg)
    assert cli.main(["azimuthal", "-c", str(path)]) == 1
    err = capsys.readouterr().err
    assert "regional networks" in err and "inv.band_hz" in err
    assert not (Path(cfg["output_dir"]) / FOLDER / "data/model.csv").exists()


def test_command_refuses_insufficient_coverage_but_tables_can_be_read_and_redrawn(tmp_path, capsys):
    path = small_data(tmp_path)
    cfg = config.load(path)
    api.run("disp", cfg)
    assert cli.main(["azimuthal", "-c", str(path)]) == 1
    assert "no node has enough azimuth coverage" in capsys.readouterr().err
    folder = Path(cfg["output_dir"]) / FOLDER
    model = api.read_model(cfg, azimuthal=True)
    period = api.read_maps(cfg, azimuthal=True)
    assert not model.values["interpretable"].any() and not period.values["interpretable"].any()
    assert model.values["azimuth_bins"].max() <= 10
    assert (folder / "data/model.nc").is_file()
    assert figure_made(folder / "figures/residuals.png")
    assert not (folder / "figures/depth.png").exists()
    assert not (folder / "figures/period.png").exists()
    saved = (folder / "data/model.csv").read_bytes()
    if redraw.gmt.available():
        api.redraw(cfg, ["azimuthal"])
    assert (folder / "data/model.csv").read_bytes() == saved
    cfg["azimuthal"]["weight"] += 0.1
    with pytest.raises(StepError, match="azimuthal.weight changed"):
        api.read_model(cfg, azimuthal=True)
    cfg["azimuthal"]["weight"] -= 0.1
    with Step(cfg, "3_disp", ["data", "disp", "dispersion"]):
        pass
    with pytest.raises(StepError, match="ran after"):
        api.read_maps(cfg, azimuthal=True)


def test_saved_distinguishable_model_draws_both_map_types(tmp_path):
    path = small_data(tmp_path)
    cfg = config.load(path)
    api.run("disp", cfg)
    with Step(cfg, FOLDER, ["data", "inv", "azimuthal"]) as step:
        from swant.inversion.run import prepare

        pdir, _, _ = prepare(cfg, step, str(Path(cfg["output_dir"]) / "3_disp/data/dispersion.csv"))
        p = dsurf_input.read_project(pdir)
        shape = (p.control.nz - 1, p.control.ny - 2, p.control.nx - 2)
        amp = np.full(shape, 2.0)
        assert write_tables(step, p, p.vs, amp, amp * 20, amp / 10, np.full(shape, 12))
        write_periods(step, p, amp, amp, amp * 20, amp / 10, np.full(shape, 12))
        Path(step.path("residuals.csv")).write_text(
            "period_s,observed_s,isotropic_s,anisotropic_s\n6,2,2.1,2.01\n10,3,3.1,3.01\n"
        )
        step.draw()
    folder = Path(cfg["output_dir"]) / FOLDER
    assert all(figure_made(folder / "figures" / name) for name in ("depth.png", "period.png", "residuals.png"))
    if redraw.gmt.available():
        api.redraw(cfg, ["azimuthal"])
