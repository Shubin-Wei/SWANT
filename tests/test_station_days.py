"""Tests for the read-only station-day similarity check (swant.station_days)."""

import csv
import json

import h5py
import numpy as np
import pytest

from swant import config, correlate, read_correlations, station_days
from swant.spectral_lines import apply_notches


class _Step:
    def __init__(self, tmp_path):
        self.root = tmp_path
        self.messages = []
        self.derived = {}

    def path(self, *parts):
        p = self.root.joinpath(*parts)
        p.parent.mkdir(parents=True, exist_ok=True)
        return str(p)

    def say(self, text):
        self.messages.append(text)

    def derive(self, key, value, rule):
        self.derived[key] = (value, rule)


def _ricker_pair(lags, dist_km, v_kms, f0_hz):
    t = dist_km / v_kms
    up = (np.pi * f0_hz * (lags - t)) ** 2
    un = (np.pi * f0_hz * (lags + t)) ** 2
    return (1.0 - 2.0 * up) * np.exp(-up) + (1.0 - 2.0 * un) * np.exp(-un)


def _make_synthetic_cc(
    tmp_path,
    stations=("A", "B", "C", "D", "E", "F"),
    n_days=6,
    nsub=1,
    fs=10.0,
    maxlag=20.0,
    fmin=0.5,
    fmax=3.0,
    v_kms=2.0,
    f0_hz=1.5,
    noise_level=0.05,
    swap=None,
    noise_station=None,
    missing=None,
    notches=(),
    love=False,
    seed=42,
):
    """Create stack.h5 and days/*.h5 with known arrival times and controlled anomalies."""
    rng = np.random.default_rng(seed)
    nsta = len(stations)
    # Non-symmetric station layout so swapping any two stations changes pair distances
    xy = np.array([[0.0, 0.0], [5.8, 1.2], [9.1, 4.7], [2.3, 8.9], [7.4, 9.6], [-2.1, 5.4]])[:nsta]
    lon = 100.0 + xy[:, 0] / 96.0
    lat = 30.0 + xy[:, 1] / 110.5
    iu, ju = np.triu_indices(nsta, 1)
    npair = iu.size
    dist = np.hypot((lon[ju] - lon[iu]) * 96.0, (lat[ju] - lat[iu]) * 110.5)
    lags = np.linspace(-maxlag, maxlag, 2 * int(round(maxlag * fs)) + 1)
    base_ccf = np.stack([_ricker_pair(lags, d, v_kms, f0_hz) for d in dist]).astype(np.float64)

    days_dir = tmp_path / "days"
    days_dir.mkdir(parents=True, exist_ok=True)
    day_files = []
    miss_set = set(missing or ())
    noise_idx = stations.index(noise_station) if noise_station is not None else -1

    swap_days, swap_pair = swap if swap is not None else (set(), None)
    sta_pos = {s: i for i, s in enumerate(stations)}

    for d_idx in range(n_days):
        day = f"2024-01-{d_idx + 1:02d}"
        present = [s for s in stations if (s, d_idx) not in miss_set]
        p_set = set(present)
        keep_gp = np.array([k for k in range(npair) if stations[iu[k]] in p_set and stations[ju[k]] in p_set])
        sub_ccf = np.zeros((nsub, keep_gp.size, lags.size), dtype=np.float32)
        sub_cnt = np.full((nsub, keep_gp.size), 10, dtype=np.int32)

        for s in range(nsub):
            for col, gp in enumerate(keep_gp):
                a, b = iu[gp], ju[gp]
                if a == noise_idx or b == noise_idx:
                    tr = rng.normal(0.0, 0.5, size=lags.size)
                else:
                    src_gp = gp
                    if d_idx in swap_days and swap_pair is not None:
                        sa, sb = sta_pos[swap_pair[0]], sta_pos[swap_pair[1]]
                        na = sb if a == sa else (sa if a == sb else a)
                        nb = sb if b == sa else (sa if b == sb else b)
                        lo, hi = min(na, nb), max(na, nb)
                        src_gp = int(np.flatnonzero((iu == lo) & (ju == hi))[0])
                    tr = base_ccf[src_gp] + noise_level * rng.normal(size=lags.size)
                sub_ccf[s, col] = tr.astype(np.float32)

        fpath = days_dir / f"{day}.h5"
        with h5py.File(fpath, "w") as h:
            h["ccf"] = sub_ccf
            if love:
                h["ccf_rr"] = sub_ccf * 0.5
                h.attrs["wave"] = "love"
            h["count"] = sub_cnt
            h["pair"] = keep_gp
            h["stations"] = np.array(present, "S")
        day_files.append(str(fpath))

    # Linear stack (exact weighted mean matching correlate.stack_days)
    tot, cnt, _, _, _ = correlate.stack_days(day_files, npair, lags.size * (2 if love else 1), method="linear")
    tot = tot[:, : lags.size]
    if notches:
        tot = apply_notches(tot, fs, notches).astype(np.float32)
    with h5py.File(tmp_path / "stack.h5", "w") as h:
        h["ccf"] = tot
        h["count"] = cnt
        h["sta1"] = np.array([stations[i] for i in iu], "S")
        h["sta2"] = np.array([stations[j] for j in ju], "S")
        h["dist_km"] = dist
        h.attrs["fs"] = fs
        h.attrs["fmin"] = fmin
        h.attrs["fmax"] = fmax
        h.attrs["maxlag"] = maxlag
        h.attrs["notches_hz"] = json.dumps([[float(a), float(b)] for a, b in notches])
        if love:
            h.attrs["wave"] = "love"

    return str(tmp_path / "stack.h5"), day_files


def _read_rows(csv_path):
    with open(csv_path) as fh:
        return list(csv.DictReader(fh))


def test_swapped_stations_have_lowest_similarity(tmp_path):
    stack_path, day_files = _make_synthetic_cc(tmp_path, swap=({4, 5}, ("A", "C")))
    with h5py.File(stack_path, "r") as h:
        ccf_before = h["ccf"][:].copy()
    cfg = {"data": {"velocity_range_kms": [1.2, 3.0]}}
    step = _Step(tmp_path)
    res = station_days.run(cfg, step, day_files, n_cores=2)
    assert res["skipped_reason"] is None

    # stack.h5 must remain unchanged
    with h5py.File(stack_path, "r") as h:
        np.testing.assert_array_equal(h["ccf"][:], ccf_before)

    rows = _read_rows(tmp_path / "station_days.csv")
    bad = [
        float(r["similarity"]) for r in rows if r["station"] in ("A", "C") and r["day"] in ("2024-01-05", "2024-01-06")
    ]
    good = [
        float(r["similarity"])
        for r in rows
        if not (r["station"] in ("A", "C") and r["day"] in ("2024-01-05", "2024-01-06"))
    ]
    assert len(bad) == 4
    assert max(bad) < min(good) - 0.3
    log = "\n".join(step.messages)
    n = sum(np.isfinite(r[2]) for r in res["rows"])
    assert "lowest station-days (10 of %d, all in station_days.csv):" % n in log
    assert "lowest days of the whole array" in log
    assert "for inspection only" in log


def test_whole_deployment_noise_station_has_lowest_median(tmp_path):
    _, day_files = _make_synthetic_cc(tmp_path, noise_station="C")
    cfg = {"data": {"velocity_range_kms": [1.2, 3.0]}}
    step = _Step(tmp_path)
    res = station_days.run(cfg, step, day_files, n_cores=1)
    assert res["station_summary"][0][0] == "C"
    assert abs(res["station_summary"][0][1]) < 0.2
    assert res["station_summary"][1][1] > 0.8
    assert any("lowest stations over all days: C " in m for m in step.messages)


def test_single_day_skips_cleanly(tmp_path):
    _, day_files = _make_synthetic_cc(tmp_path, n_days=1)
    cfg = {"data": {"velocity_range_kms": [1.2, 3.0]}}
    step = _Step(tmp_path)
    res = station_days.run(cfg, step, day_files, n_cores=1)
    assert res["skipped_reason"] == "needs at least 2 days"
    rows = _read_rows(tmp_path / "station_days.csv")
    assert rows == []
    assert any("needs at least 2 days" in m for m in step.messages)


def test_missing_station_on_one_day(tmp_path):
    _, day_files = _make_synthetic_cc(tmp_path, missing=[("D", 1)])
    cfg = {"data": {"velocity_range_kms": [1.2, 3.0]}}
    step = _Step(tmp_path)
    station_days.run(cfg, step, day_files, n_cores=1)
    rows = _read_rows(tmp_path / "station_days.csv")
    # Station D absent on day 2024-01-02
    assert not any(r["station"] == "D" and r["day"] == "2024-01-02" for r in rows)
    # Station D present on other days with 5 pairs
    d_other = [r for r in rows if r["station"] == "D"]
    assert len(d_other) == 5
    assert all(int(r["n_pairs"]) == 5 for r in d_other)
    # Other stations on day 2024-01-02 have 4 pairs instead of 5
    day2 = [r for r in rows if r["day"] == "2024-01-02"]
    assert len(day2) == 5
    assert all(int(r["n_pairs"]) == 4 for r in day2)


def test_external_correlations_skips_with_log(tmp_path, monkeypatch):
    from obspy.io.sac import SACTrace

    sac_dir = tmp_path / "sac"
    sac_dir.mkdir()
    fs = 10.0
    n = 201
    t = np.linspace(-10, 10, n)
    coords = {"A": (100.0, 30.0), "B": (100.1, 30.0)}
    y = _ricker_pair(t, 9.6, 2.0, 1.0).astype(np.float32)
    tr = SACTrace(
        data=y,
        delta=1.0 / fs,
        b=-10.0,
        evlo=coords["A"][0],
        evla=coords["A"][1],
        stlo=coords["B"][0],
        stla=coords["B"][1],
    )
    tr.write(str(sac_dir / "A_B.sac"))
    sta_csv = tmp_path / "stations.csv"
    sta_csv.write_text("name,longitude,latitude\nA,100.0,30.0\nB,100.1,30.0\n")

    cfg = config.defaults()
    cfg["output_dir"] = str(tmp_path / "out")
    cfg["_file"] = str(tmp_path / "cfg.yaml")
    cfg["data"].update(station_file=str(sta_csv), velocity_range_kms=[1.0, 3.0])
    cfg["cc"].update(fmin_hz=0.5, fmax_hz=3.0, maxlag_s=10.0)
    cfg["correlations"].update(folder=str(sac_dir), convention="C", positive_lag="evla_to_stla")
    cfg["cores"] = 1

    monkeypatch.setattr(read_correlations.Step, "draw", lambda self: None)
    read_correlations.run(cfg)
    assert not (tmp_path / "out" / "2_cc" / "data" / "station_days.csv").exists()
    log = (tmp_path / "out" / "2_cc" / "log.txt").read_text()
    assert "station-day similarity skipped" in log


@pytest.mark.parametrize("love", [False, True])
def test_substacks_and_notches_and_love_wave(tmp_path, love):
    _, day_files = _make_synthetic_cc(
        tmp_path,
        n_days=4,
        nsub=2,
        notches=[(1.5, 0.05)],
        love=love,
        noise_station="E",
    )
    cfg = {"data": {"velocity_range_kms": [1.2, 3.0]}}
    step = _Step(tmp_path)
    res = station_days.run(cfg, step, day_files, n_cores=2)
    assert res["skipped_reason"] is None
    assert res["station_summary"][0][0] == "E"
    assert abs(res["station_summary"][0][1]) < 0.25
    assert res["station_summary"][1][1] > 0.7


def test_chunked_compute_matches_single_chunk(tmp_path, monkeypatch):
    stack_path, day_files = _make_synthetic_cc(tmp_path, n_days=4, nsub=2, notches=[(1.5, 0.05)], seed=7)
    vel = [1.2, 3.0]
    monkeypatch.setattr(station_days, "PAIR_CHUNK", 1000)
    messages = []
    ref = station_days.compute(stack_path, day_files, vel, n_cores=2, log=messages.append)
    assert messages == []  # a small check does not need progress
    monkeypatch.setattr(station_days, "PAIR_CHUNK", 3)
    monkeypatch.setattr(station_days, "CHUNK_SAMPLES", 1000)
    got = station_days.compute(stack_path, day_files, vel, n_cores=2, log=messages.append)
    assert 2 <= len(messages) <= 10
    assert "checking" in messages[0]
    assert "%d / %d pairs" % (got["n_elig_pairs"], got["n_elig_pairs"]) in messages[-1]
    assert "estimated remaining 0.0 s" in messages[-1]
    assert got["band"] == ref["band"]
    assert got["n_elig_pairs"] == ref["n_elig_pairs"]
    # FFTs of another number of pairs at a time may round differently in the last digit (seen on ARM)
    assert [(s, day, n) for s, day, _, n in got["rows"]] == [(s, day, n) for s, day, _, n in ref["rows"]]
    assert [r[2] for r in got["rows"]] == pytest.approx([r[2] for r in ref["rows"]], rel=1e-12)
    summary, expected = ({r[0]: r[1:] for r in x["station_summary"]} for x in (got, ref))
    assert summary.keys() == expected.keys()
    assert all(summary[s] == pytest.approx(expected[s], rel=1e-12) for s in expected)
    assert got["overall"] == pytest.approx(ref["overall"], rel=1e-12)
