"""stack.h5, the result of step 2 (swant cc): the stacked correlations of every pair with their spectral lines, notches
and geometry, whether they were computed from records (swant.correlate) or read from files (swant.read_correlations)."""

import json
import os

import h5py
import numpy as np

from .spectral_lines import apply_notches, median_spectrum, report_spectral_lines, spectral_diagnostics


def pair_table(names, coords, iu, ju, dist, az):
    """The datasets of the pairs (names[iu], names[ju])."""
    out = {"sta1": np.array([names[i] for i in iu], "S"), "sta2": np.array([names[j] for j in ju], "S")}
    for key, idx in (("1", iu), ("2", ju)):
        out["lon" + key] = np.array([coords[names[i]]["lon"] for i in idx])
        out["lat" + key] = np.array([coords[names[i]]["lat"] for i in idx])
    return out | {"dist_km": dist, "az_deg": az}


def table(path, header, columns):
    np.savetxt(path, np.c_[tuple(columns)], fmt="%.6g", delimiter=",", header=header, comments="")


def write(cfg, step, ccf, rr, cnt, weights, pairs, days, attrs, cross=None):
    """Report the spectral lines of the correlations ccf [pair, lag], apply cc.notch_hz to them and to rr (the
    radial-radial ones of Love waves, or None) and write stack.h5, spectrum.csv (the median amplitude spectrum of the
    pairs and its background) and spectral_lines.csv.  cnt [pair]: segments (0: no data); weights: those of the robust
    stack or None; pairs: pair_table; days: the file names of the sub-stacks; attrs: the settings."""
    fs, valid = attrs["fs"], cnt > 0
    freqs, med, bg, lines = spectral_diagnostics(ccf[valid], fs, attrs["fmin"], attrs["fmax"])
    notches = [(float(fc), float(hw)) for fc, hw in (cfg["cc"]["notch_hz"] or [])]
    report_spectral_lines(step, lines, freqs[1] - freqs[0], notches)
    if notches:
        ccf = apply_notches(ccf, fs, notches)
        rr = apply_notches(rr, fs, notches) if rr is not None else rr
        step.say(
            "zero-phase notches applied (%d): %s"
            % (len(notches), ", ".join("%.3g+-%.2g Hz" % (fc, hw) for fc, hw in notches))
        )
        step.number("notches_hz", [[round(fc, 4), round(hw, 4)] for fc, hw in notches])
    after = median_spectrum(ccf[valid]) if notches else np.full(freqs.size, np.nan)
    table(step.path("spectrum.csv"), "frequency_hz,median,background,median_after_notches", (freqs, med, bg, after))
    table(
        step.path("spectral_lines.csv"), "frequency_hz,half_width_hz,ratio_to_background", np.reshape(lines, (-1, 3)).T
    )
    with h5py.File(step.path("stack.h5.tmp"), "w") as h:
        spectrum = h.create_group("spectrum")
        spectrum["frequency_hz"] = freqs
        spectrum["median_before"] = med
        spectrum["background"] = bg
        spectrum["lines"] = np.asarray(lines).reshape(-1, 3)
        if notches:
            spectrum["median_after"] = after
        h["ccf"] = ccf
        if rr is not None:
            h["ccf_rr"] = rr
        if cfg["data"]["wave"] == "love":
            h.attrs["wave"] = "love"
        if cross is not None:
            zr, rz, count_cross = cross
            h["ccf_zr"] = apply_notches(zr, fs, notches) if notches else zr
            h["ccf_rz"] = apply_notches(rz, fs, notches) if notches else rz
            h["count_cross"] = count_cross
        h["count"] = cnt
        if weights is not None:
            h["weights"] = weights  # [sub-stack of the days in order, pair]: count x weight of the robust stack
        for key, value in pairs.items():
            h[key] = value
        h["days"] = np.array(days, "S")
        h.attrs.update(attrs)
        h.attrs["notches_hz"] = json.dumps(notches)
    os.replace(step.path("stack.h5.tmp"), step.path("stack.h5"))
