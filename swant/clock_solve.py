"""Network inversion, noise-direction and local-source checks, and station flagging for swant clock."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from . import beam, fj, noise_sources
from .clock_measure import DIST_WL, bandpass_ccf, branch_snrs
from .plotting.maps import hull_ring, inside_polygon

SIGMA_MULT = 3.0  # 3-sigma significance threshold (standard Gaussian / disp_qc.py)
HUBER_K = 1.345  # 95 % asymptotic efficiency constant for Huber IRLS (Huber 1964)
BEAM_DB = 6.0  # peak-to-median contrast on surface-wave slowness ring (4x power; matches source_figures.py FLOOR)
LOCAL_SOURCE_RATIO = 2.0  # Bartlett local-to-plane-wave limit (matches noise_sources.Search.beside plane_fit < 0.5)


def _active_stations(i_idx, j_idx, n_sta, min_pairs=2):
    """Stations in the largest connected component with at least min_pairs valid measurements."""
    keep = np.ones(len(i_idx), dtype=bool)
    while True:
        if not keep.any():
            return np.array([], dtype=int), np.zeros(len(i_idx), dtype=bool)
        deg = np.bincount(i_idx[keep], minlength=n_sta) + np.bincount(j_idx[keep], minlength=n_sta)
        bad = deg < min_pairs
        new_keep = keep & (~bad[i_idx]) & (~bad[j_idx])
        if np.array_equal(new_keep, keep):
            break
        keep = new_keep
    ii, jj = i_idx[keep], j_idx[keep]
    adj = csr_matrix((np.ones(2 * len(ii)), (np.r_[ii, jj], np.r_[jj, ii])), shape=(n_sta, n_sta))
    n_comp, labels = connected_components(adj, directed=False)
    deg = np.bincount(ii, minlength=n_sta) + np.bincount(jj, minlength=n_sta)
    best = int(np.argmax([int(np.sum((labels == c) & (deg > 0))) for c in range(n_comp)]))
    active = np.flatnonzero((labels == best) & (deg > 0))
    return active, np.isin(i_idx, active) & np.isin(j_idx, active) & keep


def invert_network(i_idx, j_idx, d, weights, n_sta, factor=2.0, min_pairs=2):
    """Weighted least-squares inversion via direct SVD (Weemstra et al. 2021, eqs. 12-13, 16-17)."""
    valid = np.isfinite(d) & np.isfinite(weights) & (weights > 0)
    iv, jv, dv, wv = i_idx[valid], j_idx[valid], d[valid], weights[valid]
    active, in_comp = _active_stations(iv, jv, n_sta, min_pairs=min_pairs)
    tau = np.full(n_sta, np.nan, dtype=np.float64)
    sigma = np.full(n_sta, np.nan, dtype=np.float64)
    n_used = np.zeros(n_sta, dtype=int)
    sta_med_res = np.full(n_sta, np.nan, dtype=np.float64)
    if len(active) < 2 or in_comp.sum() < 2:
        return {
            "tau": tau,
            "sigma": sigma,
            "n_used": n_used,
            "n_obs": int(in_comp.sum()),
            "rms_res": np.nan,
            "sta_med_res": sta_med_res,
        }

    iv, jv, dv, wv = iv[in_comp], jv[in_comp], dv[in_comp], wv[in_comp]
    loc_i = np.searchsorted(active, iv)
    loc_j = np.searchsorted(active, jv)
    m_obs, n_act = len(dv), len(active)
    A = np.zeros((m_obs, n_act), dtype=np.float64)
    rows = np.arange(m_obs)
    A[rows, loc_i] = factor
    A[rows, loc_j] = -factor

    w = wv / np.max(wv)
    Aw = A * w[:, None]
    dw = dv * w
    U, s_vals, Vt = np.linalg.svd(Aw, full_matrices=False)
    tol = 1e-10 * s_vals[0] if s_vals.size and s_vals[0] > 0.0 else 0.0
    keep = s_vals > tol
    rank = int(keep.sum())
    x = Vt[keep].T @ ((U[:, keep].T @ dw) / s_vals[keep])
    res = dv - A @ x
    res_w = res * w
    dof = max(1, m_obs - rank)
    sigma2 = float(np.dot(res_w, res_w) / dof)
    cov_diag = sigma2 * np.sum((Vt[keep].T / s_vals[keep]) ** 2, axis=1)

    tau[active] = x - float(np.median(x))
    sigma[active] = np.sqrt(np.maximum(0.0, cov_diag))
    n_used[active] = np.bincount(loc_i, minlength=n_act) + np.bincount(loc_j, minlength=n_act)
    abs_res = np.abs(res) / factor
    for k_loc, s_glob in enumerate(active):
        rm = (loc_i == k_loc) | (loc_j == k_loc)
        if rm.any():
            sta_med_res[s_glob] = float(np.median(abs_res[rm]))
    rms_res = float(np.sqrt(np.mean(res**2)))
    return {
        "tau": tau,
        "sigma": sigma,
        "n_used": n_used,
        "n_obs": int(m_obs),
        "rms_res": rms_res,
        "sta_med_res": sta_med_res,
    }


def invert_network_robust(i_idx, j_idx, d, weights, n_sta, factor=2.0, min_pairs=2, n_iter=5):
    """Huber iteratively reweighted least squares (IRLS) around direct-SVD network inversion."""
    valid = np.isfinite(d) & np.isfinite(weights) & (weights > 0)
    iv, jv, dv, wv = i_idx[valid], j_idx[valid], d[valid], weights[valid]
    cur = invert_network(iv, jv, dv, wv, n_sta, factor=factor, min_pairs=min_pairs)
    if cur["n_obs"] < 2:
        return cur
    tau = cur["tau"]
    for _ in range(n_iter):
        ti, tj = tau[iv], tau[jv]
        ok = np.isfinite(ti) & np.isfinite(tj)
        if not ok.any():
            break
        res = dv[ok] - factor * (ti[ok] - tj[ok])
        scale = float(1.4826 * np.median(np.abs(res)))
        if scale <= 1e-12:
            break
        k = HUBER_K * scale
        h = np.where(np.abs(res) <= k, 1.0, k / np.maximum(np.abs(res), 1e-30))
        w_adj = wv.copy()
        w_adj[ok] *= np.sqrt(h)
        w_adj[~ok] = 0.0
        nxt = invert_network(iv, jv, dv, w_adj, n_sta, factor=factor, min_pairs=min_pairs)
        if nxt["n_obs"] < 2:
            break
        cur = nxt
        tau = cur["tau"]
    return cur


def check_noise_direction(stack_path, ccf_filt, dist_km, fs, maxlag, fine_band, vel_range, array_type="areal"):
    """Measure directional contrast of the noise field in dB.

    For areal arrays: uses cross-correlation beamforming (swant.beam.bands_power; Ruigrok et al. 2017) on the
    surface-wave slowness ring [1/v_fast, 1/v_slow], returning 10 * log10(max / median) over azimuth.
    For linear arrays: returns the median causal/acausal amplitude ratio in dB across eligible pairs.
    """
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    if array_type == "line":
        sp, sn, elig = branch_snrs(ccf_filt, dist_km, fs, maxlag, fine_band[0], fine_band[1], vel_range)
        good = elig & (sp > 0) & (sn > 0)
        if not good.any():
            return 0.0, False
        ratio = np.maximum(sp[good], sn[good]) / np.maximum(np.minimum(sp[good], sn[good]), 1e-12)
        beam_db = float(20.0 * np.log10(np.median(ratio)))
        return beam_db, bool(beam_db >= BEAM_DB)

    rows = np.arange(len(dist_km), dtype=int)
    fc = 0.5 * (fine_band[0] + fine_band[1])
    v_ref = 0.5 * (v_slow + v_fast)
    elig_rows = rows[dist_km >= DIST_WL * (v_ref / fc)]
    if len(elig_rows) >= 3:
        rows = elig_rows
    out = beam.bands_power(stack_path, rows, [tuple(fine_band)], v_slow)
    slowness, pwr, _ = out[tuple(fine_band)]
    ring = (slowness >= 1.0 / v_fast) & (slowness <= 1.0 / v_slow)
    if not ring.any():
        ring = slowness > 0.0
    ring_az = np.max(pwr[ring], axis=0)
    med = float(np.median(ring_az))
    mx = float(np.max(ring_az))
    if med > 0.0 and mx > 0.0:
        beam_db = float(10.0 * np.log10(mx / med))
    else:
        beam_db = 0.0
    return beam_db, bool(beam_db >= BEAM_DB)


def estimate_phase_velocity(ccf, dist_km, fs, f_grid, vel_range):
    """Estimate 1-D array-average phase velocity c(f_grid) via F-J ridge picking (Wang et al. 2019).

    Drops lags later than dist / v_slow + 2 / f_min and keeps lag 0, where waves across the path arrive.
    """
    nlag = ccf.shape[1]
    half = nlag // 2
    lag = (np.arange(nlag) - half) / fs
    f_arr = np.asarray(f_grid, dtype=np.float64)
    v_slow, v_fast = float(vel_range[0]), float(vel_range[1])
    t_cut = dist_km[:, None] / v_slow + 2.0 / float(f_arr[0])
    ccf_w = ccf * (np.abs(lag[None, :]) <= t_cut)
    c_scan = np.linspace(v_slow, v_fast, 120)
    x_fj = fj.spectrum_at(ccf_w, lag, f_arr)
    img = np.array([fj.fj_integral(x_fj[:, k], dist_km, 2.0 * np.pi * fk / c_scan) for k, fk in enumerate(f_arr)])
    pick = fj.ridge(img, c_scan, f_arr, None, 2.0)
    if np.isfinite(pick).sum() >= 2:
        ok = np.isfinite(pick)
        return np.interp(np.arange(len(f_arr)), np.flatnonzero(ok), pick[ok])
    return np.array([c_scan[int(np.argmax(row))] for row in img], dtype=np.float64)


def check_local_noise_source(ccf, lon, lat, i_idx, j_idx, dist_km, fs, fmin, fmax, fine_band, vel_range, n_cores=1):
    """Detect noise sources inside or beside the array using Bartlett matched-field processing (swant.noise_sources).

    Follows Corciulo et al. (2012), Sergeant et al. (2020), and Zhang et al. (2022). Returns (local_ratio, is_local),
    where local_ratio = max(B_inside, B_beside) / max(B_plane_wave).
    """
    xy = beam.offsets_km(lon, lat)
    xy = xy - xy.mean(axis=0)
    aperture = float(np.hypot(*(xy.max(axis=0) - xy.min(axis=0))))
    if aperture <= 0.0:
        return 0.0, False

    f_lo, f_hi = max(float(fmin), float(fine_band[0])), min(float(fmax), float(fine_band[1]))
    if f_hi <= f_lo:
        f_lo, f_hi = float(fine_band[0]), float(fine_band[1])
    f_grid = np.linspace(f_lo, f_hi, 7)
    c_est = estimate_phase_velocity(ccf, dist_km, fs, f_grid, vel_range)
    wl = float(np.median(c_est / f_grid))
    narrow, _ = noise_sources.extent(xy)
    if narrow < wl:
        return 0.0, False

    k_vec = 2.0 * np.pi * f_grid / c_est
    step = max(wl / 4.0, aperture / 40.0)
    half_n = int(np.ceil(aperture / step))
    axis = np.arange(-half_n, half_n + 1) * step
    gx, gy = np.meshgrid(axis, axis)
    points = np.stack([gx, gy], axis=-1).reshape(-1, 2)
    azimuth = np.arange(0.0, 360.0, 2.0)

    pt_paths = noise_sources.point_paths(xy, points)
    pl_paths = noise_sources.plane_paths(xy, azimuth)
    inside = inside_polygon(*points.T, hull_ring(*xy.T))

    # Classify near-field exterior points using the same plane-wave fit < 0.5 rule as noise_sources.Search.beside
    towards = np.degrees(np.arctan2(*points.T))
    plane_fit = np.zeros(len(points), dtype=np.float64)
    chunk = noise_sources.CHUNK
    for first in range(0, len(points), chunk):
        part = slice(first, first + chunk)
        bent = pt_paths[part] - noise_sources.plane_paths(xy, towards[part])
        for kk in k_vec:
            plane_fit[part] += np.abs(np.exp(1j * kk * bent).mean(axis=1)) ** 2 / len(k_vec)
    beside = (~inside) & (plane_fit < 0.5)

    nlag = ccf.shape[1]
    half_lag = nlag // 2
    lag = (np.arange(nlag) - half_lag) / fs
    ccf_f = bandpass_ccf(ccf, fs, fine_band[0], fine_band[1])
    spec = ccf_f @ np.exp(-2j * np.pi * np.outer(lag, f_grid))
    mat = noise_sources.as_matrix(spec, i_idx, j_idx, len(xy)).astype(np.complex64)
    denom = float(np.abs(mat).sum()) + 1e-30
    all_paths = np.r_[pt_paths, pl_paths]

    def _eval_chunk(first):
        sub = all_paths[first : first + chunk]
        out = np.zeros(len(sub), dtype=np.float64)
        for m_mat, kk in zip(mat, k_vec):
            wave = np.exp(1j * (kk * sub).astype(np.float32))
            v = wave.conj() @ m_mat
            out += np.einsum("ij,ij->i", v.real, wave.real) - np.einsum("ij,ij->i", v.imag, wave.imag)
        return out / denom

    starts = list(range(0, len(all_paths), chunk))
    if n_cores > 1 and len(starts) > 1:
        with ThreadPoolExecutor(max_workers=n_cores) as pool:
            b_all = np.concatenate(list(pool.map(_eval_chunk, starts)))
    else:
        b_all = np.concatenate([_eval_chunk(s) for s in starts])

    b_pt, b_pl = b_all[: len(points)], b_all[len(points) :]
    b_plane_max = float(np.max(b_pl)) if b_pl.size else 0.0
    b_in_max = float(np.max(b_pt[inside])) if inside.any() else 0.0
    b_be_max = float(np.max(b_pt[beside])) if beside.any() else 0.0
    local_ratio = max(b_in_max, b_be_max) / max(b_plane_max, 1e-30)
    return float(local_ratio), bool(local_ratio > LOCAL_SOURCE_RATIO)


def judge_stations(
    mean_tau,
    offset,
    error,
    var_s,
    var_err,
    quarter_period_s,
    fine_med_res=None,
    within=None,
    uneven_noise=False,
):
    """Return per-station check flag, max |offset|, drift range, and window indices of min/max."""
    n_win, n_sta = offset.shape
    check = np.full(n_sta, "", dtype="U24")
    max_abs = np.full(n_sta, np.nan)
    drift = np.full(n_sta, np.nan)
    idx_min = np.zeros(n_sta, dtype=int)
    idx_max = np.zeros(n_sta, dtype=int)

    for s in range(n_sta):
        has_drift = False
        if n_win >= 2:
            vok = np.isfinite(var_s[:, s]) & np.isfinite(var_err[:, s])
            if vok.sum() >= 2:
                vi = np.flatnonzero(vok)
                i_lo = int(vi[np.argmin(var_s[vi, s])])
                i_hi = int(vi[np.argmax(var_s[vi, s])])
                idx_min[s], idx_max[s] = i_lo, i_hi
                drift[s] = float(var_s[i_hi, s] - var_s[i_lo, s])
                d_err = float(np.hypot(var_err[i_lo, s], var_err[i_hi, s]))
                has_drift = (drift[s] >= quarter_period_s) and (drift[s] > SIGMA_MULT * d_err)

        if uneven_noise:
            check[s] = "drift/jump" if has_drift else "uneven noise"
            continue

        if (within is not None and not within[s]) or not np.isfinite(mean_tau[s]):
            check[s] = "drift/jump" if has_drift else "unmeasurable"
            continue

        if fine_med_res is not None and np.isfinite(fine_med_res[s]) and fine_med_res[s] > quarter_period_s:
            check[s] = "drift/jump" if has_drift else "unmeasurable"
            continue

        ok = np.isfinite(offset[:, s]) & np.isfinite(error[:, s])
        has_off = False
        if ok.any():
            max_abs[s] = float(np.max(np.abs(offset[ok, s])))
            has_off = bool(
                np.any(
                    (np.abs(offset[ok, s]) > SIGMA_MULT * error[ok, s]) & (np.abs(offset[ok, s]) >= quarter_period_s)
                )
            )
        if has_drift:
            check[s] = "drift/jump"
        elif has_off:
            check[s] = "offset"
    return check, max_abs, drift, idx_min, idx_max
