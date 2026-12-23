"""swant download: the choice of channels, the station table and what a run leaves on disk (no network)."""

import fnmatch
import os
from urllib.parse import quote

import obspy
import pytest
from obspy.clients.fdsn.header import FDSNNoDataException
from obspy.core.inventory import Channel, Inventory, Network, Station

from swant import cli, download, stations

T = obspy.UTCDateTime
DAY = "XX.S..DPZ__20211231T000000Z__20220103T000000Z.mseed"


def _station(code, channels=(), lon=10.0, start="2020-01-01", end=None):
    chans = [Channel(c, loc, 1.0, lon, 5.0, 0.0, sample_rate=fs, start_date=T(start)) for loc, c, fs in channels]
    return Station(code, 1.0, lon, 5.0, channels=chans, start_date=T(start), end_date=T(end) if end else None)


class _Client:
    def __init__(self, inventory):
        self.inventory = inventory

    def get_stations(self, **request):
        self.request = request
        return self.inventory


def test_survey_takes_one_channel_by_preference_and_the_first_centre():
    both = [("10", "BHZ", 40.0), ("00", "BHZ", 20.0), ("", "LHZ", 1.0)]
    a = _Client(Inventory([Network("XX", [_station("A", both), _station("B", both[2:], start="2024-01-02")])]))
    b = _Client(Inventory([Network("XX", [_station("A", both[2:])])]))
    got = download.survey(
        {"one": a, "two": b}, {"network": "XX"}, (9, 11, 0, 2), T("2024-01-01"), T("2024-01-03"), ("BHZ", "LHZ")
    )
    assert got == {"XX.A": ("BHZ", 20.0, 2.0, "one"), "XX.B": ("LHZ", 1.0, 1.0, "one")}
    assert (a.request["minlongitude"], a.request["maxlatitude"], a.request["network"]) == (9, 2, "XX")


def test_long_station_lists_are_asked_in_batches_and_a_station_named_twice_counts_once():
    codes = ["%05d" % i for i in range(400)]

    class Centre:
        requests = []

        def get_stations(self, station, **request):
            self.requests.append(station)
            asked = [c for c in codes[:-1] if any(fnmatch.fnmatch(c, p) for p in station.split(","))]
            if not asked:
                raise FDSNNoDataException("none")
            return Inventory([Network("XX", [_station(c, [("", "DPZ", 100.0)]) for c in asked])])

    span = (T("2024-01-01"), T("2024-01-03"), ("DPZ",))
    centre, whole = Centre(), Centre()
    got = download.survey({"c": centre}, {"station": ",".join(codes + ["0000?"])}, None, *span)
    assert ",".join(centre.requests).split(",") == codes + ["0000?"]
    assert len(centre.requests) > 1 and max(len(quote(r)) for r in centre.requests) <= 1500
    assert got == download.survey({"c": whole}, {"station": "*"}, None, *span) and len(got) == 399
    assert got["XX.00001"] == ("DPZ", 100.0, 2.0, "c")
    assert download._batches({"network": "XX"}) == [{"network": "XX"}]


def test_station_table_joins_epochs_at_one_place_and_gives_the_downloaded_time(tmp_path):
    inv = Inventory([
        Network("XX", [
            _station("A", start="2020-01-01", end="2022-01-01"), _station("A", start="2022-01-01"),
            _station("M", start="2020-01-01", end="2022-01-01"), _station("M", lon=10.5, start="2022-01-02"),
        ])
    ])  # fmt: skip
    for code in ("A", "M"):
        (tmp_path / "waveforms" / ("XX." + code)).mkdir(parents=True)
        (tmp_path / "waveforms" / ("XX." + code) / DAY).write_bytes(b"x")
        (tmp_path / "responses").mkdir(exist_ok=True)
        inv.select(station=code).write(str(tmp_path / "responses" / ("XX.%s.xml" % code)), format="STATIONXML")
    (tmp_path / "waveforms" / "XX.N").mkdir()
    (tmp_path / "waveforms" / "XX.N" / DAY).write_bytes(b"x")
    assert download.write_stations(str(tmp_path)) == (["XX.A", "XX.M"], ["XX.N"])
    table = stations.read_table(str(tmp_path / "stations.csv"))
    assert sorted(table) == ["XX.A", "XX.M@1", "XX.M@2"]
    assert (table["XX.A"]["start"], table["XX.A"]["end"]) == (T("2021-12-31").timestamp, T("2022-01-03").timestamp)
    assert table["XX.M@1"]["end"] == T("2022-01-01").timestamp and table["XX.M@2"]["lon"] == 10.5


def test_command_downloads_whole_days_keeps_gaps_and_close_stations(tmp_path, monkeypatch, capsys):
    import obspy.clients.fdsn as fdsn
    from obspy.clients.fdsn import mass_downloader as md

    inv = Inventory([Network("XX", [_station(c, [("", "DPZ", 100.0)]) for c in ("A", "B")])])
    asked = {}

    class Downloader:
        def __init__(self, providers):
            pass

        def download(self, domain, restrictions, mseed_storage, stationxml_storage):
            asked.update(r=restrictions, domain=domain)
            asked.setdefault("stations", []).append(restrictions.station)
            span = dict(starttime="20240101T000000Z", endtime="20240102T000000Z")
            for path in (mseed_storage, stationxml_storage):
                path = path.format(network="XX", station="A", location="", channel="DPZ", **span)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                inv.select(station="A").write(path, format="STATIONXML")

    monkeypatch.setattr(fdsn, "Client", lambda name: _Client(inv))
    monkeypatch.setattr(md, "MassDownloader", Downloader)
    out = tmp_path / "d"
    args = ["download", "-o", str(out), "--start", "2024-01-01", "--end", "2024-01-02"]
    assert cli.main(args) == 1 and "--network" in capsys.readouterr().err
    args += ["--region", "-10", "11", "-2", "2"]
    assert cli.main(args + ["--list"]) == 0 and not out.exists()
    listed = capsys.readouterr().out
    assert "0.0691 GB" in listed and "2-4 times" in listed  # 2 stations x 2 days x 100 Hz x 2 bytes, compressed
    assert cli.main(args) == 0
    r = asked["r"]
    assert (r.starttime, r.endtime, r.chunklength) == (T("2024-01-01"), T("2024-01-03"), 86400)
    assert not r.reject_channels_with_gaps and r.minimum_length == 0 and r.minimum_interstation_distance_in_m == 0
    assert (asked["domain"].minlongitude, asked["domain"].maxlatitude) == (-10, 2)
    assert "1 of 2 stations" in capsys.readouterr().out
    assert "listed stations without waveforms: XX.B" in (out / "download.log").read_text()
    asked["stations"].clear()
    codes = ["%05d" % i for i in range(400)]
    assert cli.main(args + ["--station", ",".join(codes)]) == 0
    assert len(asked["stations"]) > 1 and ",".join(asked["stations"]).split(",") == codes


@pytest.mark.parametrize("extra", (["--region", "11", "10", "0", "1"], ["--network", "XX", "--end", "2023-12-31"]))
def test_wrong_selections_stop_before_any_request(tmp_path, extra):
    assert (
        cli.main(["download", "-o", str(tmp_path / "d"), "--start", "2024-01-01", "--end", "2024-01-02"] + extra) == 1
    )
