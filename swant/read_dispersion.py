"""Read accepted fundamental-mode station-pair velocities; no waveform measurements are inferred."""

import csv
import math
import os
from collections import defaultdict
from pathlib import Path

import numpy as np

from . import config as C
from . import disp_qc, geo, leg_check, stations
from .dispersion import REASONS, runs_of
from .inversion import project as P
from .inversion.dsurf_input import read_control
from .read_correlations import match
from .step import Step

COLUMNS = "sta1 sta2 lon1 lat1 lon2 lat2 dist_km frequency_hz period_s c_kms sigma_kms u_kms u_sigma_kms snr".split()
FLAGS = ("external_c", "external_u")
VELOCITIES = (("c_kms", "sigma_kms"), ("u_kms", "u_sigma_kms"))


def input_paths(cfg):
    path = Path(cfg["dispersion"]["file"])
    if path.suffix.lower() == ".csv":
        return [str(path)]
    control = cfg["dispersion"]["control_file"] or path.with_name("DSurfTomo.in")
    return [str(path), str(control)]


def number(row, name):
    value = row.get(name, "")
    if value is None or not str(value).strip() or str(value).lower() == "nan":
        return None
    ans = float(value)
    if not math.isfinite(ans):
        raise ValueError("%s must be finite" % name)
    return ans


def csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        cols = set(reader.fieldnames or ())
        if not {"sta1", "sta2"} <= cols or not cols & {"period_s", "frequency_hz"} or not cols & {"c_kms", "u_kms"}:
            raise ValueError("%s: need sta1, sta2, period_s or frequency_hz, and c_kms or u_kms" % path)
        native = set(COLUMNS) <= cols and not cols.intersection(FLAGS)
        if cols & {"stretch_c", "stretch_u"}:
            raise ValueError("%s: velocities measured along topography are not supported" % path)
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("%s line %d: wrong number of columns" % (path, reader.line_num))
            yield reader.line_num, row, native


def dsurf_rows(cfg, path, control_path, coords):
    if Path(control_path).with_name("topography.npz").exists():
        raise ValueError("DSurfTomo data with topography.npz are not supported")
    control = read_control(control_path)
    wave = P.WAVES[cfg["data"]["wave"]]
    if control.wave != cfg["data"]["wave"]:
        raise ValueError("%s: wave type does not match data.wave" % control_path)
    names = sorted(coords)
    if len(names) < 2:
        raise ValueError("data.station_file needs at least two stations")
    source = None
    blocks = []
    with open(path) as fh:
        for n, line in enumerate(fh, 1):
            fields = line.split()
            if not fields:
                continue
            try:
                if fields[0] == "#":
                    a, b, k, w, kind = fields[1:]
                    k, w, kind = int(k), int(w), int(kind)
                    if w != wave or kind not in (0, 1):
                        raise ValueError("wave or velocity kind does not match data.wave")
                    periods = control.periods_rc if kind == 0 else control.periods_rg
                    if not 1 <= k <= len(periods):
                        raise ValueError("period index %d is outside the period table" % k)
                    source = (float(b), float(a))
                    period = float(periods[k - 1])
                else:
                    a, b, v = fields
                    if source is None:
                        raise ValueError("receiver before source header")
                    receiver = (float(b), float(a))
                    if not all(math.isfinite(x) for x in (*source, *receiver)):
                        raise ValueError("non-finite station coordinates")
                    blocks.append((n, dict(place=[source, receiver]), period, kind, v))
            except ValueError as exc:
                raise ValueError("%s line %d: %s" % (path, n, exc)) from exc
    if not blocks:
        raise ValueError("%s: no receiver rows" % path)
    indices = match([block[1] for block in blocks], names, coords)
    for (n, place, period, kind, v), (i, j) in zip(blocks, indices):
        if min(i, j) < 0:
            raise ValueError("%s line %d: no station matches coordinates %s" % (path, n, place["place"]))
        # DSurfTomo identifies stations only by position. A coincident station name is ambiguous.
        for k in (i, j):
            site = coords[names[k]]
            if sum(s["lon"] == site["lon"] and s["lat"] == site["lat"] for s in coords.values()) > 1:
                raise ValueError("%s line %d: ambiguous station coordinates" % (path, n))
        yield n, dict(sta1=names[i], sta2=names[j], period_s=period, **{VELOCITIES[kind][0]: v}), False


def station_name(name, coords):
    if name in coords:
        return name
    # A station table without network names can identify a CSV station by its code.
    code = name.split(".")[-1]
    if code in coords and not coords[code]["network"]:
        return code
    matched = [k for k, s in coords.items() if not s["network"] and "." not in name and k.split(".")[-1] == code]
    if len(matched) == 1:
        return matched[0]
    raise ValueError("station %s is not in data.station_file" % name)


def pair_geometry(a, b, coords, row, native):
    """Geodesic distance from the station table, allowing SWANT's documented CSV rounding on native read-back."""
    xy = tuple(coords[name][k] for name in (a, b) for k in ("lon", "lat"))
    if native:
        # Clean writes positions to seven decimals, dispersion to six. Correlations read from SAC use the table itself.
        filed = tuple(number(row, k) for k in ("lon1", "lat1", "lon2", "lat2"))
        if station_name(row["sta1"].strip(), coords) != a:
            filed = filed[2:] + filed[:2]
        for cand in (tuple(float("%.7f" % x) for x in xy), xy):
            if filed == tuple(float("%.6f" % x) for x in cand):
                d = geo.geodesic_km(*cand)[0]
                if number(row, "dist_km") == float("%.4f" % d):
                    return (*cand, d)
    return (*xy, geo.geodesic_km(*xy)[0])


def read(cfg):
    paths = input_paths(cfg)
    path = paths[0]
    coords = stations.read_table(cfg["data"]["station_file"])
    if cfg["dispersion"]["merge"]:
        # The correlation step may have filled network codes absent from the station table.
        from .step import data_dir

        folder = "2_cc" if cfg["correlations"]["folder"] else "1_clean"
        measured = stations.read_csv(data_dir(cfg, folder, "stations_used.csv"))
        for name in measured:
            code = station_name(name, coords)
            if code != name:
                coords[name] = coords.pop(code)
    elif len(paths) == 1 and any(not s["network"] for s in coords.values()):
        aliases = {}
        for line, row, _ in csv_rows(path):
            for key in ("sta1", "sta2"):
                name = row[key].strip()
                code = name.split(".")[-1]
                if "." in name and code in coords and not coords[code]["network"]:
                    if code in aliases and aliases[code] != name:
                        raise ValueError("%s line %d: station code %s has multiple networks" % (path, line, code))
                    aliases[code] = name
        for code, name in aliases.items():
            coords[name] = coords.pop(code)
    omitted = stations.excluded(cfg, coords)
    rows = csv_rows(path) if len(paths) == 1 else dsurf_rows(cfg, *paths, coords)
    result, locations = {}, {}
    reselect = False
    for n, row, native in rows:
        try:
            a, b = sorted(station_name(row[k].strip(), coords) for k in ("sta1", "sta2"))
            if a == b:
                raise ValueError("a station pair must have two different stations")
            t, f = number(row, "period_s"), number(row, "frequency_hz")
            if (t is None and f is None) or (t is not None and t <= 0) or (f is not None and f <= 0):
                raise ValueError("period_s or frequency_hz must be positive")
            # SWANT writes both to six decimals; their independent rounding is allowed.
            if t is not None and f is not None and abs(f * t - 1) > 0.5e-6 * (f + t) + 1e-12:
                raise ValueError("period_s and frequency_hz disagree")
            t = round(t if t is not None else 1 / f, 6)
            if t <= 0:
                raise ValueError("period is below the six-decimal period precision")
            f = f if f is not None else 1 / t
            key = (a, b, t)
            entry = result.get(key)
            if entry is not None and len(paths) == 1:
                raise ValueError("duplicate pair %s/%s at %g s" % (a, b, t))
            if (a, b) not in locations:
                geometry = pair_geometry(a, b, coords, row, native)
                if geometry[-1] <= 0:
                    raise ValueError("station pair has zero distance")
                locations[a, b] = geometry
            if entry is None:
                entry = dict(zip(COLUMNS[:9], (a, b, *locations[a, b], f, t)))
                entry.update({k: None for k in COLUMNS[9:]})
                entry.update(dict.fromkeys(FLAGS, 0))
                result[key] = entry
            found = False
            for (v, sigma), flag in zip(VELOCITIES, FLAGS):
                value = number(row, v)
                if value is None:
                    continue
                found = True
                if entry[v] is not None:
                    raise ValueError("duplicate %s for pair %s/%s at %g s" % (v, a, b, t))
                if not 0 < value <= C.VS_LIMIT:
                    raise ValueError("%s = %g: expected a surface-wave velocity in km/s (check units)" % (v, value))
                error = number(row, sigma)
                if error is not None and error < 0:
                    raise ValueError("%s must be non-negative" % sigma)
                entry[v], entry[sigma] = value, error
                # Preserve SWANT's original frequency selection on a native CSV round trip.
                if FLAGS[0] in row and FLAGS[1] in row and not cfg["dispersion"]["merge"]:
                    entry[flag] = int(bool(number(row, flag)))
                else:
                    reselect |= not native or cfg["dispersion"]["merge"]
                    entry[flag] = 0
            if not found:
                raise ValueError("no c_kms or u_kms in row")
            entry["snr"] = number(row, "snr")
        except (ValueError, TypeError) as exc:
            raise ValueError("%s line %d: %s" % (path, n, exc)) from exc
    if result and not reselect and not any(k in row for k in FLAGS):
        reselect = not P.on_grid_or_empty(np.unique([r["frequency_hz"] for r in result.values()]), 1).all()
    if reselect:
        for entry in result.values():
            for (v, _), flag in zip(VELOCITIES, FLAGS):
                entry[flag] = int(entry[v] is not None)
            entry["frequency_hz"] = 1 / entry["period_s"]
    excluded_pairs = stations.excluded_pairs(cfg, coords)
    result = {
        key: row for key, row in result.items() if not omitted.intersection(key[:2]) and key[:2] not in excluded_pairs
    }
    if not result and not cfg["dispersion"]["merge"]:
        raise ValueError("%s: no dispersion left after station or pair selection" % path)
    return result, coords


def write(path, rows):
    cols = COLUMNS + (list(FLAGS) if any(row.get(k) for row in rows.values() for k in FLAGS) else [])
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, cols, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for key in sorted(rows, key=lambda k: (k[:2], -k[2])):
            row = rows[key]
            values = dict(row)
            for col, fmt in zip(COLUMNS[2:9], ["%.6f"] * 4 + ["%.4f", "%.12g", "%.6f"]):
                values[col] = fmt % row[col]
            writer.writerow(values)


def measured_rows(path):
    with open(path, newline="") as fh:
        rows = {}
        for row in csv.DictReader(fh):
            if row["sta1"] > row["sta2"]:
                for x, y in (("sta1", "sta2"), ("lon1", "lon2"), ("lat1", "lat2")):
                    row[x], row[y] = row[y], row[x]
            key = (row["sta1"], row["sta2"], float(row["period_s"]))
            rows[key] = {k: row[k] if k in ("sta1", "sta2") else number(row, k) for k in COLUMNS}
        return rows


def merge(measured, imported, say):
    """Average the two velocities once at a common (unordered pair, period, kind); keep other observations."""
    differences = defaultdict(list)
    geometry = {key[:2]: {col: r[col] for col in COLUMNS[2:7]} for key, r in measured.items()}
    coords = {r["sta%d" % i]: (r["lon%d" % i], r["lat%d" % i]) for r in measured.values() for i in (1, 2)}
    frequencies = {key[2]: row["frequency_hz"] for key, row in measured.items()}
    for key, row in imported.items():
        row = row.copy()
        row["frequency_hz"] = frequencies.get(key[2], 1 / key[2])
        if key[:2] in geometry:
            row.update(geometry[key[:2]])
        else:
            for i in (1, 2):
                if row["sta%d" % i] in coords:
                    row["lon%d" % i], row["lat%d" % i] = coords[row["sta%d" % i]]
        if key not in measured:
            measured[key] = row.copy()
            continue
        target = measured[key]
        for (v, sigma), flag in zip(VELOCITIES, FLAGS):
            if row[v] is None:
                continue
            if target[v] is None:
                target[v], target[sigma] = row[v], row[sigma]
            else:
                differences[v, key[2]].append(row[v] - target[v])
                target[v] = (target[v] + row[v]) / 2
                target[sigma] = None  # uncertainties from different measurement methods are not interchangeable
            target[flag] = 1
        target["snr"] = None  # the combined estimate has no waveform SNR
    for (v, t), diff in sorted(differences.items()):
        say(
            "overlap %s %.6g s: imported minus measured, %d pairs, median %.6g, SD %.6g km/s"
            % (v, t, len(diff), np.median(diff), np.std(diff))
        )
    if not differences:
        say("no common station pair, period and velocity kind in the two sources")
    return measured


def quality(cfg, rows, say):
    d = cfg["disp"]
    lo, hi = cfg["data"]["velocity_range_kms"]
    for kind, (v, err) in zip(P.KINDS, VELOCITIES):
        values = [r for r in rows.values() if r[v] is not None]
        if not values:
            say("imported: no %s velocities" % kind)
            continue
        periods = sorted({r["period_s"] for r in values})
        by = defaultdict(set)
        for r in values:
            by[r["sta1"], r["sta2"]].add(r["period_s"])
        pairs = {key: len(ps) for key, ps in by.items()}
        say(
            "imported %s: %d values, %d pairs, %d periods, %d outside data.velocity_range_kms; %d without reported uncertainty"
            % (
                kind,
                len(values),
                len(pairs),
                len({r["period_s"] for r in values}),
                sum(not lo <= r[v] <= hi for r in values),
                sum(r[err] is None for r in values),
            )
        )
        if kind == "phase":
            short = sum(r["dist_km"] < d["min_wavelengths"] * r["period_s"] * r[v] for r in values)
            say("  %d phase values on paths shorter than disp.min_wavelengths (diagnostic only)" % short)
        else:
            with_phase = [r for r in values if r["c_kms"] is not None]
            short = sum(r["dist_km"] < d["group_min_wavelengths"] * r["period_s"] * r["c_kms"] for r in with_phase)
            say(
                "  %d of %d group values with phase velocity on paths shorter than disp.group_min_wavelengths "
                "(observed phase used instead of a reference); %d without phase velocity"
                % (short, len(with_phase), len(values) - len(with_phase))
            )
        longest = [max((b - a for a, b in runs_of(np.isin(periods, list(ps)))), default=0) for ps in by.values()]
        say(
            "  %d pairs with fewer than disp.min_points values; %d with no run of that length on the supplied periods; "
            "continuity on the original measurement grid is unknown"
            % (sum(n < d["min_points"] for n in pairs.values()), sum(n < d["min_points"] for n in longest))
        )
        reported_snr = [r["snr"] for r in values if r["snr"] is not None]
        say(
            "  %d of %d reported SNR values below disp.snr_min; %d without reported SNR"
            % (sum(s < d["snr_min"] for s in reported_snr), len(reported_snr), len(values) - len(reported_snr))
        )
        if kind == "phase" and d["tomographic_qc"]:
            by_period = defaultdict(list)
            for r in values:
                by_period[r["period_s"]].append(r)
            bad = 0
            for t, observations in by_period.items():
                geometry = {k: np.array([r[k] for r in observations]) for k in COLUMNS[2:6]}
                dist = np.array([r["dist_km"] for r in observations])
                c = np.array([r[v] for r in observations])[:, None]
                m = dict(c=c, reason=np.zeros(c.shape, np.int32), snr=np.ones(c.shape))
                disp_qc.reject_phase_outliers(m, geometry, dist, [1 / t], 1)
                bad += int(np.count_nonzero(m["reason"] & REASONS["tomographic_residual"]))
            say(
                "  %d phase values flagged by the existing spatial residual test (diagnostic only; "
                "skips periods with insufficient redundant paths)" % bad
            )
        elif kind == "group":
            say("  spatial residual test is for phase velocities")
    say("Imported velocities are assumed quality controlled; range, short paths and counts above are diagnostics.")
    say(
        "SNR and errors, when supplied, are kept; waveform SNR, jackknife, reference and phase-cycle QC "
        "of the original measurements cannot be repeated. Whole-cycle errors cannot be ruled out."
    )
    say(
        "Spatial consistency can also be examined from period maps and inversion residuals; no extra rejection is applied."
    )


def finish(cfg, step, imported, coords):
    quality(cfg, imported, step.say)
    if cfg["dispersion"]["merge"]:
        measured = measured_rows(step.path("dispersion.csv"))
        write(step.path("measured_dispersion.csv"), measured)
        write(step.path("imported_dispersion.csv"), imported)
        rows = merge(measured, imported, step.say)
    else:
        rows = imported
        # Results of a previous waveform run must not be mistaken for evidence about the imported data.
        for name in (
            "fj.h5",
            "measurements.h5",
            "reference.csv",
            "median_vs_reference.csv",
            "rejections.csv",
            "reference_check.csv",
            "measured_dispersion.csv",
            "imported_dispersion.csv",
        ):
            if os.path.exists(step.path(name)):
                os.remove(step.path(name))
    write(step.path("dispersion.csv"), rows)
    checks = leg_check.table(*leg_check.of_rows(rows.values()))
    leg_check.write_csv(step.path("two_leg_check.csv"), checks)
    leg_check.report(checks, step.say, leg_check.IMPORTED)
    names = {name for key in rows for name in key[:2]}
    stations.write_csv(step.path("stations_used.csv"), {name: coords[name] for name in names})
    step.number("imported dispersion rows", len(imported))
    step.number("output dispersion rows", len(rows))


def run(cfg, imported, coords):
    with Step(cfg, "3_disp", ["data", "disp", "dispersion", "cores"]) as step:
        finish(cfg, step, imported, coords)
        step.draw()
