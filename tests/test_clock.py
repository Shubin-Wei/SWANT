"""Tests for swant.clock (swant clock): station clock error checks from ambient-noise correlations."""

import csv

import h5py
import numpy as np
import pytest
from scipy.special import j0, jv

from swant import api, geo
from swant import clock as CLK
from swant.config import ConfigError
from swant.step import Step
from tests import figure_made
from tests.test_pipeline import _config

N_STA = 25
FS = 2.0
MAXLAG = 80.0
FMIN, FMAX = 0.08, 0.30
C_KMS = 3.2


def _make_array():
    rng = np.random.default_rng(7)
    a = (np.arange(5) - 2) * 20.0
    xy = np.stack(np.meshgrid(a, a), -1).reshape(-1, 2) + rng.uniform(-3.0, 3.0, (N_STA, 2))
    names = ["S%02d" % k for k in range(N_STA)]
    kx, ky = geo.km_per_degree(35.0)
    lon, lat = 105.0 + xy[:, 0] / kx, 35.0 + xy[:, 1] / ky
    i_idx, j_idx = np.triu_indices(N_STA, 1)
    dx, dy = xy[j_idx, 0] - xy[i_idx, 0], xy[j_idx, 1] - xy[i_idx, 1]
    dist_km = np.hypot(dx, dy)
    az_deg = np.degrees(np.arctan2(dx, dy)) % 360.0
    return names, lon, lat, i_idx, j_idx, dist_km, az_deg


def _plane_wave_ccf(dist_km, az_deg, energy_fn=None, noise_amp=0.04, seed=0):
    n_half = int(round(MAXLAG * FS))
    n_fft = 2 * n_half
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / FS)
    use = (freqs >= 0.05) & (freqs <= 0.35)
    f = freqs[use]
    bw = 0.30
    rise = np.clip((f - 0.05) / (0.15 * bw), 0.0, 1.0)
    fall = np.clip((0.35 - f) / (0.15 * bw), 0.0, 1.0)
    taper = 0.5 * (1.0 - np.cos(np.pi * np.minimum(rise, fall)))
    phase = 2.0 * np.pi * np.outer(dist_km / C_KMS, f)
    if energy_fn is None:
        spec = j0(phase)
    else:
        theta = np.radians(np.arange(0.0, 360.0))
        e = energy_fn(np.degrees(theta))
        e = e / e.mean()
        phi = np.radians(az_deg)[:, None]
        spec = np.zeros(phase.shape, dtype=np.complex128)
        for n in range(12):
            harm = np.mean(e * np.exp(1j * n * theta))
            spec += (1.0 if n == 0 else 2.0) * (1j**n) * jv(n, phase) * (harm * np.exp(-1j * n * phi)).real
    spec = spec * taper[None, :]
    full = np.zeros((len(dist_km), len(freqs)), dtype=np.complex128)
    full[:, use] = spec
    x = np.fft.irfft(full, n=n_fft, axis=1)
    ccf = np.concatenate([x[:, -n_half:], x[:, : n_half + 1]], axis=1)
    if noise_amp > 0:
        rng = np.random.default_rng(seed)
        scale = np.max(np.abs(ccf), axis=1, keepdims=True)
        wn = CLK.bandpass_ccf(rng.standard_normal(ccf.shape), FS, FMIN, FMAX)
        wn *= (noise_amp * scale) / (np.std(wn, axis=1, keepdims=True) + 1e-30)
        ccf = ccf + wn
    return ccf


def _write_cc(tmp_path, true_days=None, wave="rayleigh", energy_fn=None, with_days=True, one_sided=False):
    tmp_path.mkdir(parents=True, exist_ok=True)
    names, lon, lat, i_idx, j_idx, dist_km, az_deg = _make_array()
    n_days = len(true_days) if true_days is not None else 1
    cfg = _config(tmp_path)
    cfg["data"].update(wave=wave, velocity_range_kms=[2.4, 4.0])
    cfg["clean"]["fs_hz"] = FS
    cfg["cc"].update(fmin_hz=FMIN, fmax_hz=FMAX, maxlag_s=MAXLAG)
    with Step(cfg, "1_clean", ["data", "clean"]):
        pass
    with Step(cfg, "2_cc", ["data", "cc"]) as step:
        day_names = ["2024-01-%02d.h5" % (d + 1) for d in range(n_days)]
        days_dir = tmp_path / "out" / "2_cc" / "data" / "days"
        if with_days:
            days_dir.mkdir(exist_ok=True)
        stack_sum = np.zeros((len(dist_km), int(round(2 * MAXLAG * FS)) + 1), dtype=np.float64)
        for d in range(n_days):
            ccf = _plane_wave_ccf(dist_km, az_deg, energy_fn=energy_fn, seed=10 + d)
            if true_days is not None:
                delta = true_days[d, i_idx] - true_days[d, j_idx]
                aff = np.flatnonzero(np.abs(delta) > 0)
                if len(aff):
                    ccf[aff] = CLK.shift_ccf(ccf[aff], FS, delta[aff])
            stack_sum += ccf
            if with_days:
                with h5py.File(days_dir / day_names[d], "w") as h:
                    h["pair"] = np.arange(len(dist_km), dtype=np.int64)
                    h["ccf"] = ccf[None].astype(np.float32)
                    h["count"] = np.full((1, len(dist_km)), 10, dtype=np.int32)
        with h5py.File(step.path("stack.h5"), "w") as h:
            h.attrs.update(fs=FS, maxlag=MAXLAG, fmin=FMIN, fmax=FMAX, one_sided=one_sided)
            h["ccf"] = (stack_sum / n_days).astype(np.float32)
            h["count"] = np.full(len(dist_km), 10 * n_days, dtype=np.int64)
            h["sta1"] = np.array([names[i] for i in i_idx], dtype="S8")
            h["sta2"] = np.array([names[j] for j in j_idx], dtype="S8")
            h["lon1"], h["lat1"] = lon[i_idx], lat[i_idx]
            h["lon2"], h["lat2"] = lon[j_idx], lat[j_idx]
            h["dist_km"] = dist_km
            h["az_deg"] = az_deg
            if with_days:
                h["days"] = np.array(day_names, dtype="S16")
    return names, cfg


def test_shift_ccf_and_symmetry_sign():
    lags = np.arange(-200.0, 200.0 + 1.0, 1.0)
    t0, w = 80.0, 2.0 * np.pi * 0.08
    pulse = np.exp(-0.5 * ((lags - t0) / 4.0) ** 2) * np.cos(w * (lags - t0))
    pulse += np.exp(-0.5 * ((lags + t0) / 4.0) ** 2) * np.cos(w * (lags + t0))
    shifted = CLK.shift_ccf(pulse[None], 1.0, 2.3)
    filt = CLK.bandpass_ccf(shifted, 1.0, 0.04, 0.14)
    m = CLK.measure_symmetry(filt, np.array([256.0]), 1.0, 200.0, 0.04, 0.14, (2.5, 4.5))
    assert m["ok"][0]
    assert m["d"][0] == pytest.approx(4.6, abs=0.01)


def test_clock_finds_constant_drift_and_step(tmp_path):
    n_days = 12
    true_days = np.zeros((n_days, N_STA), dtype=np.float64)
    true_days[:, 2] = 1.5  # constant offset
    true_days[:, 9] = np.linspace(0.0, 2.5, n_days)  # linear drift
    true_days[6:, 17] = 1.8  # step jump

    names, cfg = _write_cc(tmp_path, true_days=true_days, wave="rayleigh")
    api.run("clock", cfg)
    out = tmp_path / "out" / "5_clock"
    assert figure_made(out / "figures" / "clocks.png")

    with open(out / "data" / "stations.csv") as fh:
        rows = {r["station"]: r for r in csv.DictReader(fh)}
    assert rows[names[2]]["check"] == "offset"
    assert float(rows[names[2]]["mean_offset_s"]) == pytest.approx(1.5, abs=0.15)
    assert rows[names[9]]["check"] == "drift/jump"
    assert float(rows[names[9]]["drift_range_s"]) == pytest.approx(2.5, abs=0.35)
    assert rows[names[17]]["check"] == "drift/jump"
    assert float(rows[names[17]]["drift_range_s"]) == pytest.approx(1.8, abs=0.35)
    untouched = [k for k in range(N_STA) if k not in (2, 9, 17)]
    assert all(rows[names[k]]["check"] == "" for k in untouched)

    with open(out / "data" / "clocks.csv") as fh:
        clk_rows = list(csv.DictReader(fh))
    assert len(clk_rows) > N_STA
    assert (out / "data" / "bands.csv").exists()


def test_clock_love_wave_tt(tmp_path):
    true_days = np.zeros((6, N_STA), dtype=np.float64)
    true_days[:, 4] = -1.6
    names, cfg = _write_cc(tmp_path, true_days=true_days, wave="love")
    api.run("clock", cfg)
    with open(tmp_path / "out" / "5_clock" / "data" / "stations.csv") as fh:
        rows = {r["station"]: r for r in csv.DictReader(fh)}
    assert rows[names[4]]["check"] == "offset"
    assert float(rows[names[4]]["mean_offset_s"]) == pytest.approx(-1.6, abs=0.15)


def test_clock_single_stack_and_one_sided_error(tmp_path):
    true_days = np.zeros((1, N_STA), dtype=np.float64)
    true_days[:, 1] = 1.4
    names, cfg = _write_cc(tmp_path / "single", true_days=true_days, with_days=False)
    api.run("clock", cfg)
    out = tmp_path / "single" / "out" / "5_clock"
    assert figure_made(out / "figures" / "clocks.png")
    with open(out / "data" / "clocks.csv") as fh:
        clk_rows = list(csv.DictReader(fh))
    assert len(clk_rows) == N_STA and clk_rows[0]["start_day"] == "all"
    with open(out / "data" / "stations.csv") as fh:
        rows = {r["station"]: r for r in csv.DictReader(fh)}
    assert rows[names[1]]["check"] == "offset"

    _, cfg_one = _write_cc(tmp_path / "one_sided", true_days=true_days, with_days=False, one_sided=True)
    with pytest.raises(ConfigError, match="two-sided"):
        api.run("clock", cfg_one)


def test_clock_mild_uneven_noise_no_false_flags(tmp_path):
    def mild_4p5x(az):
        return 1.0 + (3.5 / 5.5) * np.cos(np.radians(az - 240.0))

    true_days = np.zeros((6, N_STA), dtype=np.float64)
    _, cfg = _write_cc(tmp_path, true_days=true_days, energy_fn=mild_4p5x)
    api.run("clock", cfg)
    with open(tmp_path / "out" / "5_clock" / "data" / "stations.csv") as fh:
        rows = list(csv.DictReader(fh))
    assert all(r["check"] == "" for r in rows)
