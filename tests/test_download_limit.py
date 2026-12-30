"""A loopback FDSN server exercises the real ObsPy downloader and HTTP error handling."""

import io
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import numpy as np
import obspy
import pytest
from obspy.clients.fdsn import Client, mass_downloader
from obspy.clients.fdsn.header import DEFAULT_SERVICES
from obspy.core.inventory import Inventory, Network, Response

from swant import cli, stations
from tests.test_download import _station


@contextmanager
def centre(codes, limit_after=None, retry_after="86400"):
    inv = Inventory([Network("XX", [_station(c, [("", "DPZ", 1.0)]) for c in codes])])
    for sta in inv[0]:
        sta.channels[0].response = Response()
    requests = []
    state = dict(limit_after=limit_after, waveforms=0, limit_stationxml=False)

    def xml(code=None):
        buf = io.BytesIO()
        (inv.select(station=code) if code else inv).write(buf, format="STATIONXML")
        return buf.getvalue()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def answer(self, code, data=b""):
            requests.append((self.command, self.path.split("?")[0], code))
            self.send_response(code)
            if code == 429 and retry_after:
                self.send_header("Retry-After", retry_after)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if state["limit_after"] is not None and state["waveforms"] > state["limit_after"]:
                self.answer(429)
            else:
                self.answer(200, xml())

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"])).decode()
            rows = [line.split() for line in body.splitlines() if len(line.split()) == 6]
            if "dataselect" in self.path:
                state["waveforms"] += 1
            if (state["limit_after"] is not None and state["waveforms"] > state["limit_after"]) or (
                state["limit_stationxml"] and "station" in self.path
            ):
                self.answer(429)
            elif "dataselect" in self.path:
                buf = io.BytesIO()
                traces = []
                for net, sta, loc, cha, start, _ in rows:
                    tr = obspy.Trace(np.arange(100, dtype=np.int32))
                    tr.stats.update(
                        dict(
                            network=net,
                            station=sta,
                            location="" if loc == "--" else loc,
                            channel=cha,
                            starttime=obspy.UTCDateTime(start),
                            sampling_rate=1.0,
                        )
                    )
                    traces.append(tr)
                obspy.Stream(traces).write(buf, format="MSEED")
                self.answer(200, buf.getvalue())
            else:
                self.answer(200, xml(rows[0][1]))

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:%d" % server.server_port, requests, state, xml
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


@pytest.fixture
def small_download(monkeypatch):
    # The fake service only implements station and dataselect queries. The real
    # Client, HTTP transport and MassDownloader worker threads are used below.
    def discover(client):
        client.services = DEFAULT_SERVICES | {
            "station": {k: v for k, v in DEFAULT_SERVICES["station"].items() if k != "format"}
        }

    monkeypatch.setattr(Client, "_discover_services", discover)
    original = mass_downloader.MassDownloader.download

    def small_chunks(downloader, *args, **kwargs):
        return original(downloader, *args, **kwargs, download_chunk_size_in_mb=0.001, threads_per_client=1)

    monkeypatch.setattr(mass_downloader.MassDownloader, "download", small_chunks)


def test_http_429_stops_one_centre_keeps_files_and_allows_resume(tmp_path, small_download, capsys):
    out = tmp_path / "out"
    with centre("ABCD", limit_after=1) as (one, first, state, xml), centre("BE") as (two, second, _, _xml):
        (out / "responses").mkdir(parents=True)
        for code in "ABCD":
            (out / "responses" / ("XX.%s.xml" % code)).write_bytes(xml(code))
        args = [
            "download",
            "-o",
            str(out),
            "--network",
            "XX",
            "--start",
            "2024-01-01",
            "--end",
            "2024-01-01",
            "--provider",
            one,
            two,
        ]
        status = cli.main(args)
        said = capsys.readouterr()
        print("first centre:", first, "second centre:", second, "status:", status, "message:", said.err)
        assert status == 1
        assert first[-1][2] == 429 and sum(code == 429 for _, _, code in first) == 1
        assert one in said.err and "429" in said.err and "86400" in said.err and "same command" in said.err
        assert sorted(stations.read_table(str(out / "stations.csv"))) == ["XX.A", "XX.B", "XX.E"]
        existing = next((out / "waveforms" / "XX.A").glob("*.mseed"))
        content, stamp = existing.read_bytes(), existing.stat().st_mtime_ns
        print("partial stations:", sorted(stations.read_table(str(out / "stations.csv"))))
        state["limit_after"] = None
        assert cli.main(args) == 0
        assert sorted(stations.read_table(str(out / "stations.csv"))) == ["XX." + c for c in "ABCDE"]
        assert (existing.read_bytes(), existing.stat().st_mtime_ns) == (content, stamp)

        print("resumed stations:", sorted(stations.read_table(str(out / "stations.csv"))))


def test_stationxml_429_without_retry_header_keeps_waveforms(tmp_path, small_download, capsys):
    out = tmp_path / "out"
    with centre("AB", retry_after=None) as (one, requests, state, _):
        state["limit_stationxml"] = True
        args = [
            "download",
            "-o",
            str(out),
            "--network",
            "XX",
            "--start",
            "2024-01-01",
            "--end",
            "2024-01-01",
            "--provider",
            one,
        ]
        assert cli.main(args) == 1
        message = capsys.readouterr().err
        assert "429" in message and "2 have waveforms only" in message and "Retry-After:" not in message
        assert len(list((out / "waveforms").rglob("*.mseed"))) == 2
        assert (out / "stations.csv").read_text().splitlines() == [
            "network,station,longitude,latitude,elevation,start,end"
        ]
        assert requests[-1][2] == 429 and sum(code == 429 for _, _, code in requests) == 1
        print("stationxml limited:", requests, "2 waveforms, 0 complete stations")
        state["limit_stationxml"] = False
        count = state["waveforms"]
        assert cli.main(args) == 0 and state["waveforms"] == count
        assert sorted(stations.read_table(str(out / "stations.csv"))) == ["XX.A", "XX.B"]


@pytest.mark.parametrize("discover", [False, True])
def test_429_before_waveform_download(tmp_path, small_download, monkeypatch, capsys, discover):
    if discover:
        # Restore the real discovery paths to check 429 during initialization.
        monkeypatch.undo()
    out = tmp_path / "out"
    with centre("AB", limit_after=-1, retry_after="Wed, 31 Dec 2025 00:00:00 GMT") as (one, requests, _, _xml):
        args = [
            "download",
            "-o",
            str(out),
            "--network",
            "XX",
            "--start",
            "2024-01-01",
            "--end",
            "2024-01-01",
            "--provider",
            one,
        ]
        assert cli.main(args) == 1
        message = capsys.readouterr().err
        assert "429" in message and "Wed, 31 Dec 2025 00:00:00 GMT" in message and one in message
        assert "0 stations have waveforms and responses" in message
        assert not any(method == "POST" for method, _, _ in requests)
        assert (out / "stations.csv").exists()
        print("discovery" if discover else "survey", "limited:", requests)
        if not discover:
            assert len(requests) == 1
            assert cli.main(args + ["--list"]) == 1
            assert "429" in capsys.readouterr().err
