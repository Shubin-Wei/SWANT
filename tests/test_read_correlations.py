"""Correlations computed elsewhere (correlations.folder): SAC files of the theory of isotropic noise, their conventions,
lag branches and station pairs, and the steps from the files to dispersion."""

import csv
import os

import h5py
import numpy as np
import pytest
import yaml
from obspy.io.sac import SACTrace
from scipy.special import j0, jvp

from swant import cli, config, disp_run, init, read_correlations
from swant.geo import geodesic_km
from swant.records import DataError
from swant.step import StepError, need, other_files

FS, LAG = 10.0, 400  # samples
FREQS = np.fft.rfftfreq(4000, 1 / FS)
K = 2 * np.pi * FREQS / (1.5 + 0.5 / (0.5 + FREQS))  # phase velocity 2.5 to 1.5 km/s
SPECTRUM = np.exp(-(np.log((FREQS + 1e-9) / 0.9) ** 2) / 0.5)  # 0.4-2.5 Hz


def sample(r, convention="C", wave="rayleigh"):
    """The correlation of isotropic noise at r km, two-sided, as the convention has it."""
    X = SPECTRUM * (j0(K * r) if wave == "rayleigh" else 2 * jvp(1, K * r))  # TT: J0 - J2
    if convention.endswith("dC/dt"):
        X = X * 2j * np.pi * FREQS
    y = np.fft.irfft(X, 4000)
    y = np.r_[y[-LAG:], y[: LAG + 1]] * 1000
    return -y if convention.startswith("minus") else y


@pytest.fixture(scope="module")
def table():
    rng = np.random.default_rng(3)
    lon, lat = 10 + rng.uniform(0, 0.12, 16), 20 + rng.uniform(0, 0.12, 16)
    return {"S%02d" % i: dict(lon=float(a), lat=float(b)) for i, (a, b) in enumerate(zip(lon, lat))}


def write(folder, table, convention="C", side="two", wave="rayleigh", swap=False, **header):
    """One file per pair, the way NoisePy writes them: positions and b, no names."""
    os.makedirs(folder)
    names = sorted(table)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            p, q = (table[b], table[a]) if swap else (table[a], table[b])
            r = geodesic_km(p["lon"], p["lat"], q["lon"], q["lat"])[0]
            y = sample(r, convention, wave)[LAG if side == "one" else 0 :]
            head = dict(
                b=0.0 if side == "one" else -LAG / FS, evlo=p["lon"], evla=p["lat"], stlo=q["lon"], stla=q["lat"]
            )
            SACTrace(delta=1 / FS, data=y.astype(np.float32), **(head | header)).write("%s/%s_%s.SAC" % (folder, a, b))
    return str(folder)


@pytest.fixture(scope="module")
def files(tmp_path_factory, table):
    return write(tmp_path_factory.mktemp("files") / "zz", table)


def settings(tmp_path, table, folder, name="run", **sections):
    """A configuration of the files -> (its path, the output folder)."""
    stations = tmp_path / "stations.csv"
    rows = ["%s,%.8f,%.8f" % (k, v["lon"], v["lat"]) for k, v in table.items()]
    stations.write_text("station,longitude,latitude\n" + "\n".join(rows) + "\n")
    cfg = dict(
        output_dir=str(tmp_path / name),
        cores=2,
        data=dict(station_file=str(stations), velocity_range_kms=[1.0, 3.5]),
        correlations=dict(folder=folder, convention="C"),
        cc=dict(fmin_hz=0.4, fmax_hz=2.5),
        plots=dict(dpi=50, relief=None),
    )
    for key, values in sections.items():
        cfg[key] = cfg.get(key, {}) | values
    path = tmp_path / (name + ".yaml")
    path.write_text(yaml.safe_dump(cfg))
    return str(path), tmp_path / name


def read(out, step="2_cc", file="stack.h5"):
    with h5py.File(out / step / "data" / file) as h:
        return {k: h[k][:] for k in h if isinstance(h[k], h5py.Dataset)} | dict(h.attrs)


def log(out, step="2_cc"):
    return (out / step / "log.txt").read_text()


# -------------------------------------------------------------------------------------------------- the conventions
@pytest.mark.parametrize("side", ("two", "one"))
@pytest.mark.parametrize("convention", list(config.CONVENTIONS))
def test_every_convention_becomes_the_correlation(convention, side):
    y = sample(6.0, convention)[LAG if side == "one" else 0 :]
    x, expected = read_correlations.to_correlation(y, FS, convention, side == "one"), sample(6.0)
    assert np.abs(x - expected).max() < 0.01 * np.abs(expected).max()


@pytest.mark.parametrize("wave", ("rayleigh", "love"))
@pytest.mark.parametrize("side", ("two", "one"))
def test_the_data_show_which_convention_they_follow(table, wave, side):
    names = sorted(table)
    at = np.array([(table[n]["lon"], table[n]["lat"]) for n in names])
    i, j = np.triu_indices(len(names), 1)
    dist = geodesic_km(*at[i].T, *at[j].T)[0]
    attrs = dict(fs=FS, fmin=0.4, fmax=2.5, maxlag=LAG / FS, one_sided=side == "one")
    for true in config.CONVENTIONS:
        y = np.array([sample(r, true, wave)[LAG if side == "one" else 0 :] for r in dist])
        for stated in config.CONVENTIONS:
            turn = read_correlations.as_filed(stated)
            filed = np.array([read_correlations.to_correlation(v, FS, turn, side == "one") for v in y])
            m = read_correlations.data_convention(filed, dist, attrs, stated, [1.0, 3.5], wave == "love")
            assert m["shown"] == true
            # two-sided, an even correlation taken for an odd derivative or the reverse
            assert m["cancel"] == (side == "two" and ("d" in true) != ("d" in stated))


@pytest.mark.parametrize("stronger", (0.0, 5.0, np.inf))
def test_a_stronger_wave_on_one_side_does_not_turn_the_convention(table, stronger):
    """Noise from one side: the average and the difference of the branches both hold waves, one of them with the wrong
    sign when the negative lags are the stronger ones."""
    names = sorted(table)
    at = np.array([(table[n]["lon"], table[n]["lat"]) for n in names])
    i, j = np.triu_indices(len(names), 1)
    dist = geodesic_km(*at[i].T, *at[j].T)[0]
    attrs = dict(fs=FS, fmin=0.4, fmax=2.5, maxlag=LAG / FS, one_sided=False)
    lag = np.arange(-LAG, LAG + 1)
    side = np.where(lag < 0, min(stronger, 1.0), min(1 / stronger if stronger else np.inf, 1.0))
    for true in ("C", "dC/dt", "minus_dC/dt"):
        y = np.array([sample(r, true) for r in dist]) * side
        for stated in ("C", "dC/dt"):
            turn = read_correlations.as_filed(stated)
            filed = np.array([read_correlations.to_correlation(v, FS, turn, False) for v in y])
            m = read_correlations.data_convention(filed, dist, attrs, stated, [1.0, 3.5], False)
            assert m["shown"] == true and m["cancel"] == (("d" in true) != ("d" in stated))


def test_noise_without_waves_decides_nothing(table):
    rng = np.random.default_rng(0)
    y, dist = rng.normal(size=(300, 2 * LAG + 1)), rng.uniform(1, 15, 300)
    m = read_correlations.data_convention(
        y, dist, dict(fs=FS, fmin=0.4, fmax=2.5, maxlag=40.0, one_sided=False), "C", [1.0, 3.5], False
    )
    assert m["shown"] == ""


def test_strong_noise_at_low_frequencies_does_not_hide_a_wrong_derivative(table):
    """Files that hold C, stated to hold -dC/dt, with noise far below the waves: integrated, the noise covers them."""
    names = sorted(table)
    at = np.array([(table[n]["lon"], table[n]["lat"]) for n in names])
    i, j = np.triu_indices(len(names), 1)
    dist = geodesic_km(*at[i].T, *at[j].T)[0]
    t = np.arange(-LAG, LAG + 1) / FS
    phase = np.random.default_rng(0).uniform(0, 2 * np.pi, (len(dist), 1))
    y = np.array([sample(r) for r in dist])
    y = y + 3 * np.abs(y).max(axis=1, keepdims=True) * np.cos(2 * np.pi * 0.03 * t + phase)
    attrs = dict(fs=FS, fmin=0.4, fmax=2.5, maxlag=LAG / FS, one_sided=False)
    m = read_correlations.data_convention(y, dist, attrs, "minus_dC/dt", [1.0, 3.5], False)
    assert m["shown"] == "C"


# ------------------------------------------------------------------------------------------------------- the files
def test_a_wrong_statement_is_reported_by_cc_and_disp(tmp_path, table, files):
    path, out = settings(tmp_path, table, files, correlations=dict(convention="minus_C"))
    assert cli.main(["cc", "-c", path]) == 0
    assert "WARNING: correlations.convention is minus_C but the data look like C" in log(out)
    assert len((out / "2_cc/data/phase_convention.csv").read_text().splitlines()) > 5
    assert cli.main(["disp", "-c", path]) == 0
    assert "WARNING: correlations.convention is minus_C but the data look like C" in log(out, "3_disp")


def test_the_order_of_the_stations_does_not_change_what_the_data_show(tmp_path, table):
    folder = write(tmp_path / "dcdt", table, "dC/dt", swap=True)
    path, out = settings(tmp_path, table, folder)
    assert cli.main(["cc", "-c", path]) == 0
    assert "WARNING: correlations.convention is C but the data look like dC/dt" in log(out)


def test_files_give_the_velocities_of_the_theory(tmp_path, table, files):
    path, out = settings(tmp_path, table, files)
    assert cli.main(["cc", "-c", path]) == 0 and cli.main(["disp", "-c", path]) == 0
    assert "the data agree with correlations.convention: C" in log(out)
    assert "no sub-stacks" in log(out) and "no jackknife criterion" in log(out, "3_disp")
    assert not (out / "1_clean").exists()
    s, m = read(out), read(out, "3_disp", "measurements.h5")
    assert s["count"].tolist() == [1] * 120 and s["sta1"][0] == b"S00"
    np.testing.assert_allclose(s["ccf"][0], sample(s["dist_km"][0]), atol=0.01 * np.abs(s["ccf"][0]).max())
    ok = m["reason"] == 0
    true = np.interp(m["freqs"], FREQS[1:], 2 * np.pi * FREQS[1:] / K[1:])
    assert ok.sum() > 300
    assert np.median(np.abs((m["c"] / true)[ok] - 1)) < 0.005


def test_the_other_end_first_turns_the_lags(tmp_path, table, files):
    """A one-sided pulse at +5 s from evla to stla, for a pair whose stations are in and out of the order of the names."""
    a, b = table["S00"], table["S01"]
    y = np.zeros(2 * LAG + 1, np.float32)
    y[LAG + 50] = 1
    for first, second, way, lag in (
        (a, b, "evla_to_stla", 50),
        (b, a, "evla_to_stla", -50),
        (a, b, "stla_to_evla", -50),
    ):
        folder = tmp_path / ("%d%s" % (first is a, way))
        os.makedirs(folder)
        SACTrace(delta=0.1, b=-40.0, evlo=first["lon"], evla=first["lat"], stlo=second["lon"], stla=second["lat"], data=y
                 ).write(str(folder / "x.sac"))  # fmt: skip
        cfg = config.load(settings(tmp_path, table, str(folder), correlations=dict(positive_lag=way))[0])
        found = read_correlations.load(cfg, str(folder), sorted(table), table, print)[2]
        assert np.argmax(found[0, 1][0]) == LAG + lag


def one(folder, y=None, **header):
    os.makedirs(folder, exist_ok=True)
    y = np.ones(2 * LAG + 1) if y is None else y
    path = str(folder / ("%d.sac" % len(os.listdir(folder))))
    SACTrace(**(dict(delta=0.1, b=-40.0, data=np.asarray(y, np.float32)) | header)).write(path)


def test_files_that_cannot_be_used_are_refused(tmp_path, table):
    a, b = table["S00"], table["S01"]
    at = dict(evlo=a["lon"], evla=a["lat"], stlo=b["lon"], stla=b["lat"])
    cases = {
        "not set": [dict(evlo=a["lon"], evla=a["lat"])],
        "one rate is needed": [at, at | dict(delta=0.2, b=-80.0)],
        "no sample at lag 0": [at | dict(b=5.0)],
        "one-sided and two-sided": [at, at | dict(b=0.0)],
        "two different correlations": [at, at | dict(y=np.arange(2 * LAG + 1.0))],
        "between two stations": [at | dict(stlo=b["lon"] + 1)],
    }
    for i, (message, headers) in enumerate(cases.items()):
        folder = tmp_path / str(i)
        for h in headers:
            one(folder, **h)
        path, _ = settings(tmp_path, table, str(folder))
        with pytest.raises(DataError, match=message):
            read_correlations.load(config.load(path), str(folder), sorted(table), table, print)


def test_lag_origin_in_external_sac(tmp_path, table):
    a, b = table["S00"], table["S01"]
    at = dict(evlo=a["lon"], evla=a["lat"], stlo=b["lon"], stla=b["lat"])
    y = np.arange(2 * LAG + 1, dtype=np.float32)
    # ANCC-CIEI: unused origin outside the trace, no reference-time type,
    # but b and e symmetric with lag zero at the centre.
    folder = tmp_path / "symmetric"
    folder.mkdir()
    sac = SACTrace(data=y, delta=1 / FS, b=-LAG / FS, o=9.76871e10, **at)
    sac.iztype = None
    sac.write(str(folder / "0.sac"))
    cfg = config.load(settings(tmp_path, table, str(folder))[0])
    said = []
    found = read_correlations.load(cfg, str(folder), sorted(table), table, said.append)[2]
    np.testing.assert_array_equal(found[0, 1][0], y)
    assert "o outside the trace" in " ".join(said)
    # Honor an actual origin offset within the trace and reject an unusable origin
    # when the trace's own lag limits do not establish the centre.
    shifted = tmp_path / "shifted"
    one(shifted, y, **at, b=-35.0, o=5.0)
    found = read_correlations.load(cfg, str(shifted), sorted(table), table, print)[2]
    np.testing.assert_array_equal(found[0, 1][0], y)
    bad = tmp_path / "bad"
    bad.mkdir()
    sac.b = -35.0
    sac.write(str(bad / "0.sac"))
    with pytest.raises(DataError, match="no sample at lag 0"):
        read_correlations.load(cfg, str(bad), sorted(table), table, print)


def test_positions_across_the_date_line_and_beside_an_excluded_station():
    """The table counts longitudes beyond 180 there, the files do not.  A file of an excluded station is that station's,
    not of the one nearest to it."""
    coords = {"A": dict(lon=179.8, lat=10.0), "B": dict(lon=180.1, lat=10.0), "C": dict(lon=179.9, lat=10.1)}
    for lon in (-179.9, 180.1):
        assert read_correlations.match([dict(place=(179.8, 10.0, lon, 10.0))], sorted(coords), coords).tolist() == [
            [0, 1]
        ]


def test_the_files_of_an_excluded_station_are_left_out(tmp_path):
    table = {"A": dict(lon=0.0, lat=10.0), "B": dict(lon=0.01, lat=10.0), "C": dict(lon=0.5, lat=10.0)}
    folder = write(tmp_path / "zz", table)
    cfg = config.load(settings(tmp_path, table, folder)[0])
    found = read_correlations.load(cfg, folder, sorted(table), table, print, {"B"})[2]
    assert list(found) == [(0, 2)]


def test_a_repeated_pair_is_used_once_and_a_wrong_distance_is_reported(tmp_path, table):
    a, b, said = table["S00"], table["S01"], []
    for first, second in ((a, b), (b, a)):  # the same (even) correlation from either end
        one(
            tmp_path / "x",
            evlo=first["lon"],
            evla=first["lat"],
            stlo=second["lon"],
            stla=second["lat"],
            dist=99.0,
            lcalda=False,
        )
    (tmp_path / "x/readme.txt").write_text("not SAC")
    path, _ = settings(tmp_path, table, str(tmp_path / "x"))
    found = read_correlations.load(config.load(path), str(tmp_path / "x"), sorted(table), table, said.append)[2]
    assert list(found) == [(0, 1)]
    assert "2 SAC files" in said[0] and "1 files that are not SAC" in said[0]
    assert "1 files repeat a pair" in " ".join(said) and "off the station table" in " ".join(said)


# ---------------------------------------------------------------------------------------- Love waves, configuration
def test_love_waves_without_rr_need_a_reference_given(tmp_path, table):
    folder = write(tmp_path / "tt", table, wave="love")
    love = dict(data=dict(wave="love"))
    path, out = settings(tmp_path, table, folder, **love)
    assert cli.main(["cc", "-c", path]) == 0
    assert "no RR correlations" in log(out) and "ccf_rr" not in read(out)
    with pytest.raises(config.ConfigError, match="no radial-radial"):
        config.check_disp(config.load(path))
    curve = tmp_path / "curve.txt"
    curve.write_text("".join("%g %g\n" % (f, 2 * np.pi * f / np.interp(f, FREQS, K)) for f in np.arange(0.3, 3, 0.1)))
    path, _ = settings(tmp_path, table, folder, **love, disp=dict(reference="file", reference_file=str(curve)))
    assert cli.main(["disp", "-c", path]) == 0
    m = read(out, "3_disp", "measurements.h5")
    ok, true = m["reason"] == 0, np.interp(m["freqs"], FREQS[1:], 2 * np.pi * FREQS[1:] / K[1:])
    assert ok.sum() > 300
    assert np.median(np.abs((m["c"] / true)[ok] - 1)) < 0.005


def test_one_sided_files_do_not_show_where_the_noise_comes_from(tmp_path, table, capsys):
    path, out = settings(tmp_path, table, write(tmp_path / "one", table, side="one"), "one")
    assert cli.main(["cc", "-c", path]) == 0
    cfg = config.load(path)
    cfg["disp"]["direction_correction"] = True
    with pytest.raises(config.ConfigError, match="needs two-sided correlations"):
        disp_run.run(cfg)
    assert not (out / "3_disp").exists()


def test_one_sided_files_say_nothing_of_the_difference_between_the_lag_sides(tmp_path, table, files):
    """The one branch is written to both, and their difference of 0 read as two sides that agree."""
    one = write(tmp_path / "one", table, side="one")
    gaps = []
    for folder, name in ((one, "one"), (files, "two")):
        path, out = settings(tmp_path, table, folder, name)
        assert cli.main(["cc", "-c", path]) == 0
        assert read(out)["one_sided"] == (name == "one")
        if name == "two":  # as a stack.h5 written before the attribute
            with h5py.File(out / "2_cc/data/stack.h5", "a") as h:
                del h.attrs["one_sided"]
        assert cli.main(["disp", "-c", path]) == 0
        m = read(out, "3_disp", "measurements.h5")
        gaps.append(m["side_gap"][m["reason"] == 0])
    assert gaps[0].size > 300 and np.isnan(gaps[0]).all()
    assert np.isfinite(gaps[1]).all()


def test_settings_that_cannot_be(tmp_path, table, files):
    wrong = {
        "convention must be": dict(convention=None),
        "positive_lag": dict(positive_lag="east"),
        "folder_rr is for Love": dict(folder_rr=files),
    }
    for message, e in wrong.items():
        cfg = config.load(settings(tmp_path, table, files, correlations=e)[0])
        with pytest.raises(config.ConfigError, match=message):
            config.check_correlations(cfg)
    with pytest.raises(config.ConfigError, match="no records to clean"):
        config.check_clean(config.load(settings(tmp_path, table, files)[0]))


def test_init_writes_a_configuration_for_the_files(tmp_path, table, files, capsys):
    settings(tmp_path, table, files)
    path = str(tmp_path / "new.yaml")
    cli.main(["init", "--correlations", files, "--stations", str(tmp_path / "stations.csv"), "--out", "o", "-o", path])
    cfg = config.load(path)
    assert cfg["correlations"]["folder"] == files and cfg["correlations"]["convention"] is None
    assert cfg["cc"]["maxlag_s"] <= 40 and "Fill in correlations.convention" in capsys.readouterr().out
    with pytest.raises(ValueError, match="exists"):
        init.from_correlations(path, files, str(tmp_path / "stations.csv"), "o")


def test_init_regional_correlations_respects_available_lags(tmp_path):
    table = {"A": dict(lon=0.0, lat=0.0), "B": dict(lon=19.3, lat=0.0)}
    files = write(tmp_path / "zz", table)
    settings(tmp_path, table, files)
    path = str(tmp_path / "new.yaml")
    init.from_correlations(path, files, str(tmp_path / "stations.csv"), str(tmp_path / "out"))
    cfg = config.load(path)
    assert cfg["cc"]["fmin_hz"] == 0.004
    assert cfg["cc"]["maxlag_s"] == 40  # the existing files hold only 40 s on each side


def test_a_file_changed_after_it_was_read_makes_cc_old(tmp_path, table):
    files = write(tmp_path / "zz", table)
    path, out = settings(tmp_path, table, files)
    cfg = config.load(path)
    assert cli.main(["cc", "-c", path]) == 0
    listed = list(csv.DictReader(open(out / "2_cc" / "data" / "input_files.csv")))
    assert {r["used"] for r in listed} == {"1"} and other_files(cfg, ["2_cc"]) == ""
    first = listed[0]["file"]
    st = os.stat(first)
    os.utime(first, ns=(st.st_atime_ns, st.st_mtime_ns + 1))
    with pytest.raises(StepError, match=r"1 of the files it read .*changed since `swant cc` ran"):
        need(cfg, "2_cc", "stack.h5")
    os.utime(first, ns=(st.st_atime_ns, st.st_mtime_ns))
    need(cfg, "2_cc", "stack.h5")
    os.rename(first, os.path.join(files, "new.sac"))  # one gone, one new: the results stay in use
    need(cfg, "2_cc", "stack.h5")
    assert "swant cc` ran, files below its input folder: 1 added, 1 of the files used are gone" in other_files(
        cfg, ["2_cc"]
    )
    os.rename(files, files + "_archive")  # nothing to compare with
    need(cfg, "2_cc", "stack.h5")
    assert other_files(cfg, ["2_cc"]) == ""


def test_disp_needs_no_clean_and_a_changed_statement_makes_cc_old(tmp_path, table, files):
    path, out = settings(tmp_path, table, files)
    assert cli.main(["cc", "-c", path]) == 0
    assert need(config.load(path), "2_cc", "stack.h5") == str(out / "2_cc/data/stack.h5")
    changed, _ = settings(tmp_path, table, files, correlations=dict(convention="minus_C"))
    with pytest.raises(Exception, match="swant cc"):
        need(config.load(changed), "2_cc", "stack.h5")
