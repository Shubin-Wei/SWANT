"""Continuous records of permanent or open temporary networks from FDSN data centres (swant download).

  waveforms/<NET.STA>/*.mseed   one file per channel and UTC day
  responses/<NET.STA>.xml       StationXML with the instrument responses
  stations.csv                  station table of the stations with both
  download.log                  settings and messages of every run

The download is ObsPy's mass downloader (Krischer et al. 2015): one vertical channel and location per station (for Love
waves the two horizontal channels of one instrument, whose azimuths are in the StationXML) by priority, bulk requests
cut into days, files already on disk not requested again.  Gaps are kept (swant clean treats them), and so are stations close together (dense arrays; ObsPy's default drops those within 1 km).
"""

import csv
import fnmatch
import io
import logging
import os
import re
from collections import Counter
from threading import Lock
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import BaseHandler

DAY = 86400
# Vertical velocity sensors, the first one a station has: the order of ObsPy's mass downloader for seismometers (H and L
# are the instrument codes of high- and low-gain seismometers), then geophones (P), as nodal arrays are archived.
CHANNELS = (
    "HHZ",
    "BHZ",
    "MHZ",
    "EHZ",
    "LHZ",
    "HLZ",
    "BLZ",
    "MLZ",
    "ELZ",
    "LLZ",
    "SHZ",
    "DPZ",
    "GPZ",
    "CPZ",
    "EPZ",
    "SPZ",
)
HORIZONTAL = tuple(c[:2] + "[NE12]" for c in CHANNELS)  # Love waves: both horizontals of the same instruments
PROVIDERS = ("https://service.earthscope.org",)  # the address: ObsPy versions name it IRIS or EARTHSCOPE
STATION_CHARACTERS = 1500  # of --station in one request; EPOS-France refuses addresses over 2083 characters
BYTES_PER_SAMPLE = 2.0  # compressed miniSEED, roughly; uncompressed 4 or 8.  For the size printed before the download


class _ProviderStop(BaseHandler):
    """Per-provider urllib handler: observe 429 or 503 before ObsPy discards its headers.

    Requests already in flight can finish. Later requests fail locally with
    the same status, so the mass downloader can finish checking its files.
    """

    def __init__(self):
        self.status = None
        self.retry_after = None
        self._lock = Lock()

    @property
    def limited(self):
        return self.status is not None

    def mark(self, status, retry_after=None):
        with self._lock:
            if self.status is None:
                self.status = status
            if status == self.status:
                self.retry_after = self.retry_after or retry_after

    def handles(self, exc):
        status = getattr(exc, "status_code", None)
        if status in (429, 503):
            self.mark(status)
        return self.limited

    def http_response(self, request, response):
        if response.getcode() in (429, 503):
            self.mark(response.getcode(), response.headers.get("Retry-After"))
        return response

    https_response = http_response

    def http_request(self, request):
        if self.limited:
            raise HTTPError(
                request.full_url, self.status, "data centre unavailable (request skipped)", None, io.BytesIO()
            )
        return request

    https_request = http_request


def _limited_client(provider, limit):
    from obspy.clients.fdsn import Client

    class LimitedClient(Client):
        def _set_opener(self, user, password):
            super()._set_opener(user, password)
            # ObsPy's opener belongs to this Client, including service discovery.
            self._url_opener.add_handler(limit)

    return LimitedClient(provider)


def _limit_message(limits):
    messages = []
    for status, reason in (
        (429, "data centre download/rate limit (possibly the daily quota)"),
        (503, "data centre temporarily unavailable"),
    ):
        names = [
            name + (" (Retry-After: %s)" % limit.retry_after if limit.retry_after else "")
            for name, limit in limits.items()
            if limit.status == status
        ]
        if names:
            messages.append("HTTP %d: %s: %s" % (status, reason, ", ".join(names)))
    return "; ".join(messages)


def _retry_when(limits):
    return "later" if any(limit.status == 503 for limit in limits.values()) else "another day"


def _console_message(record):
    # ObsPy logs the complete HTTP response for each failed chunk. Keep these
    # details in download.log and let the CLI report the stopped centres once.
    message = record.getMessage()
    return "HTTP Status code: 503" not in message and "HTTP 503: data centre temporarily unavailable" not in message


def survey(clients, select, region, start, end, channels, limits=None):
    """What the station services list -> {NET.STA: (channel, sampling rate, days in operation, data centre)}: for each
    station the first of `channels` it has (patterns such as HH[NE12] take several channels, joined by +), from the first
    centre that lists it."""
    from obspy.clients.fdsn.header import FDSNException, FDSNNoDataException

    box = dict(zip(("minlongitude", "maxlongitude", "minlatitude", "maxlatitude"), region)) if region else {}
    out = {}
    for name, client in clients.items():
        found = {}
        for part in _batches(select):
            try:
                inv = client.get_stations(
                    starttime=start, endtime=end, level="channel", channel=",".join(_request(channels)), **part, **box
                )
            except FDSNNoDataException:
                continue
            except FDSNException as exc:
                if limits is None or not limits[name].handles(exc):
                    raise
                break
            batch = {}
            for net in inv:
                for sta in net:
                    wanted = [c for c in sta.channels if any(fnmatch.fnmatch(c.code, p) for p in channels)]
                    if wanted:
                        batch.setdefault("%s.%s" % (net.code, sta.code), []).extend(wanted)
            found.update(batch)  # a station that two batches name counts once
        if not found:
            if limits is None or not limits[name].limited:
                print("%s: no matching stations" % name, flush=True)
            continue
        for code, chans in found.items():
            pattern = next(p for p in channels if any(fnmatch.fnmatch(c.code, p) for c in chans))
            chans = [c for c in chans if fnmatch.fnmatch(c.code, pattern)]
            location = min(c.location_code for c in chans)
            chans = [c for c in chans if c.location_code == location]
            codes = sorted({c.code for c in chans})[: None if "[" in pattern else 1]
            used = [c for c in chans if c.code in codes]
            seconds = sum(max(0.0, min(end, c.end_date or end) - max(start, c.start_date or start)) for c in used)
            out.setdefault(code, ("+".join(codes), used[0].sample_rate, seconds / DAY / len(codes), name))
        print("%s: %d matching stations" % (name, len(found)))
    return out


def _batches(select):
    """The selection with a long list of station codes cut into several, as data centres limit the length of a request."""
    if "station" not in select:
        return [select]
    lists = [[]]
    for code in select["station"].split(","):
        if lists[-1] and len(quote(",".join(lists[-1] + [code]))) > STATION_CHARACTERS:
            lists.append([])
        lists[-1].append(code)
    return [{**select, "station": ",".join(codes)} for codes in lists]


def _request(channels):
    """The channel codes as the FDSN station service takes them: wildcards * and ? but no [ ]."""
    return list(dict.fromkeys(re.sub(r"\[.*?\]", "?", c) for c in channels))


def station_rows(inventory, first, last):
    """Rows of the station table within first..last (UTCDateTime): one per station, or one per place for a station that
    was moved (epochs that differ in something else, such as a new sensor, are joined)."""
    places = {}
    for net in inventory:
        for sta in net:
            places.setdefault((net.code, sta.code), []).append(sta)
    rows = []
    for (net, code), epochs in sorted(places.items()):
        joined = []
        for s in sorted(epochs, key=lambda s: s.start_date or first):
            place = (float(s.longitude), float(s.latitude), float(s.elevation))
            start, end = max(first, s.start_date or first), min(last, s.end_date or last)
            if start >= end:
                continue
            if joined and joined[-1][0] == place:
                joined[-1][2] = end
            else:
                joined.append([place, start, end])
        rows += [[net, code, *place, start, end] for place, start, end in joined]
    return rows


def write_stations(out_dir, *, write_empty=False):
    """stations.csv of the stations with waveforms and a StationXML file covering them, each with the time from its
    first to its last downloaded day (a record that runs over midnight must not count as another day of data)
    -> (stations written, those without metadata)."""
    import obspy

    good, bad, rows = [], [], []
    wave = os.path.join(out_dir, "waveforms")
    for code in sorted(os.listdir(wave)) if os.path.isdir(wave) else []:
        spans = [f[: -len(".mseed")].split("__")[1:] for f in os.listdir(os.path.join(wave, code))]
        if not spans:
            continue
        xml = os.path.join(out_dir, "responses", code + ".xml")
        first, last = obspy.UTCDateTime(min(s for s, _ in spans)), obspy.UTCDateTime(max(e for _, e in spans))
        got = station_rows(obspy.read_inventory(xml), first, last) if os.path.exists(xml) else []
        (good if got else bad).append(code)
        rows += got
    if good or write_empty:
        with open(os.path.join(out_dir, "stations.csv"), "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["network", "station", "longitude", "latitude", "elevation", "start", "end"])
            w.writerows(rows)
    return good, bad


def run(
    out_dir,
    start_date,
    end_date,
    network=None,
    station=None,
    region=None,
    channels=None,
    providers=None,
    list_only=False,
    wave="rayleigh",
):
    """region: (west, east, south, north) in degrees; network, station: codes, comma-separated, with wildcards."""
    import obspy
    from obspy.clients.fdsn import mass_downloader as md
    from obspy.clients.fdsn.header import FDSNException

    if network is None and region is None:
        raise ValueError("give --network, --region or both")
    if region and not (-180 <= region[0] < region[1] <= 180 and -90 <= region[2] < region[3] <= 90):
        raise ValueError("--region WEST EAST SOUTH NORTH: degrees, WEST < EAST and SOUTH < NORTH")
    start, end = obspy.UTCDateTime(start_date), obspy.UTCDateTime(end_date) + DAY  # both days included
    if start.timestamp % DAY or end.timestamp % DAY or start >= end:
        raise ValueError("--start and --end: UTC days YYYY-MM-DD, the end not before the start")
    channels = tuple(channels or (HORIZONTAL if wave == "love" else CHANNELS))
    select = {k: v for k, v in (("network", network), ("station", station)) if v}

    limits = {p: _ProviderStop() for p in providers or PROVIDERS}
    clients = {}
    for p, limit in limits.items():
        try:
            client = _limited_client(p, limit)
        except FDSNException as exc:
            if not limit.handles(exc):
                raise
        else:
            if not limit.limited:
                clients[p] = client
    listed = survey(clients, select, region, start, end, channels, limits)
    if not listed and not any(limit.limited for limit in limits.values()):
        raise ValueError("no station matches the selection; other data centres can be named with --provider")
    for (cha, fs, centre), n in sorted(Counter((c, f, p) for c, f, _, p in listed.values()).items()):
        print("  %-4s %6g Hz  %4d stations  %s" % (cha, fs, n, centre))
    size = sum(fs * days * DAY * BYTES_PER_SAMPLE * len(cha.split("+")) for cha, fs, days, _ in listed.values())
    print(
        "%d stations, %d days: about %.3g GB if every station recorded all the time (compressed records, %g bytes per"
        " sample; 2-4 times as much where a data centre stores them uncompressed)"
        % (len(listed), round((end - start) / DAY), size / 1e9, BYTES_PER_SAMPLE),
        flush=True,
    )
    if list_only:
        for code, (cha, fs, days, centre) in sorted(listed.items()):
            print("  %-10s %s %g Hz, in operation %.1f days, %s" % (code, cha, fs, days, centre))
        if any(limit.limited for limit in limits.values()):
            raise RuntimeError(_limit_message(limits) + "; repeat the same command %s." % _retry_when(limits))
        return None

    os.makedirs(out_dir, exist_ok=True)
    log = logging.getLogger("obspy.clients.fdsn.mass_downloader")
    handler = logging.FileHandler(os.path.join(out_dir, "download.log"))
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    active = {p: c for p, c in clients.items() if not limits[p].limited}
    original_handlers = set(log.handlers)
    log.addHandler(handler)
    try:
        downloader = md.MassDownloader(providers=list(active.values())) if active else None
        for console in set(log.handlers) - original_handlers - {handler}:
            console.addFilter(_console_message)
        log.info(
            "swant download: %s to %s, network %s, station %s, region %s, channels %s, data centres %s",
            start_date, end_date, network, station, region, " ".join(channels), " ".join(limits),
        )  # fmt: skip
        for part in _batches(select):
            while downloader is not None:
                downloader.download(
                    md.RectangularDomain(*[region[i] for i in (2, 3, 0, 1)]) if region else md.GlobalDomain(),
                    md.Restrictions(
                        starttime=start,
                        endtime=end,
                        station_starttime=obspy.UTCDateTime(
                            1900, 1, 1
                        ),  # every epoch: the file then also serves another
                        station_endtime=obspy.UTCDateTime(2599, 1, 1),  # period downloaded into the same folder
                        chunklength_in_sec=DAY,
                        channel_priorities=channels,
                        reject_channels_with_gaps=False,
                        minimum_length=0.0,
                        minimum_interstation_distance_in_m=0.0,
                        sanitize=False,  # keep the waveforms when a StationXML request fails: a rerun fetches it
                        **part,
                    ),
                    mseed_storage=os.path.join(
                        out_dir,
                        "waveforms",
                        "{network}.{station}",
                        "{network}.{station}.{location}.{channel}__{starttime}__{endtime}.mseed",
                    ),  # fmt: skip
                    stationxml_storage=os.path.join(out_dir, "responses", "{network}.{station}.xml"),
                )
                remaining = {p: c for p, c in active.items() if not limits[p].limited}
                if remaining.keys() == active.keys():
                    break
                # ObsPy may have discarded overlapping stations at later centres
                # in favour of the now-limited centre. Retry just this batch with
                # the remaining centres; existing waveform files are skipped.
                active = remaining
                downloader = (
                    md.MassDownloader(providers=list(active.values()), configure_logging=False) if active else None
                )
        limited = any(limit.limited for limit in limits.values())
        good, no_xml = write_stations(out_dir, write_empty=limited)
        if no_xml:
            log.warning("waveforms without StationXML for their time, not in stations.csv: %s", ", ".join(no_xml))
        without = sorted(set(listed) - set(good) - set(no_xml))
        if without:
            log.warning("listed stations without waveforms: %s", ", ".join(without))
        if limited:
            message = (
                _limit_message(limits)
                + "; %d stations have waveforms and responses, %d have waveforms only. See %s/stations.csv. "
                "Run the same command %s to resume." % (len(good), len(no_xml), out_dir, _retry_when(limits))
            )
            log.warning(message)
            raise RuntimeError(message)
    finally:
        for added in set(log.handlers) - original_handlers:
            log.removeHandler(added)
            added.close()
    if not good:
        raise ValueError("no station has both waveforms and a StationXML file (see %s/download.log)" % out_dir)
    print("%d of %d stations have waveforms and responses: %s/stations.csv" % (len(good), len(listed), out_dir))
    if no_xml or without:
        print(
            "The same command again requests only what is missing; a centre may list stations whose records another "
            "centre holds (--provider)."
        )
    print(
        "Next: swant init -o my.yaml --raw %s/waveforms --stations %s/stations.csv --response %s/responses --out output%s"
        % (out_dir, out_dir, out_dir, " --wave love" if wave == "love" else "")
    )
    return good
