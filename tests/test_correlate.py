"""Pair sums of the cc step."""

import os

import numpy as np
import pytest

from swant import cc_kernel as K
from swant.plotting import gmt


def test_pair_sums_add_the_cross_spectra_of_the_good_segments():
    rng = np.random.default_rng(0)
    nk, ns, nf = 8, 5, 2 * K.FREQ_BLOCK + 1
    spec = (rng.normal(size=(nk, ns, nf)) + 1j * rng.normal(size=(nk, ns, nf))).astype(np.complex64)
    good = rng.random((nk, ns)) > 0.3
    iu, ju = np.triu_indices(ns, 1)
    both = (good[:, iu] & good[:, ju])[..., None]
    want = 2 * np.sum(np.where(both, np.conj(spec[:, iu]) * spec[:, ju], 0), axis=0)
    for threads in (1, 3):
        acc = np.zeros((iu.size, nf), np.complex128)
        count = np.zeros(iu.size, np.int32)
        for _ in range(2):  # two blocks of segments: added to acc
            K.pair_sums(spec, good, nk, iu, ju, acc, threads, count)
        assert np.array_equal(count, 2 * both[..., 0].sum(axis=0))
        assert np.allclose(acc, want, rtol=1e-6)


def test_worker_blas_threads_are_limited():
    from threadpoolctl import threadpool_info, threadpool_limits

    from swant import resources

    with threadpool_limits():  # restores the limits afterwards
        resources.limit_threads(1)
        assert all(i["num_threads"] == 1 for i in threadpool_info())


def test_linear_detrend_matches_least_squares():
    from scipy.signal import detrend

    rng = np.random.default_rng(19)
    for n in (255, 256, 6001):
        x = (rng.normal(size=(4, n)) + np.linspace(-30, 10, n) + 120).astype(np.float32)
        np.testing.assert_allclose(K.detrend_linear(x), detrend(x.astype(np.float64), axis=1), atol=5e-12)


def test_spectral_line_in_a_long_period_band():
    from swant.spectral_lines import detect_spectral_lines

    rng = np.random.default_rng(0)
    t = np.arange(-1500, 1501)
    f = np.fft.rfftfreq(t.size, 1.0)
    shape = np.where((f > 0.015) & (f < 0.3), (0.07 / np.maximum(f, 0.01)) ** 2, 0)  # amplitudes falling with frequency
    x = np.fft.irfft(shape * np.exp(2j * np.pi * rng.random((40, f.size))), n=t.size)
    assert detect_spectral_lines(x, 1.0, 0.015, 0.3) == []
    line = np.cos(2 * np.pi * 0.1 * t) * np.abs(np.fft.rfft(x)).max() / t.size
    assert [round(fc, 2) for fc, _, _ in detect_spectral_lines(x + line, 1.0, 0.015, 0.3)] == [0.1]


def test_detect_spectral_lines_and_zero_phase_notch():
    from swant.spectral_lines import apply_notches, detect_spectral_lines

    fs, n = 50.0, 2001
    t = (np.arange(n) - n // 2) / fs
    rng = np.random.default_rng(7)
    # Broadband signal + strong coherent 4.5 Hz spike across 12 pairs
    sig = rng.normal(0.0, 0.2, size=(12, n)) + 0.5 * np.cos(2 * np.pi * 4.5 * t)[None, :]
    lines = detect_spectral_lines(sig, fs, 0.5, 16.0)
    assert any(abs(fc - 4.5) < 0.05 and ratio > 4.0 for fc, _, ratio in lines)
    notched = apply_notches(sig, fs, [(fc, hw) for fc, hw, _ in lines])
    # Spike removed; symmetric signal stays symmetric (zero phase shift)
    assert detect_spectral_lines(notched, fs, 0.5, 16.0) == []
    sym_pulse = np.exp(-0.5 * (t / 0.2) ** 2)[None, :]
    out = apply_notches(sym_pulse, fs, [(4.5, 0.06)])
    assert np.allclose(out[0], out[0, ::-1], atol=1e-12)


def test_spectral_half_width_follows_peak_shoulders_and_not_group_span():
    from swant.spectral_lines import spectral_diagnostics

    fs, n = 10.0, 1001
    f = np.fft.rfftfreq(n, 1 / fs)
    amplitude = np.ones(f.size)
    amplitude[100] = 9
    amplitude[99] = 2.5
    amplitude[101:103] = 2.5
    amplitude[106] = 5  # close peak, separated by a return to background
    amplitude[250] = 8  # isolated one-bin spike
    sig = np.fft.irfft(amplitude, n=n)
    freqs, med, bg, lines = spectral_diagnostics(np.tile(sig, (5, 1)), fs, 0.5, 4.0)
    np.testing.assert_allclose(freqs, f)
    np.testing.assert_allclose(med, amplitude)
    np.testing.assert_allclose(bg, 1)
    np.testing.assert_allclose(lines, [(f[100], f[103] - f[100], 9), (f[106], f[1], 5), (f[250], f[1], 8)])


def test_spectral_background_excludes_strong_line_and_its_shoulders():
    from swant.spectral_lines import spectral_diagnostics

    fs, n = 50.0, 3001
    f = np.fft.rfftfreq(n, 1 / fs)
    amplitude = np.ones(f.size)
    # A strong peak and its shoulders occupy over half of the background
    # window, with a weaker side peak separated by a trough.
    amplitude[366:378] = [4, 9, 14, 18, 20, 12, 10, 24, 50, 60, 40, 6]
    amplitude[380:390] = [2.5, 6, 9, 11, 10, 9, 7, 5, 3, 2.5]
    sig = np.fft.irfft(amplitude, n=n)
    _, _, bg, lines = spectral_diagnostics(np.tile(sig, (5, 1)), fs, 0.5, 20.0)
    np.testing.assert_allclose(bg[366:390], 1)
    np.testing.assert_allclose(lines, [(f[375], 10 * f[1], 60), (f[383], 7 * f[1], 11)])


def test_spectral_line_log_lists_suggestions_and_incomplete_notches():
    import json
    from types import SimpleNamespace

    from swant.spectral_lines import report_spectral_lines

    messages = []
    lines = [(1.0, 0.02, 5.0), (2.0, 0.04, 6.0), (3.0, 0.03, 7.0), (4.0, 0.02, 8.0)]
    report_spectral_lines(SimpleNamespace(say=messages.append), lines, 0.01, [(2, 0.02), (3, 0.03), (4.01, 0.02)])
    log = "\n".join(messages)
    assert "frequency spacing: 0.01 Hz" in log
    assert "4 narrowband spectral line(s) detected before notches (3 not fully covered by cc.notch_hz)" in log
    assert "1 Hz is not covered by a configured notch stopband (suggested [0.98, 1.02] Hz)" in log
    assert (
        "2 Hz: configured half-width 0.02 Hz is narrower than suggested "
        "(suggested [1.96, 2.04] Hz, configured [1.98, 2.02] Hz)" in log
    )
    assert "3 Hz: 7.00x background, suggested half-width 0.03 Hz; covered by [2.97, 3.03] Hz" in log
    assert (
        "4 Hz: configured stopbands do not cover the suggested band "
        "(suggested [3.98, 4.02] Hz, configured [3.99, 4.03] Hz)" in log
    )
    suggestion = next(x for x in messages if x.startswith("cc.notch_hz: "))
    assert json.loads(suggestion.split(": ", 1)[1]) == [[1.0, 0.02], [2.0, 0.04], [3.0, 0.03], [4.0, 0.02]]


def test_suggested_notch_list_covers_lines_verbatim_after_rounding():
    import json
    from types import SimpleNamespace

    from swant.spectral_lines import report_spectral_lines

    df = 50.0 / 7501  # non-terminating spacing: rounding fc shifts the stopband edge
    lines = [(k * df, w * df, 6.0) for k, w in ((150, 1), (300, 1), (817, 2), (2001, 3))]
    lines.append((2.345649, 0.019995, 5.0))  # center rounding alone pushes the edge past ceil(hw)
    first = []
    report_spectral_lines(SimpleNamespace(say=first.append), lines, df, [])
    suggestion = json.loads(next(x for x in first if x.startswith("cc.notch_hz: ")).split(": ", 1)[1])
    second = []
    report_spectral_lines(SimpleNamespace(say=second.append), lines, df, suggestion)
    assert not any("WARNING:" in m for m in second)
    assert "detected before notches (all covered by cc.notch_hz)" in second[1]


def test_detrended_window_qc_leaves_out_interference_despite_drift():
    from swant.correlate import day_ccf, segment_starts

    fs, seg = 10.0, 600.0
    rng = np.random.default_rng(3)
    X = rng.normal(size=(3, int(86400 * fs))).astype(np.float32)
    blast = slice(int(10000 * fs), int(10030 * fs))  # 30 s at 500 x RMS
    noise = slice(int(40000 * fs), int(40120 * fs))  # 120 s at 20 x RMS
    X[0, blast] *= 500
    X[0, noise] *= 20
    OK = np.ones(X.shape, bool)
    assert np.abs(X[0, noise]).max() < 10 * X[0].std()  # the plain standard deviation lets it through
    t = np.arange(X.shape[1]) / fs
    X[0] += 50 * np.sin(2 * np.pi * t / 86400) + 30 * t / 86400 + 500
    opt = dict(fs=fs, segment=seg, maxlag=20.0, fmin=0.5, fmax=4.0, overlap=0.5, max_over_std=10.0)
    iu, ju = np.triu_indices(3, 1)
    _, _, used, _ = day_ccf(X, OK, iu, ju, opt, 1)
    starts = segment_starts(X.shape[1], int(seg * fs), 0.5)
    hit = lambda s: (starts < s.stop) & (starts + int(seg * fs) > s.start)
    assert used[1] == used[2] == starts.size
    assert used[0] == starts.size - (hit(blast) | hit(noise)).sum()


def test_window_qc_rejects_spikes_gaps_and_zero_detrended_residuals():
    from swant.correlate import station_windows

    n = 2000
    x = np.random.default_rng(42).standard_normal((9, n)).astype(np.float32)
    x[0] += 1000
    x[1] += 100 + 0.5 * np.arange(n)
    x[2, n // 2] += 50
    x[3] *= 3
    x[4] = 0.1
    x[5] = 100 + 0.5 * np.arange(n)
    ok = np.ones_like(x, bool)
    ok[6, 0] = False
    starts = np.arange(9) * n
    gapfree, good = station_windows(x.ravel(), ok.ravel(), starts, n, 15)
    assert np.flatnonzero(~gapfree).tolist() == [6]
    assert np.flatnonzero(~good).tolist() == [2, 4, 5, 6]
    _, good = station_windows(x.ravel(), ok.ravel(), starts, n, 0)
    assert np.flatnonzero(~good).tolist() == [4, 5, 6]


def test_rejected_segments_per_station_over_the_days(tmp_path):
    import h5py

    from swant.correlate import rejected_by_station

    days = []
    for k, (names, used, gapfree) in enumerate(((["A", "B"], [90, 40], [100, 100]), (["B", "C"], [10, 0], [100, 0]))):
        days.append(str(tmp_path / ("%d.h5" % k)))
        with h5py.File(days[-1], "w") as h:
            h["stations"] = np.array(names, "S")
            h["segments_used"] = np.array(used)
            h["segments_gapfree"] = np.array(gapfree)
    rej = rejected_by_station(days)
    assert set(rej) == {"A", "B"}  # C: no gap-free segment
    assert np.isclose(rej["A"], 0.1) and np.isclose(rej["B"], 0.75)


class _Log:
    def __init__(self, folder=None):
        self.said, self.folder = [], folder

    def say(self, text):
        self.said.append(text)

    def fig(self, name):
        return str(self.folder / name)


def test_branch_log_names_the_bands_without_pairs():
    from swant.plotting.cc_figures import branch_log

    log = _Log()
    branch_log(log, {(0.3, 0.5): [np.zeros(0), np.zeros(0)]}, {(0.3, 0.5): (20.7, 18.0)}, 10.0)
    assert len(log.said) == 1 and "0.3-0.5 Hz: no pair 20.7-18 km long" in log.said[0]


def test_branch_log_gives_the_fractions_passing_the_snr():
    from swant.plotting.cc_figures import branch_log

    log = _Log()
    sp = np.array([12.0, 15.0, 5.0, 8.0])  # pairs passing both: 0; one: 1, 2; neither: 3
    sn = np.array([11.0, 4.0, 10.0, 9.9])
    branch_log(log, {(1.0, 2.0): [sp, sn]}, {(1.0, 2.0): (1.0, 10.0)}, 10.0)
    assert "both branches 1/4 (25.0 %), one branch 2/4 (50.0 %)" in log.said[0]


@pytest.mark.skipif(not gmt.available(), reason="needs GMT")
def test_beam_power_finds_the_azimuth_and_slowness_of_a_plane_wave(tmp_path):
    """Correlations with the peak at the lag of a wave from azimuth 60 deg at 2.5 km/s (it reaches the station nearer to
    its source first): the beam peaks there, and the figure is drawn."""
    import h5py

    from swant import beam
    from swant.plotting.cc_figures import noise_direction

    rng = np.random.default_rng(1)
    n, fs = 25, 20.0
    lon, lat = 100 + rng.uniform(0, 0.1, n), 30 + rng.uniform(0, 0.1, n)
    i, j = np.triu_indices(n, 1)
    xy = beam.offsets_km(lon, lat)
    source = np.array([np.sin(np.radians(60)), np.cos(np.radians(60))])
    delay = -(xy[j] - xy[i]) @ source / 2.5
    t = np.arange(-200, 201) / fs
    u = (np.pi * 1.0 * (t - delay[:, None])) ** 2
    path = tmp_path / "stack.h5"
    with h5py.File(path, "w") as h:
        h.attrs["fs"] = fs
        h["ccf"] = ((1 - 2 * u) * np.exp(-u)).astype(np.float32)
        for k, q in (("1", i), ("2", j)):
            h["sta" + k] = np.array([b"S%02d" % m for m in q])
            h["lon" + k], h["lat" + k] = lon[q], lat[q]
    out = beam.bands_power(path, np.arange(i.size), [(0.5, 1.0), (1.0, 2.0)], 1.0)
    for slowness, power, _ in out.values():
        a, b = np.unravel_index(np.argmax(power), power.shape)
        assert abs(slowness[a] - 0.4) <= 0.02 and abs(beam.AZIMUTHS[b] - 60) <= 2
    cfg = {"plots": {"dpi": 50}}
    for v_fast, faster in (
        (3.0, False),
        (2.45, False),
        (2.0, True),
    ):  # a wave of 2.5 km/s; 2.45: within the width of the lobe
        step = _Log(tmp_path)
        noise_direction(cfg, step, out, v_fast, True)
        assert (tmp_path / "noise_direction.png").is_file()
        assert all(("not a surface wave" in line) == faster for line in step.said) and len(step.said) == 2


def _cc_workers_for(names, pairs, out_dir, opt):
    from swant import correlate

    pos = {n: k for k, n in enumerate(names)}
    indices = sorted((pos[a], pos[b]) for a, b in pairs)
    correlate.G.clear()
    correlate.G.update(opt=opt, out_dir=str(out_dir), names=set(names), station_pos=pos, threads=1)
    correlate.G["pair_i"], correlate.G["pair_j"] = np.array(indices, np.int64).T


def test_a_reused_day_follows_the_present_pair_table_and_a_skipped_day_leaves_no_file(tmp_path):
    import h5py

    from swant import clean, correlate

    fs = 1.0
    x = np.random.default_rng(5).standard_normal((3, 86400)).astype(np.float32)
    src = str(tmp_path / "2024-01-01.h5")
    clean.save_day(src, ["A", "B", "C"], x, np.ones(x.shape, bool), dict(fs=fs, sources="s"))
    opt = dict(fs=fs, fmin=0.05, fmax=0.4, maxlag=20.0, segment=600.0, overlap=0.5, max_over_std=0.0, substack_hours=24)
    out = tmp_path / "days"
    out.mkdir()
    day = str(out / "2024-01-01.h5")
    every = lambda names: [(a, b) for i, a in enumerate(names) for b in names[i + 1 :]]  # noqa: E731

    _cc_workers_for(["A", "B", "C", "D"], every("ABCD"), out, opt)  # D has no data on this day
    assert "pairs" in correlate._one_day(src)[1]
    with h5py.File(day, "r") as h:
        assert list(h["pair"][:]) == [0, 1, 3]  # A-B, A-C, B-C of A-B A-C A-D B-C B-D C-D
        ac = h["ccf"][0, 1]
    _cc_workers_for(["A", "B", "C"], every("ABC"), out, opt)  # D excluded: same pairs, other indices
    assert correlate._one_day(src)[1].startswith("reused")
    with h5py.File(day, "r") as h:
        assert list(h["pair"][:]) == [0, 1, 2]
    _cc_workers_for(["A", "B", "C"], [("A", "B"), ("B", "C")], out, opt)  # A-C beyond cc.max_distance_km
    assert not correlate._one_day(src)[1].startswith("reused")
    with h5py.File(day, "r") as h:
        assert list(h["pair"][:]) == [0, 1] and not np.allclose(h["ccf"][0, 1], ac)

    _cc_workers_for(["A", "D"], [("A", "D")], out, opt)  # one station of the pair has no data: no file of this day
    assert correlate._one_day(src)[1].endswith("skipped") and not (out / "2024-01-01.h5").exists()


def test_record_sections_show_one_pair_of_every_bin_and_the_average_of_all():
    from swant.plotting import cc_figures

    fs, n = 10.0, 401
    rng = np.random.default_rng(0)
    dist = np.sort(rng.uniform(1, 80, 300))
    lag = (np.arange(n) - n // 2) / fs
    ccf = np.exp(-(((np.abs(lag) - dist[:, None] / 4) / 0.4) ** 2)) * np.cos(2 * np.pi * lag)  # waves of 4 km/s
    ccf[::7] = 0
    order = np.flatnonzero(ccf.any(axis=1))
    long = np.arange(300) % 2 == 0
    s = cc_figures.section(ccf, order, dist, long, fs, (0.7, 1.4), 15.0)
    assert s["width"] == 0.5 and s["wide"] == 2.0 and np.abs(s["t"]).max() <= 15 + 1e-9
    assert set(s["at"]) <= set(dist[order]) and len(s["at"]) == len(set((s["at"] / 2).astype(int))) == len(s["traces"])
    bins = (dist[order] / 2).astype(int)
    assert set(bins) == set((s["at"] / 2).astype(int))
    assert all(long[dist == d][0] for d in s["at"] if long[order][bins == int(d / 2)].any())  # the pairs with most data
    filled = np.isin(np.arange(len(s["image"])), (dist[order] / 0.5).astype(int))
    assert (s["image"].any(axis=1) == filled).all() and np.abs(s["image"]).max() == 1


def test_a_colour_table_of_one_value(tmp_path):
    """A uniform layer (a slice of the starting model) gave makecpt a zero range."""
    if not gmt.available():
        pytest.skip("PyGMT or GMT missing")
    path = gmt.Canvas(str(tmp_path)).cpt("v", "roma", 2.5, 2.5)
    assert os.path.getsize(path) > 0


def test_pairs_within_a_distance_found_without_every_pair():
    """With cc.max_distance_km the pairs come from a k-d tree; the same pairs, in the same order, as filtering all."""
    from swant import geo
    from swant.correlate import pairs_of

    rng = np.random.default_rng(8)
    names = ["S%03d" % k for k in range(300)]
    coords = {n: dict(lon=100 + 0.3 * rng.random(), lat=30 + 0.3 * rng.random()) for n in names}
    iu, ju = np.triu_indices(len(names), 1)
    lon, lat = (np.array([coords[n][k] for n in names]) for k in ("lon", "lat"))
    d_all = geo.geodesic_km(lon[iu], lat[iu], lon[ju], lat[ju])[0]
    for max_dist in (2.0, 10.0):
        keep = d_all <= max_dist
        got = pairs_of(names, coords, max_dist)
        assert np.array_equal(got[0], iu[keep]) and np.array_equal(got[1], ju[keep])
        assert np.allclose(got[2], d_all[keep], rtol=1e-9, atol=0)  # Vincenty iterates until the batch converges


def test_a_day_of_thousands_of_stations_can_be_written(tmp_path):
    """The requested stations were an HDF5 attribute, limited to 64 KiB: 5000 names could not be written."""
    import h5py

    from swant import correlate

    names = ["XX.S%05d" % k for k in range(5000)]
    path = str(tmp_path / "d.h5")
    opt = dict(fs=1.0, fmin=0.1, fmax=0.4, maxlag=10.0, segment=60.0, overlap=0.5, max_over_std=0.0, substack_hours=24)
    with h5py.File(path, "w") as h:  # as _one_day writes it
        h["requested"] = np.array(names, "S")
        h.attrs.update(opt)
        h.attrs.update(cleaned="t", pairs="p")
    assert not correlate._reusable(path, opt, names, "t", "p")  # old flat-window test
    with h5py.File(path, "r+") as h:
        h.attrs["format"] = correlate.DAY_FORMAT
    assert correlate._reusable(path, opt, names, "t", "p") and not correlate._reusable(path, opt, names[1:], "t", "p")


def test_lags_must_remain_distinct_after_rounding():
    from swant import config

    cfg = config.defaults()
    cfg["output_dir"] = "out"
    cfg["data"]["velocity_range_kms"] = [1.0, 3.0]
    cfg["cc"].update(segment_s=20.01, maxlag_s=10, fmin_hz=1, fmax_hz=4)
    config.check_cc(cfg)  # in seconds, segment > 2 * maxlag
    with pytest.raises(config.ConfigError, match="at least 201 samples"):
        config.check_samples(cfg, 10.0)
    cfg["cc"]["segment_s"] = 20.1
    config.check_samples(cfg, 10.0)  # odd segment, exactly 2L + 1


def test_joint_windows_reject_flat_and_gapped_traces_and_preserve_lag_sign(monkeypatch):
    from swant import correlate

    n = 1875
    opt = dict(fs=25.0, segment=75.0, maxlag=2.0, fmin=0.3, fmax=10.0, overlap=0, max_over_std=0)
    x = np.zeros((3, 3 * n), np.float32)
    for s in range(3):
        for i, lag in enumerate([0, 11, -6]):
            start = s * n + 500 + lag
            x[i, start : start + 3] = [1, -2, 1]  # zero mean and first moment, outside the taper
    x[0, :n] = 0.1  # a constant can still have a positive float32 std
    ok = np.ones_like(x, bool)
    ok[1, n + 2] = False
    iu, ju = np.triu_indices(3, 1)
    monkeypatch.setattr(correlate, "SEGMENT_BLOCK", 1)
    ccf, count, used, gapfree = correlate.day_ccf(x, ok, iu, ju, opt, 1, threads=2)
    assert used.tolist() == [2, 2, 3]
    assert gapfree.tolist() == [3, 2, 3]
    assert count.tolist() == [[1, 2, 2]]
    assert (ccf[0].argmax(axis=1) - 50).tolist() == [11, -6, -17]
    reverse, back, _, _ = correlate.day_ccf(x, ok, ju, iu, opt, 1)
    np.testing.assert_array_equal(back, count)
    np.testing.assert_allclose(reverse, ccf[..., ::-1], atol=1e-7)


def test_cc_cache_tracks_the_cleaned_revision(tmp_path, monkeypatch):
    from swant import clean, correlate

    src = str(tmp_path / "d.h5")
    out = tmp_path / "days"
    out.mkdir()
    monkeypatch.setattr(clean.time, "strftime", lambda fmt: "2000-01-01T00:00:00")
    x = np.random.default_rng(23).normal(size=(2, 600)).astype(np.float32)
    ok = np.ones_like(x, dtype=bool)
    opt = dict(fs=1, segment=600, maxlag=20, fmin=0.05, fmax=0.4, overlap=0, max_over_std=0, substack_hours=24)
    _cc_workers_for("AB", ["AB"], out, opt)
    clean.save_day(src, ["A", "B"], x, ok, dict(fs=1))
    assert not correlate._one_day(src)[1].startswith("reused")
    assert correlate._one_day(src)[1].startswith("reused")
    x[0] = x[1]
    clean.save_day(src, ["A", "B"], x, ok, dict(fs=1))  # rewritten within the same second
    assert not correlate._one_day(src)[1].startswith("reused")


def test_pair_sums_matrix_products_and_pair_loop_match_the_direct_sum():
    rng = np.random.default_rng(11)
    nk, ns, nf = 6, 20, 40
    spec = (rng.normal(size=(nk, ns, nf)) + 1j * rng.normal(size=(nk, ns, nf))).astype(np.complex64)
    good = rng.random((nk, ns)) > 0.25
    iu_all, ju_all = np.triu_indices(ns, 1)
    for iu, ju in ((iu_all, ju_all), (iu_all[:10], ju_all[:10])):  # all pairs: matrix products; 10 of 190: loop
        both = (good[:, iu] & good[:, ju])[..., None]
        want = np.sum(np.where(both, np.conj(spec[:, iu]) * spec[:, ju], 0), axis=0)
        for threads in (1, 3):
            acc = np.zeros((iu.size, nf), np.complex128)
            count = np.zeros(iu.size, np.int32)
            K.pair_sums(spec, good, nk, iu, ju, acc, threads, count)
            assert np.array_equal(count, both[..., 0].sum(axis=0))
            np.testing.assert_allclose(acc, want, rtol=1e-6, atol=1e-6)


def test_robust_stack_downweights_a_disturbed_substack_and_the_jackknife_uses_its_weights(tmp_path):
    import h5py

    from swant import correlate, disp_pairs

    rng = np.random.default_rng(31)
    nlag, nsub = 41, 6
    t = np.arange(nlag) - nlag // 2
    wave = np.exp(-0.5 * (t / 3.0) ** 2).astype(np.float32)
    traces = np.tile(wave, (nsub, 2, 1)) + 0.02 * rng.normal(size=(nsub, 2, nlag)).astype(np.float32)
    traces[2, 0] = 8.0 * rng.normal(size=nlag).astype(np.float32)  # pair 0: one disturbed sub-stack
    counts = np.full((nsub, 2), 50, dtype=np.int32)
    counts[4:, 1] = 0
    f = tmp_path / "0.h5"
    with h5py.File(f, "w") as h:
        h["pair"] = [0, 1]
        h["ccf"] = traces
        h["count"] = counts
    lin, cnt_lin, none, _, _ = correlate.stack_days([str(f)], 2, nlag)
    rob, cnt, wts, down, active = correlate.stack_days([str(f)], 2, nlag, "robust", 2)
    assert none is None and cnt.tolist() == cnt_lin.tolist() == [300, 200] and active == 10 and down >= 1
    assert wts[2, 0] < 0.1 * counts[2, 0]
    np.testing.assert_allclose(wts[:, 1], counts[:, 1])  # stationary pair: the linear stack
    np.testing.assert_allclose(rob[1], lin[1], atol=1e-6)
    assert np.linalg.norm(rob[0] - wave) < 0.25 * np.linalg.norm(lin[0] - wave)
    fs, maxlag = 10.0, 2.0
    w = wts[:, 0].astype(float)
    sets_rob = disp_pairs.delete_one_stacks(rob[0] * w.sum(), w.sum(), traces[:, 0], w, fs, maxlag, 21)
    c = counts[:, 0].astype(float)
    sets_lin = disp_pairs.delete_one_stacks(lin[0] * c.sum(), c.sum(), traces[:, 0], c, fs, maxlag, 21)
    assert sets_rob.std(axis=0).max() < 0.3 * sets_lin.std(axis=0).max()


def test_sparse_day_reads_only_pair_endpoints_and_drops_an_unpaired_day(tmp_path, monkeypatch):
    import h5py

    from swant import clean, correlate

    src = str(tmp_path / "d.h5")
    out = tmp_path / "days"
    out.mkdir()
    x = np.random.default_rng(42).normal(size=(3, 1200)).astype(np.float32)
    clean.save_day(src, ["D", "B", "C"], x, np.ones_like(x, bool), dict(fs=1.0))
    opt = dict(fs=1.0, fmin=0.05, fmax=0.4, maxlag=20.0, segment=600.0, overlap=0, max_over_std=0, substack_hours=24)
    loads = []
    load = clean.load_day

    def record_load(src, names):
        loads.append(names)
        return load(src, names)

    monkeypatch.setattr(clean, "load_day", record_load)
    _cc_workers_for("ABCD", ["AB", "BD"], out, opt)
    correlate._one_day(src)
    assert loads == [["B", "D"]]
    with h5py.File(out / "d.h5") as h:
        assert h["pair"][:].tolist() == [1]
        assert h["count"][:].tolist() == [[2]]
    _cc_workers_for("ABCD", ["BD"], out, opt)
    assert correlate._one_day(src)[1].startswith("reused")
    with h5py.File(out / "d.h5") as h:
        assert h["pair"][:].tolist() == [0]
    _cc_workers_for("ABCD", ["AB", "AC"], out, opt)
    assert correlate._one_day(src)[1].endswith("skipped")
    assert not (out / "d.h5").exists()
    assert loads == [["B", "D"]]


def test_chunked_stack_weights_by_joint_windows_and_maps_missing_pairs(tmp_path, monkeypatch):
    import h5py

    from swant import correlate

    monkeypatch.setattr(correlate, "PAIR_CHUNK", 2)
    days = []
    rng = np.random.default_rng(14)
    total = np.zeros((6, 13))
    count = np.zeros(6, np.int64)
    for k, pairs in enumerate(([0, 2, 3], [1, 2, 3, 5])):
        days.append(tmp_path / f"{k}.h5")
        traces = rng.normal(size=(3, len(pairs), 13)).astype(np.float32)
        windows = rng.integers(0, 100, size=traces.shape[:2], dtype=np.int32)
        windows[0, 0] = 0
        with h5py.File(days[-1], "w") as h:
            h["pair"], h["ccf"], h["count"] = pairs, traces, windows
        for s in range(3):
            total[pairs] += windows[s, :, None].astype(float) * traces[s]
            count[pairs] += windows[s]
    ccf, actual = correlate.stack_days(days, 6, 13)[:2]
    np.testing.assert_array_equal(actual, count)
    np.testing.assert_array_equal(ccf, (total / np.maximum(count, 1)[:, None]).astype(np.float32))


@pytest.mark.parametrize("love", [False, True])
def test_robust_stack_same_with_read_ahead_and_small_memory(tmp_path, monkeypatch, love):
    import h5py

    from swant import correlate

    rng = np.random.default_rng(52)
    days, npair, nlag = [], 80, 13
    for k, pairs in enumerate((np.arange(80), np.arange(2, 80, 2), np.arange(79, -1, -1))):
        path = tmp_path / ("%d.h5" % k)
        days.append(path)
        shape = (3, len(pairs), nlag)
        with h5py.File(path, "w") as h:
            h["pair"] = pairs
            h["ccf"] = rng.normal(size=shape).astype(np.float32)
            if love:
                h["ccf_rr"] = rng.normal(size=shape).astype(np.float32)
            h["count"] = rng.integers(0, 5, size=shape[:2], dtype=np.int32)
    nlag *= 2 if love else 1
    with monkeypatch.context() as m:
        m.setattr(correlate, "PAIR_CHUNK", 1)
        m.setattr(correlate, "STACK_OPEN_FILES", 1)
        reference = correlate.stack_days(days, npair + 10, nlag, "robust", 1)
    with monkeypatch.context() as m:
        m.setattr(correlate, "PAIR_CHUNK", 70)
        parallel = correlate.stack_days(days, npair + 10, nlag, "robust", 4, keys=["ccf", "ccf_rr"] if love else None)
    monkeypatch.setattr(correlate.resources, "available_memory", lambda: 1)
    small = correlate.stack_days(days, npair + 10, nlag, "robust", 4)
    for result in (parallel, small):
        for actual, expected in zip(result, reference):
            np.testing.assert_array_equal(actual, expected)


def test_sparse_day_matches_filtered_global_table_without_building_all_pairs(tmp_path, monkeypatch):
    from swant import correlate

    names = [f"S{i:05d}" for i in range(4000)]
    pairs = list(zip(names, names[1:]))
    _cc_workers_for(names, pairs, tmp_path, {})
    monkeypatch.setattr(np, "triu_indices", lambda *args: pytest.fail("enumerated all station pairs"))
    for stations in (names, names[1::2], names[20:100] + names[1500:]):
        pos = {name: i for i, name in enumerate(stations)}
        expected = [(pos[a], pos[b], k) for k, (a, b) in enumerate(pairs) if a in pos and b in pos]
        assert list(zip(*correlate._day_pairs(stations))) == expected


def test_dense_pair_products_with_bounded_frequency_blocks(monkeypatch):
    rng = np.random.default_rng(40)
    nk, ns, nf = 7, 24, 13
    spec = (rng.normal(size=(nk, ns, nf)) + 1j * rng.normal(size=(nk, ns, nf))).astype(np.complex64)
    good = rng.random((nk, ns)) > 0.2
    i, j = np.triu_indices(ns, 1)
    both = good[:, i] & good[:, j]
    want = np.sum(np.where(both[..., None], spec[:, i].astype(complex).conj() * spec[:, j], 0), axis=0)
    per_freq = 16 * (ns**2 + len(i) + 3 * ns * nk)
    for budget in (3 * per_freq, 1):  # tiled GEMM and sparse fallback
        monkeypatch.setattr(K, "GEMM_BLOCK_BYTES", budget)
        acc, count = np.zeros_like(want), np.zeros(len(i), np.int32)
        K.pair_sums(spec, good, nk, i, j, acc, 2, count)
        np.testing.assert_allclose(acc, want, atol=2e-6)
        np.testing.assert_array_equal(count, both.sum(axis=0))


def test_whitening_keeps_the_delay_with_a_spectral_hole_and_a_line():
    from scipy.signal import butter, sosfiltfilt

    from swant.correlate import day_ccf

    fs, n = 20.0, 1200
    rng = np.random.default_rng(12)
    x = sosfiltfilt(butter(8, [3.0, 5.0], "bandstop", fs=fs, output="sos"), rng.standard_normal(12 * n))
    x += np.sin(2 * np.pi * 6.25 * np.arange(x.size) / fs)  # the same line at both stations, no delay
    data = np.array([x, np.roll(x, 25)], np.float32) + 0.01 * rng.standard_normal((2, x.size)).astype(np.float32)
    opts = dict(fs=fs, segment=n / fs, maxlag=5.0, fmin=0.5, fmax=8.0, overlap=0.0, max_over_std=0.0)
    ccf, count, *_ = day_ccf(data, np.ones(data.shape, bool), np.array([0]), np.array([1]), opts, 1)
    assert count[0, 0] == 12 and ccf[0, 0].argmax() == int(5 * fs + 25)


def test_whitening_width_follows_the_segment_frequency_spacing():
    from swant.correlate import day_ccf

    rng = np.random.default_rng(21)
    n, fs = 1200, 20.0
    x = rng.standard_normal(8 * n)
    data = np.array([x, np.roll(x, 11) + 0.2 * rng.standard_normal(x.size)], np.float32)
    ok = np.ones_like(data, bool)
    iu, ju = np.array([0]), np.array([1])
    opts = dict(fs=fs, segment=n / fs, maxlag=5.0, fmin=0.53, fmax=7.9, overlap=0.5, max_over_std=0.0)
    ccf, count, *_ = day_ccf(data, ok, iu, ju, opts, 1)
    # Same discrete traces in a ten-times slower physical experiment.
    slower = dict(opts, fs=fs / 10, segment=opts["segment"] * 10, maxlag=50.0, fmin=0.053, fmax=0.79)
    slow_ccf, slow_count, *_ = day_ccf(data, ok, iu, ju, slower, 1)
    np.testing.assert_array_equal(slow_count, count)
    np.testing.assert_allclose(slow_ccf, ccf, atol=1e-7, rtol=1e-6)


@pytest.mark.parametrize("days", (2, 30))
def test_correlations_through_time_a_row_for_every_day_of_a_long_record(tmp_path, monkeypatch, days):
    from types import SimpleNamespace

    import h5py

    from swant.plotting import cc_figures

    fs, maxlag = 10.0, 10.0
    x = np.random.default_rng(0).standard_normal((3 * days, 201))
    start = 86400 * (20000 + np.arange(3 * days) / 3)
    keep = np.r_[0:3, 6 : 3 * days] if days > 2 else np.arange(6)  # the second day without data
    step = SimpleNamespace(path=lambda name: str(tmp_path / name), fig=lambda name: str(tmp_path / name), say=print)
    with h5py.File(step.path("stack.h5"), "w") as h:
        h.attrs["notches_hz"] = "[]"
    monkeypatch.setattr(cc_figures, "_pair_rows", lambda *args: (x[keep], np.ones(len(keep)), start[keep], 28800.0))
    drawn = []

    def draw(cfg, make, out, log):
        cells = dict(zip(make.__code__.co_freevars, (c.cell_contents for c in make.__closure__)))
        drawn.append(cells["image"])

    monkeypatch.setattr(cc_figures.G, "draw", draw)
    cc_figures.through_time({}, step, 0, "A_B", 4.0, fs, maxlag, (1.0, 2.0), (4.0, 2.0), False)
    blank = np.isnan(drawn[0]).all(axis=1)
    assert len(blank) == (6 if days == 2 else 30) and np.flatnonzero(blank).tolist() == ([] if days == 2 else [1])


def test_the_sections_show_the_band_where_the_most_pairs_have_both_lag_sides():
    from swant.plotting import cc_figures

    bs = [(0.1, 0.2), (0.2, 0.5), (0.5, 1.0), (1.0, 1.6)]
    one_side = np.array([[20.0] * 9, [2.0] * 9])
    snr = {bs[0]: np.zeros((2, 0)), bs[1]: np.full((2, 4), 12.0), bs[2]: one_side, bs[3]: np.full((2, 9), 3.0)}
    assert cc_figures.band_shown(bs, snr, 10.0) == bs[1]
    assert cc_figures.band_shown(bs, snr, 50.0) == bs[2]  # none anywhere: the middle one
