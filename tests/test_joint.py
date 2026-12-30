"""swant joint: two models from the travel times of both waves on a small grid, and the messages of the command."""

import dataclasses
import io

import numpy as np
import pytest
import yaml

pytest.importorskip("numba")
from swant import api, cli, config, redraw  # noqa: E402
from swant.inversion import checker, dsurf_input, dsurf_main, joint_checker, joint_resolution, joint_run  # noqa: E402
from swant.inversion.joint import INNER, JointInversion, wave_shares  # noqa: E402
from swant.plotting import gmt
from swant.step import Step, StepError  # noqa: E402
from tests import figure_made  # noqa: E402
from tests.test_dsurf_forward import STATIONS, write_project  # noqa: E402
from tests.test_love import love_project  # noqa: E402
from tests.test_model_netcdf import compare_model  # noqa: E402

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
    assert abs(np.median(gamma[INNER][m]) - 1.1) < 0.01 and np.percentile(abs(gamma[INNER][m] / 1.1 - 1), 90) < 0.05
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


@pytest.mark.parametrize("travel_times", ["rays", "waves"])
def test_one_vs_from_two_copies_of_a_wave_is_the_model_of_swant_inv(tmp_path, travel_times):
    (rayleigh, _), _ = folders(tmp_path)
    with open(rayleigh / "DSurfTomo.in", "a") as fh:
        fh.write(travel_times + "\n")
    screen = io.StringIO()
    dsurf_main.run(rayleigh, "DSurfTomo.in", screen=screen)
    used = [
        line.split()[-1] for line in screen.getvalue().splitlines() if "iterations with the travel times of" in line
    ]
    assert used == (["rays"] if travel_times == "rays" else ["rays", "waves"])
    alone = np.loadtxt(rayleigh / "DSurfTomo.inMeasure.dat")[:, 3].reshape(3, 6, 5)
    p = dsurf_input.read_project(rayleigh)
    vs, *_ = JointInversion([p, p], (0.01, 0.01), 2, **QUIET).one_vs()
    np.testing.assert_allclose(vs[INNER], alone, rtol=1e-3)
    assert abs(alone / p.vs[INNER] - 1).max() > 0.02
    assert wave_shares((0.01, 0.01)).tolist() == [0.5, 0.5] and np.allclose(wave_shares((1, 2)), (0.8, 0.2))


def test_the_inversions_use_one_blas_thread_and_restore_the_others(tmp_path, monkeypatch):
    from threadpoolctl import threadpool_info, threadpool_limits

    from swant.inversion import joint, start_model

    def threads():
        return {i["num_threads"] for i in threadpool_info() if i["user_api"] == "blas"}

    seen = []

    def noted(name, function):
        return lambda *a, **k: (seen.append((name, threads())), function(*a, **k))[1]

    (rayleigh, love), _ = folders(tmp_path, iterations=1)
    for name, module, solve in (("inv", dsurf_main, "solve_csr"), ("joint", joint, "solve")):
        monkeypatch.setattr(module, solve, noted(name, getattr(module, solve)))
    monkeypatch.setattr(np.linalg, "lstsq", noted("start", np.linalg.lstsq))
    with threadpool_limits(2, "blas"):
        dsurf_main.run(rayleigh, "DSurfTomo.in", screen=io.StringIO())
        j = JointInversion(read((rayleigh, love)), (1, 1), 2, **QUIET)
        j.invert(j.start)
        t = np.array([0.3, 0.5, 0.8])
        start_model.invert1d(t, np.array([2.0, 2.2, 2.4]), np.array([0.0, 0.3, 0.8]), log=lambda text: None)
        assert threads() == {2}
    assert {name for name, _ in seen} == {"inv", "joint", "start"} and all(n == {1} for _, n in seen)


def test_the_kernels_of_gamma_are_the_sums_of_the_resolution_matrix(tmp_path):
    paths, _ = folders(tmp_path)
    j = JointInversion(read(paths), (0.002, 0.003), 2, **QUIET)
    gamma, smooth = np.ones_like(j.start), j.smooth_gamma(0.05, 0.01)
    state = j.predict(j.start, gamma)
    matrix, _ = j.system(state, j.start, gamma, smooth)
    data = sum(len(o) for o in j.observed)
    a = matrix.toarray()
    r = np.linalg.solve(a.T @ a, a[:data].T @ a[:data])[j.size :, j.size :]
    expected = r.reshape(j.size, j.shape[0], -1).sum(axis=2)
    kernels = joint_resolution.gamma_kernels(matrix, data, j.shape[0])
    np.testing.assert_allclose(kernels, expected, atol=2e-3)
    table = joint_resolution.of_model(j, state, j.start, gamma, smooth)
    np.testing.assert_allclose(table[:, 0], expected.sum(axis=1), atol=5e-3)
    assert 0.5 < np.median(table[:, 0][seen(state).ravel()]) < 1.1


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
        (dict(data=dict(topography="dem.nc")), None, "data.topography is None for the Rayleigh waves and .*dem.nc for"),
        (dict(inv=dict(data="both")), None, "phase velocities only; .*love.yaml has inv.data: both"),
        (None, dict(joint=dict(gamma_weight=-1)), "must be >= 0"),
    ],
)
def test_settings_that_do_not_fit_together_are_named(tmp_path, love, rayleigh, message):
    cfg = configs(tmp_path, love, rayleigh)
    with pytest.raises(config.ConfigError, match=message):
        joint_run.run(cfg)


def finished_inversions(tmp_path, cfg, iterations=2):
    """swant inv of both waves, the steps before it recorded as finished."""
    paths, _ = folders(tmp_path, iterations=iterations)
    rows = ["XX,S%d,%.4f,%.4f" % (k, lon, lat) for k, (lat, lon) in enumerate(STATIONS)]
    (tmp_path / "stations.csv").write_text("network,station,longitude,latitude\n" + "\n".join(rows) + "\n")
    for c, folder in ((cfg, paths[0]), (config.load(cfg["joint"]["love_config"]), paths[1])):
        for name, section in (("1_clean", "clean"), ("2_cc", "cc"), ("3_disp", "disp")):
            with Step(c, name, ["data", section]):
                pass
        with Step(c, "4_inv", ["data", "inv"]) as step:
            project = step.dir + "/data/dsurftomo"
            folder.rename(project)
            dsurf_main.run(project, "DSurfTomo.in", dws_file="dws.txt", screen=io.StringIO())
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
    for name, rows in (("vs_model", one), ("anisotropic_model", two)):
        variables = {k: k.removesuffix("_kms") for k in rows.dtype.names[3:]}
        compare_model(folder / "data" / (name + ".csv"), variables, "rayleigh,love")
    assert one.size == two.size == 4 * 6 * 5  # the half-space too
    np.testing.assert_allclose(two["vsh_kms"] / two["vsv_kms"], two["vsh_vsv"], atol=1e-4)
    np.testing.assert_allclose(two["anisotropy_percent"], 200 * (two["vsh_vsv"] - 1) / (two["vsh_vsv"] + 1), atol=2e-3)
    bottom = two["depth_km"] == two["depth_km"].max()
    assert (two["vsh_vsv"][bottom] == 1).all() and (two["dws_love"][bottom] == 0).all()
    both = (two["dws_love"] > 0) & (two["dws_rayleigh"] > 0)
    assert (two["ratio_share"][both] != 0).all() and np.isnan(two["ratio_share"][bottom]).all()
    total = fit[fit["period_s"] == "all"]
    assert fit.size == 2 * (1 + 4) and total["wave"].tolist() == ["rayleigh", "love"]
    np.testing.assert_allclose(total["ratio_alone"], 1, atol=1e-3)
    assert (total["ratio_anisotropic"] < total["ratio_one_vs"]).all()
    names = "vs_model.png", "anisotropy.png", "anisotropy_sections.pdf"
    assert all(figure_made(folder / "figures" / name) for name in names)
    params = yaml.safe_load((folder / "params.yaml").read_text())
    assert params["status"] == "finished" and params["joint"]["gamma_weight"] == 0.15
    log_text = (folder / "log.txt").read_text()
    assert "Vsh/Vsv comes from depths down to (km)" in log_text
    assert "lambda/3 to lambda/2" in log_text and "lambda/6 to lambda/4" in log_text
    assert "is not constrained by both waves: do not interpret it" in log_text
    assert "shallowest depth constrained by Rayleigh waves (km):  0.13-0.2" in log_text
    assert "shallowest depth constrained by Love waves (km):      0.07-0.1" in log_text
    assert "shallowest depth constrained by both waves (km):      0.13-0.2" in log_text
    changed = configs(tmp_path, love=dict(inv=dict(weight=0.3)))
    with pytest.raises(StepError, match=r"inv.weight changed since `swant inv` ran.*love.yaml"):
        joint_run.run(changed)


def again(cfg):
    """swant inv run again, with the same result."""
    with Step(cfg, "4_inv", ["data", "inv"]):
        pass


def test_a_wave_inverted_again_makes_the_joint_model_out_of_date(tmp_path, recwarn):
    cfg = configs(tmp_path)
    finished_inversions(tmp_path, cfg)
    love = config.load(cfg["joint"]["love_config"])
    assert joint_run.outdated_note(cfg, love) == ""  # no swant joint yet
    joint_run.run(cfg)
    api.read_model(cfg, joint=True)
    assert joint_run.outdated(cfg, love) == [] and not [w for w in recwarn if "5_joint" in str(w.message)]
    (note,) = joint_run.notes_after(love)  # the log of swant inv of either wave
    assert "out_rayleigh/5_joint are of an earlier inversion of these Love waves" in note
    assert ["5_joint are of an earlier" in s for s in joint_run.notes_after(cfg)] == [True]
    again(love)
    with pytest.warns(UserWarning, match=r"5_joint are out of date \(`swant inv` of the Love waves ran after it\)"):
        api.read_model(cfg, joint=True)
    again(cfg)
    cfg["joint"]["gamma_weight"] = 0.3
    assert [s.split()[-6:-4] for s in joint_run.outdated(cfg, love)[:2]] == [["the", "Rayleigh"], ["the", "Love"]]
    assert joint_run.outdated(cfg, love)[2] == "joint.gamma_weight changed"
    joint_run.run(cfg)
    assert joint_run.outdated(cfg, love) == []


def test_figures_of_both_waves_are_not_drawn_again_after_either_was_inverted_again(tmp_path, capsys):
    cfg = configs(tmp_path, rayleigh=dict(checker=dict(noise=1e-4)))
    finished_inversions(tmp_path, cfg)
    joint_run.run(cfg)
    checker.run(cfg, 2.8, joint=True)
    if gmt.available():
        redraw.run(cfg, ["joint", "checker"])
    again(config.load(cfg["joint"]["love_config"]))
    for step, folder in (("joint", "5_joint"), ("checker", "5_checker_joint_2.8km")):
        with pytest.raises(StepError, match=folder + r" .*`swant inv` of the Love waves ran after it.*`swant " + step):
            redraw.run(cfg, [step])
    changed = configs(tmp_path, love=dict(inv=dict(weight=0.3)))
    with pytest.raises(StepError, match="inv.weight changed since `swant inv` ran.*love.yaml"):
        redraw.run(changed, ["joint"])
    capsys.readouterr()
    cfg["joint"]["love_config"] = None
    if gmt.available():
        redraw.run(cfg)  # every step: those that cannot be drawn are named
        assert "figures of 5_joint left as they are: " in capsys.readouterr().out


def test_love_waves_given_the_nodes_of_an_earlier_rayleigh_inversion_are_named(tmp_path):
    start = tmp_path / "start.csv"
    given = dict(inv=dict(start_model_file="start.csv", depths_km=[0.0, 1.0]))
    start.write_text("0 1\n")
    cfg = configs(tmp_path, love=given)
    finished_inversions(tmp_path, cfg)
    love = config.load(cfg["joint"]["love_config"])
    mod = tmp_path / "out_rayleigh" / "4_inv" / "data" / "dsurftomo" / "MOD"
    (tmp_path / "out_love" / "4_inv" / "data" / "dsurftomo" / "MOD").write_text(mod.read_text())
    again(love)
    assert joint_run.other_start(cfg, love) == ""
    again(cfg)
    assert joint_run.other_start(cfg, love) == ""  # again, with the same nodes and starting model
    first = mod.read_text().split()[len(dsurf_input.read_project(mod.parent).depths)]  # the first velocity
    mod.write_text(mod.read_text().replace(first, "%.5f" % (float(first) + 0.01)))
    joint_run.run(cfg)
    log = (tmp_path / "out_rayleigh" / "5_joint" / "log.txt").read_text()
    assert "inverted with inv.start_model_file other than that of the present" in log
    assert log.split("WARNING: ")[1].split("\n")[0] in "".join(joint_run.notes_after(cfg))  # already after swant inv
    again(love)  # with the old starting model once more
    assert "inv.start_model_file" in joint_run.other_start(cfg, love)
    love["inv"].update(start_model_file=None, depths_km=None)  # their own: nothing to agree with
    assert joint_run.other_start(cfg, love) == ""


def test_the_projects_share_the_grid_and_a_half_space_the_love_waves_need(tmp_path):
    cfg = configs(tmp_path)
    finished_inversions(tmp_path, cfg)
    data = [str(tmp_path / ("out_" + w) / "4_inv" / "data") for w in joint_run.WAVES]
    (first, second), lowest = joint_run.read_projects(*data)
    assert second.vs is first.vs and dataclasses.astuple(second.control)[1:8] == dataclasses.astuple(first.control)[1:8]
    assert lowest > 2.4 and first.vs[-1].min() >= np.float32(lowest)


def test_the_inversion_ends_when_no_shorter_update_can_lower_the_objective(tmp_path, monkeypatch):
    paths, _ = folders(tmp_path)
    lines = []
    j = JointInversion(read(paths), (1, 1), 2, say=lines.append)
    values = iter([1.0, 1e6])  # the first update raises the objective far more than its slope would lower it
    monkeypatch.setattr(j, "objective", lambda *a: next(values))
    vs, _, _, updates = j.invert(j.start)
    assert updates == 0 and vs is j.start and j.end == "converged after 0 updates"
    assert ["does not lower the objective" in s for s in lines[-2:]] == [True, False]
    assert "converged: a shorter update would lower the objective by" in lines[-1]


def test_the_synthetic_times_are_those_of_swant_checker(tmp_path):
    (rayleigh, love), true = folders(tmp_path)
    projects = read((rayleigh, love))
    j = JointInversion(projects, (1, 1), 2, **QUIET)
    for p, times in zip(projects, j.synthetic_times(true, np.ones(true.shape))):
        assert p.control.noiselevel == 0
        np.testing.assert_allclose(dsurf_main.synthetic_data(p, true, 2, None), times, rtol=1e-6)
    faster = j.synthetic_times(true, np.full(true.shape, 1.1))
    assert np.array_equal(faster[0], j.synthetic_times(true, np.ones(true.shape))[0])  # Rayleigh waves: Vsv only
    assert (faster[1] < 0.97 * times).all()


def test_the_recovery_gives_the_share_that_comes_back_and_the_share_that_leaks():
    p = np.tile([10.0, -10.0, 5.0, -5.0], 2)
    z = np.repeat([0.0, 0.5], 4)
    seen = np.array([1.0, 1, 1, 1, 1, 1, 1, 0])
    m = np.c_[np.arange(8.0), np.zeros(8), z, 0 * p, -0.2 * p, p, 0.8 * p, seen, np.ones(8)]  # pattern in gamma only
    vsv, gamma = joint_checker.recovery(m, {})
    assert vsv[:, 1].tolist() == [4, 3]
    np.testing.assert_allclose(vsv[:, 2:4], [[-1, -0.2]] * 2)
    np.testing.assert_allclose(gamma[:, 2:4], [[1, 0.8]] * 2)
    np.testing.assert_allclose(vsv[0, 4], gamma[0, 4])  # both off by a fifth of the pattern
    np.testing.assert_allclose(gamma[0, 4], 2 * np.sqrt((1 + 1 + 0.25 + 0.25) / 4))


def test_the_checkerboard_of_the_joint_inversion(tmp_path, capsys):
    cfg = configs(tmp_path, rayleigh=dict(checker=dict(noise=1e-4)))
    finished_inversions(tmp_path, cfg, iterations=4)
    command = ["checker", "-c", cfg["_file"], "--joint", "--size"]
    assert cli.main([*command, "0.01"]) == 1 and "twice the grid spacing" in capsys.readouterr().err
    assert cli.main([*command, "2.8"]) == 0  # 2.5 grid spacings
    folder = tmp_path / "out_rayleigh" / "5_checker_joint_2.8km"
    table = np.genfromtxt(folder / "data/recovery.csv", delimiter=",", names=True, dtype=None, encoding="utf-8")
    assert table.size == 3 * 2 * 3  # true models, parameters, depths
    for case, has in joint_checker.CASES.items():
        m = np.genfromtxt(folder / ("data/model_%s.csv" % case), delimiter=",", names=True)
        assert [m["true_dvsv_percent"].any(), m["true_dgamma_percent"].any()] == [bool(q) for q in has]
        for parameter, own in zip(joint_checker.PARAMETERS, has):
            slope = table["slope"][(table["case"] == case) & (table["parameter"] == parameter)]
            assert (slope > 0.4).all() if own else (abs(slope) < 0.1).all()
    assert figure_made(folder / "figures" / "pattern_gamma.png")
    assert yaml.safe_load((folder / "params.yaml").read_text())["upstream"]["love"]["4_inv"]


def test_a_period_without_a_residual_gets_no_noise(monkeypatch):
    rows = np.zeros((2, 9))
    rows[:, 8] = 0.01, np.nan
    monkeypatch.setattr(checker, "residual_table", lambda pdir: (rows, None, None))
    assert checker.noise_sd(dict(checker=dict(noise="auto")), "")[1].tolist() == [0.01, 0]
    assert checker.noise_sd(dict(checker=dict(noise=0.02)), "")[1].tolist() == [0.02, 0.02]


def test_vsh_stays_within_the_bounds_of_vs_and_the_update_is_scaled_as_a_whole(tmp_path):
    paths, _ = folders(tmp_path)
    j = JointInversion(read(paths), (1, 1), 2, **QUIET)
    c, vsv, one = j.control, j.start, np.ones_like(j.start)
    big = [np.full(j.shape, 0.25), np.full(j.shape, 1.0)]
    vsv2, gamma2 = j.updated(vsv, one, big)
    vsh = (vsv2 * gamma2)[INNER]
    assert vsh.max() == np.float32(c.maxvel) and vsh.min() < c.maxvel and (vsv2[-1] == vsv[-1]).all()
    low = j.updated(vsv, one, [np.zeros(j.shape), np.full(j.shape, -0.9)])
    np.testing.assert_allclose((low[0] * low[1])[INNER].min(), c.minvel, rtol=1e-6)
    factor = j.step_factor(big, vsv, one)
    change = np.abs(big[0] + vsv[INNER] * big[1]).max()  # of Vsh, the larger one
    np.testing.assert_allclose(factor * change, dsurf_main.MAX_STEP, rtol=1e-6)
    assert j.step_factor([0.01 * q for q in big], vsv, one) == 1


def test_shallowest_depth_uses_the_swant_inv_rule(tmp_path):
    rdir, ldir = tmp_path / "r", tmp_path / "l"
    rdir.mkdir()
    ldir.mkdir()
    (rdir / "start_fit.csv").write_text("velocity,period_s,v_average_kms\nphase,0.5,1.2\nphase,1.0,2.0\n")
    (ldir / "start_fit.csv").write_text("velocity,period_s,v_average_kms\nphase,0.5,3.6\nphase,1.0,4.0\n")
    lam_r, b_r, div_r = joint_run.shallowest_depth(rdir, "rayleigh")
    lam_l, b_l, div_l = joint_run.shallowest_depth(ldir, "love")
    assert np.isclose(lam_r, 0.6) and div_r == (3, 2)
    np.testing.assert_allclose(b_r, (0.2, 0.3))
    assert np.isclose(lam_l, 1.8) and div_l == (6, 4)
    np.testing.assert_allclose(b_l, (0.3, 0.45))
    assert (max(b_r[0], b_l[0]), max(b_r[1], b_l[1])) == b_l


def test_parallel_gamma_kernels_are_identical_to_serial():
    from scipy.sparse import csr_matrix

    rng = np.random.default_rng(8)
    matrix = csr_matrix(rng.normal(size=(20, 12)))
    serial = joint_resolution.gamma_kernels(matrix, 14, 3)
    parallel = joint_resolution.gamma_kernels(matrix, 14, 3, cores=2)
    np.testing.assert_array_equal(serial, parallel)
