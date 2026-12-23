"""swant joint: two models from the travel times of both waves on a small grid, and the messages of the command."""

import dataclasses
import io

import numpy as np
import pytest
import yaml

pytest.importorskip("numba")
from swant import config  # noqa: E402
from swant.inversion import dsurf_input, dsurf_main, joint_run  # noqa: E402
from swant.inversion.joint import INNER, JointInversion, wave_shares  # noqa: E402
from swant.step import Step, StepError  # noqa: E402
from tests.test_dsurf_forward import STATIONS, write_project  # noqa: E402
from tests.test_love import love_project  # noqa: E402

PERIODS = "4                                c: kmax%s\n0.2 0.3 0.45 0.7\n"
QUIET = dict(say=lambda text: None)


def folders(tmp_path, gamma=1.1, iterations=6):
    """A Rayleigh and a Love project of one grid; travel times of a model that differs from the starting model by up
    to 6 % in Vsv, with Vsh / Vsv = gamma."""
    out = []
    for name, write, key in (("rayleigh", write_project, "Rc"), ("love", love_project, "Lc")):
        folder = write(tmp_path / name)
        text = (folder / "DSurfTomo.in").read_text()
        old = "2                                c: kmaxRc" if key == "Rc" else "2  c: kmaxLc"
        assert old in text
        text = text.replace(old + "\n0.3 0.8\n", PERIODS % key)
        text = text.replace("1.0 1.0                          c: weight", "0.05 0.03  c: weight")
        text = text.replace("1                                c: iterations", "%d  c: iterations" % iterations)
        (folder / "DSurfTomo.in").write_text(text)
        text = (folder / "surfdata.dat").read_text()
        first = text[: text.index(" 2 %d 0" % (2 if key == "Rc" else 1))].rsplit("#", 1)[0]  # the lines of period 1
        blocks = [first.replace(" 1 2 0", " %d 2 0" % k).replace(" 1 1 0", " %d 1 0" % k) for k in range(1, 5)]
        (folder / "surfdata.dat").write_text("".join(blocks))
        out.append(folder)
    projects = [dsurf_input.read_project(f) for f in out]
    j = JointInversion(projects, (1, 1), 2, **QUIET)
    wave = 1 + 0.06 * np.sin(np.arange(8))[None, :, None] * np.cos(np.arange(7))[None, None, :]
    true = (j.start * wave).astype(np.float32)
    g = np.full(true.shape, gamma)
    g[-1] = 1
    for folder, p in zip(out, projects):
        times = j.forward(p, true, g if gamma != 1 else None).times
        velocity = iter(p.measurements.distance / times)
        rows = (folder / "surfdata.dat").read_text().splitlines()
        rows = [s if s[0] == "#" else "%s %.8f" % (" ".join(s.split()[:2]), next(velocity)) for s in rows]
        (folder / "surfdata.dat").write_text("\n".join(rows) + "\n")
    return out, true


def read(paths):
    return [dsurf_input.read_project(p) for p in paths]


def seen(state):
    n = [np.asarray(abs(s.matrices[0]).sum(axis=0)).ravel() for s in state]
    return (np.minimum(*n) > 0.2 * np.median(np.minimum(*n)[np.minimum(*n) > 0])).reshape(3, 6, 5)


def test_vsh_over_vsv_comes_back_and_only_the_second_model_fits_both_waves(tmp_path):
    paths, true = folders(tmp_path)
    j = JointInversion(read(paths), (0.002, 0.003), 2, **QUIET)
    one, _, before, _ = j.invert(j.start)
    vsv, gamma, after, _ = j.invert(one, np.ones_like(one), j.smooth_gamma(0.05, 0.001))
    m = seen(after)
    assert m.sum() > 20
    assert abs(np.median(gamma[INNER][m]) - 1.1) < 0.01 and np.percentile(abs(gamma[INNER][m] / 1.1 - 1), 90) < 0.03
    assert np.median(abs(vsv / true - 1)[INNER][m]) < 0.02
    one_vs, two = (np.sqrt(j.mean_squares(s, [q.weights for q in s])) for s in (before, after))
    assert (one_vs > 0.01).any() and (two < 0.004).all()
    assert (gamma[-1] == 1).all() and np.array_equal(vsv[-1], j.start[-1])


def test_isotropic_data_give_the_same_model_whether_gamma_is_held_or_free(tmp_path):
    paths, true = folders(tmp_path, gamma=1)
    j = JointInversion(read(paths), (1, 1), 2, **QUIET)
    one, none, _, _ = j.invert(j.start)
    assert none is None
    held, gamma, _, _ = j.invert(j.start, np.ones_like(one), j.smooth_gamma(0.0, 1e4))
    assert abs(gamma - 1).max() < 1e-6
    np.testing.assert_allclose(held, one, rtol=1e-3)
    _, free, state, _ = j.invert(one, np.ones_like(one), j.smooth_gamma(0.15, 0.03))
    assert abs(free[INNER][seen(state)] - 1).max() < 0.03


def test_one_vs_from_two_copies_of_a_wave_is_the_model_of_swant_inv(tmp_path):
    (rayleigh, _), _ = folders(tmp_path)
    dsurf_main.run(rayleigh, "DSurfTomo.in", screen=io.StringIO())
    alone = np.loadtxt(rayleigh / "DSurfTomo.inMeasure.dat")[:, 3].reshape(3, 6, 5)
    p = dsurf_input.read_project(rayleigh)
    vs, _, _, _ = JointInversion([p, p], (0.01, 0.01), 2, **QUIET).invert(p.vs)
    np.testing.assert_allclose(vs[INNER], alone, rtol=1e-3)
    assert abs(alone / p.vs[INNER] - 1).max() > 0.02
    assert wave_shares((0.01, 0.01)).tolist() == [0.5, 0.5] and np.allclose(wave_shares((1, 2)), (0.8, 0.2))


def configs(tmp_path, love=None, rayleigh=None):
    """Configuration files of the two waves; love, rayleigh: {section: settings} to change."""
    for wave, other in (("love", love), ("rayleigh", rayleigh)):
        cfg = dict(output_dir="out_" + wave, cores=2, plots=dict(relief=None, dpi=50))
        cfg["data"] = dict(wave=wave, raw_dir="raw", station_file="stations.csv", velocity_range_kms=[1.0, 4.0])
        if wave == "rayleigh":
            cfg["joint"] = dict(love_config="love.yaml")
        for section, settings in (other or {}).items():
            cfg.setdefault(section, {}).update(settings)
        (tmp_path / (wave + ".yaml")).write_text(yaml.safe_dump(cfg))
    return config.load(str(tmp_path / "rayleigh.yaml"))


@pytest.mark.parametrize(
    "love, rayleigh, message",
    [
        (None, dict(joint=dict(love_config=None)), "fill in joint.love_config"),
        (None, dict(joint=dict(love_config="rayleigh.yaml")), "has data.wave: rayleigh, not love"),
        (None, dict(data=dict(wave="love")), "started with the configuration of the Rayleigh waves"),
        (dict(inv=dict(vp_vs_ratio=1.8)), None, "inv.vp_vs_ratio is None for the Rayleigh waves and 1.8 for the Love"),
        (dict(data=dict(array="line")), None, "data.array is areal for the Rayleigh waves and line for the Love"),
        (dict(inv=dict(data="both")), None, "phase velocities only; .*love.yaml has inv.data: both"),
        (None, dict(joint=dict(gamma_weight=-1)), "must be >= 0"),
    ],
)
def test_settings_that_do_not_fit_together_are_named(tmp_path, love, rayleigh, message):
    cfg = configs(tmp_path, love, rayleigh)
    with pytest.raises(config.ConfigError, match=message):
        joint_run.run(cfg)


def finished_inversions(tmp_path, cfg):
    """swant inv of both waves, the steps before it recorded as finished."""
    paths, _ = folders(tmp_path, iterations=2)
    rows = ["XX,S%d,%.4f,%.4f" % (k, lon, lat) for k, (lat, lon) in enumerate(STATIONS)]
    (tmp_path / "stations.csv").write_text("network,station,longitude,latitude\n" + "\n".join(rows) + "\n")
    for c, folder in ((cfg, paths[0]), (config.load(cfg["joint"]["love_config"]), paths[1])):
        for name, section in (("1_clean", "clean"), ("2_cc", "cc"), ("3_disp", "disp")):
            with Step(c, name, ["data", section]):
                pass
        with Step(c, "4_inv", ["data", "inv"]) as step:
            project = step.dir + "/data/dsurftomo"
            folder.rename(project)
            dsurf_main.run(project, "DSurfTomo.in", screen=io.StringIO())
            with open(step.path("start_fit.csv"), "w") as fh:
                fh.write("velocity,period_s,v_average_kms\nphase,0.2,2.0\nphase,0.7,2.4\n")


def test_the_command_writes_both_models_and_their_fit(tmp_path):
    cfg = configs(tmp_path)
    with pytest.raises(StepError, match=r"run `swant inv` first \(with -c .*rayleigh.yaml\)"):
        joint_run.run(cfg)
    finished_inversions(tmp_path, cfg)
    joint_run.run(cfg)
    folder = tmp_path / "out_rayleigh" / "5_joint"
    one, two, fit = (
        np.genfromtxt(folder / "data" / name, delimiter=",", names=True, dtype=None, encoding="utf-8")
        for name in ("vs_model.csv", "anisotropic_model.csv", "fit.csv")
    )
    assert one.size == two.size == 4 * 6 * 5  # the half-space too
    np.testing.assert_allclose(two["vsh_kms"] / two["vsv_kms"], two["vsh_vsv"], atol=1e-4)
    np.testing.assert_allclose(two["anisotropy_percent"], 200 * (two["vsh_vsv"] - 1) / (two["vsh_vsv"] + 1), atol=2e-3)
    bottom = two["depth_km"] == two["depth_km"].max()
    assert (two["vsh_vsv"][bottom] == 1).all() and (two["dws_love"][bottom] == 0).all()
    total = fit[fit["period_s"] == "all"]
    assert fit.size == 2 * (1 + 4) and total["wave"].tolist() == ["rayleigh", "love"]
    np.testing.assert_allclose(total["ratio_alone"], 1, atol=1e-3)
    assert (total["ratio_anisotropic"] < total["ratio_one_vs"]).all()
    assert (folder / "figures" / "fit.png").is_file()
    params = yaml.safe_load((folder / "params.yaml").read_text())
    assert params["status"] == "finished" and params["joint"]["gamma_weight"] == 0.15
    changed = configs(tmp_path, love=dict(inv=dict(weight=0.3)))
    with pytest.raises(StepError, match=r"inv.weight changed since `swant inv` ran.*love.yaml"):
        joint_run.run(changed)


def test_the_projects_share_the_grid_and_a_half_space_the_love_waves_need(tmp_path):
    cfg = configs(tmp_path)
    finished_inversions(tmp_path, cfg)
    data = [str(tmp_path / ("out_" + w) / "4_inv" / "data") for w in joint_run.WAVES]
    (first, second), lowest = joint_run.read_projects(*data)
    assert second.vs is first.vs and dataclasses.astuple(second.control)[1:8] == dataclasses.astuple(first.control)[1:8]
    assert lowest > 2.4 and first.vs[-1].min() >= np.float32(lowest)


def test_the_log_says_what_follows_an_update_that_does_not_lower_the_objective(tmp_path, monkeypatch):
    paths, _ = folders(tmp_path)
    lines = []
    j = JointInversion(read(paths), (1, 1), 2, say=lines.append)
    values = iter(range(1, 100))  # every update raises the objective
    monkeypatch.setattr(j, "objective", lambda *a: next(values))
    vs, _, _, updates = j.invert(j.start)
    assert updates == 0 and vs is j.start
    lines = [s.split(": ")[1] for s in lines if "does not lower the objective" in s]
    assert lines == ["half of it is tried"] * dsurf_main.MAX_HALVINGS + ["the model is kept"]
