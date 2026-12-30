"""Existing station-pair dispersion and its inversion periods."""

import csv
from pathlib import Path

import numpy as np
import pytest

from swant import config
from swant import read_dispersion as R
from swant.inversion import project as P
from swant.inversion.run import inversion_curve, read_table
from swant.step import StepError, need


def configuration(tmp_path, text, **dispersion):
    sta = tmp_path / "stations.csv"
    sta.write_text("station,lon,lat\nA,0,0\nB,0,1\nC,1,0\n")
    path = tmp_path / "input.csv"
    path.write_text(text)
    return config.from_dict(
        dict(
            output_dir=str(tmp_path / "out"),
            data=dict(station_file=str(sta), velocity_range_kms=[1, 5]),
            dispersion=dict(file=str(path), **dispersion),
            cores=1,
        )
    )


HEADER = "sta1,sta2,period_s,c_kms\n"


@pytest.mark.parametrize(
    "data, error",
    [
        ("A,B,5,3000\n", "line 2.*km/s"),
        ("A,D,5,3\n", "line 2.*station D"),
        ("A,B,5,3\nB,A,5,3.2\n", "line 3.*duplicate"),
        ("A,B,0,3\n", "line 2.*positive"),
    ],
)
def test_bad_rows(tmp_path, data, error):
    cfg = configuration(tmp_path, HEADER + data)
    with pytest.raises(ValueError, match=error):
        R.read(cfg)


def test_missing_columns(tmp_path):
    cfg = configuration(tmp_path, "sta1,sta2,period_s\nA,B,3\n")
    with pytest.raises(ValueError, match="need sta1"):
        R.read(cfg)


@pytest.mark.parametrize(
    "periods",
    [
        [5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 25, 28, 30, 35, 40],
        [6, 8, 10, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 50, 60, 70, 80, 100],
    ],
)
def test_all_integer_periods(tmp_path, periods):
    cfg = configuration(tmp_path, HEADER + "".join("A,B,%s,3\n" % t for t in periods))
    imported, _ = R.read(cfg)
    out = tmp_path / "out.csv"
    R.write(out, imported)
    tab = read_table(out)
    np.testing.assert_array_equal(inversion_curve(tab, "phase", 1)[:, 0], periods)
    assert P.records(tab)[1]["phase"] == periods


@pytest.mark.parametrize("periods", [[6], [6, 6.1, 6.2]])
def test_periods_between_native_grid_points(tmp_path, periods):
    cfg = configuration(tmp_path, HEADER + "".join("A,B,%s,3\n" % t for t in periods))
    imported, _ = R.read(cfg)
    out = tmp_path / "out.csv"
    R.write(out, imported)
    tab = read_table(out)
    np.testing.assert_array_equal(inversion_curve(tab, "phase", 1)[:, 0], periods)
    assert P.records(tab)[1]["phase"] == periods


def test_native_roundtrip(tmp_path):
    cfg = configuration(tmp_path, ",".join(R.COLUMNS) + "\n")
    path = Path(cfg["dispersion"]["file"])
    with path.open("a") as fh:
        writer = csv.writer(fh)
        for f in (1, 1.1, 1.2, 1.3, 1.4, 1.5, 2):
            writer.writerow(["XX.A", "XX.B", 0, 0, 0, 1, 110.5744, f, "%.6f" % (1 / f), 2, "", "", "", ""])
    imported, coords = R.read(cfg)
    assert set(coords) == {"XX.A", "XX.B", "C"}
    out = tmp_path / "out.csv"
    R.write(out, imported)
    before, after = read_table(path), read_table(out)
    assert before.dtype.names == after.dtype.names
    np.testing.assert_array_equal(inversion_curve(before, "phase", 1), inversion_curve(after, "phase", 1))


def test_native_high_frequencies_are_recognized_from_frequency_column(tmp_path):
    cfg = configuration(tmp_path, ",".join(R.COLUMNS) + "\n")
    with Path(cfg["dispersion"]["file"]).open("a") as fh:
        writer = csv.writer(fh)
        for f in (200, 220, 240, 300):
            writer.writerow(["A", "B", 0, 0, 0, 1, 110.5744, f, "%.6f" % (1 / f), 2, "", "", "", ""])
    imported, _ = R.read(cfg)
    assert all(not r["external_c"] for r in imported.values())


def test_import_step_tracks_input_file_and_group_only(tmp_path, monkeypatch):
    from swant.disp_run import run
    from swant.plotting import disp_figures

    cfg = configuration(tmp_path, "sta1,sta2,frequency_hz,u_kms\nA,B,0.2,3\n")
    monkeypatch.setattr(disp_figures, "make", lambda *_: None)
    run(cfg)
    result = need(cfg, "3_disp", "dispersion.csv")
    tab = read_table(result)
    assert P.records(tab, "group")[1] == {"group": [5]}
    assert np.isnan(tab["c_kms"]).all()
    Path(cfg["dispersion"]["file"]).write_text("sta1,sta2,frequency_hz,u_kms\nA,B,0.2,3.1\n")
    with pytest.raises(StepError, match="dispersion.file.*contents"):
        need(cfg, "3_disp", "dispersion.csv")


def test_merges_at_exact_period_only(tmp_path):
    a = configuration(tmp_path, HEADER + "A,B,5,3\nA,B,10,3.2\n")
    x, _ = R.read(a)
    Path(a["dispersion"]["file"]).write_text(HEADER + "B,A,5,3.2\nA,B,6,3.5\n")
    y, _ = R.read(a)
    messages = []
    joined = R.merge(x, y, messages.append)
    assert joined["A", "B", 5]["c_kms"] == 3.1
    assert joined["A", "B", 6]["c_kms"] == 3.5
    assert joined["A", "B", 10]["c_kms"] == 3.2
    assert "1 pairs" in messages[0]


def test_excluded_pair_is_unordered_and_checked(tmp_path):
    cfg = configuration(tmp_path, HEADER + "A,B,5,3\nA,C,5,3\n")
    cfg["disp"]["exclude_pairs"] = [["B", "A"]]
    rows, _ = R.read(cfg)
    assert set(rows) == {("A", "C", 5)}
    cfg["disp"]["exclude_pairs"] = [["A", "D"]]
    with pytest.raises(ValueError, match="disp.exclude_pairs: there is no station D"):
        R.read(cfg)


def test_pair_selection_preserves_stack_rows_and_cache(tmp_path):
    import h5py

    from swant.disp_run import FJ_FORMAT, _reusable_fj, selected_stack

    stack, filtered, fj = [str(tmp_path / name) for name in ("stack.h5", "selected.h5", "fj.h5")]
    with h5py.File(stack, "w") as h:
        h["ccf"] = np.arange(12).reshape(3, 4)
        h["count"] = [4, 5, 6]
        h.attrs["fs"] = 2.0
    selected_stack(stack, filtered, np.array([4, 0, 6]))
    with h5py.File(filtered, "r") as h:
        np.testing.assert_array_equal(h["ccf"][:], np.arange(12).reshape(3, 4))
        np.testing.assert_array_equal(h["count"][:], [4, 0, 6])
        assert h.attrs["fs"] == 2.0
    with h5py.File(stack, "r") as h:
        np.testing.assert_array_equal(h["count"][:], [4, 5, 6])
    st = Path(stack).stat()
    f, c = np.array([1.0, 2.0]), np.array([2.0, 3.0])
    with h5py.File(fj, "w") as h:
        h.attrs.update(
            fj_format=FJ_FORMAT,
            stack_size=st.st_size,
            stack_mtime=st.st_mtime_ns,
            fj_max_distance_km=-1.0,
            exclude_pairs='[["A", "B"]]',
        )
        h["freqs"], h["c"], h["image"] = f, c, np.ones((2, 2))
    assert _reusable_fj(fj, stack, f, c, None) is None
    assert _reusable_fj(fj, stack, f, c, None, exclude_pairs={("A", "B")}) is not None


def test_native_geometry_roundtrip_after_clean_rounding(tmp_path):
    from swant import geo

    cfg = configuration(tmp_path, ",".join(R.COLUMNS) + "\n")
    Path(cfg["data"]["station_file"]).write_text("station,lon,lat\nA,0.12345651,0\nB,1.23456789,1\n")
    lon1, lon2 = (float("%.7f" % x) for x in (0.12345651, 1.23456789))
    dist = geo.geodesic_km(lon1, 0, lon2, 1)[0]
    path = Path(cfg["dispersion"]["file"])
    with path.open("a") as fh:
        csv.writer(fh).writerow(["A", "B", "%.6f" % lon1, 0, "%.6f" % lon2, 1, "%.4f" % dist, 1, 1, 3, "", "", "", ""])
    imported, _ = R.read(cfg)
    out = tmp_path / "out.csv"
    R.write(out, imported)
    before, after = read_table(path), read_table(out)
    for col in R.COLUMNS[2:9]:
        np.testing.assert_array_equal(before[col], after[col])


def test_dsurftomo_love_phase_and_group(tmp_path):
    cfg = configuration(tmp_path, HEADER)
    cfg["data"]["wave"] = "love"
    data = tmp_path / "surfdata.dat"
    cfg["dispersion"]["file"] = str(data)
    (tmp_path / "DSurfTomo.in").write_text(
        "c\nc\nc\nsurfdata.dat\n4 4 2\n1 0\n1 1\n3\n0.15 0.03\n3\n1 5\n1\n0.1\n0\n0\n2\n6 8\n1\n6\n0\n0\n3\n"
    )
    data.write_text("# 0 0 1 1 0\n1 0 3.1\n# 0 0 1 1 1\n1 0 2.9\n")
    imported, _ = R.read(cfg)
    row = imported["A", "B", 6]
    assert row["c_kms"] == 3.1
    assert row["u_kms"] == 2.9
    data.write_text("# 0 0 1 1 0\n30 30 3.1\n")
    with pytest.raises(ValueError, match="line 2: no station matches"):
        R.read(cfg)


def test_average_curve_coverage_bias():
    from swant.inversion import start_model

    # At 1 s only the two slow paths; at 2 s, two slow and three fast paths.
    period = np.array([1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3])
    velocity = np.array([2, 2, 2, 2, 4, 4, 4, 3, 3, 5, 5, 5], float)
    pairs = np.array([["A", "B%d" % q] for q in [0, 1, 0, 1, 2, 3, 4, 0, 1, 2, 3, 4]])
    avg = start_model.average_curve(period, velocity, 1)
    assert start_model.coverage_bias(period, velocity, pairs, avg) == (1, 2, -50, 2)
    assert start_model.coverage_bias(period, velocity, pairs, avg[1:]) == (2, 3, 0, 5)
    assert start_model.coverage_bias(period, velocity, pairs, avg[:1]) is None
