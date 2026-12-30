"""Unit tests for Rayleigh-wave 2-psi azimuthal anisotropy kernels, ray weights, and inversion."""

import math

import numpy as np
import pytest

pytest.importorskip("numba")
from swant.inversion import dsurf_disp96 as D  # noqa: E402
from swant.inversion import dsurf_forward, dsurf_input, dsurf_kernels, dsurf_main, dsurf_sregn  # noqa: E402
from swant.inversion.azimuthal import (  # noqa: E402
    INNER,
    AzimuthalInversion,
    azimuth_bins,
    fast_direction_diff,
    gc_gs_from_amp_phi,
    strength_and_fast_direction,
)
from tests.test_dsurf_forward import write_project  # noqa: E402

F4 = np.float32
DEPTHS_1D = np.array([0.0, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0], F4)
MODELS_1D = {
    "gradient": np.array([0.8, 1.1, 1.3, 1.6, 1.9, 2.2, 2.5, 2.8, 3.0, 3.2, 3.3], F4),
    "slow_layer": np.array([1.4, 1.5, 1.2, 1.1, 1.6, 2.2, 2.5, 2.8, 3.0, 3.2, 3.3], F4),
    "hard_rock": np.array([2.6, 2.7, 2.8, 2.9, 3.0, 3.1, 3.2, 3.3, 3.35, 3.4, 3.45], F4),
}
PERIODS_1D = np.array([0.1, 0.2, 0.5, 1.0, 2.0], np.float64)


def _flat_eval(vs, period, bc_equal_gc=False):
    minthk = F4(5.0)
    cg, cp, _ = D.column_roots(DEPTHS_1D, vs, minthk, np.array([period]), 0, 0.0, False, None)
    ug, _, _ = D.column_roots(DEPTHS_1D, vs, minthk, np.array([period]), 1, 0.0, False, None)
    vp, rho = D.materials(vs, 0.0)
    n, th, a, b, r = D.refine(minthk, DEPTHS_1D, vp, vs, rho)
    zd, za, zb, zrho, vtp, rtp, rhof, rho2f, bb2f = dsurf_sregn._prepare_flat_model(n, th, a, b, r)
    dcda = np.empty(n, np.float64)
    dcdb = np.empty(n, np.float64)
    dcdr = np.empty(n, np.float64)
    dcg = np.empty(n, np.float64)
    moduli = np.empty((n, 7), np.float64)
    dsurf_sregn._sregn96_flat(
        n, zd, za, zb, zrho, vtp, rtp, rhof, rho2f, bb2f, period, cp[0], dcda, dcdb, dcdr, dcg, bc_equal_gc, moduli
    )
    return cg[0], cp[0], ug[0], za, zb, zrho, dcg, moduli


def test_moduli_sum_equals_c_squared_over_2U():
    """Check 1: sum of A, C, L, F energy terms equals c^2 / (2 U) for all 15 model-period pairs."""
    for name, vs in MODELS_1D.items():
        for t in PERIODS_1D:
            _, cp, ug, _, _, _, _, moduli = _flat_eval(vs, t)
            total = moduli[:, :4].sum()
            expected = cp * cp / (2.0 * ug)
            assert abs(total / expected - 1.0) < 2.0e-4, f"{name} T={t}: {total / expected}"


def test_kg_matches_depthkernel_ti_formula():
    """Check 2: K_G matches depthkernelTI.f90 lines 101-103 using SWANT's own partials."""
    for name, vs in MODELS_1D.items():
        for t in PERIODS_1D:
            _, _, _, za, zb, zrho, dcg, moduli = _flat_eval(vs, t, bc_equal_gc=False)
            ta = zrho * za * za
            tl = zrho * zb * zb
            tf = ta - 2.0 * tl
            dcdah = moduli[:, 4]
            dcdbv = moduli[:, 5]
            dcdn = moduli[:, 6]
            dcr_da = 0.5 / (zrho * za) * dcdah - tf / ((ta - 2.0 * tl) ** 2) * dcdn
            dcr_dl = 0.5 / (zrho * zb) * dcdbv + 2.0 * tf / ((ta - 2.0 * tl) ** 2) * dcdn
            expected = dcr_da * ta + dcr_dl * tl
            np.testing.assert_allclose(dcg, expected, rtol=1e-11, atol=1e-13, err_msg=f"{name} T={t}")

            _, _, _, _, _, _, dcg_eq, _ = _flat_eval(vs, t, bc_equal_gc=True)
            expected_eq = (dcr_da + dcr_dl) * tl
            np.testing.assert_allclose(dcg_eq, expected_eq, rtol=1e-11, atol=1e-13, err_msg=f"{name} eq T={t}")


def _write_uniform_azim_project(folder, vs0=2.0, period=0.5):
    """Uniform Vs model with paths along N (0), E (90), NE (45), NW (135) and reverse directions."""
    folder.mkdir(parents=True, exist_ok=True)
    nx, ny, nz = 12, 12, 6
    goxd, gozd = 35.06, 104.94
    dvxd, dvzd = 0.01, 0.012
    depths = np.array([0.0, 0.25, 0.5, 1.0, 2.0, 4.0], F4)
    # Center near (35.005, 105.006)
    clat, clon = 35.005, 105.006
    dlat, dlon = 0.03, 0.03 / math.cos(math.radians(clat))
    # Stations: center, N, S, E, W, NE, SW, NW, SE
    pts = [
        (clat, clon),
        (clat + dlat, clon),
        (clat - dlat, clon),
        (clat, clon + dlon),
        (clat, clon - dlon),
        (clat + dlat * 0.7, clon + dlon * 0.7),
        (clat - dlat * 0.7, clon - dlon * 0.7),
        (clat + dlat * 0.7, clon - dlon * 0.7),
        (clat - dlat * 0.7, clon + dlon * 0.7),
    ]
    c_true = D.column_phase(depths, np.full(nz, vs0, F4), F4(3), np.array([period]), 0)[0]
    (folder / "DSurfTomo.in").write_text(
        "c\nc\nc\n"
        "surfdata.dat\n"
        f"{nx} {ny} {nz}\n"
        f"{goxd} {gozd}\n"
        f"{dvxd} {dvzd}\n"
        f"{len(pts)}\n"
        "1.0 0.03\n"
        "3\n"
        "0.5 5.0\n"
        "4\n"
        "0.1\n"
        "1\n"
        f"{period}\n"
        "0\n0\n0\n0\n0.0\n3.0\nrays\n"
    )
    with open(folder / "MOD", "w") as fh:
        fh.write(" ".join(str(float(d)) for d in depths) + "\n")
        for _ in range(nz * ny):
            fh.write(" ".join([f"{vs0:.5f}"] * nx) + "\n")
    lines = []
    # Pairs: N (0), E (90), NE (45), NW (135), S (180), W (270), SW (225), SE (315)
    for src_i, dst_i in [(0, 1), (0, 3), (0, 5), (0, 7), (0, 2), (0, 4), (0, 6), (0, 8)]:
        slat, slon = pts[src_i]
        dlat_i, dlon_i = pts[dst_i]
        lines.append(f"# {slat:.6f} {slon:.6f} 1 2 0\n")
        lines.append(f"{dlat_i:.6f} {dlon_i:.6f} {c_true:.6f}\n")
    (folder / "surfdata.dat").write_text("".join(lines))
    return folder, c_true, ["N", "E", "NE", "NW", "S", "W", "SW", "SE"]


@pytest.mark.parametrize(
    "gc_val, gs_val, expected_signs",
    [
        # Pure Gc > 0: fast N/S (dt < 0), slow E/W (dt > 0), NE/NW near 0
        (0.04, 0.0, {"N": -1, "S": -1, "E": 1, "W": 1, "NE": 0, "NW": 0, "SW": 0, "SE": 0}),
        # Pure Gs > 0: fast NE/SW (dt < 0), slow NW/SE (dt > 0), N/E near 0
        (0.0, 0.04, {"N": 0, "S": 0, "E": 0, "W": 0, "NE": -1, "SW": -1, "NW": 1, "SE": 1}),
    ],
)
def test_uniform_anisotropy_travel_times_and_signs(tmp_path, gc_val, gs_val, expected_signs):
    """Check 3: uniform Vs and uniform (Gc, Gs) match r/c * (1 - delta(psi)) with correct signs."""
    folder, c_true, labels = _write_uniform_azim_project(tmp_path / "uni", vs0=2.0, period=0.5)
    p = dsurf_input.read_project(folder)
    az = AzimuthalInversion(p, workers=2, say=lambda _: None)
    # Uniform (Gc, Gs) on all inverted nodes (half-space kept 0, but deep enough at T=0.5 s, Vs=2 km/s, lambda=1 km)
    gc = np.full(p.vs.shape, gc_val)
    gs = np.full(p.vs.shape, gs_val)
    gc[-1] = gs[-1] = 0.0

    f = az.forward(p.vs, anisotropic=True)
    t_iso = f.times.astype(np.float64)
    t_aniso = t_iso + f.jacobian_cos @ gc[INNER].ravel() + f.jacobian_sin @ gs[INNER].ravel()

    # Exact 1-D K_G integrated across inverted depths
    dcg_sum = f.jacobian_cos.shape  # noqa: F841
    k_g_nodes = dsurf_kernels.depth_kernels(
        p.depths, p.vs, p.control.periods_rc, p.control.minthk, workers=1, interior_only=False, azim=True
    ).azim[0, 5, 5, :-1]
    kg_total = k_g_nodes.sum()

    dist = p.measurements.distance.astype(np.float64)
    t_exact_iso = dist / c_true
    max_iso_err = np.max(np.abs(t_iso - t_exact_iso))

    # Path azimuth clockwise from north
    rows = p.measurements.calsurfg_rows()
    kk, ss, rr = rows[:, 0] - 1, rows[:, 1], rows[:, 2]
    sx, sz = p.measurements.scx[kk, ss], p.measurements.scz[kk, ss]
    rx, rz, _ = p.measurements.receiver_arrays(kk, ss, rr)
    psi = np.arctan2((rz - sz) * np.sin(0.5 * (sx + rx)), sx - rx)
    delta = (kg_total / c_true) * (gc_val * np.cos(2.0 * psi) + gs_val * np.sin(2.0 * psi))
    t_hand = t_exact_iso * (1.0 - delta)

    np.testing.assert_allclose(t_aniso, t_hand, atol=max_iso_err + 1e-3)
    dt = t_aniso - t_iso
    for lbl, dt_i in zip(labels, dt):
        sgn = expected_signs[lbl]
        if sgn == 0:
            assert abs(dt_i) < 0.05 * np.max(np.abs(dt)), f"{lbl}: dt={dt_i}"
        else:
            assert np.sign(dt_i) == sgn and abs(dt_i) > 0.01, f"{lbl}: dt={dt_i}"


def test_anisotropic_off_matches_isotropic_forward(tmp_path):
    """When azimuthal anisotropy is off, AzimuthalInversion.forward matches dsurf_forward.forward identically
    within the same checkout (cross-branch comparison against MAIN is run separately)."""
    folder = write_project(tmp_path / "fwd")
    p = dsurf_input.read_project(folder)
    res1 = dsurf_forward.forward(p, dsurf_main.REAL_FORWARD, workers=2)
    az = AzimuthalInversion(p, workers=2, say=lambda _: None)
    res2 = az.forward(p.vs, anisotropic=False)
    assert np.array_equal(res1.times, res2.times)
    assert np.array_equal(res1.jacobian.data, res2.jacobian.data)
    assert np.array_equal(res1.jacobian.indices, res2.jacobian.indices)
    assert res2.jacobian_cos is None and res2.jacobian_sin is None
    assert res2.azim_skipped == 0


def test_small_vs_weight_and_bound_do_not_stall_anisotropy(tmp_path):
    """With small Vs weight and Vsv hitting minvel, (Gc/L, Gs/L) still reaches fixed-Vsv optimality."""
    folder, _, _ = _write_uniform_azim_project(tmp_path / "stall", vs0=2.0, period=0.5)
    p = dsurf_input.read_project(folder)
    # Place part of the interior Vsv at minvel with a small Vs weight.
    p.control.weight = F4(0.05)
    p.control.minvel = F4(1.98)
    p.control.maxiter = 6
    vs_start = p.vs.copy()
    vs_start[INNER][:, 1:4, 1:4] = F4(1.98)

    az = AzimuthalInversion(p, workers=2, say=lambda _: None)
    gc_t, gs_t = gc_gs_from_amp_phi(0.03, 35.0)
    gc_m = np.full(p.vs.shape, gc_t)
    gs_m = np.full(p.vs.shape, gs_t)
    gc_m[-1] = gs_m[-1] = 0.0
    f = az.forward(vs_start, anisotropic=True)
    obs = f.times + f.jacobian_cos @ gc_m[INNER].ravel() + f.jacobian_sin @ gs_m[INNER].ravel()
    az.observed = obs.astype(np.float32)

    smooth_g = az.smooth_g(0.2, 0.01)
    vsv_r, gc_r, gs_r, state_r, n_it = az.invert(vs_start, np.zeros_like(vs_start), np.zeros_like(vs_start), smooth_g)
    assert n_it >= 1
    assert np.all(vsv_r[INNER] >= p.control.minvel)

    # One extra fixed-Vsv solve should barely move (Gc, Gs) or lower the objective.
    before = az.objective(state_r, state_r.weights, vsv_r, gc_r, gs_r, smooth_g)
    gc_opt, gs_opt, times_opt = az._solve_aniso_fixed_vsv(state_r, state_r.weights, gc_r, gs_r, smooth_g)
    temp = az._state_from_times(state_r, times_opt)
    after = az.objective(temp, state_r.weights, vsv_r, gc_opt, gs_opt, smooth_g)
    assert after >= before * (1.0 - 1e-3)

    a_r, p_r = strength_and_fast_direction(gc_r[INNER], gs_r[INNER])
    a_opt, _ = strength_and_fast_direction(gc_opt[INNER], gs_opt[INNER])
    bins = azimuth_bins(p, state_r.matrices[0])
    mask = bins > 0
    assert mask.any()
    rel_change = abs(np.median(a_opt[mask]) - np.median(a_r[mask])) / max(np.median(a_opt[mask]), 1e-12)
    assert rel_change < 0.01
    assert np.median(fast_direction_diff(p_r[mask], 35.0)) < 10.0


def test_channel_decay_skips_azim_kernel():
    """Strong low-velocity channel sets K_G to 0 and increments azim_skipped."""
    dep = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 2.0, 4.0], F4)
    # Strong fast cap over very slow channel: _channel_decay > 7.5 at short periods
    vs = np.array([3.2, 3.2, 3.2, 0.9, 0.9, 2.5, 3.0, 3.4], F4)[:, None, None]
    vs = np.broadcast_to(vs, (dep.size, 4, 4)).copy()
    periods = np.array([0.1, 0.2, 1.5], np.float64)
    k = dsurf_kernels.depth_kernels(dep, vs, periods, F4(5.0), workers=1, interior_only=True, azim=True)
    assert k.azim_skipped > 0
    # Short period with strong decay must be zeroed at interior nodes
    assert np.all(k.azim[0, 1:-1, 1:-1, :] == 0.0)
    # Long period is unaffected and nonzero
    assert np.any(k.azim[2, 1:-1, 1:-1, :] > 0.0)


def test_strength_and_fast_direction_roundtrip_and_rotation(tmp_path):
    """Helper roundtrip and rotational invariance of the joint solver."""
    amp = np.array([0.01, 0.02, 0.035])
    phi = np.array([0.0, 37.5, 142.0])
    gc, gs = gc_gs_from_amp_phi(amp, phi)
    amp2, phi2 = strength_and_fast_direction(gc, gs)
    np.testing.assert_allclose(amp2, amp, rtol=1e-12)
    np.testing.assert_allclose(fast_direction_diff(phi2, phi), 0.0, atol=1e-10)

    # Small symmetric-azimuth recovery + rotation invariance
    folder, _, _ = _write_uniform_azim_project(tmp_path / "inv", vs0=2.0, period=0.5)
    p = dsurf_input.read_project(folder)
    res_a = []
    for phi_true in (20.0, 65.0):
        az = AzimuthalInversion(p, workers=2, say=lambda _: None)
        gc_t, gs_t = gc_gs_from_amp_phi(0.02, phi_true)
        gc_m = np.full(p.vs.shape, gc_t)
        gs_m = np.full(p.vs.shape, gs_t)
        gc_m[-1] = gs_m[-1] = 0.0
        f = az.forward(p.vs, anisotropic=True)
        obs = f.times + f.jacobian_cos @ gc_m[INNER].ravel() + f.jacobian_sin @ gs_m[INNER].ravel()
        az.observed = obs.astype(np.float32)
        _, gc_r, gs_r, state, _ = az.release(p.vs, 0.2, 0.01)
        a_r, p_r = strength_and_fast_direction(gc_r[INNER], gs_r[INNER])
        bins = azimuth_bins(p, state.matrices[0])
        assert bins.shape == az.shape
        res_a.append((a_r, p_r, bins))
    # Median amplitude agrees across 45-degree rotation and fast direction follows phi_true
    mask = res_a[0][2] > 0
    assert mask.any()
    np.testing.assert_allclose(np.median(res_a[0][0][mask]), np.median(res_a[1][0][mask]), rtol=0.1)
    assert np.median(fast_direction_diff(res_a[0][1][mask], 20.0)) < 10.0
    assert np.median(fast_direction_diff(res_a[1][1][mask], 65.0)) < 10.0
