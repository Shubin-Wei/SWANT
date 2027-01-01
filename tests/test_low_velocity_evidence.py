"""The low-velocity diagnostic reads the automatic Rayleigh phase starting model only."""

from itertools import combinations

import numpy as np
import yaml

from swant import config
from swant.inversion import run, start_model
from swant.step import Step

Z = np.array([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1, 1.5, 2, 3])
T = np.round([1 / 7, 0.2, 0.25, 1 / 3, 0.5, 2 / 3, 1, 4 / 3, 1.818182], 6)
GRADIENT = np.array([2.4, 2.5, 2.6, 2.68, 2.75, 2.8, 2.9, 3.0, 3.15, 3.25, 3.4])
LOW = np.array([2.75, 2.75, 2.8, 2.25, 2.25, 2.3, 2.9, 3.0, 3.15, 3.25, 3.4])


def prepare(tmp_path, true, wave="rayleigh", supplied=False):
    velocity = start_model.phase_velocity(Z, true, T, wave=wave)
    angles = 2 * np.pi * np.arange(10) / 10
    stations = np.c_[0.02 * np.cos(angles), 0.02 * np.sin(angles)]
    site = 0.004 * np.random.default_rng(1).normal(size=(10, T.size))  # the velocity differs from station to station
    disp = tmp_path / "dispersion.csv"
    with disp.open("w") as f:
        f.write("sta1,sta2,lat1,lon1,lat2,lon2,period_s,frequency_hz,c_kms,sigma_kms,external_c\n")
        for (i, a), (j, b) in combinations(enumerate(stations), 2):
            for t, c in zip(T, velocity * (1 + (site[i] + site[j]) / 2)):
                f.write(f"S{i},S{j},{a[0]},{a[1]},{b[0]},{b[1]},{t},{1 / t},{c},{0.0025 * c},1\n")
    path = tmp_path / "config.yaml"
    inv = dict(depths_km=Z.tolist(), grid_km=1.0)
    if supplied:
        start = tmp_path / "start.csv"
        np.savetxt(start, np.c_[Z, true], delimiter=",")
        inv["start_model_file"] = str(start)
    path.write_text(yaml.safe_dump(dict(output_dir=str(tmp_path / "output"), data=dict(wave=wave), inv=inv, cores=1)))
    cfg = config.load(path)
    with Step(cfg, "4_inv", ["data", "inv"]) as step:
        _, _, model = run.prepare(cfg, step, str(disp))
    log = (tmp_path / "output" / "4_inv" / "log.txt").read_text()
    return model, log


def test_low_velocity_supported(tmp_path):
    model, log = prepare(tmp_path, LOW)
    with open(tmp_path / "output/4_inv/data/start_fit.csv") as f:
        curve = np.genfromtxt(f, delimiter=",", names=True)["v_average_kms"]
    np.testing.assert_allclose(model, start_model.invert1d(T, curve, Z, log=lambda _: None)[0], rtol=1e-3)
    assert "Vs of the starting model decreases" in log
    assert "the data need a decrease of Vs" in log


def test_monotone_curve_does_not_exclude_low_velocity(tmp_path):
    _, log = prepare(tmp_path, GRADIENT)
    assert "low-velocity layer: none in the starting model" in log
    assert "the curve alone does not rule one out" in log


def test_love_has_no_low_velocity_check(tmp_path):
    _, log = prepare(tmp_path, GRADIENT, wave="love")
    assert "low-velocity layer" not in log


def test_supplied_model_has_no_low_velocity_check(tmp_path):
    model, log = prepare(tmp_path, LOW, supplied=True)
    np.testing.assert_array_equal(model, LOW)
    assert "low-velocity layer" not in log
