"""Array phase-velocity spectrum by the frequency-Bessel (F-J) transform (Wang, Wu & Chen 2019).

For a laterally uniform medium and isotropic noise the cross-correlation spectrum of two stations r apart is
C(r, w) ~ J0(w r / c(w)) (Aki 1957).  The F-J spectrum

    I(w, c) = integral C(r, w) J0(w r / c) r dr

is largest where c is the phase velocity of a mode at w.  As in the open-source CC-FJpy (Li et al. 2021) for noise
data, C is the real part of the spectrum of the stacked correlation, and the integral over the pairs is the
trapezoidal rule over the distances in increasing order, the pairs at one distance averaged; double precision.
Every pair with data is used.

Love waves are on the horizontal components, together with Rayleigh waves.  For isotropic noise (Aki 1957; Haney et
al. 2012), with P the power of each wave,

    TT = P_L [J0 - J2](k_L r) + P_R [J0 + J2](k_R r) ,   RR = P_R [J0 - J2](k_R r) + P_L [J0 + J2](k_L r) ,

so that (TT + RR) / 2 = P_L J0(k_L r) + P_R J0(k_R r) and (TT - RR) / 2 = -P_L J2(k_L r) + P_R J2(k_R r).  By the
orthogonality of the Bessel functions of each order, the sum

    integral [(TT + RR) / 2 J0(k r) - (TT - RR) / 2 J2(k r)] r dr = 2 P_L delta(k - k_L) / k

holds the Love waves alone (multicomponent F-J: Hu et al. 2020).  It is computed as the integral of TT J1'(k r) +
RR J1(k r) / (k r), J1'(x) = [J0 - J2](x) / 2 and J1(x) / x = [J0 + J2](x) / 2, and in the Modified F-J with the same
combinations of Y0 and Y2 (Luo et al. 2022).  The spectra then have a last axis of two, TT and RR.
"""

from time import monotonic

import numpy as np
from scipy.signal import find_peaks
from scipy.special import j0, j1, y0, y1

from .signal import branches, refine_peak, runs_of


def spectrum_at(x, lag, f):
    """Real part of the spectrum of the two-sided correlations x [npair, nlag] (lag in s, centred on 0) at the
    frequencies f: the cosine transform (the sine part is the antisymmetric part, not used)."""
    return x.astype(np.float64) @ np.cos(2 * np.pi * np.outer(lag, f))


def causal_spectra_at(x, fs, maxlag, f):
    """Complex one-sided (causal symmetric) cosine + i sine spectrum of two-sided correlations x [npair, 2L+1] at
    frequencies f, for the Modified F-J transform (Xi et al. 2021; CC-FJpy).  The t = 0 sample is weighted by 0.5 so
    that its real part matches spectrum_at."""
    pos, neg = branches(np.asarray(x, np.float64), fs, maxlag)
    sym = 0.5 * (pos + neg)
    t = np.arange(sym.shape[1]) / fs
    w0 = np.ones_like(t)
    w0[0] = 0.5
    sw = sym * w0[None, :]
    c_cos = 2.0 * (sw @ np.cos(2 * np.pi * np.outer(t, f)))
    c_sin = 2.0 * (sw @ np.sin(2 * np.pi * np.outer(t, f)))
    return (c_cos + 1j * c_sin).astype(np.complex128)


def fj_integral(X, r, k, bessel=j0):
    """I(k) = sum over the distances of X J0(k r) r dr (bessel: the function in the place of J0) with the trapezoidal
    weights of the sorted distances r; pairs at the same distance (to 1 mm; a regular array has many) are averaged
    first: the trapezoidal rule needs distinct abscissas, and between equal ones it gives the pairs in the middle no weight, whichever they are."""
    r, inv = np.unique(np.round(np.asarray(r, np.float64), 6), return_inverse=True)
    if len(r) < 2:
        return np.zeros(len(k))
    X = np.bincount(inv, np.asarray(X, np.float64), len(r)) / np.bincount(inv, minlength=len(r))
    w = np.empty(len(r))
    w[1:-1] = 0.5 * (r[2:] - r[:-2])
    w[0], w[-1] = 0.5 * (r[1] - r[0]), 0.5 * (r[-1] - r[-2])
    a = X * r * w
    out = np.zeros(len(k))
    for i0 in range(0, len(r), 2000):  # blocks of pairs: bounded memory
        out += a[i0 : i0 + 2000] @ bessel(np.outer(r[i0 : i0 + 2000], k))
    return out


def _over_x(bessel1):
    """x -> J1(x) / x (or Y1(x) / x); half at x = 0 for J1."""
    return lambda x: bessel1(np.maximum(x, 1e-9)) / np.maximum(x, 1e-9)


def _derivative(bessel0, bessel1):
    """x -> J1'(x) = J0(x) - J1(x) / x (or Y1')."""
    return lambda x: bessel0(x) - _over_x(bessel1)(x)


def _held(neumann):
    """The function of the second kind held at its value at kr = 1 below it."""
    return lambda x: neumann(np.maximum(x, 1.0))


# The functions of the first and of the second kind that multiply the spectra of TT and of RR.  Y1'(x) and Y1(x) / x go as
# +-2 / (pi x^2) towards 0: with r dr the noise of two stations side by side is multiplied by 1 / (k^2 r), without bound
# and growing with the velocity, while the waves on TT and RR, equal at r = 0, cancel.  Held below kr = 1, where the near
# field ends and both are still below 1 like J1' and J1(x) / x, such a pair counts little, as with J0, Y0, J1' and J1(x) / x.
LOVE = (_derivative(j0, j1), _held(_derivative(y0, y1))), (_over_x(j1), _held(_over_x(y1)))


def components(X, kind):
    """Spectra of a single frequency -> (spectra [pair], J, Y) for each term.
    ZR-RZ holds the antisymmetric mixed-component spectrum (ZR - RZ) / 2 (Hu et al. 2020, eqs. 13–16).
    """
    if kind == "ZZ":
        return [(X, j0, y0)]
    if kind == "ZR-RZ":
        return [(X, j1, _held(y1))]
    if kind == "TT":
        return [(X[:, 0], *LOVE[0])]
    if kind == "TT-RR":
        return [(X[:, c], *LOVE[c]) for c in range(2)]
    raise ValueError("unknown F-J correlations: %s" % kind)


def apart(r):
    """The pairs at a distance (km, to 1 mm) above 0: Y0(0) = -inf."""
    return np.round(r, 6) > 0


def mfj_integral(X_cos, X_sin, r, k, bessel=j0, neumann=y0):
    """Modified F-J integral (Xi et al. 2021): Re[integral conj(X_+(r, w)) H0^(1)(k r) r dr] =
    integral (X_cos J0(k r) + X_sin Y0(k r)) r dr with trapezoidal weights after averaging equal distances,
    of the pairs that are apart."""
    r = np.asarray(r, np.float64)
    X_cos = np.asarray(X_cos, np.float64)
    X_sin = np.asarray(X_sin, np.float64)
    valid = apart(r)
    if not np.all(valid):
        r, X_cos, X_sin = r[valid], X_cos[valid], X_sin[valid]
    if len(r) < 2:
        return np.zeros(len(k))
    r, inv = np.unique(np.round(r, 6), return_inverse=True)
    if len(r) < 2:
        return np.zeros(len(k))
    cnt = np.bincount(inv, minlength=len(r))
    Xc = np.bincount(inv, X_cos, len(r)) / cnt
    Xs = np.bincount(inv, X_sin, len(r)) / cnt
    w = np.empty(len(r))
    w[1:-1] = 0.5 * (r[2:] - r[:-2])
    w[0], w[-1] = 0.5 * (r[1] - r[0]), 0.5 * (r[-1] - r[-2])
    ac = Xc * r * w
    as_ = Xs * r * w
    out = np.zeros(len(k))
    for i0 in range(0, len(r), 2000):
        kr = np.outer(r[i0 : i0 + 2000], k)
        out += ac[i0 : i0 + 2000] @ bessel(kr) + as_[i0 : i0 + 2000] @ neumann(kr)
    return out


def stack_spectra(path, rows, freqs, block=2000, analytic=False, key="ccf"):
    """spectrum_at (or causal_spectra_at when analytic=True for Modified F-J) of the stacked correlations of the pairs
    rows (increasing) of stack.h5 -> [len(rows), nfreq], read a block of pairs at a time.  key: the correlations."""
    import h5py

    with h5py.File(path, "r") as h:
        L = (h[key].shape[1] - 1) // 2
        fs = float(h.attrs["fs"])
        if analytic:
            maxlag = float(h.attrs.get("maxlag", L / fs))
            X = np.empty((len(rows), len(freqs)), np.complex128)
            for i0 in range(0, len(rows), block):
                X[i0 : i0 + block] = causal_spectra_at(h[key][rows[i0 : i0 + block]], fs, maxlag, freqs)
        else:
            lag = np.arange(-L, L + 1) / fs
            X = np.empty((len(rows), len(freqs)), np.float64)
            for i0 in range(0, len(rows), block):
                X[i0 : i0 + block] = spectrum_at(h[key][rows[i0 : i0 + block]], lag, freqs)
    return X


def image(X, dist, freqs, c, log=None, kind="ZZ"):
    """max(I(f, c), 0) [nfreq, nc] of the spectra X [npair, nfreq] (or [npair, nfreq, 2], TT and RR, for Love waves;
    stack_spectra, spectrum_at, or causal_spectra_at for Modified F-J when X is complex) of the pairs at distances dist
    (km): the positive main lobes, as Wang et al. (2019), Xi et al. (2021) and CC-FJpy (Li et al. 2021).
    log: a line per tenth of the frequencies, at most one a second."""
    out = np.zeros((len(freqs), len(c)))
    every, last = max(1, len(freqs) // 10), monotonic()
    is_mfj = np.iscomplexobj(X)
    for i, f in enumerate(freqs):
        k = 2 * np.pi * f / c
        val = sum(
            mfj_integral(np.real(x), np.imag(x), dist, k, bessel, neumann)
            if is_mfj
            else fj_integral(x, dist, k, bessel)
            for x, bessel, neumann in components(X[:, i], kind)
        )
        out[i] = np.maximum(val, 0.0)
        if log and (((i + 1) % every == 0 and monotonic() - last >= 1) or i + 1 == len(freqs)):
            last = monotonic()
            log("  F-J spectrum: %d / %d frequencies" % (i + 1, len(freqs)))
    return out


def pick(img, c, freqs, band=None):
    """Largest value of each frequency inside `band` (Hz; None: every frequency) with parabolic sub-grid refinement;
    a peak on the edge of the velocity scan is not a ridge and is not picked.  -> picks (NaN where none)."""
    out = np.full(len(freqs), np.nan)
    c_idx = np.arange(len(c))
    for i, f in enumerate(freqs):
        if band is not None and not (band[0] * (1 - 1e-9) <= f <= band[1] * (1 + 1e-9)):
            continue
        j = int(np.argmax(img[i]))
        if 0 < j < len(c) - 1 and img[i, j] > 0:
            j_ref = refine_peak(img[i], j)
            out[i] = float(np.interp(j_ref, c_idx, c))
    return out


def ridge(img, c, freqs, band, weight):
    """Maximise sum of normalised peak heights minus weight * sum of squared speed steps (km/s).

    The amplitude and continuity objective follows pysismo.pscrosscorr.dispcurve_penaltyfunc.
    Here dynamic programming searches all paths through positive interior F-J peaks.  A row whose peaks all
    cost more than they add is left without a pick (_ridge_path).  A row without peaks breaks the path, so it
    supplies neither a pick nor a constraint across the gap.
    """
    candidates = []
    for f, row in zip(freqs, img):
        if band is not None and not (band[0] * (1 - 1e-9) <= f <= band[1] * (1 + 1e-9)):
            candidates.append([])
            continue
        peaks = find_peaks(row)[0]
        candidates.append(peaks[row[peaks] > 0])

    out = np.full(len(freqs), np.nan)
    for start, end in runs_of([len(j) > 0 for j in candidates]):
        rows = np.arange(start, end)
        out[rows] = _ridge_path(img, c, rows, candidates[start:end], weight)
    return out


def _ridge_path(img, c, rows, candidates, weight, log_freqs=None, required=None):
    """Dynamic programming over the candidate peaks, then parabolic refinement of the selected ridge.

    The steps are between successive picks, and a row may be left without one (NaN), except where `required`
    (one flag per row).  At the lowest frequencies, where the wavelength nears the length of the array, the ridge
    can have no peak in the velocity range; a pick forced there would draw the ridge above it onto weak peaks.
    log_freqs: score the guided ridge (trace) instead, with steps in log velocity per step in log frequency.
    """
    velocity = c if log_freqs is None else np.log(c)
    required = np.zeros(len(rows), bool) if required is None else np.asarray(required)
    scores, back = [], []
    first = 0  # the earliest row the next pick may follow: none beyond a required row
    for k, (i, j) in enumerate(zip(rows, candidates)):
        if log_freqs is None:
            amplitude = img[i, j] / img[i, j].max()
        else:
            amplitude = np.sqrt(img[i, j] / img[i].max())
        best = np.full(len(j), -np.inf if required[:k].any() else 0.0)
        origin = np.full((len(j), 2), -1)
        for m in range(first, k):
            spacing = 1.0 if log_freqs is None else log_freqs[k] - log_freqs[m]
            jumps = velocity[j, None] - velocity[candidates[m]]
            paths = scores[m] - (weight / spacing) * jumps**2
            chosen = np.argmax(paths, axis=1)
            value = paths[np.arange(len(j)), chosen]
            better = value > best
            best[better] = value[better]
            origin[better] = np.c_[np.full(len(j), m), chosen][better]
        scores.append(amplitude + best)
        back.append(origin)
        if required[k]:
            first = k
    k = first + int(np.argmax([s.max() for s in scores[first:]]))
    n = int(np.argmax(scores[k]))
    out = np.full(len(rows), np.nan)
    grid = np.arange(len(c))
    while k >= 0:
        out[k] = np.interp(refine_peak(img[rows[k]], candidates[k][n]), grid, c)
        k, n = back[k][n]
    return out


def trace(img, c, freqs, points, band=None, every_row=False):
    """Find one F-J ridge constrained by all guide points simultaneously.

    Each guide fixes the nearest positive interior peak in the nearest row with peaks. Rows and guides outside `band`
    take no part: without a guide inside there is no ridge (no picks). The score rewards
    the square root of the relative peak height and penalizes the integrated squared slope
    in log frequency and log velocity. Rows without peaks supply no pick or amplitude score.
    Between the guides every row with peaks gets a pick.  Beyond them a row whose peaks all cost more than they add is
    left without one, as in ridge(), unless every_row: at the lowest frequencies the ridge can leave the velocity
    range, and picks forced there drew it off the clear ridge above them.
    -> (picks, where each guide snapped: dicts of its row, peak velocity and number of peaks in the row).
    """
    log_freqs = np.log(freqs)
    rows, candidates = [], []
    for i in np.argsort(freqs):
        peaks = find_peaks(img[i])[0]
        peaks = peaks[img[i, peaks] > 0]
        if not len(peaks):
            continue
        rows.append(i)
        candidates.append(peaks)
    out = np.full(len(freqs), np.nan)
    snapped = []
    if rows:
        log_rows = log_freqs[rows]
        grid = np.arange(len(c))
        lo, hi = band or (0, np.inf)
        lo, hi = lo * (1 - 1e-9), hi * (1 + 1e-9)
        inside = range(*np.searchsorted(freqs[rows], [lo, hi]))
        used = [len(inside) > 0 and bool(lo <= f <= hi) for f, _ in points]
        near = [log_rows[inside.start : inside.stop] if u else log_rows for u in used]
        target_k = [
            int(np.argmin(np.abs(x - np.log(f)))) + u * inside.start for x, u, (f, _) in zip(near, used, points)
        ]
        last = {place: idx for idx, place in enumerate(zip(used, target_k))}
        guided = {k: idx for (u, k), idx in last.items() if u}
        for idx, (f, v) in enumerate(points):
            f, v = float(f), float(v)
            k = target_k[idx]
            row_i = int(rows[k])
            row_f = float(freqs[row_i])
            peaks = candidates[k]
            j = int(peaks[np.argmin(np.abs(c[peaks] - v))])
            peak_c = float(np.interp(refine_peak(img[row_i], j), grid, c))
            snapped.append(
                dict(
                    guide_f=f,
                    guide_c=v,
                    row_f=row_f,
                    peak_c=peak_c,
                    n_peaks=int(len(peaks)),
                    in_band=used[idx],
                    overridden=idx != last[used[idx], k],
                )
            )
        for k, idx in guided.items():
            v = points[idx][1]
            peaks = candidates[k]
            candidates[k] = peaks[[np.argmin(np.abs(c[peaks] - v))]]
        if guided:
            required = np.full(len(rows), every_row)
            required[min(guided) : max(guided) + 1] = True
            part = slice(inside.start, inside.stop)
            out[rows[part]] = _ridge_path(img, c, rows[part], candidates[part], 10.0, log_rows[part], required[part])
    return out, snapped


# the farthest of the nearest points has tricube weight 0: 7 points leave 6 with weight, so that a robust refit can
# weigh an outlier down (with 3, as span 0.3 gives on a band of up to 13 frequencies, a fit interpolates them exactly)
MIN_NEAR = 7


def rlowess(x, y, span=0.3, robust=5):
    """Robust locally weighted linear regression (lowess, Cleveland 1979), as MATLAB's smooth(x, y, span, 'rlowess'):
    each value is a straight line fitted by weighted least squares to its nearest ceil(span n) points, at least MIN_NEAR, with tricube
    weights of the distance; then `robust` refits with bisquare weights of the residuals (zero beyond 6 median
    absolute residuals), which takes isolated outliers out.  As Cleveland's lowest (the lowess of R): a value whose
    neighbours all weigh nothing keeps its own, and where the weighted neighbours are too close in x for a line
    (spread below 0.001 of the range of x) their weighted mean is taken.  The median residual is that of all values,
    so a robust refit can weigh every neighbour of a scattered end of an otherwise smooth curve down to zero."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    k = min(n, max(MIN_NEAR, int(np.ceil(span * n))))
    near = np.argsort(np.abs(x[:, None] - x[None, :]), axis=1, kind="stable")[:, :k]
    tiny = 1e-3 * (x.max() - x.min())
    rw = np.ones(n)
    out = np.empty(n)
    for it in range(robust + 1):
        for i in range(n):
            j = near[i]
            d = np.abs(x[j] - x[i])
            w = (1 - (d / d.max()) ** 3) ** 3 * rw[j] if d.max() > 0 else rw[j]
            if w.sum() <= 0:
                out[i] = y[i]
                continue
            w = w / w.sum()
            dx = x[j] - x[i]
            mean = np.sum(w * dx)
            spread = np.sum(w * (dx - mean) ** 2)
            fit = np.sum(w * y[j])  # the weighted mean, or the line at x[i] below
            if np.sqrt(spread) > tiny:
                fit += np.sum(w * (dx - mean) * y[j]) / spread * (0.0 - mean)
            out[i] = fit
        r = y - out
        mad = np.median(np.abs(r))
        if 6 * mad < 1e-7 * np.mean(np.abs(y)):  # a fit to rounding error (lowest of R): no outlier to weigh down
            break
        u = r / (6 * mad)
        rw = np.where(np.abs(u) < 1, (1 - u**2) ** 2, 0.0)
    return out


def smooth_curve(freqs, picks, span=0.3):
    """The reference from the picks, as GSpecDisp makes its average dispersion curve (Sadeghisorkhani et al. 2018):
    the picks smoothed against period with robust local regression, span 0.3 (GSpecDisp uses the local quadratic,
    rloess; SWANT the local line, rlowess: on a short band a quadratic bends to an outlier at its end); frequencies between picks interpolated (ln f); NaN
    outside the range of the picks (no extrapolation)."""
    ok = np.isfinite(picks)
    if ok.sum() < 3:
        raise RuntimeError("the F-J spectrum gave %d picks; at least 3 are needed for a reference curve" % ok.sum())
    f = freqs[ok]
    s = rlowess(1 / f, picks[ok], span)
    o = np.argsort(f)
    out = np.interp(np.log(freqs), np.log(f[o]), s[o])
    out[(freqs < f.min() * (1 - 1e-9)) | (freqs > f.max() * (1 + 1e-9))] = np.nan
    return out
