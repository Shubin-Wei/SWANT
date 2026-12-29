"""Mixed Z/R correlations: polarization sign, rotation, independent stack and freshness."""

from pathlib import Path

import h5py
import numpy as np
import pytest
import yaml
from scipy.special import j1

from swant import clean, config, correlate, cross_terms, disp_run, fj, geo, stations
from swant.step import Step, StepError, need

OPT = dict(fs=10.0, fmin=0.5, fmax=1.5, maxlag=8.0, segment=40.0, overlap=0.0, max_over_std=0.0)


@pytest.mark.parametrize("chi", [0.8, -0.8])
def test_plane_wave_polarization_sign(chi):
    rng = np.random.default_rng(31)
    xy = rng.uniform(0, 12, (16, 2))
    iu, ju = np.triu_indices(len(xy), 1)
    delta = xy[ju] - xy[iu]
    dist = np.linalg.norm(delta, axis=1)
    north, east = (delta / dist[:, None]).T
    zero = np.zeros_like(north)
    turn = np.array([[north, east, zero, zero], [zero, zero, north, east]])
    az = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    direction = np.array([np.cos(az), np.sin(az)])
    velocity = 2.0
    t = np.arange(400) / OPT["fs"]
    phase = 2 * np.pi * (t[None, None, :] - (xy @ direction)[:, :, None] / velocity)
    X = (
        np.stack(
            [
                np.cos(phase),
                -chi * np.sin(phase) * direction[0][None, :, None],
                -chi * np.sin(phase) * direction[1][None, :, None],
            ],
            axis=1,
        )
        .reshape(len(xy), 3, -1)
        .astype(np.float32)
    )
    ok = np.ones((X.shape[0], X.shape[-1]), bool)
    cross, *_ = correlate.day_ccf(X, ok, iu, ju, OPT, 1, 2, turn, cross_terms.COMPONENTS)
    zz, *_ = correlate.day_ccf(X[:, 0], ok, iu, ju, OPT, 1, 2)
    zr, rz = np.split(cross[0], 2, axis=1)
    lag = np.arange(-80, 81) / OPT["fs"]
    f = np.array([1.0])
    k = 2 * np.pi * f / velocity
    i1 = fj.fj_integral(fj.spectrum_at((zr - rz) / 2, lag, f)[:, 0], dist, k, j1)[0]
    izz = fj.fj_integral(fj.spectrum_at(zz[0], lag, f)[:, 0], dist, k)[0]
    print("chi=%+.1f I1=%+.8g I_ZZ=%+.8g I1/I_ZZ=%+.8g" % (chi, i1, izz, i1 / izz))
    assert i1 * chi > 0


def test_rotation_against_rotating_records():
    rng = np.random.default_rng(11)
    X = rng.normal(size=(2, 3, 4000)).astype(np.float32)
    ok = np.ones((2, 4000), bool)
    lon1, lat1, lon2, lat2 = (np.array([x]) for x in (10, 60, 24, 64))
    theta = np.radians(geo.geodesic_km(lon1, lat1, lon2, lat2)[1][0])
    psi = np.radians(geo.geodesic_km(lon2, lat2, lon1, lat1)[1][0]) + np.pi
    turn = cross_terms.rotation(lon1, lat1, lon2, lat2)
    iu, ju = np.array([0]), np.array([1])
    got, cnt, *_ = correlate.day_ccf(X, ok, iu, ju, OPT, 1, turn=turn, components=cross_terms.COMPONENTS)
    Y = X.copy()
    for i, a in enumerate((theta, psi)):
        Y[i, 1] = np.cos(a) * X[i, 1] + np.sin(a) * X[i, 2]
        Y[i, 2] = -np.sin(a) * X[i, 1] + np.cos(a) * X[i, 2]
    direct = np.array([[[1], [0], [0], [0]], [[0], [0], [1], [0]]])
    expected, direct_count, *_ = correlate.day_ccf(
        Y, ok, iu, ju, OPT, 1, turn=direct, components=cross_terms.COMPONENTS
    )
    np.testing.assert_array_equal(cnt, direct_count)
    print("rotation max absolute difference", np.max(np.abs(got - expected)))
    np.testing.assert_allclose(got, expected, atol=2e-8)


def _cleaned(cfg, names, x):
    with Step(cfg, "1_clean", ["data", "clean"]):
        folder = Path(cfg["output_dir"]) / "1_clean/data"
        (folder / "days").mkdir(exist_ok=True)
        stations.write_csv(
            folder / "stations_used.csv",
            {name: dict(lon=i * 0.01, lat=i * 0.005, elev=0) for i, name in enumerate(names)},
        )
        clean.save_day(
            str(folder / "days/2024-01-01.h5"), names, x, np.ones((len(names), x.shape[-1]), bool), dict(fs=1)
        )


def test_cross_stack_independent_of_zz_and_horizontal_clean_freshness(tmp_path, monkeypatch):
    monkeypatch.setattr(Step, "draw", lambda self: None)
    zcfg = config.complete(
        dict(
            output_dir="z",
            cores=1,
            data=dict(velocity_range_kms=[0.5, 3]),
            clean=dict(fs_hz=1),
            cc=dict(fmin_hz=0.05, fmax_hz=0.4, maxlag_s=10, segment_s=60, substack_hours=8),
        ),
        str(tmp_path / "z.yaml"),
    )
    lpath = tmp_path / "love.yaml"
    lpath.write_text(yaml.safe_dump(dict(output_dir="h", data=dict(wave="love"), clean=dict(fs_hz=1))))
    lcfg = config.load(str(lpath))
    rng = np.random.default_rng(43)
    z = rng.normal(size=(3, 86400)).astype(np.float32)
    ne = rng.normal(size=(2, 2, 86400)).astype(np.float32)
    _cleaned(zcfg, ["A", "B", "C"], z)
    _cleaned(lcfg, ["A", "B"], ne)
    correlate.run(zcfg)
    path = need(zcfg, "2_cc", "stack.h5")
    with h5py.File(path, "r") as h:
        baseline = {k: h[k][:] for k in ("ccf", "count", "weights")}
        assert "ccf_zr" not in h
    zcfg["cc"]["horizontal_config"] = str(lpath)
    correlate.run(zcfg)
    with h5py.File(need(zcfg, "2_cc", "stack.h5"), "r") as h:
        for key, value in baseline.items():
            np.testing.assert_array_equal(h[key][:], value)
        assert h["count_cross"][0] > 0
        assert h["count_cross"][1:].tolist() == [0, 0]
        assert not h["ccf_zr"][1:].any() and not h["ccf_rz"][1:].any()
        print("ZZ equal: ccf, count, weights; count_cross", h["count_cross"][:])
    _cleaned(lcfg, ["A", "B"], ne)
    with pytest.raises(StepError, match="run `swant cc` again"):
        disp_run.run(zcfg)
    zcfg["cc"]["horizontal_config"] = None
    correlate.run(zcfg)
    with h5py.File(need(zcfg, "2_cc", "stack.h5"), "r") as h:
        for key, value in baseline.items():
            np.testing.assert_array_equal(h[key][:], value)
        assert "ccf_zr" not in h
