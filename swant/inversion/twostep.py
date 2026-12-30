"""Two-step 3-D surface-wave inversion (swant twostep): 1-D Vs inversion at each node of swant maps.

At every grid node inside the station array with ray coverage (finite v_kms, finite resolution_km, dws > 0) and at
least MIN_PERIODS valid measurements, invert the local phase and/or group velocity curve for a 1-D Vs profile (Vsh for
Love waves), using the same forward calculation and depth-kernel derivatives as swant inv (dsurf_disp96,
dsurf_kernels._kernel; Brocher 2005 or inv.vp_vs_ratio), the same depth-node rule (inv.depths_km or
start_model.depth_nodes), and the same 1-D starting model (inv.start_model_file or start_model.invert1d).

Because swant maps' sigma_kms is only the random data error and excludes smoothing bias (1 sigma covers 1-36 % of true
values on the areal synthetic), it is combined in quadrature with a 1 % relative error floor (ERROR_FLOOR, following
Yao et al. 2008; Herrmann 2013 surf96 minimum error floor):

    e_i = sqrt((sigma_i / d_i)^2 + ERROR_FLOOR^2),   w_{d,i} = ERROR_FLOOR / (e_i * d_i * sqrt(N)).

When sigma_kms is missing or negligible compared with 1 %, w_{d,i} reduces to start_model.invert1d's 1 / (d_i sqrt(N)).
Regularization, as in swant inv, acts on the change from the starting model, ln(Vs / Vs_start): quadratic first
differences over depth (weight start_model.SMOOTH[wave], depth normalized by the array's longest wavelength / 2) and
damping (inv.damping / sqrt(n_u)), plus Levenberg-Marquardt step damping (start_model.DAMP).  The pseudo-Huber
smoothing of start_model.invert1d is for one average curve: neighbouring nodes, inverted independently, would put
their velocity steps between different depth nodes, and small map errors would become speckle in Vs.  Nodes outside the
array, without rays, or with fewer than MIN_PERIODS valid measurements are left NaN (dws = 0) and not extrapolated.

Line arrays (data.array: line) are rejected: the maps of single periods resolve a line unevenly, and direct inversion
(swant inv) recovers its structure better.

Results in OUTPUT/5_twostep/data (figures in OUTPUT/5_twostep/figures):
  vs_model.csv         same columns and format as 4_inv/data/vs_model.csv (lon, lat, depth_km, vs_kms, dvs_percent,
                       dws); last depth is the fixed half-space; uninverted nodes are NaN with dws 0
  vs_model.nc          the same model as NetCDF
  start_model.csv      depth_km, vs_kms of the 1-D starting model
  start_fit.csv        period_s, velocity, pairs, v_average_kms, v_start_model_kms
  point_residuals.csv  per inverted node: lon, lat, n_periods, min/max period, start/final rms (km/s and %), variance
                       reduction (%), iterations, converged
  stations.csv         lon, lat of the stations used (from 5_maps)
"""

import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from functools import partial

import numpy as np
import yaml

from .. import resources
from ..config import VS_LIMIT
from ..geo import round_step
from ..model_netcdf import write_csv_model
from ..resources import one_blas_thread
from ..step import Step, StepError, _finished, data_dir, need
from ..steps import STEPS
from . import attenuation, dsurf_kernels
from . import project as P
from . import start_model as S
from .run import read_table

FOLDER = STEPS["twostep"].folder
MIN_PERIODS = 3
ERROR_FLOOR = 0.01  # 1 % relative error floor (Yao et al. 2008; surf96 minimum error floor)
CONVERGED = 1e-4  # stop when max |d ln Vs| < 1e-4 (~0.01 % Vs change)
MIN_VS_FLOOR = 0.05  # absolute safety floor (km/s) if vs_min is None


def need_maps(cfg):
    """Validate that 3_disp and 5_maps are finished and consistent -> (maps.csv, fit.csv, stations.csv)."""
    need(cfg, "3_disp", "dispersion.csv")
    maps_dir = os.path.join(cfg["output_dir"], STEPS["maps"].folder)
    params = os.path.join(maps_dir, "params.yaml")
    if not os.path.exists(params):
        raise StepError("%s not found: run `swant maps` first" % params)
    with open(params) as fh:
        rec = yaml.safe_load(fh) or {}
    if rec.get("status") != "finished":
        raise StepError("the last `swant maps` did not finish (%s): run `swant maps` again" % params)
    if rec.get("upstream", {}).get("3_disp") != _finished(cfg, "3_disp"):
        raise StepError("`swant disp` ran after `swant maps`: run `swant maps` again")
    changed = []
    for sec, key in (
        ("data", "array"),
        ("data", "wave"),
        ("inv", "band_hz"),
        ("inv", "min_pairs"),
        ("inv", "grid_km"),
    ):
        if sec in rec and key in rec[sec] and rec[sec][key] != cfg[sec][key]:
            changed.append("%s.%s" % (sec, key))
    if changed:
        raise StepError("%s changed since `swant maps` ran: run `swant maps` again" % ", ".join(changed))
    paths = tuple(data_dir(cfg, STEPS["maps"].folder, name) for name in ("maps.csv", "fit.csv", "stations.csv"))
    for p in paths:
        if not os.path.exists(p):
            raise StepError("%s not found: run `swant maps` again" % p)
    return paths


@one_blas_thread
def invert_point(
    T,
    d,
    group,
    z,
    vs_start,
    *,
    sigma=None,
    vp_vs=0.0,
    wave="rayleigh",
    smooth=None,
    damp_model=0.03,
    vs_min=None,
    vs_max=None,
    max_iter=20,
    lam_max=None,
):
    """Gauss-Newton 1-D Vs inversion at one grid node on m = ln Vs above the fixed half-space z[-1].

    Parameters
    ----------
    T, d : array_like [N]
        Periods (s) and phase/group velocities (km/s).
    group : array_like [N] of bool
        False for phase velocity, True for group velocity.
    z, vs_start : array_like [nz]
        Depth nodes (km, from 0 increasing; last node is the fixed half-space) and starting Vs (km/s).
    sigma : array_like [N], optional
        Random map standard errors (km/s). Combined in quadrature with ERROR_FLOOR * d.
    lam_max : float, optional
        Longest wavelength (km) used to normalize vertical depth differences; default max(d * T).

    Returns
    -------
    dict
        vs [nz], pred [N], start_pred [N], G_vs [N, nz - 1], iterations, converged, without_mode.
    """
    T = np.asarray(T, np.float64)
    d = np.asarray(d, np.float64)
    group = np.broadcast_to(np.asarray(group, bool), T.shape).copy()
    z = np.asarray(z, np.float64)
    vs_start = np.asarray(vs_start, np.float64)
    if T.size == 0:
        raise ValueError("at least one period is required")
    if z.ndim != 1 or z.shape != vs_start.shape or z.size < 2 or z[0] != 0 or np.any(np.diff(z) <= 0):
        raise ValueError("depth nodes must start at 0, strictly increase, and match vs_start (at least 2 nodes)")

    # dsurf_disp96 requires periods sorted ascending within each block (phase first, then group).
    phase_idx = np.flatnonzero(~group)
    group_idx = np.flatnonzero(group)
    phase_idx = phase_idx[np.argsort(T[phase_idx], kind="stable")]
    group_idx = group_idx[np.argsort(T[group_idx], kind="stable")]
    order = np.r_[phase_idx, group_idx]
    nrc = int(phase_idx.size)
    inv_order = np.empty_like(order)
    inv_order[order] = np.arange(order.size)

    t_s = np.ascontiguousarray(T[order], np.float64)
    d_s = d[order]
    n_data = int(t_s.size)

    if sigma is None:
        rel_err = np.full(n_data, ERROR_FLOOR, np.float64)
    else:
        sig_s = np.asarray(sigma, np.float64)[order]
        ok_sig = np.isfinite(sig_s) & (sig_s > 0)
        rel_err = np.where(ok_sig, np.hypot(sig_s / d_s, ERROR_FLOOR), ERROR_FLOOR)
    w_d = ERROR_FLOOR / (rel_err * d_s * np.sqrt(n_data))

    nz = int(z.size)
    nu = nz - 1
    z_f4 = np.ascontiguousarray(z, np.float32)
    mt_f4 = np.float32(S.MINTHK)
    vs = vs_start.copy()
    m0 = np.log(vs_start[:nu])

    lo = float(vs_min) if vs_min is not None else MIN_VS_FLOOR
    hi = min(float(vs_max) if vs_max is not None else VS_LIMIT, VS_LIMIT / 1.02)
    log_lo, log_hi = np.log(max(lo, 1e-3)), np.log(max(hi, lo * 1.01))

    lam_norm = float(lam_max) if lam_max is not None else float((d_s * t_s).max())
    width = np.diff(z) / (lam_norm / 2.0)
    R = (np.diff(np.eye(nz), axis=0) / np.sqrt(width[:, None]))[:, :nu]
    smooth_w = float(S.SMOOTH[wave] if smooth is None else smooth)
    d_model = float(damp_model) / np.sqrt(nu)
    eye_u = np.eye(nu)

    def forward(v):
        col = np.ascontiguousarray(v, np.float32)
        s = np.zeros((n_data, nz), np.float64)
        c = dsurf_kernels._kernel(z_f4, col, mt_f4, t_s, nrc, nu, s, vp_vs=vp_vs, wave=wave)
        c = dsurf_kernels._checked(c, t_s)
        without = bool(wave == "love" and np.any(np.all(s[:, :nu] == 0.0, axis=1)))
        return c, s[:, :nu], without

    g, G_vs, without_mode = forward(vs)
    start_pred = g.copy()
    converged = False
    iters = 0
    for it in range(int(max_iter)):
        r = d_s - g
        m = np.log(vs[:nu])
        G_m = G_vs * vs[:nu][None, :]
        A = np.vstack([w_d[:, None] * G_m, smooth_w * R, d_model * eye_u, S.DAMP * eye_u])
        b = np.concatenate([w_d * r, -smooth_w * R @ (m - m0), -d_model * (m - m0), np.zeros(nu)])
        dm = np.clip(np.linalg.lstsq(A, b, rcond=None)[0], -S.MAX_STEP, S.MAX_STEP)
        dm = np.clip(m + dm, log_lo, log_hi) - m
        iters = it + 1
        for halving in range(S.MAX_HALVINGS + 1):
            step = dm * 0.5**halving
            v_try = vs.copy()
            v_try[:nu] = vs[:nu] * np.exp(step)
            try:
                g_try, G_try, without_try = forward(v_try)
                vs, g, G_vs, without_mode = v_try, g_try, G_try, without_try
                break
            except dsurf_kernels.NoVelocity:
                continue
        else:
            break
        if np.abs(step).max() < CONVERGED:
            converged = True
            break

    return dict(
        vs=vs,
        pred=g[inv_order],
        start_pred=start_pred[inv_order],
        G_vs=G_vs[inv_order],
        iterations=iters,
        converged=converged,
        without_mode=without_mode,
    )


def _node_order(table):
    """Unique (lon, lat) nodes in the exact order of 4_inv/data/vs_model.csv: lon ascending, lat descending."""
    lons = np.unique(np.round(table["lon"], 6))
    lats = np.unique(np.round(table["lat"], 6))[::-1]
    return lons, lats


def run(cfg):
    from .. import config as C
    from ..plotting import maps

    C.check_inv(cfg)
    if cfg["data"]["array"] == "line":
        raise C.ConfigError(
            "swant twostep is for areal arrays and regional networks (data.array: areal), not line arrays: "
            "single-period maps resolve a line unevenly, and `swant inv` recovers its structure better; "
            "use `swant inv` instead"
        )
    maps_csv, fit_csv, stations_csv = need_maps(cfg)
    lon_lat = np.loadtxt(stations_csv, delimiter=",", skiprows=1, ndmin=2)
    maps.hull_ring(lon_lat[:, 0], lon_lat[:, 1])

    with Step(cfg, FOLDER, ["data", "inv", "cores"]) as step:
        inv, wave = dict(cfg["inv"]), cfg["data"]["wave"]
        step.upstream[STEPS["maps"].folder] = _finished(cfg, STEPS["maps"].folder)
        n_cores, how = resources.cores(cfg["cores"])
        step.say("cores: %d (%s)" % (n_cores, how))
        _constants(step, wave)

        all_kinds = P.kinds(inv["data"])
        map_tab = read_table(maps_csv, ("velocity",))
        fit_tab = read_table(fit_csv, ("velocity",))
        has_sigma = "sigma_kms" in map_tab.dtype.names

        avgs = {}
        for kind in all_kinds:
            sub = fit_tab[fit_tab["velocity"] == kind]
            if not len(sub) or not np.any(map_tab["velocity"] == kind):
                raise RuntimeError(
                    "no %s-velocity maps in %s (run `swant maps` with matching inv.data)" % (kind, maps_csv)
                )
            order = np.argsort(sub["period_s"])
            sub = sub[order]
            avgs[kind] = np.c_[sub["period_s"], sub["v_reference_kms"], sub["travel_times"]]
            step.say(
                "%s velocity: %d period maps (%.4g-%.4g s)"
                % (kind, len(sub), float(sub["period_s"].min()), float(sub["period_s"].max()))
            )

        if sum(len(a) for a in avgs.values()) < MIN_PERIODS:
            raise RuntimeError(
                "only %d period maps available: too few for a 1-D model, which needs at least %d"
                % (sum(len(a) for a in avgs.values()), MIN_PERIODS)
            )

        lam_kind = "phase" if "phase" in avgs else "group"
        lam_min = float((avgs[lam_kind][:, 0] * avgs[lam_kind][:, 1]).min())
        lam_max = float((avgs[lam_kind][:, 0] * avgs[lam_kind][:, 1]).max())
        hi, lo = (2, 3) if wave == "rayleigh" else (4, 6)
        step.say(
            "shortest wavelength: %.3g km (%s); shallowest depth constrained by the data ~%.3g-%.3g km"
            % (lam_min, lam_kind, lam_min / lo, lam_min / hi)
        )
        step.number("shallowest depth constrained by the data (km)", [round(lam_min / k, 2) for k in (lo, hi)])

        if inv["depths_km"] is not None:
            z = np.array(inv["depths_km"], float)
        else:
            z = np.array(
                step.derive(
                    "inv.depths_km",
                    [round(float(v), 3) for v in S.depth_nodes(avgs[lam_kind])],
                    "from 0 in steps of max(shortest wavelength / 4, depth / 4) to the first node past "
                    "the longest wavelength (the last node: fixed half-space), at round depths; wavelengths from "
                    "the %s velocities" % lam_kind,
                )
            )

        T_avg = np.concatenate([a[:, 0] for a in avgs.values()])
        d_avg = np.concatenate([a[:, 1] for a in avgs.values()])
        n_avg = np.concatenate([a[:, 2] for a in avgs.values()])
        grp_avg = np.concatenate([np.full(len(a), kind == "group") for kind, a in avgs.items()])
        vp_vs = P.vp_vs(cfg)
        loss = (inv["qs"], float(inv["qs_reference_hz"] or 1), z, wave, vp_vs)

        if inv["start_model_file"]:
            mz, mv = S.read_node_model(inv["start_model_file"])
            if z[-1] > mz[-1] + 1e-6:
                raise RuntimeError("inv.start_model_file ends at %.3f km; the nodes reach %.3f km" % (mz[-1], z[-1]))
            vs_start = np.interp(z, mz, mv)
            step.say("starting model: %s interpolated to the nodes" % inv["start_model_file"])
            with open(step.path("start_fit.csv"), "w") as fh:
                fh.write("period_s,velocity,pairs,v_average_kms,v_start_model_kms\n")
                for kind, a in avgs.items():
                    for t, v, n in a:
                        fh.write("%.6f,%s,%d,%.5f,\n" % (t, kind, n, v))
        else:
            step.say(
                "starting model: 1-D inversion of the average curve%s, %d velocities at %d periods, for Vs at %d depth nodes"
                % ("s" if len(avgs) > 1 else "", len(T_avg), len(np.unique(T_avg)), len(z))
            )
            invert_start = partial(S.invert1d, z=z, log=step.say, group=grp_avg, vp_vs=vp_vs, wave=wave)
            if inv["qs"] is None:
                vs_start, pred, _ = invert_start(T_avg, d_avg)
            else:
                vs_start, pred = attenuation.start_model(T_avg, d_avg, grp_avg, invert_start, *loss)
            with open(step.path("start_fit.csv"), "w") as fh:
                fh.write("period_s,velocity,pairs,v_average_kms,v_start_model_kms\n")
                for t, g_, n, a, b in zip(T_avg, grp_avg, n_avg, d_avg, pred):
                    fh.write("%.6f,%s,%d,%.5f,%.5f\n" % (t, "group" if g_ else "phase", n, a, b))
            step.number("1-D fit rms (km/s)", round(float(np.sqrt(np.mean((d_avg - pred) ** 2))), 4))
            step.number(
                "1-D relative fit rms (%)", round(100 * float(np.sqrt(np.mean(((d_avg - pred) / d_avg) ** 2))), 3)
            )
        np.savetxt(
            step.path("start_model.csv"), np.c_[z, vs_start], fmt="%.4f,%.5f", header="depth_km,vs_kms", comments=""
        )

        vs_min = (
            float(inv["vs_min_kms"])
            if inv["vs_min_kms"] is not None
            else step.derive(
                "inv.vs_min_kms",
                round_step(0.6 * float(vs_start.min()), "down"),
                "0.6 x the slowest Vs of the starting model, rounded down",
            )
        )
        vs_max = (
            float(inv["vs_max_kms"])
            if inv["vs_max_kms"] is not None
            else step.derive(
                "inv.vs_max_kms",
                min(round_step(1.4 * float(vs_start.max()), "up"), VS_LIMIT),
                "1.4 x the fastest Vs of the starting model, rounded up, at most %g" % VS_LIMIT,
            )
        )
        if not vs_min < vs_max:
            raise C.ConfigError("inv.vs_min_kms %g is not below inv.vs_max_kms %g" % (vs_min, vs_max))

        # Filter maps.csv to the requested velocity kinds and valid nodes.
        keep_kind = np.isin(map_tab["velocity"], all_kinds)
        sub_tab = map_tab[keep_kind]
        lons, lats = _node_order(sub_tab)
        nlon, nlat, nz = len(lons), len(lats), len(z)
        npts = nlon * nlat

        # Attenuation correction factor per (kind, period) when inv.qs is set.
        elastic_map = {}
        if inv["qs"] is not None:
            every = np.unique(np.round(sub_tab["period_s"], 6))
            seen = dict(zip(every, attenuation.mean_loss(inv["qs"], z, vs_start, every, wave, vp_vs).T))
            for kind in all_kinds:
                ts = np.unique(np.round(sub_tab["period_s"][sub_tab["velocity"] == kind], 6))
                t_el, fac = attenuation.elastic(ts, 1.0, kind == "group", np.array([seen[q] for q in ts]).T, loss[1])
                for q, te, fe in zip(ts, t_el, fac):
                    elastic_map[(kind, round(float(q), 6))] = (float(te), float(fe))
            step.say(
                "attenuation (inv.qs): dispersion taken out of period-map velocities; Vs refers to %g Hz" % loss[1]
            )

        # Group valid observations by grid node index.
        valid = np.isfinite(sub_tab["v_kms"]) & np.isfinite(sub_tab["resolution_km"]) & (sub_tab["dws"] > 0)
        vtab = sub_tab[valid]
        ix = np.searchsorted(lons, np.round(vtab["lon"], 6))
        iy = np.searchsorted(lats[::-1], np.round(vtab["lat"], 6))
        iy = (nlat - 1) - iy  # lats is descending
        node_idx = ix * nlat + iy

        buckets = [[] for _ in range(npts)]
        for row_i, ni in enumerate(node_idx):
            buckets[int(ni)].append(row_i)

        lon_grid = np.repeat(lons, nlat)
        lat_grid = np.tile(lats, nlon)
        todo = [ni for ni in range(npts) if len(buckets[ni]) >= MIN_PERIODS]
        skipped = npts - len(todo)
        step.say(
            "grid: %d x %d nodes (latitude x longitude), %d depth nodes; %d points to invert (>= %d periods), "
            "%d left empty (outside array, DWS = 0, or < %d periods)"
            % (nlat, nlon, nz, len(todo), MIN_PERIODS, skipped, MIN_PERIODS)
        )
        if not has_sigma:
            step.say(
                "  maps.csv has no sigma_kms column: using uniform %.1f %% relative error floor" % (100 * ERROR_FLOOR)
            )
        if not todo:
            raise RuntimeError("no grid node inside the array has %d valid periods in %s" % (MIN_PERIODS, maps_csv))

        def one(ni):
            rows = np.asarray(buckets[ni], np.int64)
            t_raw = vtab["period_s"][rows].astype(np.float64)
            v_raw = vtab["v_kms"][rows].astype(np.float64)
            is_grp = vtab["velocity"][rows] == "group"
            dws_m = vtab["dws"][rows].astype(np.float64)
            sig = vtab["sigma_kms"][rows].astype(np.float64) if has_sigma else None
            if elastic_map:
                t_use, v_use, sig_use = t_raw.copy(), v_raw.copy(), None if sig is None else sig.copy()
                for k in range(rows.size):
                    te, fe = elastic_map[("group" if is_grp[k] else "phase", round(float(t_raw[k]), 6))]
                    t_use[k] = te
                    v_use[k] = v_raw[k] * fe
                    if sig_use is not None and np.isfinite(sig_use[k]):
                        sig_use[k] = sig_use[k] * fe
            else:
                t_use, v_use, sig_use = t_raw, v_raw, sig
            res = invert_point(
                t_use,
                v_use,
                is_grp,
                z,
                vs_start,
                sigma=sig_use,
                vp_vs=vp_vs,
                wave=wave,
                damp_model=float(inv["damping"]),
                vs_min=vs_min,
                vs_max=vs_max,
                max_iter=int(inv["iterations"]),
                lam_max=lam_max,
            )
            dws_z = np.zeros(nz, np.float64)
            dws_z[: nz - 1] = np.abs(res["G_vs"]).T @ dws_m
            r0 = v_use - res["start_pred"]
            r1 = v_use - res["pred"]
            rms0 = float(np.sqrt(np.mean(r0**2)))
            rms1 = float(np.sqrt(np.mean(r1**2)))
            rel0 = 100.0 * float(np.sqrt(np.mean((r0 / v_use) ** 2)))
            rel1 = 100.0 * float(np.sqrt(np.mean((r1 / v_use) ** 2)))
            vr = 100.0 * (1.0 - (rms1 / rms0) ** 2) if rms0 > 0 else np.nan
            stats = (
                float(lon_grid[ni]),
                float(lat_grid[ni]),
                int(rows.size),
                float(t_raw.min()),
                float(t_raw.max()),
                rms0,
                rms1,
                rel0,
                rel1,
                vr,
                int(res["iterations"]),
                int(res["converged"]),
            )
            return ni, res["vs"], dws_z, stats, bool(res["without_mode"])

        # Warm up numba before parallel execution.
        results = [one(todo[0])]
        if len(todo) > 1:
            if n_cores == 1:
                results.extend(one(ni) for ni in todo[1:])
            else:
                with ThreadPoolExecutor(max_workers=n_cores) as pool:
                    results.extend(pool.map(one, todo[1:]))

        vs_3d = np.full((nz, npts), np.nan, np.float64)
        dws_3d = np.zeros((nz, npts), np.float64)
        pt_rows = []
        without_count = 0
        for ni, vs_col, dws_col, stats, without in results:
            vs_3d[:, ni] = vs_col
            dws_3d[:, ni] = dws_col
            pt_rows.append(stats)
            without_count += int(without)

        # Write vs_model.csv with identical columns and format to 4_inv/data/vs_model.csv.
        depth_col = np.repeat(z, npts)
        lon_col = np.tile(lon_grid, nz)
        lat_col = np.tile(lat_grid, nz)
        vs_col_all = vs_3d.ravel()
        base_col = np.repeat(vs_start, npts)
        dvs_col_all = 100.0 * (vs_col_all / base_col - 1.0)
        dws_col_all = dws_3d.ravel()
        np.savetxt(
            step.path("vs_model.csv"),
            np.c_[lon_col, lat_col, depth_col, vs_col_all, dvs_col_all, dws_col_all],
            fmt=("%.6f", "%.6f", "%.4f", "%.5f", "%.3f", "%.6g"),
            delimiter=",",
            header="lon,lat,depth_km,vs_kms,dvs_percent,dws",
            comments="",
        )
        write_csv_model(step.path("vs_model.csv"), wave)

        # Write point_residuals.csv
        with open(step.path("point_residuals.csv"), "w") as fh:
            fh.write(
                "lon,lat,n_periods,min_period_s,max_period_s,rms_start_kms,rms_final_kms,"
                "rms_rel_start_pct,rms_rel_final_pct,var_reduction_pct,iterations,converged\n"
            )
            for row in sorted(pt_rows, key=lambda r: (r[0], -r[1])):
                fh.write("%.6f,%.6f,%d,%.6f,%.6f,%.6f,%.6f,%.3f,%.3f,%.1f,%d,%d\n" % row)

        shutil.copy2(stations_csv, step.path("stations.csv"))

        arr = np.array(pt_rows, np.float64)
        inv_vs = vs_3d[: nz - 1].ravel()
        inv_vs = inv_vs[np.isfinite(inv_vs)]
        name = P.VS[wave]
        at_lo = int((inv_vs <= vs_min * (1 + 1e-4)).sum())
        at_hi = int((inv_vs >= min(vs_max, VS_LIMIT / 1.02) * (1 - 1e-4)).sum())
        step.number("points inverted", len(todo))
        step.number("points left empty", skipped)
        step.number("relative rms residual, start median (%)", round(float(np.nanmedian(arr[:, 7])), 3))
        step.number("relative rms residual, final median (%)", round(float(np.nanmedian(arr[:, 8])), 3))
        step.number("relative rms residual, final p95 (%)", round(float(np.nanpercentile(arr[:, 8], 95)), 3))
        step.number("variance reduction, median (%)", round(float(np.nanmedian(arr[:, 9])), 1))
        step.number("points converged", int(arr[:, 11].sum()))
        step.number(
            "%s range of the model (km/s)" % name, [round(float(inv_vs.min()), 3), round(float(inv_vs.max()), 3)]
        )
        step.number("inverted nodes at the %s limits (lower, upper)" % name, [at_lo, at_hi])
        if without_count:
            step.number("columns without a Love mode at some period", without_count)
        if at_lo or at_hi:
            step.say(
                "  note: %d of %d inverted nodes at the lower %s limit %g km/s, %d at the upper %g km/s"
                % (at_lo, inv_vs.size, name, vs_min, at_hi, vs_max)
            )
        step.say(
            "  note: two-step inversion smooths horizontally in swant maps and vertically here; small anomalies may "
            "recover with lower amplitude than direct inversion (swant inv)"
        )
        step.draw()


def _constants(step, wave):
    for key, value, basis in (
        ("minimum periods per point", MIN_PERIODS, "same minimum as swant inv for a 1-D model"),
        (
            "relative error floor",
            ERROR_FLOOR,
            "combined in quadrature with sigma_kms; excludes smoothing bias (Yao et al. 2008; surf96 minimum floor)",
        ),
        (
            "1-D vertical smoothing",
            S.SMOOTH[wave],
            "quadratic first differences of ln(Vs / starting Vs) over depth (weight start_model.SMOOTH)",
        ),
        ("1-D step damping", S.DAMP, "Levenberg-Marquardt damping of each Gauss-Newton step (start_model.DAMP)"),
        ("1-D largest step", S.MAX_STEP, "of ln Vs per iteration (start_model.MAX_STEP)"),
        ("1-D convergence tolerance", CONVERGED, "max |d ln Vs| between iterations"),
        ("sublayers per node interval", S.MINTHK, "depth kernels; DSurfTomo default (range 2-5)"),
    ):
        step.constant(key, value, basis)
