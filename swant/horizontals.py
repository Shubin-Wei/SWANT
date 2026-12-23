"""The two horizontal components of Love-wave work (data.wave: love): the two channels of each station and their
azimuths, north and east from them, and the rotation of a pair's correlations to its transverse and radial directions.

Azimuth of a channel (degrees clockwise from north, the positive direction of its motion), the first source that has
it: the response files (data.response, StationXML azimuth, epoch by epoch), the SAC header cmpaz, a channel code
ending in N (0) or E (90).  Codes ending in 1 or 2 say nothing about the direction (SEED manual), and swant clean stops
when nothing else does.
"""

import fnmatch
from collections import defaultdict

import numpy as np

from . import geo
from . import records as R

NAMED = {"N": 0.0, "E": 90.0}
MIN_ANGLE = 30.0  # degrees between the two channels: closer, north and east amplify their noise twofold and more


# ------------------------------------------------------------------------------------------------ the two channels
def match(rows, table, channels, exclude=()):
    """Records of each table station on two horizontal channels of one sensor (the same location, sampling rate and
    channel code but its last letter) -> (first {name: rows}, second {name: rows}, notes, unused), first and unused as
    swant.records.match."""
    second = defaultdict(list)
    for r in rows:
        if fnmatch.fnmatch(r["channel"], channels[1]):
            second[_sensor(r)].append(r)
    alone = [r for r in rows if fnmatch.fnmatch(r["channel"], channels[0]) and _sensor(r) not in second]
    skip = {id(r) for r in alone}
    what = "%s and %s" % tuple(channels)
    first, notes, unmatched = R.match([r for r in rows if id(r) not in skip], table, channels[0], exclude, what)
    if alone:
        codes = sorted({"%s.%s" % (r["network"], r["station"]) for r in alone})
        notes.append("records of one horizontal channel only (not used): %s" % ", ".join(codes))
    other = {}
    for name, got in first.items():
        found = second[_sensor(got[0])]
        hours = defaultdict(float)
        for r in found:
            hours[r["channel"]] += r["end"] - r["start"]
        channel = max(hours, key=hours.get)
        other[name] = R.within_place([r for r in found if r["channel"] == channel], got[0])
    lost = sorted(n for n in first if not other[n])
    for name in lost:
        unmatched[name] = ("no %s records in the station table times" % channels[1], first.pop(name))
        del other[name]
    return first, other, notes, unmatched


def _sensor(r):
    return r["network"], r["station"], r["location"], r["channel"][:-1], r["fs"]


# ----------------------------------------------------------------------------------------------------- north and east
def _epochs(rows, inv):
    """Epochs of the channel in the response files -> [(start, end, azimuth or None)] (timestamps)."""
    if inv is None:
        return []
    r = rows[0]
    sel = inv.select(network=r["network"], station=r["station"], location=r["location"], channel=r["channel"])
    return [
        (
            ch.start_date.timestamp if ch.start_date else -np.inf,
            ch.end_date.timestamp if ch.end_date else np.inf,
            ch.azimuth,
        )
        for net in sel
        for sta in net
        for ch in sta
    ]


def azimuths(rows, inv, t0, n, fs):
    """Azimuth (degrees) of a channel at the n samples from t0; NaN where no source gives it."""
    out = np.full(n, NAMED.get(rows[0]["channel"][-1], np.nan))
    for r in sorted(rows, key=lambda r: r["start"]):
        if r["cmpaz"] != "":
            out[_samples(r["start"], r["end"], t0, n, fs)] = r["cmpaz"]
    for start, end, azimuth in _epochs(rows, inv):
        if azimuth is not None:
            out[_samples(start, end, t0, n, fs)] = azimuth
    return out


def _samples(start, end, t0, n, fs):
    a, b = (int(np.clip(np.ceil((t - t0) * fs), 0, n)) for t in (start, end))
    return slice(a, b)


RESPONSE, SAC, NAME = "the response file", "SAC cmpaz", "the channel name"


def azimuth_sources(rows, inv):
    """The azimuths of a channel over its records and where each comes from (azimuths) -> [(azimuth, source)]; the
    azimuth is NaN where no source gives it."""
    epochs = [e for e in _epochs(rows, inv) if e[2] is not None]
    out = []
    for r in rows:
        own = (r["cmpaz"], SAC) if r["cmpaz"] != "" else (NAMED.get(r["channel"][-1], np.nan), NAME)
        for t in [r["start"]] + [t for a, b, _ in epochs for t in (a, b) if r["start"] < t < r["end"]]:
            given = [azimuth for a, b, azimuth in epochs if a <= t < b]
            out.append((given[-1], RESPONSE) if given else own)
    return list(dict.fromkeys(out))


def orientation(first, second, inv):
    """-> ({station: columns of stations_used.csv}, lines for the log): the azimuths of both channels, their sources,
    and a warning for the stations whose channel codes are all that tells the direction."""
    table, by_source = {}, defaultdict(list)
    for name in sorted(first.keys() & second.keys()):
        pair = [azimuth_sources(rows[name], inv) for rows in (first, second)]
        sources = " and ".join(sorted({source for got in pair for _, source in got}))
        table[name] = dict(
            azimuths="+".join("/".join("%g" % azimuth for azimuth, _ in got) for got in pair), azimuth_source=sources
        )
        by_source[sources].append(name)
    lines = [
        "azimuths of the horizontal channels from %s: %d stations" % (source, len(names))
        for source, names in sorted(by_source.items())
    ]
    named = sorted(n for source, names in by_source.items() if NAME in source for n in names)
    if named:
        lines.append(
            "WARNING: no azimuth is given for %d stations; their channels ending in N and E are taken as true north and "
            "east: %s%s. Wrong azimuths mix Rayleigh into Love waves. Give measured ones as the channel azimuths of a "
            "StationXML file (data.response); instruments set by compass point to magnetic north: add the declination"
            % (len(named), ", ".join(named[:20]), " ..." if len(named) > 20 else "")
        )
    return table, lines


def without_azimuth(first, second, inv):
    """Stations with a channel whose azimuth no source gives for some of its records, as 'NAME CHANNEL'."""
    out = []
    for name in sorted(first):
        for rows in (first[name], second[name]):
            named = rows[0]["channel"][-1] in NAMED
            known = any(azimuth is not None for _, _, azimuth in _epochs(rows, inv))
            if not (named or known or all(r["cmpaz"] != "" for r in rows)):
                out.append("%s %s" % (name, rows[0]["channel"]))
    return out


def north_east(a, b, az_a, az_b):
    """Records a, b [n] of motion along the azimuths az_a, az_b (degrees, [n] or scalar) -> (north, east) [2, n]:
    a = N cos(az_a) + E sin(az_a) and the same for b, solved for N and E; the two need not be at right angles."""
    pa, pb = np.radians(az_a), np.radians(az_b)
    det = np.sin(pb - pa)
    if np.min(np.abs(det)) < np.sin(np.radians(MIN_ANGLE)):
        raise R.DataError("the azimuths of the two horizontal channels are less than %g degrees apart" % MIN_ANGLE)
    return np.stack([(a * np.sin(pb) - b * np.sin(pa)) / det, (b * np.cos(pa) - a * np.cos(pb)) / det])


# --------------------------------------------------------------------------------------------- transverse and radial
COMPONENTS = ((0, 0), (0, 1), (1, 0), (1, 1))  # of the two stations: NN, NE, EN, EE (north 0, east 1)


def rotation(lon1, lat1, lon2, lat2):
    """Weights [2, 4, pair] of the correlations COMPONENTS in TT and RR (Lin et al. 2008, eq. 1).  R points along the
    geodesic from station 1 to station 2 at both stations, T 90 degrees clockwise from it: the azimuth is each
    station's own, theta at station 1 and the back azimuth + 180 degrees at station 2."""
    theta = np.radians(geo.geodesic_km(lon1, lat1, lon2, lat2)[1])
    psi = np.radians(geo.geodesic_km(lon2, lat2, lon1, lat1)[1]) + np.pi
    radial = [np.stack([np.cos(a), np.sin(a)]) for a in (theta, psi)]  # weights of north and east
    transverse = [np.stack([-np.sin(a), np.cos(a)]) for a in (theta, psi)]
    return np.stack([[d[0][i] * d[1][j] for i, j in COMPONENTS] for d in (transverse, radial)])
