"""Love waves (data.wave: love): the two horizontal channels, their rotation, TT and RR against the theory of isotropic
noise, and the steps from records to dispersion."""

import h5py
import numpy as np
import obspy
import pytest
import yaml
from obspy.core.inventory import Channel, Inventory, Network, Station
from scipy.special import h2vp, j0, jv, jvp

from swant import clean, cli, config, correlate, download, fj, ftan, horizontals, init, local_reference, records
from swant.geo import geodesic_km
from swant.step import StepError, need

T0 = 1704067200.0  # 2024-01-01 00:00 UTC
FS = 20.0


def row(channel, start=0.0, end=100.0, station="A", location="", cmpaz=""):
    return dict(file=channel, network="XX", station=station, location=location, channel=channel, fs=100.0, start=start,
                end=end, cmpinc="", cmpaz=cmpaz)  # fmt: skip


TABLE = {"XX.%s" % s: dict(network="XX", station=s) for s in "AB"}
PATTERNS = ("*[N1]", "*[E2]")


# ------------------------------------------------------------------------------------------------------- the channels
def test_the_two_channels_come_from_one_sensor():
    rows = [
        row("HHN"), row("HHE"), row("HHZ"), row("BH1", end=500.0),  # the longest record has no partner
        row("DP1", station="B"), row("DP2", station="B", location="01"),
    ]  # fmt: skip
    first, second, notes, unused = horizontals.match(rows, TABLE, PATTERNS)
    assert [r["channel"] for r in first["XX.A"] + second["XX.A"]] == ["HHN", "HHE"]
    assert "XX.B" not in first and "*[N1] and *[E2]" in unused["XX.B"][0]
    assert any("one horizontal channel only" in n and "XX.B" in n for n in notes)


def test_azimuth_sources_in_order():
    def inventory(azimuth):
        cha = Channel(
            "HH1", "", 1.0, 2.0, 0.0, 0.0, azimuth=azimuth, sample_rate=100.0, start_date=obspy.UTCDateTime(50)
        )
        return Inventory([Network("XX", [Station("A", 1.0, 2.0, 0.0, channels=[cha])])])

    at = lambda rows, inv: horizontals.azimuths(rows, inv, 0.0, 100, 1.0)  # noqa: E731
    assert np.all(at([row("HHE")], None) == 90)
    assert np.all(at([row("HHE", cmpaz=80.0)], None) == 80)
    assert np.isnan(at([row("HH1")], None)).all()
    az = at([row("HH1", cmpaz=80.0)], inventory(30.0))  # the epoch begins at 50 s
    assert np.all(az[:50] == 80) and np.all(az[50:] == 30)
    rows = {"XX.A": [row("HH1")]}, {"XX.A": [row("HHE")]}
    assert horizontals.without_azimuth(*rows, None) == ["XX.A HH1"]
    assert horizontals.without_azimuth(*rows, inventory(30.0)) == []


def test_the_source_of_each_azimuth_is_told_and_channel_names_are_warned_of():
    cha = Channel("HHN", "", 1.0, 2.0, 0.0, 0.0, azimuth=30.0, sample_rate=100.0, start_date=obspy.UTCDateTime(50))
    inv = Inventory([Network("XX", [Station("A", 1.0, 2.0, 0.0, channels=[cha])])])
    first = {"XX.A": [row("HHN")], "XX.B": [row("HHN", station="B", cmpaz=5.0)]}
    second = {"XX.A": [row("HHE", cmpaz=95.0)], "XX.B": [row("HHE", station="B", cmpaz=95.0)]}
    table, lines = horizontals.orientation(first, second, inv)
    assert table["XX.A"]["azimuths"] == "0/30+95"  # the epoch begins at 50 s
    assert table["XX.A"]["azimuth_source"] == "SAC cmpaz and the channel name and the response file"
    assert table["XX.B"] == dict(azimuths="5+95", azimuth_source="SAC cmpaz")
    assert "WARNING" in lines[-1] and "XX.A" in lines[-1] and "XX.B" not in lines[-1] and "declination" in lines[-1]
    given = {"XX.B": first["XX.B"]}, {"XX.B": second["XX.B"]}
    assert horizontals.orientation(*given, None)[1] == [
        "azimuths of the horizontal channels from SAC cmpaz: 1 stations"
    ]


def test_the_azimuth_of_a_sac_header_is_read(tmp_path):
    for code, header in (("HH1", dict(cmpaz=80.0)), ("HH2", {})):
        tr = obspy.Trace(np.zeros(100, np.float32), dict(network="XX", station="A", channel=code))
        tr.stats.sac = header
        tr.write(str(tmp_path / code), format="SAC")
    rows = records.build_index(str(tmp_path), str(tmp_path / "index.csv"), table=TABLE)[0]
    assert {r["channel"]: r["cmpaz"] for r in rows} == {"HH1": 80.0, "HH2": ""}


def test_north_and_east_from_two_oblique_channels():
    n, e = np.random.default_rng(0).standard_normal((2, 50))
    along = lambda az: n * np.cos(np.radians(az)) + e * np.sin(np.radians(az))  # noqa: E731
    np.testing.assert_allclose(horizontals.north_east(along(20), along(100), 20, 100), [n, e])
    with pytest.raises(records.DataError, match="less than 30 degrees"):
        horizontals.north_east(n, e, 20, 195)


# ------------------------------------------------------------------------------------------------------- the rotation
def test_rotation_is_that_of_lin_et_al_and_uses_the_azimuth_at_each_end():
    lon1, lat1, lon2, lat2 = 100.0, 60.0, 120.0, 65.0
    theta = np.radians(geodesic_km(lon1, lat1, lon2, lat2)[1])
    psi = np.radians(geodesic_km(lon2, lat2, lon1, lat1)[1])
    assert abs(np.degrees(psi - theta) - 180) > 10  # far from the plane
    tt, rr = horizontals.rotation(*(np.array([v]) for v in (lon1, lat1, lon2, lat2)))[..., 0]
    s, c, s2, c2 = np.sin(theta), np.cos(theta), np.sin(psi), np.cos(psi)
    np.testing.assert_allclose(tt, [-s * s2, s * c2, c * s2, -c * c2])  # NN, NE, EN, EE (Lin et al. 2008, eq. 1)
    np.testing.assert_allclose(rr, [-c * c2, -c * s2, -s * c2, -s * s2])


def test_correlations_do_not_depend_on_the_directions_of_the_components():
    rng = np.random.default_rng(1)
    X = rng.standard_normal((3, 2, 4000)).astype(np.float32)
    X[1] += 2 * np.roll(X[0], 7, axis=-1)
    ok = np.ones((3, 4000), bool)
    ok[2, 1000:1300] = False
    opt = dict(fs=FS, fmin=0.5, fmax=6.0, maxlag=5.0, segment=20.0, overlap=0.5, max_over_std=0.0)
    iu, ju = np.triu_indices(3, 1)
    phi = np.array([30.0, 100.0, 250.0])

    def turn(a):  # the weights of horizontals.rotation on a plane
        r = [np.cos(np.radians(a)), np.sin(np.radians(a))]
        t = [-r[1], r[0]]
        return np.stack([[d[i] * d[j] for i, j in horizontals.COMPONENTS] for d in (t, r)])

    one, count, _, gapfree = correlate.day_ccf(X, ok, iu, ju, opt, 2, turn=turn(phi))
    b = np.radians(25.0)
    Y = np.stack([X[:, 0] * np.cos(b) + X[:, 1] * np.sin(b), X[:, 1] * np.cos(b) - X[:, 0] * np.sin(b)], axis=1)
    two, _, _, _ = correlate.day_ccf(Y.astype(np.float32), ok, iu, ju, opt, 2, turn=turn(phi - 25.0))
    assert one.shape == (2, 3, 2 * 201) and count.shape == (2, 3) and gapfree[2] < gapfree[0]
    np.testing.assert_allclose(one, two, atol=1e-5 * np.abs(one).max())


# --------------------------------------------------------------------------------------------------------- the theory
R_KM = np.sort(np.random.default_rng(3).uniform(0.2, 12.0, 1500))
F = np.array([1.0, 2.0])
C_LOVE, C_RAYLEIGH, C = 1.5, 2.4, np.arange(0.8, 3.5, 0.01)


def horizontal_spectra(love=1.0, rayleigh=1.0):
    """TT and RR [pair, frequency, 2] of isotropic noise, complex with the far field of the causal part."""
    out = np.zeros((R_KM.size, F.size, 2))
    for power, c, order in ((love, C_LOVE, (-1, 1)), (rayleigh, C_RAYLEIGH, (1, -1))):
        x = 2 * np.pi * np.outer(R_KM, F) / c
        for q, sign in enumerate(order):
            out[..., q] += power * (j0(x) + sign * jv(2, x)) / 2
    return out


def test_fj_spectrum_of_tt_and_rr_holds_the_love_waves_only():
    X = horizontal_spectra()
    at = lambda img, c: img[:, np.argmin(np.abs(C - c))]  # noqa: E731
    img = fj.image(X, R_KM, F, C, kind="TT-RR")
    np.testing.assert_allclose(C[img.argmax(axis=1)], C_LOVE, atol=0.02)
    assert np.all(at(img, C_RAYLEIGH) < 0.1 * img.max(axis=1))
    np.testing.assert_allclose(
        fj.image(horizontal_spectra(rayleigh=0.0), R_KM, F, C, kind="TT-RR"), img, atol=0.1 * img.max()
    )
    # no Love waves: what is left is small beside the Love waves of the same power
    assert fj.image(horizontal_spectra(love=0.0), R_KM, F, C, kind="TT-RR").max() < 0.15 * img.max()


def test_a_line_takes_the_same_combination():
    X = horizontal_spectra()
    first = np.zeros(R_KM.size)
    img = local_reference.node_spectra(X, R_KM, first, R_KM, [6.0], F, C_LOVE / F, C, 1e3, kind="TT-RR")[0]
    np.testing.assert_allclose(C[img.argmax(axis=1)], C_LOVE, atol=0.02)
    whole = fj.image(X, R_KM, F, C, kind="TT-RR")
    np.testing.assert_allclose(img, whole / whole.max(axis=1, keepdims=True), atol=1e-6)


@pytest.mark.parametrize("near", [0.0, 0.001])
def test_two_stations_side_by_side_do_not_hide_the_love_waves(near):
    """Y1'(kr) and Y1(kr) / (kr) go as 1 / (kr)^2: with some noise one pair 1 m apart drew the highest peak to the
    fastest velocity, and one at the same place made the local spectrum of a line NaN."""
    rng = np.random.default_rng(0)
    X = np.r_[horizontal_spectra()[:1], horizontal_spectra()]
    X = X + 0.5 * X.std() * (rng.standard_normal(X.shape) + 1j * rng.standard_normal(X.shape))
    r = np.r_[near, R_KM]
    whole = fj.image(X, r, F, C, kind="TT-RR")
    local = local_reference.node_spectra(X, r, np.zeros(r.size), r, [6.0], F, C_LOVE / F, C, 1e3, kind="TT-RR")[0]
    for img in (whole, local):
        np.testing.assert_allclose(C[img.argmax(axis=1)], C_LOVE, atol=0.03)


def test_finite_distance_phase_of_love_waves():
    kr = 2 * np.pi * np.array([2.0, 3.0, 6.0])
    f, dist, c = kr / (2 * np.pi), 1.0, 1.0
    phase = np.unwrap(np.r_[0, -np.angle(h2vp(1, kr))])[1:]  # H1' = (H0 - H2) / 2, of the far field exp(-i (kr - pi/4))
    phase += 2 * np.pi * np.round((kr - np.pi / 4 - phase) / (2 * np.pi))
    c_far = 2 * np.pi * f * dist / (phase + np.pi / 4)
    assert np.all(c_far < c) and c_far[0] == pytest.approx(1 / 1.00555, abs=2e-4)
    np.testing.assert_allclose(ftan.hankel_correct(c_far, f, dist, love=True), c, rtol=1e-5)
    np.testing.assert_allclose((j0(kr) - jv(2, kr)) / 2, jvp(1, kr))


# ---------------------------------------------------------------------------------------------------------- the steps
AZIMUTH = {"A": (0.0, 90.0), "B": (40.0, 130.0), "C": (200.0, 285.0)}


def _records(tmp_path, channels=("1", "2")):
    """A day of one Love and one Rayleigh wave field (plane waves from many directions) at three stations."""
    (tmp_path / "raw").mkdir()
    rng = np.random.default_rng(0)
    n = int(86400 * FS)
    f = np.fft.rfftfreq(n, 1 / FS)
    table, stations, north, east = ["network,station,longitude,latitude"], [], {}, {}
    waves = [
        (c, love, a, rng.standard_normal(f.size) + 1j * rng.standard_normal(f.size))
        for love, c in ((True, C_LOVE), (False, C_RAYLEIGH))
        for a in rng.uniform(0, 360, 6)
    ]
    for name, (x, y) in zip("ABC", ((0, 0), (1.0, 0.3), (-0.4, 1.5))):
        N, E = np.zeros(f.size, complex), np.zeros(f.size, complex)
        for c, love, a, spec in waves:  # towards the azimuth a; Love: motion 90 degrees clockwise from it
            s, k = np.sin(np.radians(a)), np.cos(np.radians(a))
            w = spec * np.exp(-2j * np.pi * f * (x * s + y * k) / c)
            N += w * (-s if love else k)
            E += w * (k if love else s)
        north[name], east[name] = (np.fft.irfft(v, n) for v in (N, E))
        lon, lat = 117.0 + x / 85.0, 40.0 + y / 111.0
        table.append("XX,%s,%.6f,%.6f" % (name, lon, lat))
        chans = []
        for last, az in zip(channels, AZIMUTH[name]):
            a = np.radians(az)
            data = (north[name] * np.cos(a) + east[name] * np.sin(a)).astype(np.float32)
            head = dict(
                network="XX", station=name, channel="DP" + last, sampling_rate=FS, starttime=obspy.UTCDateTime(T0)
            )
            obspy.Trace(data, head).write(str(tmp_path / "raw" / ("%s%s.mseed" % (name, last))), format="MSEED")
            chans.append(Channel("DP" + last, "", lat, lon, 0.0, 0.0, azimuth=az, dip=0.0, sample_rate=FS))
        stations.append(Station(name, lat, lon, 0.0, channels=chans))
    (tmp_path / "stations.csv").write_text("\n".join(table) + "\n")
    return north, east, Inventory([Network("XX", stations)])


def _config(tmp_path, **data):
    data = dict(raw_dir="raw", station_file="stations.csv", velocity_range_kms=[1.0, 3.0], wave="love", **data)
    cfg = dict(
        output_dir="out", cores=2, data=data, clean=dict(fs_hz=5), plots=dict(relief=None, dpi=50),
        cc=dict(fmin_hz=0.2, fmax_hz=2.0, maxlag_s=20, segment_s=60, substack_hours=8),
    )  # fmt: skip
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(cfg))
    return config.load(str(tmp_path / "config.yaml"))


def test_turned_records_to_tt_and_rr(tmp_path, monkeypatch):
    north, east, inventory = _records(tmp_path)
    with pytest.raises(records.DataError, match="not known: XX.A DP1, XX.A DP2, XX.B DP1.*azimuth"):
        clean.run(_config(tmp_path))
    # azimuths alone, without responses; a channel that is not in the file is told before any record is read
    from swant import waveforms

    inventory.select(station="[AB]").write(str(tmp_path / "part.xml"), format="STATIONXML")
    with monkeypatch.context() as m:
        m.setattr(waveforms, "read_day", None)
        with pytest.raises(records.DataError, match="no channel for 2 channels: XX.C..DP. on 2024-01-01"):
            clean.run(_config(tmp_path, response="part.xml"))
    inventory.write(str(tmp_path / "resp.xml"), format="STATIONXML")
    cfg = _config(tmp_path, response="resp.xml")
    clean.run(cfg)
    log = (tmp_path / "out" / "1_clean" / "log.txt").read_text()
    assert "not removed (" in log and "only the directions of the channels" in log and "the response file: 3" in log
    assert "DP1+DP2" in (tmp_path / "out" / "1_clean" / "data" / "stations_used.csv").read_text()
    day = str(tmp_path / "out" / "1_clean" / "data" / "days" / "2024-01-01.h5")
    names, x, ok, _ = clean.load_day(day)
    assert x.shape == (3, 2, 5 * 86400) and ok.shape == (3, 5 * 86400)
    f = np.fft.rfftfreq(x.shape[-1], 0.2)
    low = f < 1.5  # below the anti-alias filter
    for k, name in enumerate("ABC"):
        for got, true in zip(x[k], (north[name], east[name])):
            a = np.fft.rfft(got)[low]
            b = np.fft.rfft(true)[: f.size][low] / 4  # irfft and rfft scale with the number of samples
            assert np.linalg.norm(a - b) < 0.05 * np.linalg.norm(b)
    correlate.run(cfg)
    with h5py.File(need(cfg, "2_cc", "stack.h5"), "r") as h:
        assert h["ccf"].shape == h["ccf_rr"].shape == (3, 201) and h.attrs["wave"] == "love"
        assert not np.allclose(h["ccf"][:], h["ccf_rr"][:])
    correlate.run(cfg)
    assert "reused" in (tmp_path / "out" / "2_cc" / "log.txt").read_text()
    cfg["data"]["wave"] = "rayleigh"
    with pytest.raises(StepError, match="data.wave"):
        need(cfg, "2_cc", "stack.h5")


def test_init_and_configuration_of_love_waves(tmp_path):
    _records(tmp_path, ("N", "E"))
    path = str(tmp_path / "love.yaml")
    init.run(path, str(tmp_path / "raw"), str(tmp_path / "stations.csv"), str(tmp_path / "o"), n_cores=1, wave="love")
    cfg = config.load(path)
    assert cfg["data"]["wave"] == "love" and cfg["data"]["horizontal_channels"] == list(PATTERNS)
    assert cfg["data"]["velocity_range_kms"] == list(init.LOVE_DEFAULT)
    cfg["disp"]["direction_correction"] = True
    with pytest.raises(config.ConfigError, match="vertical component"):
        config.check_disp(cfg)
    cfg["data"]["horizontal_channels"] = "*N"
    with pytest.raises(config.ConfigError, match="two channel patterns"):
        config.check_cc(cfg)


def test_download_lists_both_horizontal_channels(monkeypatch):
    def station(code, channels):
        chans = [Channel(c, "00", 1.0, 2.0, 0.0, 0.0, sample_rate=100.0) for c in channels]
        return Station(code, 1.0, 2.0, 0.0, channels=chans)

    class Client:
        def get_stations(self, **request):
            self.request = request
            return Inventory(
                [Network("XX", [station("A", ["BH1", "BH2", "HHZ", "HHN", "HHE"]), station("B", ["HHZ"])])]
            )

    client, day = Client(), obspy.UTCDateTime(T0)
    got = download.survey({"one": client}, {}, None, day, day + 86400, download.HORIZONTAL)
    assert got == {"XX.A": ("HHE+HHN", 100.0, 1.0, "one")}
    assert "HH?" in client.request["channel"].split(",")
    seen = {}
    monkeypatch.setattr(download, "run", lambda *a, **k: seen.update(k))
    assert cli.main(["download", "-o", "x", "--start", "2024-01-01", "--end", "2024-01-01", "--wave", "love"]) == 0
    assert seen["wave"] == "love"
