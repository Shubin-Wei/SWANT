"""DSurfTomo's main program in Python: outputs and the synthetic branch (the identity with the native binary was
shown with comparison tools kept outside the repository)."""

import io

import numpy as np
import pytest

pytest.importorskip("numba")
from swant.inversion import dsurf_input, dsurf_main, least_squares  # noqa: E402
from tests.test_dsurf_forward import uniform_kernels, write_project  # noqa: E402


def project(tmp_path, iterations=2, synthetic=False):
    folder = write_project(tmp_path / "p")
    text = (
        (folder / "DSurfTomo.in")
        .read_text()
        .replace("1                                c: iterations", "%d c" % iterations)
    )
    if synthetic:
        text = text.replace("0                                c: synthetic flag", "1 c")
        model = (folder / "MOD").read_text().splitlines()
        (folder / "MOD.true").write_text("\n".join(model[1:]) + "\n")
    (folder / "DSurfTomo.in").write_text(text)
    return folder


def fake_kernels(folder):
    p = dsurf_input.read_project(folder)

    def kernels(depths, vs):
        k = uniform_kernels(p, phase=2.0)
        k.phase = k.phase + 0.1 * (vs[0] - 2.0)[None]  # depends on the model, so iterations change
        return k

    return kernels


def test_writes_native_files_and_log_lines(tmp_path):
    folder = project(tmp_path)
    screen = io.StringIO()
    timings = dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=screen)
    assert len(timings) == 2 and {"senk", "traveltime", "lsmr"} <= set(timings[0])
    names = {p.name for p in folder.iterdir()}
    assert {"DSurfTomo.inMeasure.dat", "DSurfTomo.inMeasure.dat.iter001", "DSurfTomo.inMeasure.dat.iter002"} <= names
    assert {"residualFirst.dat", "residualLast.dat", "DSurfTomo.in.log"} <= names
    rows = (folder / "DSurfTomo.inMeasure.dat").read_text().splitlines()
    assert len(rows) == 5 * 6 * 3 and len(rows[0]) == 40
    log = (folder / "DSurfTomo.in.log").read_text()
    assert log.count("mean,std_devs and rms of residual:") == 3 and "Maximum and Average DWS values:" in log
    assert log.count("final model: mean,std_devs and rms of residual:") == 1  # and one per iteration
    assert " mean,std_devs and rms of residual after weighting: " in screen.getvalue()
    residual = np.loadtxt(folder / "residualFirst.dat")
    assert residual.shape == (12, 6) and np.all((residual[:, 5] >= 0.0) & (residual[:, 5] <= 1.0))


def test_the_last_residuals_and_dws_are_those_of_the_delivered_model(tmp_path):
    """main.f90 writes residualLast.dat in its last iteration, before the update: with one iteration it equals
    residualFirst.dat.  SWANT computes it, and the DWS, again for the model it delivers."""
    folder = project(tmp_path, iterations=1)
    dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=io.StringIO(), dws_file="dws.txt")
    first, last = np.loadtxt(folder / "residualFirst.dat"), np.loadtxt(folder / "residualLast.dat")
    assert np.array_equal(first[:, 2], last[:, 2]) and not np.allclose(first[:, 1], last[:, 1])
    p = dsurf_input.read_project(folder)
    _, vs = dsurf_input.read_model(folder / "MOD", p.control.nx, p.control.ny, p.control.nz)
    final = np.loadtxt(folder / "DSurfTomo.inMeasure.dat")[:, 3]
    p.vs[:-1, 1:-1, 1:-1] = final.reshape(p.control.nz - 1, p.control.ny - 2, p.control.nx - 2)
    times = dsurf_main.forward(p, dsurf_main.REAL_FORWARD, 1, fake_kernels(folder)(p.depths, p.vs)).times
    assert np.allclose(last[: len(times), 1], times, rtol=1e-5)
    assert (folder / "dws.txt").exists()


def test_vs_model_keeps_the_fixed_half_space_below_the_inverted_nodes(tmp_path):
    from swant.inversion.run import model_table, with_half_space

    folder = project(tmp_path, iterations=1)
    dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=io.StringIO(), dws_file="dws.txt")
    p = dsurf_input.read_project(folder)
    a, dws = model_table(folder, "DSurfTomo.inMeasure.dat")
    full, dws_full = with_half_space(folder, a, dws)
    assert np.allclose(np.unique(full[:, 2]), p.depths)  # every depth node, the last one too
    n = (p.control.nx - 2) * (p.control.ny - 2)
    assert full.shape[0] == n * p.control.nz
    assert (np.unique(full[:, 2], return_counts=True)[1] == n).all()
    assert np.array_equal(full[-n:, :2], a[:n, :2]) and np.allclose(full[-n:, 3], p.vs[-1, 1:-1, 1:-1].ravel())
    assert np.array_equal(dws_full[-n:], np.zeros(n))


def test_nodes_clipped_to_the_velocity_bounds_are_counted(tmp_path):
    from swant.inversion.run import at_limits, model_table

    folder = project(tmp_path, iterations=1)
    text = (folder / "DSurfTomo.in").read_text().replace("1.0 5.0  ", "2.0 2.4  ")
    (folder / "DSurfTomo.in").write_text(text)
    dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=io.StringIO(), dws_file="dws.txt")
    v = model_table(folder, "DSurfTomo.inMeasure.dat")[0][:, 3]
    bounds, n = at_limits(folder, v)
    assert np.allclose(bounds, (2.0, 2.4))
    assert n == [int((v <= 2.0002).sum()), int((v >= 2.39976).sum())] and n[0] > 0 and n[1] > 0
    assert sum(n) < len(v)


def test_synthetic_branch_writes_true_and_inverted_models(tmp_path):
    folder = project(tmp_path, iterations=1, synthetic=True)
    dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=io.StringIO())
    names = {p.name for p in folder.iterdir()}
    assert {"Vs_model.real", "DSurfTomo.inSyn.dat", "velmap2dRc.dat"} <= names
    assert "DSurfTomo.inMeasure.dat" not in names
    # velmap2dRc.dat: one line per interior node and period, columns apart (SWANT; CalSurfG's 5f8.4 ran into each other)
    assert np.loadtxt(folder / "velmap2dRc.dat").shape == (2 * 5 * 6, 4)


def test_sparsity_line_is_read_but_not_used(tmp_path):
    """SWANT sizes the arrays from the data: a sparsity fraction that would stop native DSurfTomo does not stop it."""
    folder = project(tmp_path)
    text = (folder / "DSurfTomo.in").read_text().replace("0.5                              c: sparsity", "0.001 c")
    (folder / "DSurfTomo.in").write_text(text)
    dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=io.StringIO())
    assert "Program finishes successfully" in (folder / "DSurfTomo.in.log").read_text()


def test_noise_per_period_in_seconds(tmp_path):
    """SWANT's checkerboard noise: the standard deviation of the row's period (NOISE_FILE), not a fraction of t."""
    d = project(tmp_path)
    p = dsurf_input.read_project(d)
    c, k, true_vs = p.control, fake_kernels(d), p.vs.copy()
    clean = dsurf_main.synthetic_data(p, true_vs, 1, None, k)  # noiselevel 0
    np.savetxt(d / dsurf_main.NOISE_FILE, np.c_[c.periods_rc, 0.01 * np.arange(1, len(c.periods_rc) + 1)])
    of_waves = dsurf_main.synthetic_data(p, true_vs, 1, None, k, waves=True)  # the project itself uses rays
    assert c.travel_times == "rays" and not np.array_equal(of_waves, clean)
    noisy = dsurf_main.synthetic_data(p, true_vs, 1, None, k, noise_file=d / dsurf_main.NOISE_FILE)
    rows = p.measurements.row_periods()
    z = (noisy - clean) / (0.01 * rows)  # standard normal draws, whatever the period
    assert np.all(np.isfinite(z)) and 0 < np.abs(z).max() < 6
    np.savetxt(d / dsurf_main.NOISE_FILE, np.c_[[99.0], [0.01]])
    with pytest.raises(ValueError, match="no noise"):
        dsurf_main.synthetic_data(p, true_vs, 1, None, k, noise_file=d / dsurf_main.NOISE_FILE)


def test_progress_shows_the_stages_of_every_iteration():
    from swant.inversion.run import Progress

    said = []
    p = Progress(said.append)
    for it in (1, 2):
        p.write(" computing sensitivity matrix...\n Rayleigh wave phase velocity depth kernel\n")
        p.write(" solving the linear system (LSMR)...\n")
        p.write(" %dth iteration...\n mean,std_devs and rms of residual after weighting:   -2.4 33.5 0.034\n" % it)
    assert said[:3] == [
        "  depth kernels and travel times",
        "  iteration 1: solving the linear system (LSMR)",
        "  iteration 1: residuals after weighting, mean -2.4, standard deviation 33.5",
    ]
    assert said[4] == "  iteration 2: solving the linear system (LSMR)" and len(said) == 6
    p.write(" update x 1 does not lower the objective\n")
    p.write(" converged: the next update would lower the objective by 0.02 %\n")
    p.write(" final model: mean,std_devs and rms of residual after weighting:   -1.0 20.5 0.021\n")
    assert said[6:] == [
        "  iteration 2: update x 1 does not lower the objective",
        "  iteration 2: converged: the next update would lower the objective by 0.02 %",
        "  final model: residuals after weighting, mean -1.0, standard deviation 20.5",
    ]


def test_skip_iteration_model_files(tmp_path):
    folder = project(tmp_path, iterations=2)
    dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=io.StringIO(), write_iterations=False)
    names = {p.name for p in folder.iterdir()}
    assert {"DSurfTomo.inMeasure.dat", "residualFirst.dat", "residualLast.dat", "DSurfTomo.in.log"} <= names
    assert not any(n.startswith("DSurfTomo.inMeasure.dat.iter") for n in names)


def test_an_lsmr_that_stops_at_its_iteration_limit_is_reported(tmp_path, monkeypatch):
    folder = project(tmp_path, iterations=1)
    monkeypatch.setattr(dsurf_main, "solve_csr", lambda *a: least_squares.solve_csr(*a, maxiter=1))
    screen = io.StringIO()
    timings = dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=screen)
    assert timings[0]["lsmr_istop"] == 7 and "LSMR stopped before converging after 1 iterations" in screen.getvalue()


def test_nodes_held_at_a_bound_take_no_part_in_the_solve(tmp_path, monkeypatch):
    """Nodes at the lower bound that the data push below it are left out of the system, the others are not; away from
    the bounds the whole system is solved."""
    c = dsurf_input.read_project(project(tmp_path)).control
    vs = np.array([c.minvel, c.minvel, 2.0, c.maxvel, c.maxvel], np.float32)
    held = dsurf_main._held(vs, np.array([-1.0, 1.0, -1.0, 1.0, -1.0]), c)
    assert held.tolist() == [True, False, False, True, False]

    left = []

    def solve(*a):
        solution = least_squares.solve_csr(*a)
        left.append(int(np.sum(solution.x == 0)))
        return solution

    monkeypatch.setattr(dsurf_main, "solve_csr", solve)
    (tmp_path / "bounds").mkdir()
    folder = project(tmp_path / "bounds", iterations=3)
    text = (folder / "DSurfTomo.in").read_text().replace("1.0 5.0  ", "2.0 2.4  ")
    (folder / "DSurfTomo.in").write_text(text)
    timings = dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=io.StringIO())
    assert left == [t["held"] for t in timings] and max(left) > 0


def test_an_update_that_overshoots_is_shortened(tmp_path, monkeypatch):
    """An update eight times too long raises the objective: it is shortened until it lowers it; one of the wrong sign
    (as the bounds of Vs can make it) is not tried, and the model stays."""
    from swant.inversion import least_squares

    def scaled(factor):
        def solve(*a):
            result = least_squares.solve_csr(*a)
            return least_squares.Solution(result.x * factor, result.istop, result.itn)

        return solve

    folder = project(tmp_path, iterations=1)
    k = fake_kernels(folder)
    monkeypatch.setattr(dsurf_main, "solve_csr", scaled(8))
    assert 0 < dsurf_main.run(folder, "DSurfTomo.in", kernels=k, screen=io.StringIO())[0]["step"] < 1
    monkeypatch.setattr(dsurf_main, "solve_csr", scaled(-1))
    screen = io.StringIO()
    assert dsurf_main.run(folder, "DSurfTomo.in", kernels=k, screen=screen)[0]["step"] == 0
    assert screen.getvalue().count("computing sensitivity matrix") == 1
    assert "at the starting model the bounds of Vs leave no update that lowers" in screen.getvalue()


def test_the_shorter_step_is_the_minimum_of_the_parabola():
    f = lambda s: 3 * (s - 0.3) ** 2  # slope at 0: -1.8
    step, expected = dsurf_main.shorter(1.0, -1.8, f(1) - f(0))
    assert step == pytest.approx(0.3) and expected == pytest.approx(f(0) - f(0.3))
    assert dsurf_main.shorter(0.5, -1.8, f(0.5) - f(0))[0] == pytest.approx(0.25)  # at most half of the last
    assert dsurf_main.shorter(1.0, -1.8, 100.0)[0] == pytest.approx(0.1)  # at least a tenth


def test_the_iterations_end_after_an_update_that_brings_or_can_bring_too_little(tmp_path, monkeypatch):
    folder = project(tmp_path, iterations=5)
    k = fake_kernels(folder)

    def run(*objectives):
        values = iter(objectives)
        monkeypatch.setattr(dsurf_main, "_objective", lambda *a: next(values))
        screen = io.StringIO()
        return dsurf_main.run(folder, "DSurfTomo.in", kernels=k, screen=screen)[-1], screen.getvalue()

    f = 1e-2  # an objective that the update promises to lower by much more than CONVERGED
    last, text = run(f, 0.9999 * f)  # it brings less: the update is kept, and is the last
    assert last["promised"] > 0.01 and last["step"] == 1 and last["end"] == "converged after 1 updates"
    assert " converged: the update lowered the objective by 0.01 %" in text
    last, text = run(f, 1e6)  # the parabola through this trial expects nothing of a shorter one: the model stays
    assert last["step"] == 0 and last["end"] == "converged after 0 updates"
    assert last["last_update"] is None
    assert text.count("computing sensitivity matrix") == 2  # of the starting model and of the trial
    assert (folder / "residualFirst.dat").read_text() == (folder / "residualLast.dat").read_text()


def test_the_iterations_end_when_the_next_update_promises_too_little(tmp_path, monkeypatch):
    """Converged (here by a threshold above any decrease): no further forward calculation, the model stays."""
    folder = project(tmp_path, iterations=3)
    monkeypatch.setattr(dsurf_main, "CONVERGED", 1.0)
    screen = io.StringIO()
    timings = dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=screen)
    assert [t["step"] for t in timings] == [0.0] and screen.getvalue().count(" converged:") == 1
    assert screen.getvalue().count("computing sensitivity matrix") == 1
    assert (folder / "residualFirst.dat").read_text() == (folder / "residualLast.dat").read_text()


def test_the_smoothing_scale_follows_the_grid_spacing(tmp_path):
    from swant.inversion import dsurf_input
    from swant.inversion.model_regularization import smoothing_scale

    pr = dsurf_input.read_project(project(tmp_path))
    s = smoothing_scale(pr)
    pr.control.dvxd = pr.control.dvxd * 2  # a grid twice as coarse: half the scale
    assert s > 0 and np.isclose(smoothing_scale(pr), s / 2, rtol=1e-6)


def test_the_corner_of_an_l_curve():
    from swant.inversion.lcurve import corner, corner_angles, dominated

    misfit = np.array([1.0, 1.02, 1.08, 1.5, 4.0, 10.0])  # the weights increasing: misfit up, roughness down
    rough = np.array([10.0, 4.0, 1.6, 1.15, 1.04, 1.0])
    assert corner(corner_angles(misfit, rough)) == 2
    # the synthetic areal example (weights 0.02 ... 2): at 0.02 the residual rises above that of 0.05 (not converged)
    misfit = np.array([0.0204, 0.0168, 0.0170, 0.0179, 0.0193, 0.0213, 0.0254])
    rough = np.array([0.143, 0.0824, 0.0455, 0.0230, 0.0115, 0.00776, 0.00473])
    assert dominated(misfit, rough).tolist() == [True] + [False] * 6
    # its bends are blunt: no weight is recommended
    angles = corner_angles(misfit, rough)
    assert np.isnan(angles[[0, 1, 6]]).all() and 165 < np.nanmin(angles) and corner(angles) is None


def test_velmap_of_a_western_and_southern_grid(tmp_path):
    """-120.1234 did not fit CalSurfG's f8.4 (********) and -30.1234 ran into the longitude before it."""
    from types import SimpleNamespace

    c = SimpleNamespace(periods_rc=[1.0], gozd=-120.1234, dvzd=0.01, goxd=-30.1234, dvxd=0.01)
    dsurf_main._velmap(tmp_path / "v.dat", c, np.full((1, 3, 3), 2.5, np.float32))
    a = np.loadtxt(tmp_path / "v.dat", ndmin=2)
    assert np.allclose(a[0], [-120.1234, -30.1234, 1.0, 2.5], atol=1e-4)


def test_the_help_of_the_program_is_printed(capsys):
    with pytest.raises(SystemExit) as stopped:
        dsurf_main.main(["--help"])
    assert stopped.value.code == 0 and "80 % of the idle cores" in " ".join(capsys.readouterr().out.split())


def test_a_large_update_is_scaled_as_a_whole():
    """Nodes that cannot move, at a bound the update points beyond, do not count."""
    update, moves = np.array([1.0, -0.2, 4.0]), np.array([True, True, False])
    assert dsurf_main.limited(update, moves) == 0.5 and dsurf_main.limited(0.1 * update, moves) == 1
    assert dsurf_main.limited(update, np.zeros(3, bool)) == 1


def test_the_log_tells_how_the_iterations_ended(tmp_path, monkeypatch):
    from swant.inversion.run import Progress

    ending = dsurf_main.ending
    assert ending(4, 6, 1e-4, None) == "converged after 4 updates"
    assert ending(4, 6, 0.2, 1e-4) == "converged after 4 updates"
    assert "the model is the one it started from" in ending(0, 6, 0.2, None)
    assert ending(3, 6, 0.2, None) == (
        "NOT CONVERGED: after 3 updates none lowers the objective, though the next one promised 20 %"
    )
    folder = project(tmp_path, iterations=1)
    screen = io.StringIO()
    timings = dsurf_main.run(folder, "DSurfTomo.in", kernels=fake_kernels(folder), screen=screen)
    assert timings[-1]["end"].startswith("NOT CONVERGED: all 1 iterations used, the last lowered the objective by")
    iteration, change = timings[-1]["last_update"]
    old = dsurf_input.read_project(folder).vs[:-1, 1:-1, 1:-1].ravel()
    new = np.loadtxt(folder / "DSurfTomo.inMeasure.dat")[:, 3]
    assert iteration == 1
    np.testing.assert_allclose(change.ravel(), 100 * (new - old) / old, atol=0.0004)
    said = []
    p = Progress(said.append)
    p.write(screen.getvalue())
    assert "  end of the iterations: " + timings[-1]["end"] in said


def test_last_line_update_reports_depth_and_actual_node_groups(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from swant.inversion import run
    from swant.plotting import inv_figures

    nodes = np.array([[0, 0, 0, 2], [0, 0.01, 0, 2], [0.01, 0, 0.1, 2], [0.01, 0.01, 0.1, 2]])
    dws = np.array([1, 0, 0, 1])
    stations = {i: {"lon": x, "lat": 0.0} for i, x in enumerate((0.0, 0.01))}
    monkeypatch.setattr(run, "model_table", lambda *a: (nodes, dws))
    monkeypatch.setattr(inv_figures, "surfdata_stations", lambda *a: stations)
    monkeypatch.setattr(dsurf_input, "read_control", lambda *a: SimpleNamespace(dvxd=0.01, dvzd=0.01))
    messages = []
    run.last_line_update(tmp_path, SimpleNamespace(say=messages.append), (7, np.array([2, -4, 1, 3])))
    assert "iteration 7" in messages[0]
    assert messages[-2].split() == ["0", "2", "4", "4"]
    assert messages[-1].split() == ["0.1", "1", "3", "1"]
