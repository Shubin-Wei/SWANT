"""The F-J references of overlapping areal subarrays."""

import numpy as np
import pytest
from scipy.special import j0, j1, jv, y0, y1, yv

from swant import areal_reference, fj, reference
from swant.config import ConfigError, check_disp, defaults
from swant.geo import km_per_degree


def geometry(n=16):
    xy = np.random.default_rng(7).uniform(-3, 3, (n, 2))
    lon, lat = xy.T / np.array(km_per_degree(0.0))[:, None]
    i, j = np.triu_indices(n, 1)
    coords = dict(lon1=lon[i], lon2=lon[j], lat1=lat[i], lat2=lat[j])
    return coords, np.linalg.norm(xy[i] - xy[j], axis=1), i, j


@pytest.mark.parametrize("wave", ["rayleigh", "love", "modified", "modified_love", "cross", "modified_cross"])
def test_window_integrals_use_ground_distances_and_both_horizontal_components(wave):
    coords, dist, i, j = geometry()
    freqs = np.array([0.9, 1.2, 1.6])
    c_scan = np.linspace(0.8, 3.2, 121)
    stretch = np.tile([1.03, 1.10, 1.04], (len(dist), 1))
    r = dist[:, None] * stretch
    c = 1.6
    kr = 2 * np.pi * r * freqs / c
    if wave in ("love", "modified_love"):
        X = np.stack(((j0(kr) - jv(2, kr)) / 2, (j0(kr) + jv(2, kr)) / 2), axis=-1)
        if wave == "modified_love":
            X = X + 1j * np.stack(((y0(kr) - yv(2, kr)) / 2, (y0(kr) + yv(2, kr)) / 2), axis=-1)
    elif wave in ("cross", "modified_cross"):
        X = j1(kr)
        if wave == "modified_cross":
            X = X + 1j * y1(np.maximum(kr, 1))
    elif wave == "modified":
        X = j0(kr) + 1j * y0(kr)
    else:
        X = j0(kr)
    kind = "TT-RR" if wave in ("love", "modified_love") else "ZZ"
    if wave in ("cross", "modified_cross"):
        kind = "ZR-RZ"
    use = np.arange(len(dist))
    _, _, _, first, second, minimum, reach = areal_reference.grids(coords, use)
    img, diameter = areal_reference.node_spectra(
        X, dist, freqs, c_scan, c / freqs, minimum, reach, first, second, 4.0, stretch, kind=kind
    )
    # Independently compute the F-J integral on the pairs inside each circular window.
    for n in range(len(reach)):
        for k, f in enumerate(freqs):
            rows = reach[n] <= diameter[n, k] / 2 + 1e-9
            if np.unique(np.r_[i[rows], j[rows]]).size < 10 or r[rows, k].max() < c / f:
                assert not img[n, k].any()
                continue
            whole = fj.image(X[rows][:, [k]], r[rows, k], freqs[[k]], c_scan, kind=kind)[0]
            np.testing.assert_allclose(img[n, k], whole / whole.max(), atol=2e-5)


def test_all_nodes_fall_back_without_a_ridge():
    coords, dist, _, _ = geometry(6)
    f, c_scan = np.geomspace(0.8, 3.0, 12), np.linspace(0.8, 3.0, 111)
    c = np.full_like(f, 2.0)
    local = areal_reference.curves(
        np.zeros((len(dist), len(f))), dist, coords, np.arange(len(dist)), f, c, c, c_scan, 4.0, log=lambda *_: None
    )
    assert not local["picked"].any()
    np.testing.assert_allclose(local["c"], 2.0)
    np.testing.assert_allclose(1 / reference.along_paths(1 / local["c"], local["lon"], local["lat"], coords), 2.0)


def test_areal_windows_are_opt_in_and_only_for_fj(tmp_path):
    cfg = defaults()
    cfg["data"]["array"] = "areal"
    assert not reference.local_windows(cfg)
    cfg["disp"]["fj_areal_window_wavelengths"] = 4.0
    assert reference.local_windows(cfg)
    cfg["disp"]["reference"] = "file"
    assert not reference.local_windows(cfg)
    cfg["disp"]["reference"] = "fj"
    cfg["data"]["array"] = "line"
    cfg["disp"]["fj_window_wavelengths"] = None
    assert not reference.local_windows(cfg)
    cfg["data"]["array"] = "areal"
    cfg["output_dir"] = str(tmp_path)
    cfg["data"]["velocity_range_kms"] = [0.8, 3.0]
    cfg["disp"]["fj_areal_window_wavelengths"] = 0.5
    with pytest.raises(ConfigError, match="fj_areal_window_wavelengths"):
        check_disp(cfg)


def test_reference_build_returns_path_curves_when_enabled():
    coords, dist, _, _ = geometry(25)
    use = np.arange(len(dist))
    freqs = np.geomspace(0.8, 2.5, 10)
    stretch = np.broadcast_to(np.linspace(1.0, 1.1, len(freqs)), (len(dist), len(freqs)))
    c = 1.5
    X = j0(2 * np.pi * dist[:, None] * stretch * freqs / c)
    cfg = defaults()
    cfg["data"].update(array="areal", velocity_range_kms=[1.0, 2.0])
    off = reference.build(cfg, X, dist, freqs, coords=coords, use=use, stretch=stretch, log=lambda *_: None)
    assert "pair_c" not in off and "local" not in off
    cfg["disp"]["fj_areal_window_wavelengths"] = 4.0
    on = reference.build(cfg, X, dist, freqs, coords=coords, use=use, stretch=stretch, log=lambda *_: None)
    local = on["local"]
    assert local["picked"].any()
    assert on["pair_c"].shape == (len(dist), len(freqs))
    np.testing.assert_array_equal(on["fj_image"], off["fj_image"])
    np.testing.assert_allclose(
        on["pair_c"], 1 / reference.along_paths(1 / local["c"], local["lon"], local["lat"], coords)
    )
