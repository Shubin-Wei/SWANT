"""Tests for two-step 3-D inversion (swant twostep)."""

import os
from pathlib import Path

import numpy as np
import pytest
import yaml

from swant import api, config, redraw
from swant.inversion import start_model as S
from swant.inversion import twostep
from swant.step import StepError


def _make_maps_fixture(tmp_path, *, array="areal", wave="rayleigh", data_mode="phase", include_sigma=True, extra=None):
    """Create a minimal finished 3_disp + 5_maps output tree backed by a known laterally varying 3-D model."""
    out = tmp_path / "output"
    disp_dir = out / "3_disp"
    maps_dir = out / "5_maps"
    (disp_dir / "data").mkdir(parents=True)
    (maps_dir / "data").mkdir(parents=True)

    cfg = {
        "output_dir": str(out),
        "data": {
            "array": array,
            "wave": wave,
            "velocity_range_kms": [0.5, 4.0],
            "station_file": str(tmp_path / "s.csv"),
        },
        "dispersion": {"file": str(tmp_path / "dummy.csv"), "merge": False},
        "inv": {"data": data_mode, "weight": 0.15, "damping": 0.03, "iterations": 12},
        "cores": 2,
        "plots": {"relief": None, "dpi": 72},
    }
    if extra:
        for k, v in extra.items():
            if isinstance(v, dict) and k in cfg:
                cfg[k].update(v)
            else:
                cfg[k] = v
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    loaded = config.load(str(cfg_path))

    # Write minimal upstream records.
    (tmp_path / "dummy.csv").write_text("sta1,sta2,period_s,c_kms\n")
    stations = np.array([[117.00, 40.00], [117.05, 40.00], [117.05, 40.05], [117.00, 40.05]])
    (tmp_path / "s.csv").write_text(
        "station longitude latitude\n" + "\n".join(f"S{i} {x} {y}" for i, (x, y) in enumerate(stations))
    )
    from swant.step import input_files

    disp_rec = {
        "data": loaded["data"],
        "disp": loaded["disp"],
        "dispersion": loaded["dispersion"],
        "input_files_sha1": input_files(loaded, "3_disp"),
        "status": "finished",
        "started": "2026-12-30T00:00:01.000",
        "finished": "2026-12-30T00:00:02.000",
        "upstream": {},
        "swant_version": "test",
    }
    (disp_dir / "params.yaml").write_text(yaml.safe_dump(disp_rec, sort_keys=False))
    (disp_dir / "data" / "dispersion.csv").write_text("sta1,sta2,period_s,c_kms\n")

    maps_rec = {
        "data": loaded["data"],
        "inv": loaded["inv"],
        "cores": loaded["cores"],
        "status": "finished",
        "started": "2026-12-30T00:00:03.000",
        "finished": "2026-12-30T00:00:04.000",
        "upstream": {"3_disp": "2026-12-30T00:00:02.000"},
        "swant_version": "test",
    }
    (maps_dir / "params.yaml").write_text(yaml.safe_dump(maps_rec, sort_keys=False))
    np.savetxt(maps_dir / "data" / "stations.csv", stations, fmt="%.6f", delimiter=",", header="lon,lat", comments="")

    # 3 x 3 grid: (1, 1) is inside hull and has all periods; (0, 0) outside hull (res=nan); (2, 2) only 2 periods.
    lons = np.array([116.99, 117.025, 117.06])
    lats = np.array([40.06, 40.025, 39.99])  # descending
    periods = np.array([0.2, 0.333333, 0.5, 0.666667, 1.0])
    z_mod = np.array([0.0, 0.1, 0.25, 0.5, 1.0, 2.0])
    vs_base = np.array([1.0, 1.2, 1.5, 2.0, 2.5, 3.0])
    kinds = ["phase", "group"] if data_mode == "both" else [data_mode]

    header = "velocity,period_s,lon,lat,v_kms,dv_percent,resolution_km,centre_offset_km,dws"
    if include_sigma:
        header += ",sigma_kms"
    map_rows = [header]
    fit_rows = [
        "velocity,period_s,travel_times,v_reference_kms,rms_start_s,rms_final_s,"
        "var_reduction_pct,rms_rel_final_pct,resolution_km,wavelength_km"
    ]
    for kind in kinds:
        igr = 1 if kind == "group" else 0
        c_base = S.phase_velocity(z_mod, vs_base, periods, igr=igr, wave=wave)
        c_fast = S.phase_velocity(z_mod, vs_base * 1.05, periods, igr=igr, wave=wave)
        for k, t in enumerate(periods):
            v0 = float(c_base[k])
            fit_rows.append(f"{kind},{t:.6f},20,{v0:.5f},0.010000,0.002000,96.0,0.50,2.0,{v0 * t:.3f}")
            for ix, lo in enumerate(lons):
                for iy, la in enumerate(lats):
                    if ix == 0 and iy == 0:
                        # Outside array: res = nan, dws = 0
                        v, res, off, dws, sig = v0, np.nan, np.nan, 0.0, np.nan
                    elif ix == 2 and iy == 2:
                        # Fewer than 3 valid measurements total (even in "both" mode: 1 phase + 1 group = 2)
                        keep = k < (1 if data_mode == "both" else 2)
                        v, res, off, dws, sig = (
                            v0,
                            (2.0 if keep else np.nan),
                            (0.1 if keep else np.nan),
                            (10.0 if keep else 0.0),
                            0.005,
                        )
                    elif ix == 1 and iy == 1:
                        v, res, off, dws, sig = float(c_fast[k]), 1.5, 0.05, 50.0, 0.005
                    else:
                        v, res, off, dws, sig = v0, 2.0, 0.1, 25.0, 0.005
                    row = f"{kind},{t:.6f},{lo:.6f},{la:.6f},{v:.5f},{100 * (v / v0 - 1):.3f},{res:.4g},{off:.4g},{dws:.6g}"
                    if include_sigma:
                        row += f",{sig:.6g}"
                    map_rows.append(row)

    (maps_dir / "data" / "maps.csv").write_text("\n".join(map_rows) + "\n")
    (maps_dir / "data" / "fit.csv").write_text("\n".join(fit_rows) + "\n")
    return loaded, str(cfg_path)


def test_invert_point_recovers_a_node_unlike_the_starting_model():
    """A node 5 % faster than the starting model at the top, 5 % slower at depth, periods given in any order."""
    z = np.array([0.0, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0, 1.5, 2.5])
    vs_start = np.array([1.0, 1.25, 1.5, 1.85, 2.15, 2.4, 2.65, 2.85, 3.0, 3.1])
    vs_true = vs_start * np.array([1.05, 1.05, 1.04, 1.02, 1.0, 0.98, 0.96, 0.95, 0.95, 1.0])
    T = np.array([0.1, 0.15, 0.2, 0.25, 0.3333, 0.5, 0.6667, 1.0, 1.5])
    c_true = S.phase_velocity(z, vs_true, T)
    perm = np.array([4, 1, 7, 0, 8, 2, 5, 3, 6])
    res = twostep.invert_point(T[perm], c_true[perm], np.zeros(T.size, bool), z, vs_start)
    lam = T * c_true
    seen = (z >= lam.min() / 3) & (z <= lam.max() / 2)
    assert np.abs(res["vs"][seen] / vs_true[seen] - 1).max() < 0.02
    assert res["vs"][-1] == pytest.approx(vs_start[-1])  # fixed half-space
    np.testing.assert_allclose(res["pred"], c_true[perm], rtol=0.005)


def test_invert_point_phase_group_both_and_sigma():
    z = np.array([0.0, 0.1, 0.25, 0.5, 1.0, 2.0])
    vs_true = np.array([1.0, 1.3, 1.7, 2.2, 2.7, 3.0])
    T = np.array([0.15, 0.25, 0.4, 0.6, 0.9])
    c = S.phase_velocity(z, vs_true, T, igr=0)
    u = S.phase_velocity(z, vs_true, T, igr=1)
    T_both = np.r_[T, T]
    d_both = np.r_[c, u]
    grp = np.r_[np.zeros(T.size, bool), np.ones(T.size, bool)]
    vs_start = np.interp(z, [0.0, z[-1]], [1.1, vs_true[-1]])

    # Adding a huge sigma on a corrupted last point should keep the model close to true.
    d_bad = d_both.copy()
    d_bad[-1] *= 1.3
    sig = np.full_like(d_both, 0.005)
    sig[-1] = 5.0
    res_good = twostep.invert_point(T_both, d_both, grp, z, vs_start, sigma=np.full_like(d_both, 0.005), vp_vs=1.8)
    res_down = twostep.invert_point(T_both, d_bad, grp, z, vs_start, sigma=sig, vp_vs=1.8)
    assert np.median(np.abs(res_down["vs"][:-1] / res_good["vs"][:-1] - 1.0)) < 0.02


def test_small_map_errors_do_not_become_speckle():
    """Neighbouring nodes with the same true model and 0.3 % map errors: Vs above half the longest wavelength differs
    by a few times that, not by steps placed at different depths."""
    z = np.array([0.0, 5.0, 10.0, 15.0, 20.0, 30.0, 40.0, 50.0, 75.0, 200.0])
    vs_true = np.array([2.2, 3.0, 3.4, 3.5, 3.6, 3.8, 4.1, 4.3, 4.4, 4.4])
    T = np.array([6.67, 10.0, 13.3, 20.0, 25.0, 33.3, 50.0])
    c = S.phase_velocity(z, vs_true, T)
    vs_start = S.invert1d(T, c, z, log=lambda *_: None)[0]
    errors = np.random.default_rng(1).normal(0, 0.003, (20, T.size))
    vs = [twostep.invert_point(T, c * (1 + e), False, z, vs_start, sigma=0.003 * c)["vs"] for e in errors]
    assert np.median(np.std(np.log(vs), axis=0)[1:8]) < 0.01


def test_invert_point_love_wave_and_bounds():
    z = np.array([0.0, 0.1, 0.25, 0.5, 1.0, 2.0])
    vs_true = np.array([1.0, 1.3, 1.7, 2.2, 2.7, 3.2])
    T = np.array([0.15, 0.25, 0.4, 0.6, 0.9])
    c = S.phase_velocity(z, vs_true, T, igr=0, wave="love")
    vs_start = np.interp(z, [0.0, z[-1]], [1.2, vs_true[-1]])
    res = twostep.invert_point(T, c, np.zeros(T.size, bool), z, vs_start, wave="love", vs_min=1.1, vs_max=2.9)
    assert np.all(res["vs"][:-1] >= 1.1 - 1e-6)
    assert np.all(res["vs"][:-1] <= 2.9 + 1e-6)
    assert res["vs"][-1] == pytest.approx(vs_start[-1])


def test_twostep_rejects_line_array(tmp_path):
    cfg, _ = _make_maps_fixture(tmp_path, array="line")
    with pytest.raises(config.ConfigError, match="not line arrays"):
        twostep.run(cfg)


def test_twostep_requires_maps_and_detects_stale(tmp_path):
    cfg, _ = _make_maps_fixture(tmp_path)
    params = Path(cfg["output_dir"]) / "5_maps" / "params.yaml"
    backup = params.read_text()
    params.unlink()
    with pytest.raises(StepError, match="run `swant maps` first"):
        twostep.run(cfg)

    # Stale 5_maps relative to 3_disp.
    rec = yaml.safe_load(backup)
    rec["upstream"]["3_disp"] = "2026-12-29T00:00:00.000"
    params.write_text(yaml.safe_dump(rec, sort_keys=False))
    with pytest.raises(StepError, match="`swant disp` ran after `swant maps`"):
        twostep.run(cfg)


@pytest.mark.parametrize("data_mode", ["phase", "group", "both"])
def test_twostep_step_outputs_and_uninverted_nans(tmp_path, data_mode, monkeypatch):
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: None)
    cfg, _ = _make_maps_fixture(tmp_path, data_mode=data_mode, include_sigma=(data_mode != "group"))
    twostep.run(cfg)
    out = Path(cfg["output_dir"]) / "5_twostep" / "data"
    for name in (
        "vs_model.csv",
        "vs_model.nc",
        "start_model.csv",
        "start_fit.csv",
        "point_residuals.csv",
        "stations.csv",
    ):
        assert (out / name).exists()
    header = (out / "vs_model.csv").read_text().splitlines()[0]
    assert header == "lon,lat,depth_km,vs_kms,dvs_percent,dws"
    model = api.read_model(str(out / "vs_model.csv"))
    # (0, 0) outside hull (lon=116.99, lat=40.06 -> i=0, j=2 since lat sorted ascending in read_model) is NaN, dws 0
    assert np.all(np.isnan(model.values["vs_kms"][0, 2, :]))
    assert np.all(model.values["dws"][0, 2, :] == 0.0)
    # (2, 2) with < 3 valid periods (lon=117.06, lat=39.99 -> i=2, j=0) is NaN, dws 0
    assert np.all(np.isnan(model.values["vs_kms"][2, 0, :]))
    assert np.all(model.values["dws"][2, 0, :] == 0.0)
    # Center node (1, 1) is inverted and faster than surrounding background nodes
    assert np.all(np.isfinite(model.values["vs_kms"][1, 1, :]))
    assert model.values["vs_kms"][1, 1, 2] > model.values["vs_kms"][1, 0, 2]
    # Fixed half-space DWS is 0 everywhere
    assert np.all(model.values["dws"][:, :, -1] == 0.0)
    # point_residuals.csv holds exactly the 7 inverted nodes
    pt = np.genfromtxt(out / "point_residuals.csv", delimiter=",", names=True)
    assert pt.size == 7
    assert redraw.finished(cfg, "twostep") == ["5_twostep"]


def test_twostep_respects_custom_depths_start_model_and_qs(tmp_path, monkeypatch):
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: None)
    start_file = tmp_path / "start.csv"
    start_file.write_text("depth_km,vs_kms\n0.0,1.0\n0.5,2.0\n2.0,3.0\n")
    cfg, _ = _make_maps_fixture(
        tmp_path,
        extra={
            "inv": {
                "depths_km": [0.0, 0.2, 0.5, 1.0, 1.8],
                "start_model_file": str(start_file),
                "qs": 40.0,
                "qs_reference_hz": 1.0,
            }
        },
    )
    twostep.run(cfg)
    model = api.read_model(str(Path(cfg["output_dir"]) / "5_twostep" / "data" / "vs_model.csv"))
    np.testing.assert_allclose(model.depth, [0.0, 0.2, 0.5, 1.0, 1.8])
    assert np.all(np.isfinite(model.values["vs_kms"][1, 1, :]))
    assert os.path.exists(Path(cfg["output_dir"]) / "5_twostep" / "data" / "point_residuals.csv")


def test_twostep_love_and_stale_redraw_check(tmp_path, monkeypatch):
    monkeypatch.setattr("swant.plotting.gmt.available", lambda: None)
    cfg, _ = _make_maps_fixture(tmp_path, wave="love")
    twostep.run(cfg)
    redraw.check(cfg, "5_twostep")
    # Simulate swant maps running again after twostep
    params = Path(cfg["output_dir"]) / "5_maps" / "params.yaml"
    rec = yaml.safe_load(params.read_text())
    rec["finished"] = "2026-12-30T01:00:00.000"
    params.write_text(yaml.safe_dump(rec, sort_keys=False))
    with pytest.raises(StepError, match="`swant maps` ran after `swant twostep`"):
        redraw.check(cfg, "5_twostep")
