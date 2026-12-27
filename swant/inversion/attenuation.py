"""The dispersion that anelastic attenuation adds to the measured velocities, taken out before the inversion (inv.qs).

In a layer of quality factor Q (constant with frequency) the wave speeds grow with frequency (Liu et al. 1976; Kanamori
& Anderson 1977),

    V(f) = V(f0) (1 + e),    e = ln(f / f0) / (pi Q),

and f0 (inv.qs_reference_hz) is the frequency the resulting Vs refers to.  Where e is the same in every layer and for P
and S waves, all speeds are multiplied by 1 + e at the frequency f; with the frequency divided by the same number the
wavelengths, and with them the wave equation, stay what they were.  With f' = f / (1 + e), exactly,

    c(f) = (1 + e) c0(f'),    U(f) = (1 + e) U0(f') / (1 - s / (1 + e)),    s = de / d ln f,

c0 and U0 the velocities of the elastic medium whose speeds are V(f0).  So a velocity measured at f is inverted as the
elastic one at f': the forward calculation, its derivatives and every later step stay as they are.

A Q that changes with depth enters by the mean of 1 / Q that the wave sees at that period, weighted with the
sensitivity of its phase velocity in the 1-D starting model, dc / dln Vs of the depth nodes (first order).  The Q of P
waves is taken equal to that of S waves; Rayleigh waves hardly depend on it.
"""

import numpy as np

from ..config import ConfigError
from ..periods import by_period, told
from .dsurf_kernels import depth_kernels
from .project import KINDS
from .start_model import MINTHK

ROUNDS = 5  # of the 1-D inversion, at most
DLNF = 0.02  # step in ln f of the change of the mean 1 / Q
SETTLED = 1e-3  # relative change of the mean 1 / Q at which they end


def mean_loss(qs, depths, vs, periods, wave, vp_vs=0.0):
    """The mean of 1 / Q that the wave of each period sees in the node model vs, and its change with ln f [2, periods];
    qs: a number, or [[depth_km, Q], ...], linear in between."""
    q = np.array([[0.0, qs]] if np.isscalar(qs) else qs, float)
    column = np.asarray(vs, float)[:, None, None]

    def seen(step):
        t, back = np.unique(np.asarray(periods) * np.exp(-step), return_inverse=True)
        k = depth_kernels(depths, column, t, MINTHK, interior_only=False, vp_vs=vp_vs, wave=wave).vs[:, 0, 0] * vs
        return (k @ (1 / np.interp(depths, *q.T)) / k.sum(axis=1))[back]

    return np.array([seen(0.0), (seen(DLNF) - seen(-DLNF)) / (2 * DLNF)])


def elastic(periods, velocities, group, loss, reference_hz):
    """Periods and velocities (phase, or group where group is True) of the elastic medium whose wave speeds are those at
    reference_hz, from the measured ones; loss: mean_loss at the periods."""
    lnf = -np.log(periods * reference_hz)
    grown = 1 + loss[0] / np.pi * lnf  # 1 + e
    slope = (loss[0] + loss[1] * lnf) / np.pi  # de / d ln f
    bad = (grown <= 0) | (group & (grown <= slope))
    if bad.any():
        raise ConfigError(
            "inv.qs, inv.qs_reference_hz: no elastic velocity at %s: the attenuation is too strong for the dispersion "
            "law 1 + ln(f / f0) / (pi Q) so far below f0 = %g Hz. Use a higher Q or a reference frequency in the band"
            % (
                ", ".join(
                    "%s, Q %.3g" % (told(1 / t, by_period(1 / periods)), 1 / v)
                    for t, v in zip(periods[bad], loss[0][bad])
                ),
                reference_hz,
            )
        )
    return periods * grown, velocities / grown * np.where(group, 1 - slope / grown, 1.0)


def start_model(periods, velocities, group, invert, qs, reference_hz, depths, wave, vp_vs):
    """The starting model that invert (start_model.invert1d of periods and velocities) finds for the elastic velocities,
    and its velocities with attenuation.  The mean 1 / Q depends on the model: a few rounds."""
    loss = np.zeros((2, len(periods)))
    loss[0] = 1 / np.mean(qs if np.isscalar(qs) else np.array(qs, float)[:, 1])
    for _ in range(ROUNDS):
        t, v = elastic(periods, velocities, group, loss, reference_hz)
        vs, pred, _ = invert(t, v)
        before, loss = loss, mean_loss(qs, depths, vs, periods, wave, vp_vs)
        if np.abs(loss - before)[0].max() < SETTLED * loss[0].max():
            break
    return vs, pred * velocities / v


def correct(recs, periods, vs, qs, reference_hz, depths, wave, vp_vs):
    """Puts the elastic velocities into the records of project.records -> (their periods, {measured period (text): mean Q})."""
    every = np.array(sorted({t for ts in periods.values() for t in ts}))
    loss = dict(zip(every, mean_loss(qs, depths, vs, every, wave, vp_vs).T))
    new, code, out = {}, {}, {}
    for kind, ts in periods.items():
        t, factor = elastic(np.array(ts), 1.0, kind == "group", np.array([loss[q] for q in ts]).T, reference_hz)
        out[kind] = [round(float(q), 6) for q in t]
        new.update({(kind, q): f for q, f in zip(ts, factor)})
        code.update({(KINDS[kind][1], n + 1): (kind, q) for n, q in enumerate(ts)})
    for r in recs:
        r["index"] = {k: float(v * new[code[k]]) for k, v in r["index"].items()}
        r["values"] = {k: float(v * new[k]) for k, v in r["values"].items()}
    return out, {"%.4g" % t: round(float(1 / q[0]), 1) for t, q in loss.items()}
