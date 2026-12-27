"""swant.inversion.attenuation against velocities calculated with the wave speeds of every layer at each frequency."""

import numpy as np
import pytest

from swant import config
from swant.inversion import attenuation as A
from swant.inversion import start_model as S
from swant.inversion.dsurf_disp96 import _DC_FINE, _surfdisp96_with_phase, brocher, refine
from swant.step import summary_text

Z = np.array([0, 0.05, 0.1, 0.2, 0.4, 0.8, 1.5])
VS = np.array([0.5, 0.8, 1.0, 1.4, 2.0, 2.6, 3.0])
T = np.array([0.2, 0.3, 0.5, 1.0, 1.6])
RAMP = [[0, 10], [1, 60]]


def measured(qs, wave, group=False):
    """Velocities at T of the layers of the node model, Vs that at 1 Hz."""
    vs = VS.astype(np.float32)
    vp, rho = brocher(vs)
    n, *layers = refine(np.float32(3), Z.astype(np.float32), vp, vs, rho)
    h, vp, vs, rho = (np.float64(x) for x in layers)
    q = np.interp(np.cumsum(h) - h / 2, *np.array([[0, qs]] if np.isscalar(qs) else qs, float).T)

    def phase(t):
        grown = 1 - np.log(t) / (np.pi * q)
        c, cb, cg = np.zeros((3, 1))
        rows = [np.array(x, np.float32) for x in (h, vp * grown, vs * grown, rho)]
        _surfdisp96_with_phase(*rows, n, np.array([t]), cg, c, cb, 0, _DC_FINE, wave == "love")
        return cg[0]

    c = np.array([phase(t) for t in T])
    if not group:
        return c
    step = 5e-3  # d omega / d k
    w = 2 * np.pi / T
    return np.array([2 * a * step / (a * (1 + step) / phase(t / (1 + step)) - a * (1 - step) / phase(t / (1 - step)))
                     for a, t in zip(w, T)])  # fmt: skip


@pytest.mark.parametrize("wave", ["rayleigh", "love"])
@pytest.mark.parametrize(
    "qs, group, left", [(20, False, 3e-5), (20, True, 3e-4), (RAMP, False, 2e-3), (RAMP, True, 3e-3)]
)
def test_the_velocities_become_those_of_the_elastic_layers(wave, qs, group, left):
    v = measured(qs, wave, group)
    loss = A.mean_loss(qs, Z, VS, T, wave)
    t, elastic = A.elastic(T, v, group, loss, 1.0)
    np.testing.assert_allclose(elastic, S.velocity(Z, VS, t, group, wave=wave), rtol=left)
    assert abs(v / S.velocity(Z, VS, T, group, wave=wave) - 1).max() > 0.03  # what it was before


def test_the_starting_model_and_the_records_lose_the_attenuation():
    c = measured(20, "rayleigh")

    def invert(t, v):  # the model whose velocities these are
        np.testing.assert_allclose(v, S.velocity(Z, VS, t, False), rtol=3e-5)
        return VS, v, None

    vs, pred = A.start_model(T, c, np.zeros(T.size, bool), invert, 20, 1.0, Z, "rayleigh", 0.0)
    np.testing.assert_allclose(pred, c)
    recs = [{"index": {(0, n + 1): x for n, x in enumerate(c)}, "values": {("phase", t): x for t, x in zip(T, c)}}]
    periods, seen = A.correct(recs, {"phase": list(T)}, vs, 20, 1.0, Z, "rayleigh", 0.0)
    np.testing.assert_allclose(periods["phase"], T * (1 - np.log(T) / (20 * np.pi)), atol=1e-6)
    np.testing.assert_allclose(list(recs[0]["index"].values()), S.velocity(Z, VS, periods["phase"], False), rtol=3e-5)
    assert list(recs[0]["values"].values()) == list(recs[0]["index"].values())
    np.testing.assert_allclose(list(seen.values()), 20, atol=0.05)
    assert "0.2:" in summary_text({"mean Q seen at each period (s)": seen})  # the log takes it


@pytest.mark.parametrize("group, f, q", [(False, 0.2, 1.2), (True, 0.4, 1.2)])
def test_attenuation_that_leaves_no_elastic_velocity_is_refused(group, f, q):
    """1 + e < 0 at 0.2 Hz; at 0.4 Hz it is positive, but smaller than de / d ln f: no positive group velocity."""
    periods, loss = np.array([1 / f, 1.0]), np.array([[1 / q, 1 / q], [0.0, 0.0]])
    with pytest.raises(config.ConfigError, match=r"at %g s \(%g Hz\), Q 1.2" % (1 / f, f)):
        A.elastic(periods, np.ones(2), group, loss, 10.0)
    A.elastic(periods, np.ones(2), group, loss / 20, 10.0)


@pytest.mark.parametrize(
    "bad",
    [
        dict(qs=0.5),
        dict(qs=[20, 30]),
        dict(qs=[[1, 20], [0, 30]]),
        dict(qs=[[-1, 50], [1, 100]]),
        dict(qs=[[0, np.inf]]),
        dict(qs=[[0, 20], [np.nan, 30]]),
        dict(qs=[[0, 20], [1, np.nan]]),
        dict(qs=[[0, "20"]]),
        dict(qs_reference_hz=0),
        dict(qs_reference_hz=np.inf),
        dict(qs_reference_hz="one"),
    ],
)
def test_settings_without_meaning_are_refused(tmp_path, bad):
    path = tmp_path / "config.yaml"
    path.write_text("output_dir: out\n")
    cfg = config.load(str(path))
    cfg["inv"].update(bad)
    with pytest.raises(config.ConfigError, match="inv.qs"):
        config.check_inv(cfg)
