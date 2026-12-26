"""Spectral lines of machinery in the correlations (swant cc): detection on the median spectrum, the suggested notches,
and the zero-phase notches of cc.notch_hz."""

import numpy as np


def median_spectrum(ccf):
    """Median FFT amplitude of the correlations, over at most about 4000 of them (evenly spaced)."""
    ccf = np.atleast_2d(ccf)
    sub = ccf[:: max(1, len(ccf) // 4000)]
    return np.median(np.abs(np.fft.rfft(sub.astype(np.float64), axis=1)), axis=0)


def spectral_diagnostics(ccf, fs, fmin, fmax, ratio_min=4.0):
    """Frequency grid, median amplitude, running median background and lines of the unnotched stack.  The background
    window is 0.5 Hz, or fmin where that is less: a long-period band lies within 0.5 Hz as a whole."""
    from scipy.ndimage import maximum_filter1d, median_filter

    ccf = np.atleast_2d(ccf)
    med = median_spectrum(ccf)
    freqs = np.fft.rfftfreq(ccf.shape[1], 1.0 / fs)
    df = freqs[1] - freqs[0]
    bg_hz = min(0.5, fmin)
    w = max(9, int(round(bg_hz / df)))
    if w % 2 == 0:
        w += 1
    bg = median_filter(med, size=w)
    inside = (freqs >= fmin * 1.15) & (freqs <= fmax * 0.92)
    # A strong line and its shoulders can fill much of the median window.
    # Exclude windows containing an initially detected bin and interpolate the
    # background from the neighbouring windows, correcting only upward bias.
    seed = inside & (med >= ratio_min * np.maximum(bg, 1e-30))
    masked = maximum_filter1d(seed, size=w)
    if masked.any() and not masked.all():
        bg[masked] = np.minimum(bg[masked], np.interp(freqs[masked], freqs[~masked], bg[~masked]))
    ratio = med / np.maximum(bg, 1e-30)
    idx = np.flatnonzero(inside & (ratio >= ratio_min))
    lines = []
    if ccf.shape[1] >= 16 and idx.size:
        gap = max(1, int(round(0.12 * bg_hz / df)))
        # Peaks separated by a return below the shoulder threshold need
        # separate stopbands, even when their detection bins are close.
        below = np.cumsum(ratio < 2)
        groups = np.split(idx, np.where((np.diff(idx) > gap) | (np.diff(below[idx]) > 0))[0] + 1)
        for g in groups:
            pk = g[int(np.argmax(ratio[g]))]
            fc = float(freqs[pk])
            left = right = pk
            while left > 0 and ratio[left] >= 2:
                left -= 1
            while right < len(freqs) - 1 and ratio[right] >= 2:
                right += 1
            hw = float(max(df, fc - freqs[left], freqs[right] - fc))
            lines.append((fc, hw, float(ratio[pk])))
    return freqs, med, bg, lines


def detect_spectral_lines(ccf, fs, fmin, fmax, ratio_min=4.0):
    """Coherent narrowband spectral spikes in the stacked correlations -> [(fc_Hz, half_width_Hz, ratio), ...]."""
    ccf = np.atleast_2d(ccf)
    if ccf.shape[0] == 0 or ccf.shape[1] < 16:
        return []
    return spectral_diagnostics(ccf, fs, fmin, fmax, ratio_min)[-1]


def _suggest_notch(fc, hw, dec):
    """(centre, half-width) rounded to dec decimals so that the rounded band still covers fc +- hw."""
    fc_r = round(float(fc), dec)
    return fc_r, np.ceil((hw + abs(fc - fc_r)) * 10**dec) / 10**dec


def report_spectral_lines(step, lines, df, notches):
    dec = max(0, int(np.ceil(-np.log10(df))) + 1)  # a tenth of the frequency spacing

    def fmt_f(x):
        return ("%.*f" % (dec + 2, x)).rstrip("0").rstrip(".")

    step.say("stack spectrum frequency spacing: %.6g Hz (approximately 1 / (2 x maxlag))" % df)
    coverage = []
    for fc, hw, ratio in lines:
        if notches:
            covering = [(f, w) for f, w in notches if abs(fc - f) <= w]
            best = max(covering, key=lambda nw: nw[1] - abs(fc - nw[0])) if covering else None
            covered = best is not None and (best[1] - abs(fc - best[0])) >= hw
        else:
            covering, best, covered = [], None, False
        coverage.append((covering, best, covered))
    uncovered = sum(1 for _, _, ok in coverage if not ok)
    if lines:
        if not notches:
            step.say(
                "WARNING: %d narrowband spectral line(s) detected in the unnotched stack; inspect data/spectral_lines.csv"
                % len(lines)
            )
        elif uncovered == 0:
            step.say(
                "%d narrowband spectral line(s) detected before notches (all covered by cc.notch_hz); "
                "inspect data/spectral_lines.csv" % len(lines)
            )
        else:
            step.say(
                "WARNING: %d narrowband spectral line(s) detected before notches "
                "(%d not fully covered by cc.notch_hz); inspect data/spectral_lines.csv" % (len(lines), uncovered)
            )
    for (fc, hw, ratio), (covering, best, covered) in zip(lines, coverage):
        if notches and covered:
            f, w = best
            step.say(
                "  %.6g Hz: %.2fx background, suggested half-width %.6g Hz; covered by [%s, %s] Hz"
                % (fc, ratio, hw, fmt_f(f - w), fmt_f(f + w))
            )
            continue
        step.say("  %.6g Hz: %.2fx background, suggested half-width %.6g Hz" % (fc, ratio, hw))
        if notches:
            sug_str = "[%s, %s]" % (fmt_f(fc - hw), fmt_f(fc + hw))
            if not covering:
                step.say(
                    "    WARNING: %.6g Hz is not covered by a configured notch stopband (suggested %s Hz)"
                    % (fc, sug_str)
                )
            else:
                cfg_str = ", ".join("[%s, %s]" % (fmt_f(f - w), fmt_f(f + w)) for f, w in covering)
                if max(w for _, w in covering) < hw:
                    step.say(
                        "    WARNING: %.6g Hz: configured half-width %.6g Hz is narrower than suggested "
                        "(suggested %s Hz, configured %s Hz)" % (fc, max(w for _, w in covering), sug_str, cfg_str)
                    )
                else:
                    step.say(
                        "    WARNING: %.6g Hz: configured stopbands do not cover the suggested band "
                        "(suggested %s Hz, configured %s Hz)" % (fc, sug_str, cfg_str)
                    )
    suggested = [_suggest_notch(fc, hw, dec) for fc, hw, _ in lines]
    step.say("cc.notch_hz: [%s]" % ", ".join("[%.*f, %.*f]" % (dec, fc_r, dec, hw_r) for fc_r, hw_r in suggested))
    if lines and (not notches or uncovered > 0):
        step.say(
            "Review the suggested bands in data/spectral_lines.csv, edit cc.notch_hz if desired and run swant cc again."
        )


def apply_notches(ccf, fs, notches):
    """Zero-phase raised-cosine notches at [(fc_Hz, half_width_Hz), ...] on the last axis of ccf."""
    if not notches:
        return ccf
    x = np.asarray(ccf)
    n = x.shape[-1]
    freqs = np.fft.rfftfreq(n, 1.0 / fs)
    w = np.ones(freqs.size, np.float64)
    for fc, hw in notches:
        d = np.abs(freqs - float(fc))
        hw = float(hw)
        w = np.where(d <= hw, 0.0, w)
        trans = (d > hw) & (d < 1.5 * hw)
        w = np.where(trans, w * 0.5 * (1.0 - np.cos(np.pi * (d - hw) / (0.5 * hw))), w)
    out = np.fft.irfft(np.fft.rfft(x.astype(np.float64), axis=-1) * w, n=n, axis=-1)
    return out.astype(x.dtype, copy=False)
