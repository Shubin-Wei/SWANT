"""The steps end to end on small inputs (seconds): records -> swant clean -> cc -> export-sac with responses removed,
a setting changed and a step that stopped; exact correlations -> swant disp -> inv (phase, both, a given starting
model) -> checker with --flip-depth.  They check the orchestration (files, caches, the checks between steps), not
the accuracy (test_measurement and the benchmark do)."""

import os
import re
import shutil

import h5py
import numpy as np
import pytest
import yaml

from swant import __version__, api, clean, config, correlate, disp_run, export, redraw, spectral_lines
from swant.correlate import pairs_of
from swant.geo import km_per_degree
from swant.inversion import checker, project
from swant.inversion import run as inv
from swant.plotting import disp_figures, gmt
from swant.signal import grid_freqs
from swant.step import Step, StepError, need
from tests import figure_made
from tests.test_measurement import C_TRUE, FS, MAXLAG, j0_correlations

T0 = 1704067200.0  # 2024-01-01 00:00 UTC


def _config(tmp_path, **sections):
    cfg = dict(output_dir="out", cores=2, plots=dict(relief=None, dpi=50))
    for key, value in sections.items():
        cfg[key] = value
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(cfg))
    return config.load(str(path))


def _response():
    from obspy.core.inventory import Response

    return Response.from_paz(
        zeros=[0j, 0j], poles=[-0.444 + 0.444j, -0.444 - 0.444j], stage_gain=1000.0, input_units="M/S",
        output_units="COUNTS", normalization_frequency=5.0,
    )  # fmt: skip


def _records(tmp_path, names, xy_km, fs=20.0):
    """One UTC day of noise per station (miniSEED), the station table and a StationXML of their responses."""
    import obspy
    from obspy.core.inventory import Channel, Inventory, Network, Station

    raw = tmp_path / "raw"
    raw.mkdir()
    rng = np.random.default_rng(0)
    common = rng.standard_normal(int(86400 * fs))
    stations, rows = [], ["network,station,longitude,latitude,elevation"]
    for name, (x, y) in zip(names, xy_km):
        lon, lat = 117.0 + x / 85.0, 40.0 + y / 111.0
        data = (common + rng.standard_normal(common.size)).astype(np.float32)
        tr = obspy.Trace(data, dict(network="XX", station=name, channel="DPZ", sampling_rate=fs))
        tr.stats.starttime = obspy.UTCDateTime(T0)
        tr.write(str(raw / ("%s.mseed" % name)), format="MSEED")
        rows.append("XX,%s,%.6f,%.6f,0" % (name, lon, lat))
        cha = Channel("DPZ", "", lat, lon, 0.0, 0.0, sample_rate=fs, response=_response(),
                      start_date=obspy.UTCDateTime(T0 - 86400))  # fmt: skip
        stations.append(Station(name, lat, lon, 0.0, channels=[cha]))
    (tmp_path / "stations.csv").write_text("\n".join(rows) + "\n")
    Inventory(networks=[Network("XX", stations=stations)], source="test").write(
        str(tmp_path / "resp.xml"), format="STATIONXML"
    )


def test_records_to_sac_with_responses_a_changed_setting_and_a_stopped_step(tmp_path, monkeypatch):
    _records(tmp_path, ["A", "B", "C"], [(0, 0), (1, 0), (0, 3)])
    data = dict(raw_dir="raw", station_file="stations.csv", response="resp.xml", velocity_range_kms=[1.5, 3.5])
    cc = dict(fmin_hz=0.2, fmax_hz=1.5, maxlag_s=20, segment_s=120, substack_hours=8)
    cfg = _config(tmp_path, data=data, clean=dict(fs_hz=5), cc=cc)
    clean.run(cfg)
    clean.run(cfg)  # again: every day reused
    log = (tmp_path / "out" / "1_clean" / "log.txt").read_text().split("=" * 116)
    assert "instrument responses: removed" in log[0] and "reused" in log[1]
    correlate.run(cfg)
    assert export.run(cfg, str(tmp_path / "sac")) == 3  # A-B, A-C, B-C
    with pytest.raises(FileExistsError, match="new folder"):  # the pairs no longer exported would stay there
        export.run(cfg, str(tmp_path / "sac"))
    figures = sorted(os.listdir(tmp_path / "out" / "2_cc" / "figures"))
    with pytest.raises(config.ConfigError, match="fmax"):  # a mistake found before the step starts
        correlate.run(_config(tmp_path, data=data, clean=dict(fs_hz=5), cc=dict(cc, fmax_hz=2.5)))
    assert sorted(os.listdir(tmp_path / "out" / "2_cc" / "figures")) == figures
    with h5py.File(need(cfg, "2_cc", "stack.h5"), "r") as h:
        assert "median_after" not in h["spectrum"]
        np.testing.assert_allclose(h["spectrum/median_before"][:], spectral_lines.median_spectrum(h["ccf"][:]))
    need(cfg, "2_cc", "stack.h5")  # still the finished step
    narrow = _config(  # with a notch: the sub-stacks of the figures get it as well
        tmp_path, data=dict(data, exclude_stations=["XX.C"]), clean=dict(fs_hz=5), cc=dict(cc, notch_hz=[[1.0, 0.05]])
    )
    correlate.run(narrow)  # a station left out without cleaning again (tutorial)
    assert export.run(narrow, str(tmp_path / "sac_ab")) == 1
    assert figure_made(tmp_path / "out" / "2_cc" / "figures" / "ccf_image.png")
    with h5py.File(need(narrow, "2_cc", "stack.h5"), "r") as h:
        np.testing.assert_allclose(h["spectrum/median_after"][:], spectral_lines.median_spectrum(h["ccf"][:]))
        before = h["spectrum/median_before"][:]
        assert not np.array_equal(before, h["spectrum/median_after"][:])
    drawn = tmp_path / "out" / "2_cc" / "figures"
    before = {p.name: p.read_bytes() for p in drawn.iterdir()}
    if gmt.available():
        (drawn / "ccf_time_of_an_earlier_run.png").touch()
        (drawn / "notes.txt").touch()
        redraw.run(narrow, ["cc"])
        assert {p.name for p in drawn.iterdir()} == {*before, "notes.txt"}
        assert all((drawn / name).read_bytes() == old for name, old in before.items() if name.endswith(".png"))
    table = tmp_path / "stations.csv"
    text = table.read_text()
    table.write_text(text.replace("117.000000", "117.020000"))  # a coordinate corrected in place
    with pytest.raises(StepError, match=r"data.station_file \(its contents\) changed since `swant clean`"):
        export.run(narrow, str(tmp_path / "sac_ab2"))
    table.write_text(text)
    record = tmp_path / "raw" / "A.mseed"  # used; the station of C.mseed is left out
    before = record.stat()
    os.utime(record, ns=(before.st_atime_ns, before.st_mtime_ns + 1))
    with pytest.raises(StepError, match=r"1 of the files it read .*A.mseed\) changed since `swant clean` ran"):
        need(narrow, "2_cc")
    os.utime(record, ns=(before.st_atime_ns, before.st_mtime_ns))
    need(narrow, "2_cc")

    cfg = _config(tmp_path, data=data, clean=dict(fs_hz=5), cc=dict(cc, max_distance_km=2.0))
    with pytest.raises(StepError, match="cc.max_distance_km.* changed since `swant cc` ran"):
        export.run(cfg, str(tmp_path / "sac2"))
    correlate.run(cfg)  # the day for the remaining pair: computed again, not reused
    assert "reused" not in (tmp_path / "out" / "2_cc" / "log.txt").read_text().split("=" * 116)[-1]
    with h5py.File(need(cfg, "2_cc", "stack.h5"), "r") as h:
        assert h["sta1"][:].astype(str).tolist() == ["XX.A"] and h["sta2"][:].astype(str).tolist() == ["XX.B"]
        assert h["count"][0] > 0

    with pytest.raises(config.ConfigError, match="leaves no pair"):  # it ran through every day to an empty stack
        correlate.run(_config(tmp_path, data=data, clean=dict(fs_hz=5), cc=dict(cc, max_distance_km=0.5)))

    def stop(*args):
        raise RuntimeError("disk full")

    monkeypatch.setattr(correlate, "stack_days", stop)
    with pytest.raises(RuntimeError, match="disk full"):
        correlate.run(cfg)
    with pytest.raises(StepError, match="the last `swant cc` did not finish"):  # the old stack is not exported
        export.run(cfg, str(tmp_path / "sac3"))


def test_a_narrower_selection_needs_no_new_cleaning():
    from swant.step import _widened

    cleaned = dict(start_date="2026-03-15", end_date=None, exclude_stations=["XX.A"])
    now = dict(cleaned, start_date="2026-03-20", exclude_stations=["XX.A", "XX.B"])
    assert _widened(cleaned, now) == []
    now = dict(start_date=None, end_date="2026-04-01", exclude_stations=[])
    assert _widened(cleaned, now) == ["data.start_date", "data.exclude_stations"]


def test_clean_stalled_progress_names_all_active_station_days(tmp_path, monkeypatch):
    from multiprocessing import Barrier, Event

    from swant import records, waveforms
    from swant.plotting import clean_figures
    from tests.test_inputs import _row

    (tmp_path / "stations.csv").write_text(
        "network,station,longitude,latitude\nXX,A,100,30\nXX,B,100.1,30\nXX,C,100,30.1\n"
    )
    rows = [_row("XX", s, fs=1.0, start=T0, end=T0 + 2 * records.DAY) for s in ("A", "B", "C")]
    monkeypatch.setattr(records, "build_index", lambda *args, **kwargs: (rows, []))
    monkeypatch.setattr(records, "indexed_files", lambda path: {})
    monkeypatch.setattr(clean_figures, "make", lambda *args: None)
    monkeypatch.setattr(clean.resources, "parallel", lambda *args: 2)  # two days, two readers each
    arrived = Barrier(5)
    resume = Event()

    def read_day(rows, *args):
        if rows[0]["station"] != "C":
            arrived.wait(timeout=10)
            assert resume.wait(timeout=10)
        return np.zeros(int(records.DAY), np.float32), np.ones(int(records.DAY), bool)

    monkeypatch.setattr(waveforms, "read_day", read_day)
    monkeypatch.setattr(waveforms, "read_raw", lambda rows, t0: np.zeros(int(records.DAY), np.float32))
    wait = clean.wait
    first = True

    def poll(pending, **kwargs):
        nonlocal first
        if first:
            first = False
            arrived.wait(timeout=10)  # all four readers have started; no station-day has finished
            return set(), pending  # simulate a progress timeout without waiting a minute
        resume.set()
        return wait(pending, **kwargs)

    monkeypatch.setattr(clean, "wait", poll)
    cfg = _config(
        tmp_path,
        cores=4,
        data=dict(raw_dir="raw", station_file="stations.csv", velocity_range_kms=[1, 3]),
        clean=dict(fs_hz=1),
        cc=dict(fmin_hz=0.1, fmax_hz=0.4),
    )
    clean.run(cfg)
    log = (tmp_path / "out" / "1_clean" / "log.txt").read_text()
    assert (
        "instrument responses: not removed (data.response is empty: the same instrument is assumed everywhere)" in log
    )
    assert "station-days read: 0 / 6, elapsed " in log and "estimated remaining unknown" in log
    assert "estimated remaining 0.0 s" in log
    assert [
        line.split("]", 1)[1].strip() for line in log.splitlines() if "currently reading station-days:" in line
    ] == ["currently reading station-days: 2024-01-01 XX.A, 2024-01-01 XX.B, 2024-01-02 XX.A, 2024-01-02 XX.B"]
    assert "cleaned days about 0.00207 GB (6 station-days at 1 Hz)" in log
    assert "24 h sub-stacks: estimated 3 / 3 overlapping pairs with fewer than 3 groups" in log
    assert "day 2024-01-01: 3 stations" in log and "day 2024-01-02: 3 stations" in log


def test_clean_worker_death_reports_signal_and_station_day(tmp_path, monkeypatch):
    import os
    import signal
    import time

    from swant import records, waveforms
    from tests.test_inputs import _row

    (tmp_path / "stations.csv").write_text("network,station,longitude,latitude\nXX,A,100,30\nXX,B,100.1,30\n")
    rows = [_row("XX", s, fs=1.0, start=T0, end=T0 + records.DAY) for s in ("A", "B")]
    monkeypatch.setattr(records, "build_index", lambda *args, **kwargs: (rows, []))
    monkeypatch.setattr(records, "indexed_files", lambda path: {})

    def read_day(rows, *args):
        os.kill(os.getpid(), signal.SIGTERM)
        time.sleep(60)  # macOS may deliver the signal to another thread: still reading when the process ends

    monkeypatch.setattr(waveforms, "read_day", read_day)
    cfg = _config(
        tmp_path,
        cores=1,
        data=dict(raw_dir="raw", station_file="stations.csv", velocity_range_kms=[1, 3]),
        clean=dict(fs_hz=1),
        cc=dict(fmin_hz=0.1, fmax_hz=0.4),
    )
    with pytest.raises(RuntimeError, match=r"signal SIGTERM \(15\), processing 2024-01-01 XX.A"):
        clean.run(cfg)


def test_clean_reports_unused_stations_and_maps_all_table_locations(tmp_path, monkeypatch):
    import obspy

    from swant import stations
    from swant.plotting import maps

    raw = tmp_path / "raw"
    raw.mkdir()
    for name, day, channel, n in (
        ("A", 0, "DPZ", 5000),
        ("B", 0, "DPZ", 5000),
        ("D", 0, "DPN", 5000),
        ("E", 1, "DPZ", 5000),
        ("F", 0, "DPZ", 4),
        ("G", 0, "DPZ", 5000),
        ("H", 0, "DPZ", 5000),
        ("I", 0, "DPZ", 5000),
        ("J", 0, "DPZ", 5000),
    ):
        tr = obspy.Trace(
            np.full(n, np.nan, dtype=np.float32) if name == "I" else np.arange(n, dtype=np.float32),
            dict(
                network="XX",
                station=name,
                channel=channel,
                sampling_rate=20,
                starttime=obspy.UTCDateTime(T0 + 86400 * day),
            ),
        )
        tr.write(str(raw / (name + ".mseed")), format="MSEED")
        if name == "J":
            tr.data += 1
            tr.write(str(raw / "J_conflict.mseed"), format="MSEED")
    (tmp_path / "stations.csv").write_text(
        "network,station,longitude,latitude,start,end\n"
        "XX,A,10.00,0.00,,\n"
        "XX,B,10.02,0.01,,\n"
        "XX,C,10.05,0.04,,\n"
        "XX,D,10.04,0.01,,\n"
        "XX,E,10.01,0.03,,\n"
        "XX,F,10.03,0.02,,\n"
        "XX,G,10.06,0.02,,\n"
        "XX,H,10.07,0.04,2024-01-03,2024-01-04\n"
        "XX,I,10.08,0.04,,\n"
        "XX,J,10.09,0.04,,\n"
    )
    data = dict(
        raw_dir="raw",
        station_file="stations.csv",
        velocity_range_kms=[1, 3],
        start_date="2024-01-01",
        end_date="2024-01-01",
        exclude_stations=["XX.G"],
    )
    cfg = _config(tmp_path, data=data, clean=dict(fs_hz=5), plots=dict(relief=None, dpi=150))
    original = maps.station_map
    plotted = []

    def station_map(cfg, used, out, log, *, unused):
        plotted.append((set(used), set(unused)))
        return original(cfg, used, out, log, unused=unused)

    monkeypatch.setattr(maps, "station_map", station_map)
    clean.run(cfg)
    step = tmp_path / "out" / "1_clean"
    assert set(stations.read_csv(step / "data" / "stations_used.csv")) == {"XX.A", "XX.B"}
    assert plotted == [({"XX.A", "XX.B"}, {"XX.C", "XX.D", "XX.E", "XX.F", "XX.G", "XX.H", "XX.I", "XX.J"})]
    log = (step / "log.txt").read_text()
    reason_lines = (
        "XX.C: not used - no matching *Z records (UTC dates: none)",
        "XX.D: not used - no matching *Z records (UTC dates: 2024-01-01)",
        "XX.E: not used - all matching records outside selected dates (UTC dates: 2024-01-02)",
        "XX.F: not used - records too short (UTC dates: 2024-01-01)",
        "XX.G: not used - excluded by data.exclude_stations (UTC dates: 2024-01-01)",
        "XX.H: not used - all matching records outside station table times (UTC dates: 2024-01-01)",
        "XX.I: not used - all gaps (UTC dates: 2024-01-01)",
        "XX.J: not used - conflicting overlaps (UTC dates: 2024-01-01)",
    )
    assert all(line in log for line in reason_lines)
    assert figure_made(step / "figures" / "stations.png")
    # Legacy days that omit rejected stations do not carry the reason yet.
    with h5py.File(step / "data" / "days" / "2024-01-01.h5", "a") as h:
        del h.attrs["rejected"]
    clean.run(cfg)
    upgraded_log = (step / "log.txt").read_text().split("=" * 116)[-1]
    assert "reused (same settings and raw files)" not in upgraded_log
    assert all(line in upgraded_log for line in reason_lines)
    clean.run(cfg)  # also report the same reasons when a cleaned day is reused
    reused_log = (step / "log.txt").read_text().split("=" * 116)[-1]
    assert "reused (same settings and raw files)" in reused_log
    assert all(line in reused_log for line in reason_lines)
    assert plotted[-1] == plotted[0]


def test_swant_clean_names_the_stations_it_cannot_decimate_before_reading(tmp_path):
    _records(tmp_path, ["A", "B"], [(0, 0), (1, 0)])
    data = dict(raw_dir="raw", station_file="stations.csv", velocity_range_kms=[1.5, 3.5])
    cc = dict(fmin_hz=0.2, fmax_hz=1.2, maxlag_s=20, segment_s=120)
    with pytest.raises(ValueError, match=r"clean.fs_hz = 3 Hz .*A \(20 Hz\), .*B \(20 Hz\)"):
        clean.run(_config(tmp_path, data=data, clean=dict(fs_hz=3), cc=cc))
    assert not list((tmp_path / "out" / "1_clean" / "data").rglob("*.h5"))  # no day read


def test_a_model_reference_edited_in_place_or_another_vp_vs_makes_the_measurements_out_of_date(tmp_path):
    model = tmp_path / "reference_model.csv"
    model.write_text("0 1.0\n1 2.0\n")
    data, disp = dict(velocity_range_kms=[1.0, 3.0]), dict(reference="model", reference_file="reference_model.csv")
    cfg = _config(tmp_path, data=data, disp=disp)
    for folder, sec in (("1_clean", "clean"), ("2_cc", "cc"), ("3_disp", "disp")):
        with Step(cfg, folder, ["data", sec]):
            pass
    need(cfg, "3_disp")
    with pytest.raises(StepError, match=r"inv.vp_vs_ratio changed since `swant disp`"):
        need(_config(tmp_path, data=data, disp=disp, inv=dict(vp_vs_ratio=1.8)), "3_disp")
    model.write_text("0 1.1\n1 2.0\n")
    with pytest.raises(StepError, match=r"disp.reference_file \(its contents\) changed since `swant disp`"):
        need(cfg, "3_disp")
    inside = tmp_path / "out" / "4_inv" / "data" / "vs_model.csv"
    inside.parent.mkdir(parents=True)
    inside.write_text("0 1.0\n")  # rewritten by every swant inv: a reference only as a copy
    with pytest.raises(config.ConfigError, match="inside output_dir"):
        config.check_disp(_config(tmp_path, data=data, disp=dict(disp, reference_file=str(inside))))


def test_sac_files_start_at_the_lag_of_their_first_sample(tmp_path):
    """b was -maxlag from the settings: with maxlag x fs not whole (2.1 s at 4 Hz: 8 samples, 2.0 s) zero lag fell
    0.1 s off its sample."""
    from obspy import read

    cfg = _config(tmp_path, data=dict(velocity_range_kms=[1.5, 3.5]))
    for folder, sec in (("1_clean", "clean"), ("2_cc", "cc")):
        with Step(cfg, folder, ["data", sec]):
            pass
    x = np.zeros((1, 17), np.float32)
    x[0, 8] = 1.0  # zero lag
    with h5py.File(str(tmp_path / "out" / "2_cc" / "data" / "stack.h5"), "w") as h:
        h["ccf"], h["count"], h["sta1"], h["sta2"] = x, np.array([5]), np.array([b"XX.A"]), np.array([b"XX.B"])
        for k in ("lon1", "lat1", "lon2", "lat2", "dist_km", "az_deg"):
            h[k] = np.array([1.0])
        h.attrs.update(fs=4.0, maxlag=2.1)
    assert export.run(cfg, str(tmp_path / "sac")) == 1
    tr = read(str(tmp_path / "sac" / "XX.A_XX.B.sac"))[0]
    assert tr.stats.sac.b == -2.0 and tr.data.argmax() == 8


@pytest.mark.parametrize("notches,wave", [([], "rayleigh"), ([[1.0, 0.1]], "love")])
def test_daily_sac_export(tmp_path, notches, wave, capsys):
    import json

    from obspy import UTCDateTime
    from obspy.io.sac import SACTrace

    cfg = _config(tmp_path, data=dict(wave=wave), cc=dict(stack_method="linear", substack_hours=12, notch_hz=notches))
    _finish(cfg, "1_clean", "2_cc")
    cc = tmp_path / "out" / "2_cc" / "data"
    (cc / "days").mkdir()
    files = [cc / "days" / day for day in ("2024-01-01.h5", "2024-01-02.h5")]
    rng = np.random.default_rng(12)
    for f, pairs, counts in zip(files, [[0], [0, 1]], [[[2], [0]], [[3, 5], [7, 6]]]):
        with h5py.File(f, "w") as h:
            h["ccf"] = rng.standard_normal((2, len(pairs), 101)).astype(np.float32)
            h["pair"], h["count"] = pairs, counts
            h.attrs["substack_hours"] = 12
            if wave == "love":
                h["ccf_rr"] = np.zeros_like(h["ccf"][:])
    x, cnt, *_ = correlate.stack_days(files, 2, 101, keys=["ccf"])
    fs = 4.0
    x = spectral_lines.apply_notches(x, fs, notches)
    with h5py.File(cc / "stack.h5", "w") as h:
        h["ccf"], h["count"] = x, cnt
        h["sta1"], h["sta2"] = [b"XX.A", b"XX.A"], [b"XX.B", b"XX.C"]
        h["days"] = np.array([f.name for f in files], "S")
        for k in ("lon1", "lat1", "lon2", "lat2", "dist_km", "az_deg"):
            h[k] = [1.0, 2.0]
        h.attrs.update(fs=fs, wave=wave, notches_hz=json.dumps(notches))
    out = tmp_path / "daily"
    from swant import cli

    assert cli.main(["export-sac", "-c", str(tmp_path / "config.yaml"), "-o", str(out),
                     "--daily", "--stations", "XX.A", "XX.B"]) == 0  # fmt: skip
    assert "3 SAC files (about" in capsys.readouterr().out
    sacs = sorted(out.rglob("*.sac"))
    assert len(sacs) == 3 and {p.parent.name for p in sacs} == {"XX.A_XX.B"}
    traces = [SACTrace.read(str(p)) for p in sacs]
    assert [t.reftime for t in traces] == [
        UTCDateTime("2024-01-01"),
        UTCDateTime("2024-01-02"),
        UTCDateTime("2024-01-02T12:00"),
    ]
    assert [t.user0 for t in traces] == [2, 3, 7]
    for t in traces:
        assert t.b == -12.5 and t.e == 12.5 and t.delta == 0.25
        assert t.kevnm == "XX.A" and t.kstnm == "B" and t.dist == 1
        assert t.kcmpnm == ("TT" if wave == "love" else None)
    np.testing.assert_allclose(np.average([t.data for t in traces], axis=0, weights=[2, 3, 7]), x[0], atol=2e-7)
    with pytest.raises(FileExistsError, match="new folder"):
        export.run(cfg, out, daily=True)
    with pytest.raises(StepError, match="no correlations of XX.D"):
        export.run(cfg, tmp_path / "unknown", stations=["XX.A", "XX.D"])
    assert export.run(cfg, tmp_path / "stacked", stations=["XX.A", "XX.C"]) == 1
    with h5py.File(cc / "stack.h5", "r+") as h:
        del h["days"]
        h["days"] = np.array([], "S")
    with pytest.raises(StepError, match="no daily sub-stacks"):
        export.run(cfg, tmp_path / "external", daily=True)


@pytest.fixture(scope="module")
def correlations(tmp_path_factory):
    """Exact correlations of 9 stations (3 sub-stacks with a little noise) in place of swant cc, the steps before it
    recorded as finished."""
    tmp = tmp_path_factory.mktemp("chain")
    km = np.array([[0, 0], [6, 1], [2, 7], [9, 8], [4, 3.5], [11, 2], [7, 11], [1, 11], [10, 5]], float)
    names = ["S%d" % k for k in range(len(km))]
    coords = {s: dict(lon=117.0 + x / 85.0, lat=40.0 + y / 111.0) for s, (x, y) in zip(names, km)}
    iu, ju, dist, az = pairs_of(names, coords)
    subs = j0_correlations(dist)[None] + 0.01 * np.random.default_rng(2).standard_normal(
        (3, len(dist), 2 * int(MAXLAG * FS) + 1)
    )
    cc = tmp / "out" / "2_cc" / "data"
    (cc / "days").mkdir(parents=True)
    with h5py.File(str(cc / "stack.h5"), "w") as h:
        h["ccf"], h["count"], h["dist_km"], h["az_deg"] = subs.mean(0), np.full(len(dist), 30), dist, az
        h["sta1"], h["sta2"] = np.array([names[i] for i in iu], "S"), np.array([names[j] for j in ju], "S")
        for k, idx in (("1", iu), ("2", ju)):
            h["lon" + k] = np.array([coords[names[i]]["lon"] for i in idx])
            h["lat" + k] = np.array([coords[names[i]]["lat"] for i in idx])
        h.attrs.update(fs=FS, maxlag=MAXLAG, fmin=0.4, fmax=16.0, notches_hz="[]")
        h["days"] = np.array(["2026-01-0%d.h5" % (d + 1) for d in range(3)], "S")
    for d in range(3):
        with h5py.File(str(cc / "days" / ("2026-01-0%d.h5" % (d + 1))), "w") as h:
            h["pair"], h["ccf"], h["count"] = np.arange(len(dist)), subs[d][None], np.full((1, len(dist)), 10)
    clean_dir = tmp / "out" / "1_clean" / "data"
    clean_dir.mkdir(parents=True)
    with open(clean_dir / "stations_used.csv", "w") as fh:
        fh.write("name,network,station,longitude,latitude,elevation\n")
        for s in names:
            fh.write("%s,,%s,%.6f,%.6f,0\n" % (s, s, coords[s]["lon"], coords[s]["lat"]))
    shutil.copy(clean_dir / "stations_used.csv", tmp / "stations.csv")
    f = grid_freqs(0.5, 10.0)
    np.savetxt(str(tmp / "curve.txt"), np.c_[f, C_TRUE(f)])
    return tmp


def _finish(cfg, *folders):
    for folder in folders:
        with Step(cfg, folder, ["data", "correlations", {"1_clean": "clean"}.get(folder, folder[2:])]):
            pass


def test_the_array_layout_a_starting_model_edited_in_place_and_the_source_of_the_correlations_are_checked(tmp_path):
    start = tmp_path / "start.csv"
    start.write_text("0 1.0\n1 2.0\n")
    given = dict(inv=dict(start_model_file="start.csv"))
    cfg = _config(tmp_path, **given)
    _finish(cfg, "1_clean", "2_cc", "3_disp", "4_inv")
    need(cfg, "4_inv")
    line = _config(tmp_path, data=dict(array="line"), **given)
    with pytest.raises(StepError, match=r"^data.array changed since `swant disp` ran: run `swant disp` again"):
        need(line, "3_disp")
    need(line, "2_cc")  # the layout is not a setting of the correlations
    params = tmp_path / "out" / "3_disp" / "params.yaml"
    old = yaml.safe_load(params.read_text())
    del old["data"]["array"]  # results of a version without the setting: what it did is not known
    params.write_text(yaml.safe_dump(old))
    with pytest.raises(StepError, match=r"data.array \(not recorded then\) changed since `swant disp`"):
        need(cfg, "3_disp")
    _finish(cfg, "3_disp", "4_inv")
    start.write_text("0 1.1\n1 2.0\n")
    with pytest.raises(StepError, match=r"inv.start_model_file \(its contents\) changed since `swant inv`"):
        need(cfg, "4_inv")
    _finish(_config(tmp_path, correlations=dict(folder="sac")), "2_cc")  # read from files, beside an old 1_clean
    with pytest.raises(StepError, match="correlations.folder changed since `swant cc`"):
        need(_config(tmp_path), "2_cc")


def test_results_of_another_version_are_named_once_and_used(tmp_path, capsys):
    cfg = _config(tmp_path)
    _finish(cfg, "1_clean", "2_cc")
    assert "another version" not in capsys.readouterr().out
    params = tmp_path / "out" / "1_clean" / "params.yaml"
    params.write_text(params.read_text().replace("swant_version: " + __version__, "swant_version: 3.0.0"))
    _finish(cfg, "2_cc")
    log = (tmp_path / "out" / "2_cc" / "log.txt").read_text()
    assert log.count("results of another version") == 1 and "(1_clean by 3.0.0) are used by swant " in log
    assert need(cfg, "2_cc")
    (tmp_path / "out" / "2_cc" / "data" / "stack.h5").touch()
    with pytest.warns(UserWarning, match=r"1_clean by 3.0.0"), pytest.raises(OSError):  # (an empty stack.h5)
        api.read_correlations(cfg)


def test_another_vp_vs_makes_measurements_corrected_with_a_model_out_of_date(tmp_path):
    (tmp_path / "model.csv").write_text("lon,lat,depth_km,vs_kms\n")
    disp = dict(higher_mode_model="model.csv")
    cfg = _config(tmp_path, disp=disp)
    for folder, sec in (("1_clean", "clean"), ("2_cc", "cc"), ("3_disp", "disp")):
        with Step(cfg, folder, ["data", sec]):
            pass
    need(cfg, "3_disp")
    with pytest.raises(StepError, match=r"inv.vp_vs_ratio changed since `swant disp`"):
        need(_config(tmp_path, disp=disp, inv=dict(vp_vs_ratio=1.8)), "3_disp")


def _chain_config(tmp, **inv_settings):
    disp = dict(fmin_hz=1.0, fmax_hz=4.0, reference="file", reference_file="curve.txt", max_jackknife_rel=None)
    settings = dict(iterations=1, grid_km=2.0, depths_km=[0.0, 0.5, 1.0, 2.0])
    settings.update(inv_settings)
    data = dict(velocity_range_kms=[1.5, 3.5], station_file="stations.csv")
    return _config(tmp, data=data, disp=disp, inv=settings, checker=dict(noise=0.001))


def test_the_error_of_too_few_periods_names_the_frequencies_taken_and_their_pairs(tmp_path):
    """Seven frequencies with enough pairs between 1.8 and 2.8 Hz, of which the inversion takes 2 and 2.8 Hz."""
    pairs = {1.5: 2, 1.8: 6, 1.9: 6, 2.0: 7, 2.2: 8, 2.4: 8, 2.6: 8, 2.8: 7, 3.0: 4}
    data = tmp_path / "out" / "3_disp" / "data"
    data.mkdir(parents=True)
    with open(data / "dispersion.csv", "w") as fh:
        fh.write("sta1,sta2,lon1,lat1,lon2,lat2,dist_km,frequency_hz,period_s,c_kms,sigma_kms,u_kms,u_sigma_kms,snr\n")
        for f, n in pairs.items():
            for q in range(n):
                fh.write("A,B%d,117,40,117.%d,40,9,%.6f,%.6f,2,0.01,,,20\n" % (q, q + 1, f, 1 / f))
    cfg = _config(tmp_path, data=dict(array="line"), inv=dict(band_hz=[1.5, 3.0]))
    _finish(cfg, "1_clean", "2_cc", "3_disp")
    with pytest.raises(RuntimeError, match="only 2 periods .*have 5 pairs: too few for a 1-D model") as err:
        inv.run(cfg)
    text = str(err.value)
    assert "phase velocity: 7 of 9 measured frequencies have 5 pairs, 2 of them are taken" in text
    assert "considered: 1.5 Hz: 2, 2 Hz: 7, 2.8 Hz: 7, 3 Hz: 4." in text
    assert "inv.band_hz (now 1.5-3 Hz)" in text and "inv.data: both" in text
    assert "inv.min_pairs (now 5 pairs per period" in text


def test_correlations_to_a_model_and_a_checkerboard(correlations):
    tmp = correlations
    cfg = _chain_config(tmp)
    for folder, sec in (("1_clean", "clean"), ("2_cc", "cc")):
        with Step(cfg, folder, ["data", sec]):
            pass
    disp_run.run(cfg)
    inv.run(cfg)
    log = (tmp / "out" / "4_inv" / "log.txt").read_text()
    assert "shallowest depth constrained by the data" in log
    assert re.search(
        r"1-D inversion of the average curve, \d+ velocities at \d+ periods, for Vs at \d+ depth nodes", log
    )
    data = tmp / "out" / "4_inv" / "data"
    a = np.loadtxt(data / "vs_model.csv", delimiter=",", skiprows=1)
    assert np.unique(a[:, 2]).tolist() == [0.0, 0.5, 1.0, 2.0] and (a[:, 5] > 0).any()
    from swant.inversion import lcurve, resolution, start_test

    resolution.run(cfg, 40)
    res = np.genfromtxt(tmp / "out" / "5_resolution" / "data" / "resolution.csv", delimiter=",", names=True)
    assert set(res["depth_km"]) == {0.0, 0.5, 1.0} and 3 <= res.size <= 40  # every inverted depth
    layers = np.loadtxt(tmp / "out" / "5_resolution" / "data" / "depth_kernels.csv", delimiter=",", skiprows=1)
    assert layers.shape == (3, 4)  # the depth and the share of each layer
    assert figure_made(tmp / "out" / "5_resolution" / "figures" / "averaging_kernels.png")
    assert not (tmp / "out" / "5_resolution" / "figures" / "errors.png").exists()  # only with --errors

    lcurve.run(cfg, [0.1, 0.5, 2.0])
    lc = np.loadtxt(tmp / "out" / "5_lcurve" / "data" / "lcurve.csv", delimiter=",", skiprows=1)
    assert lc.shape == (3, 5) and lc[0, 2] > lc[-1, 2]  # smoother with a larger weight; the last column: angles
    assert figure_made(tmp / "out" / "5_lcurve" / "figures" / "lcurve.png")
    assert "travel times kept by every weight" in (tmp / "out" / "5_lcurve" / "log.txt").read_text()
    with pytest.raises(config.ConfigError, match="three different positive weights"):  # the corner divided by zero
        lcurve.run(cfg, [0.1, 0.5, 0.5])
    start_test.run(cfg, 5.0)
    table = np.genfromtxt(tmp / "out" / "5_starts" / "data" / "starts.csv", delimiter=",", names=True)
    assert table["depth_km"].tolist() == [0.0, 0.5, 1.0] and (table["nodes"] > 0).all()  # without the half-space
    assert np.allclose(table["start_faster_kms"] / table["start_own_kms"], 1.05, atol=1e-3)
    k = (a[:, 2] == 0.5) & (a[:, 5] > 0)  # the first model is that of swant inv
    assert abs(table["final_own_kms"][1] - a[k, 3].mean()) < 1e-3
    assert figure_made(tmp / "out" / "5_starts" / "figures" / "starts.png")
    with pytest.raises(config.ConfigError, match="above 0 and below 100"):
        start_test.run(cfg, 0.0)
    with pytest.raises(config.ConfigError, match="twice the grid spacing"):  # before the step: no folder made
        checker.run(cfg, 2.0)
    assert not (tmp / "out" / "5_checker_2km").exists()
    checker.run(cfg, 4.0, flip_depth=0.7)
    rec = np.loadtxt(tmp / "out" / "5_checker_4km_flip0.7km" / "data" / "recovery.csv", delimiter=",", skiprows=1)
    assert rec.shape == (3, 4) and (rec[:, 1] > 0).all()  # the inverted depths, all with data

    drawn = {p: p.stat().st_mtime_ns for p in (tmp / "out").glob("*/figures/*.png")}
    if gmt.available():
        redraw.run(cfg)  # from the files alone: the same figures, all of them new
        again = {p: p.stat().st_mtime_ns for p in (tmp / "out").glob("*/figures/*.png")}
        folders = {p.parts[-3] for p in again}
        assert {"3_disp", "4_inv", "5_resolution", "5_lcurve", "5_starts"} <= folders
        made = ("1_clean", "2_cc")  # without their steps: no figures before
        assert {p for p in again if p.parts[-3] not in made} == drawn.keys()
        assert all(again[p] > drawn[p] for p in drawn)
    with pytest.raises(StepError, match="no finished results of `swant maps`"):
        redraw.run(cfg, ["maps"])
    (tmp / "out" / "5_lcurve" / "data" / "lcurve.csv").unlink()  # as if made by a version without this file
    why = "lcurve.csv not found .*may not have written it.*run `swant lcurve`" if gmt.available() else "GMT is not"
    with pytest.raises(StepError, match=why):
        redraw.run(cfg, ["lcurve"])
    assert all(figure_made(tmp / "out" / "5_lcurve" / "figures" / name) for name in ("lcurve.png", "lcurve.pdf"))
    inv.run(cfg)
    with pytest.raises(StepError, match="`swant inv` ran after `swant lcurve`"):
        redraw.run(cfg, ["lcurve"])

    assert "5_joint" not in (tmp / "out" / "4_inv" / "log.txt").read_text()
    (tmp / "out" / "5_joint").mkdir()  # of a swant joint after the first inversion
    start = tmp / "start.csv"
    start.write_text((data / "start_model.csv").read_text())
    for settings in (dict(data="both"), dict(start_model_file=str(start))):
        cfg = _chain_config(tmp, **settings)
        inv.run(cfg)
        fit = inv.read_table(str(data / "start_fit.csv"), ("velocity",))
        assert set(fit["velocity"]) == ({"phase", "group"} if "data" in settings else {"phase"})
        if "start_model_file" in settings:
            assert np.isnan(fit["v_start_model_kms"]).all()
    assert os.path.exists(data / "vs_model.csv")
    with pytest.raises(config.ConfigError, match="not below"):  # vs_max from the starting model, below the vs_min given
        inv.run(_chain_config(tmp, vs_min_kms=6.0))
    cfg["data"]["wave"] = "love"
    with pytest.raises(StepError, match="data.wave changed"):
        inv.run(cfg)
    for folder, sec in (("1_clean", "clean"), ("2_cc", "cc"), ("3_disp", "disp")):
        with Step(cfg, folder, ["data", sec]):  # the same velocities taken for Love waves
            pass
    inv.run(cfg)
    assert " 1 0\n" in (data / "dsurftomo" / "surfdata.dat").read_text()
    note = "5_joint, 5_lcurve, 5_resolution, 5_starts are of an earlier inversion"
    assert note in (tmp / "out" / "4_inv" / "log.txt").read_text()
    assert "Vsh range of the model" in (tmp / "out" / "4_inv" / "log.txt").read_text()


def test_starting_models_and_how_far_the_final_ones_are_apart():
    from swant.inversion.start_test import by_depth, starting_models

    z, vs = np.array([0.0, 1.0, 3.0]), np.array([1.0, 2.0, 4.0])
    for wave, half_space in (("rayleigh", 3.6), ("love", 4.0)):  # Love waves need the faster half-space
        starts = starting_models(z, vs, 10, wave)
        assert np.allclose(starts, [vs, 1.1 * vs, [0.9, 1.8, half_space], [1, 2, 4]])
    final = np.array([[1.0, 2.0, 2.2], [1.0, 2.2, 2.4], [1.0, 1.8, 2.0], [1.0, 2.0, 2.2]])
    table = by_depth(np.array([0.0, 1.0, 1.0]), final, z, starts)
    assert table[:, :2].tolist() == [[0, 1], [1, 2]]
    assert np.allclose(table[1, 2:10], [2, 2.2, 1.8, 2, 2.1, 2.3, 1.9, 2.1])
    assert table[0, 11] == 0 and np.isclose(table[1, 11], 100 * np.sqrt(0.02) * (1 / 2.0 + 1 / 2.2) / 2)


@pytest.mark.parametrize("array", ["areal", "line"])
def test_correlations_to_velocity_maps(correlations, array):
    from swant import api, cli

    tmp = correlations
    cfg = _chain_config(tmp)
    cfg["data"]["array"] = array
    cfg["output_dir"] = str(tmp / "out")
    (tmp / "maps.yaml").write_text(yaml.safe_dump({k: v for k, v in cfg.items() if not k.startswith("_")}))
    for folder, sec in (("1_clean", "clean"), ("2_cc", "cc")):
        with Step(cfg, folder, ["data", sec]):
            pass
    disp_run.run(config.load(str(tmp / "maps.yaml")))
    assert cli.main(["maps", "-c", str(tmp / "maps.yaml"), "--weight", "0.4"]) == 0
    out = tmp / "out" / "5_maps"
    assert "smoothing weight 0.4" in (out / "log.txt").read_text()
    fit = inv.read_table(str(out / "data" / "fit.csv"), ("velocity",))
    assert set(fit["velocity"]) == {"phase", "group"} and (fit["travel_times"] >= 9).all()
    names = [["velocity"] if array == "line" else ["velocity", "resolution"], []][not gmt.available()]
    figures = {"%s_%s.png" % (kind, name) for kind in ("phase", "group") for name in names}
    assert {p.name for p in (out / "figures").glob("*.png")} == figures
    maps = api.read_maps(str(tmp / "maps.yaml"))
    v, across = maps.values["v_kms"], maps.values["resolution_km"]
    assert v.shape == (len(maps.lon), len(maps.lat), len(maps.period)) and np.isfinite(across).any(axis=(0, 1)).all()
    for k, period in enumerate(maps.period):  # a medium without lateral change
        assert abs(np.median(v[:, :, k]) / C_TRUE(1 / period) - 1) < 0.02
    with pytest.raises(ValueError, match="no love velocity"):
        api.read_maps(str(out / "data" / "maps.csv"), "love")


def test_swant_disp_without_any_phase_velocity_ends_with_a_warning(correlations, tmp_path, capsys):
    shutil.copytree(correlations / "out" / "2_cc", tmp_path / "out" / "2_cc")
    shutil.copy(correlations / "curve.txt", tmp_path)
    disp = dict(fmin_hz=1.0, fmax_hz=2.0, reference="file", reference_file="curve.txt", snr_min=1e6)
    cfg = _config(tmp_path, data=dict(velocity_range_kms=[1.5, 3.5]), disp=disp)
    _finish(cfg, "1_clean", "2_cc")
    disp_run.run(cfg)
    end = capsys.readouterr().out.split("run time (s)")[-1]
    assert "WARNING: NO PHASE VELOCITY WAS ACCEPTED on any of the 36 pairs" in end
    assert re.search(r"of 396 values .*: snr \d+ \(disp.snr_min\)", end)
    assert "figures/fj_reference.png" in end and "data/rejections.csv" in end
    data = tmp_path / "out" / "3_disp" / "data"
    assert (data / "measurements.h5").exists() and len((data / "dispersion.csv").read_text().splitlines()) == 1


@pytest.mark.parametrize(
    "array,line_width,areal_width,no_gmt",
    [("line", 4.0, None, False), ("line", 4.0, None, True), ("line", None, None, False), ("areal", 4.0, 4.0, False)],
)
def test_local_line_reference_files_and_figures(
    correlations, tmp_path, monkeypatch, array, line_width, areal_width, no_gmt
):
    shutil.copytree(correlations / "out" / "2_cc", tmp_path / "out" / "2_cc")
    disp = dict(
        fmin_hz=1.0, fmax_hz=2.0, fj_points=[[1.0, 2.5]], max_jackknife_rel=None,
        fj_window_wavelengths=line_width, fj_areal_window_wavelengths=areal_width,
    )  # fmt: skip
    cfg = _config(tmp_path, data=dict(array=array, velocity_range_kms=[1.5, 3.5]), disp=disp)
    _finish(cfg, "1_clean", "2_cc")
    built = []
    build = disp_run.reference.build

    def remember(*args, **kwargs):
        ref = build(*args, **kwargs)
        built.append(ref)
        return ref

    monkeypatch.setattr(disp_run.reference, "build", remember)
    if no_gmt:
        monkeypatch.setattr(gmt, "available", lambda: None)

        def missing(*args, **kwargs):
            raise ModuleNotFoundError("pygmt")

        monkeypatch.setattr(gmt, "draw", missing)
    disp_run.run(cfg)
    step = Step(cfg, "3_disp", [])
    ref, _ = disp_figures.read(step)
    local_line = array == "line" and line_width is not None
    assert ("position_km" in ref.get("local", {})) == local_line
    out = tmp_path / "out" / "3_disp"
    log = (out / "log.txt").read_text()
    fig = out / "figures" / "fj_reference_local.png"
    if local_line:
        local = ref["local"]
        for key, values in built[-1]["local"].items():
            np.testing.assert_array_equal(local[key], values)
        assert local["position_km"][0] == 0 and np.all(np.diff(local["position_km"]) > 0)
        assert local["image"].shape == (*local["c"].shape, len(ref["fj_c"]))
        assert local["picks"].shape == local["picked"].shape == local["span_km"].shape == local["c"].shape
        assert local["window_km"].shape == local["freqs"].shape
        with h5py.File(step.path("fj.h5"), "r") as h:
            assert h["local/image"].compression == "gzip" and h["local/image"].dtype == np.float32
        assert "CHECK figures/fj_reference.png and figures/fj_reference_local.png" in log
        assert "disp.fj_points constrain only the whole-array curve" in log
        assert (
            "starts from the whole-array seed at %.6g Hz, %.6g km/s" % (local["freqs"][0], local["array_c"][0]) in log
        )
        if gmt.available():
            assert fig.stat().st_size > 0 and fig.with_suffix(".pdf").stat().st_size > 0
            old = fig.stat().st_mtime_ns
            redraw.run(cfg, ["disp"])
            assert fig.stat().st_mtime_ns > old
        else:
            assert not fig.exists()
            assert "figures/fj_reference_local.png not drawn: GMT is not installed" in log
    else:
        assert not fig.exists()
        assert not fig.with_suffix(".pdf").exists()
        assert "figures/fj_reference_local.png" not in log
        if array == "areal":
            assert "diameter" in ref["local"]
            assert figure_made(out / "figures" / "fj_local_maps.png")
        else:
            assert "local" not in ref


def test_distances_along_an_inclined_ground(correlations, tmp_path):
    from scipy.io import netcdf_file

    cfg = _chain_config(correlations)
    cfg["output_dir"] = str(correlations / "out")
    lon, lat = 117.0 + np.arange(-6, 18) / 85.0, 40.0 + np.arange(-6, 18) / 111.0
    kx, ky = km_per_degree(lat.mean())
    with netcdf_file(tmp_path / "ground.nc", "w") as f:
        for name, v in (("lon", lon), ("lat", lat)):
            f.createDimension(name, len(v))
            f.createVariable(name, "d", (name,))[:] = v
        z = f.createVariable("z", "d", ("lat", "lon"))
        z[:] = 1000 * (0.2 * (lon - 117.0) * kx + 0.15 * (lat[:, None] - 40.0) * ky)
    table = []
    for ground in (None, str(tmp_path / "ground.nc")):
        cfg["data"]["topography"] = ground
        _finish(cfg, "1_clean", "2_cc")
        disp_run.run(cfg)
        table.append(inv.read_table(str(correlations / "out" / "3_disp" / "data" / "dispersion.csv"), ("sta1", "sta2")))
    level, inclined = table
    d = np.c_[(inclined["lon2"] - inclined["lon1"]) * kx, (inclined["lat2"] - inclined["lat1"]) * ky]
    stretch = np.sqrt(1 + (d @ [0.2, 0.15]) ** 2 / (d**2).sum(axis=1))
    np.testing.assert_allclose(
        inclined["stretch_c"], stretch, rtol=2e-3
    )  # the smoothed plane bends at the edge of the grid
    np.testing.assert_allclose(inclined["stretch_u"], stretch, rtol=4e-3)
    records = project.records(inclined)[0]
    on_map = {(r["sta1"], r["sta2"], *k): v for r in records for k, v in r["on_map"].items()}
    plain = {(r["sta1"], r["sta2"], *k): v for r in project.records(level)[0] for k, v in r["values"].items()}
    both = on_map.keys() & plain.keys()  # the same correlations: the same distance on the map over the time
    assert len(both) > 0.9 * len(plain)
    np.testing.assert_allclose([on_map[k] for k in both], [plain[k] for k in both], rtol=5e-3)
    cfg["data"]["topography"] = str(tmp_path / "small.nc")
    with netcdf_file(tmp_path / "small.nc", "w") as f:
        for name, v in (("lon", lon[:9]), ("lat", lat)):
            f.createDimension(name, len(v))
            f.createVariable(name, "d", (name,))[:] = v
        f.createVariable("z", "d", ("lat", "lon"))[:] = 0.0
    with pytest.raises(config.ConfigError, match="does not reach all stations"):
        disp_run.run(cfg)


def test_pairs_without_data_are_not_measured_nor_counted(correlations, tmp_path):
    """The progress counted the pairs without data (no_data at once) with those measured: 36 / 36 for 31 measured."""
    import shutil

    from swant import disp_pairs
    from swant import dispersion as D
    from swant.reference import group_velocity

    stack = tmp_path / "stack.h5"
    shutil.copy(correlations / "out" / "2_cc" / "data" / "stack.h5", stack)
    with h5py.File(str(stack), "r+") as h:
        h["count"][:5] = 0
        npair = h["count"].size
    days = sorted(str(p) for p in (correlations / "out" / "2_cc" / "data" / "days").iterdir())
    f = grid_freqs(1.0, 4.0)
    said = []
    p = disp_run.settings(_chain_config(correlations))
    m = disp_pairs.measure_all(
        str(stack), days, f, C_TRUE(f), group_velocity(f, C_TRUE(f)), p, [3.5, 1.5], 2, said.append
    )
    assert said[-1] == "  pairs measured: %d / %d" % (npair - 5, npair - 5)
    assert (m["reason"][:5] == D.REASONS["no_data"]).all() and (m["reason_u"][:5] == D.REASONS["no_data"]).all()
    assert np.isfinite(m["c"][5:]).any()


def test_clean_remaining_time_excludes_reused_station_days(tmp_path, monkeypatch):
    from swant import records, waveforms
    from swant.plotting import clean_figures
    from tests.test_inputs import _row

    (tmp_path / "stations.csv").write_text(
        "network,station,longitude,latitude\nXX,A,100,30\nXX,B,100.1,30\nXX,C,100,30.1\n"
    )
    rows = [_row("XX", s, fs=1.0, start=T0, end=T0 + 2 * records.DAY) for s in ("A", "B", "C")]
    monkeypatch.setattr(records, "build_index", lambda *args, **kwargs: (rows, []))
    monkeypatch.setattr(records, "indexed_files", lambda path: {})
    monkeypatch.setattr(clean_figures, "make", lambda *args: None)
    monkeypatch.setattr(
        waveforms, "read_day", lambda *args: (np.zeros(int(records.DAY), np.float32), np.ones(int(records.DAY), bool))
    )
    monkeypatch.setattr(waveforms, "read_raw", lambda *args: np.zeros(int(records.DAY), np.float32))
    cfg = _config(
        tmp_path,
        cores=1,
        data=dict(raw_dir="raw", station_file="stations.csv", velocity_range_kms=[1, 3]),
        clean=dict(fs_hz=1),
        cc=dict(fmin_hz=0.1, fmax_hz=0.4),
    )
    clean.run(cfg)
    reusable = clean._reusable
    monkeypatch.setattr(
        clean, "_reusable", lambda path, *args: not path.endswith("2024-01-02.h5") and reusable(path, *args)
    )
    counts = []
    remaining = clean.resources.remaining_time

    def estimate(elapsed, done, total):
        counts.append((done, total))
        return remaining(elapsed, done, total)

    monkeypatch.setattr(clean.resources, "remaining_time", estimate)
    clean.run(cfg)
    assert counts[-1] == (3, 3)
    log = (tmp_path / "out" / "1_clean" / "log.txt").read_text().split("=" * 116)[-1]
    assert "station-days read: 3 / 3" in log and "estimated remaining 0.0 s, 3 reused" in log
    monkeypatch.setattr(clean, "_reusable", reusable)
    clean.run(cfg)
    assert counts[-1] == (0, 0)


@pytest.mark.parametrize("setting", [4, 5.5, "5", True, 5.0])
def test_min_pairs_must_be_an_integer_at_least_five(tmp_path, setting):
    cfg = _config(tmp_path, inv=dict(min_pairs=setting))
    with pytest.raises(config.ConfigError, match="inv.min_pairs"):
        config.check_inv(cfg)


def test_min_pairs_setting_changes_only_the_period_selection(tmp_path):
    path = tmp_path / "dispersion.csv"
    with path.open("w") as fh:
        fh.write("sta1,sta2,lon1,lat1,lon2,lat2,frequency_hz,period_s,c_kms\n")
        for f, n in [(1, 40), (2, 8), (4, 8)]:
            for q in range(n):
                fh.write("A,B%d,0,0,%d,0,%g,%g,2\n" % (q, q + 1, f, 1 / f))
    cfg = _config(tmp_path)
    with Step(cfg, "4_inv", ["inv"]) as step:
        tab, least = inv.measurements(step, cfg["inv"], path)
        assert least == 10 == inv.min_pairs(40)
        legacy = dict(cfg["inv"])
        legacy.pop("min_pairs")
        _, legacy_least = inv.measurements(step, legacy, path)
        assert legacy_least == least
        np.testing.assert_array_equal(inv.inversion_curve(tab, "phase", least)[:, 0], [1])
        new_tab, least = inv.measurements(step, dict(cfg["inv"], min_pairs=5), path)
        assert least == 5
        np.testing.assert_array_equal(tab, new_tab)
        np.testing.assert_array_equal(inv.inversion_curve(tab, "phase", least)[:, 0], [0.25, 0.5, 1])
