"""swant.api against what the commands write from the same data, and what importing it loads."""

import subprocess
import sys

import h5py
import numpy as np
import pytest
import yaml

from swant import api, cli
from swant.config import ConfigError
from swant.inversion import checker, joint_checker, joint_run
from swant.step import Step, StepError
from tests.test_joint import configs, finished_inversions
from tests.test_model_netcdf import compare_model
from tests.test_pipeline import _chain_config, correlations  # noqa: F401 (a fixture)


@pytest.fixture(scope="module")
def chain(correlations):  # noqa: F811
    """swant disp and inv on exact correlations -> (configuration file, results folder)."""
    cfg = _chain_config(correlations)
    for folder, section in (("1_clean", "clean"), ("2_cc", "cc")):
        with Step(cfg, folder, ["data", section]):
            pass
    path = correlations / "config.yaml"
    for step in ("disp", "inv"):
        api.run(step, path)
    return path, correlations / "out"


def test_importing_loads_neither_figures_nor_compiled_code():
    code = "import sys, swant; n = len(sys.modules); from swant import api; print(n, *sys.modules)"
    before, *loaded = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.split()
    assert "swant.api" in loaded and int(before) < len(loaded)
    assert not {"numba", "matplotlib", "scipy", "h5py", "obspy", "swant.step"} & set(loaded)
    code = "import sys, swant; print(*[m for m in sys.modules if m.startswith(('swant', 'numpy'))])"
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, text=True).stdout.split() == ["swant"]


def test_a_step_is_the_one_of_the_command(chain, monkeypatch):
    path, out = chain
    table = out / "3_disp" / "data" / "dispersion.csv"
    first = table.read_bytes()
    assert cli.main(["disp", "-c", str(path)]) == 0 and table.read_bytes() == first
    api.run("inv", path)  # after swant disp again
    calls = []
    monkeypatch.setattr(joint_checker, "run", lambda cfg, *a: calls.append(a))
    cli.main(["checker", "-c", str(path), "--size", "4", "--joint"])
    api.run("checker", api.load_config(path), size=4, joint=True)
    assert calls == [(4, None)] * 2
    monkeypatch.setattr(
        checker,
        "run",
        lambda cfg, size=None, flip_depth=None, joint=False, waves=False, recover=False, only=None, without=None: (
            calls.append((size, flip_depth, waves, recover, only, without))
        ),
    )
    cli.main(["checker", "-c", str(path), "--size", "4", "--flip-depth", "0.7", "--waves"])
    api.run("checker", path, size=4, flip_depth=0.7, waves=True)
    cli.main(["checker", "-c", str(path), "--only", "-117.5", "-117", "35", "36", "0", "1", "--waves"])
    api.run("checker", path, recover=True)
    assert calls[2:4] == [(4, [0.7], True, False, None, None), (4, 0.7, True, False, None, None)]
    box = [-117.5, -117, 35, 36, 0, 1]
    assert calls[4:] == [(None, None, True, False, box, None), (None, None, False, True, None, None)]
    with pytest.raises(ValueError, match="step must be one of clean, cc"):
        api.run("invert", path)
    with pytest.raises(TypeError, match="size"):
        api.run("disp", path, size=4)


def test_the_results_are_read_as_written(chain):
    path, out = chain
    cc = api.read_correlations(path)
    with h5py.File(out / "2_cc" / "data" / "stack.h5", "r") as h:
        assert (cc.ccf == h["ccf"][:]).all() and cc.fs == h.attrs["fs"] and cc.ccf_rr is None
        assert cc.lag[0] == -h.attrs["maxlag"] and cc.lag[cc.lag.size // 2] == 0 and cc.lag.size == cc.ccf.shape[1]
        assert (cc.pairs["dist_km"] == h["dist_km"][:]).all() and cc.pairs["sta2"][0] == h["sta2"][0].decode()
    table = api.read_dispersion(path)
    lines = (out / "3_disp" / "data" / "dispersion.csv").read_text().splitlines()
    assert ",".join(table.dtype.names) == lines[0] and len(table) == len(lines) - 1
    last = lines[-1].split(",")
    assert (table["sta1"][-1], table["c_kms"][-1]) == (last[0], float(last[9]))
    ref = api.read_reference(out / "3_disp" / "data" / "reference.csv")
    assert ref.size == len(np.unique(table["frequency_hz"])) and np.isfinite(ref["c_ref_kms"]).all()
    model = api.read_model(path)
    rows = np.loadtxt(out / "4_inv" / "data" / "vs_model.csv", delimiter=",", skiprows=1)
    i, j, k = (np.searchsorted(axis, rows[:, n]) for n, axis in enumerate(model[:3]))
    assert model.values["vs_kms"].size == len(rows) and model.depth.tolist() == [0, 0.5, 1, 2]
    for n, name in enumerate(("vs_kms", "dvs_percent", "dws"), start=3):
        assert (model.values[name][i, j, k] == rows[:, n]).all()
    compare_model(
        out / "4_inv" / "data" / "vs_model.csv",
        {"vs_kms": "vs", "dvs_percent": "dvs_percent", "dws": "dws"},
        "rayleigh",
    )
    cfg = api.load_config(path)
    cfg["disp"]["snr_min"] = 5.0
    with pytest.raises(StepError, match="disp.snr_min changed"):
        api.read_dispersion(cfg)


def test_settings_from_python_are_checked_as_those_of_the_file(tmp_path, monkeypatch):
    given = []
    monkeypatch.setattr("swant.disp_run.run", given.append)
    (tmp_path / "my.yaml").write_text("output_dir: out\n")
    cfg = api.load_config(tmp_path / "my.yaml")
    api.run("disp", cfg)
    assert given.pop() == cfg  # nothing changed: the same settings

    cfg["disp"]["snr_mim"] = 5.0
    with pytest.raises(ConfigError, match="unknown key 'disp.snr_mim'; did you mean 'snr_min'?"):
        api.run("disp", cfg)
    with pytest.raises(ConfigError, match="unknown key 'disp.snr_mim'"):
        api.read_dispersion(cfg)
    del cfg["disp"]["snr_mim"]
    for section, key, value, message in (
        ("disp", "snr_min", "high", "disp.snr_min: a number is needed, not 'high'"),
        ("data", "exclude_stations", "XX.A", "must be a list of station names"),
        ("data", "start_date", "June", "must be a day"),
    ):
        with pytest.raises(ConfigError, match=message):
            api.run("disp", cfg | {section: cfg[section] | {key: value}})
    with pytest.raises(ConfigError, match="'inv' must be a mapping"):
        api.run("disp", cfg | {"inv": 3})

    cfg["cores"], cfg["inv"]["band_hz"] = np.int64(4), np.array([1.0, 3.0])  # NumPy values are taken
    cfg["inv"]["start_model_file"] = "start.csv"  # from the folder of the file, as written in it
    api.run("disp", cfg)
    used = given.pop()
    assert used["cores"] == 4 and used["inv"]["band_hz"] == [1.0, 3.0]
    assert used["inv"]["start_model_file"] == str(tmp_path / "start.csv")
    assert cfg["inv"]["start_model_file"] == "start.csv"  # the settings given are left as they are
    monkeypatch.chdir(tmp_path)
    api.run("disp", {"output_dir": "new"})  # without a file: the defaults, from the working folder
    assert given.pop()["output_dir"] == str(tmp_path / "new")


def test_a_joint_model_is_read_with_its_anisotropy(tmp_path):
    cfg = configs(tmp_path)
    finished_inversions(tmp_path, cfg)
    joint_run.run(cfg)
    model = api.read_model(cfg, joint=True)
    names = "vsv_kms vsh_kms vsh_vsv vs_voigt_kms anisotropy_percent dws_rayleigh dws_love"
    names += " ratio_share ratio_depth_centre_km ratio_depth_thickness_km"
    assert list(model.values) == names.split()
    assert model.values["vsh_vsv"].shape == (len(model.lon), len(model.lat), len(model.depth))
    rows = np.loadtxt(
        tmp_path / "out_rayleigh" / "5_joint" / "data" / "anisotropic_model.csv", delimiter=",", skiprows=1
    )
    i, j, k = (np.searchsorted(axis, rows[:, n]) for n, axis in enumerate(model[:3]))
    assert (model.values["vsh_vsv"][i, j, k] == rows[:, 5]).all()


def _check_measurements(path, out, freqs):
    """One pair at a time against measurements.h5, the F-J spectrum against fj.h5."""
    cc = api.read_correlations(path)
    with h5py.File(out / "3_disp" / "data" / "measurements.h5", "r") as h:
        m = {k: h[k][:] for k in ("c", "u", "snr", "reason", "reason_u")}
        c_ref, u_ref = h["c_ref"][:], h["u_ref"][:]
        np.testing.assert_array_equal(freqs, h["freqs"][:])
    accepted = 0
    for q, pair in enumerate(cc.pairs):
        one = api.measure_dispersion(cc.ccf[q], cc.fs, pair["dist_km"], freqs, c_ref, u_ref, config=path)
        for k in ("c", "u", "snr"):
            np.testing.assert_allclose(getattr(one, k), m[k][q], rtol=1e-6)
        assert (one.reason_u == m["reason_u"][q]).all() and not one.reason[m["reason"][q] == 0].any()
        accepted += (m["reason"][q] == 0).sum()
    assert accepted > 100
    np.testing.assert_allclose(api.measure_dispersion(cc.ccf[q], cc.fs, pair["dist_km"], freqs, c_ref, config=path).c,
                               one.c, rtol=1e-6)  # fmt: skip
    with h5py.File(out / "3_disp" / "data" / "fj.h5", "r") as h:
        image = api.fj_spectrum(cc.ccf, cc.fs, cc.pairs["dist_km"], freqs, h["c"][:], ccf_rr=cc.ccf_rr)
        np.testing.assert_allclose(image, h["image"][:], rtol=1e-9, atol=1e-9 * image.max())
    return cc


def test_one_pair_and_the_spectrum_are_those_of_the_command(chain):
    path, out = chain
    freqs = api.read_reference(path)["frequency_hz"]
    cc = _check_measurements(path, out, freqs)
    classic = api.fj_spectrum(cc.ccf, cc.fs, cc.pairs["dist_km"], freqs, [2.0, 2.5, 3.0], method="fj")
    assert classic.shape == (freqs.size, 3) and (classic >= 0).all()
    with pytest.raises(ValueError, match="mfj or fj"):
        api.fj_spectrum(cc.ccf, cc.fs, cc.pairs["dist_km"], freqs, [2.0, 3.0], method="mfk")


def test_love_waves_and_the_stronger_branch_are_those_of_the_command(chain, tmp_path):
    path, out = chain
    data = tmp_path / "out" / "2_cc" / "data"
    data.mkdir(parents=True)
    with h5py.File(out / "2_cc" / "data" / "stack.h5", "r") as old, h5py.File(data / "stack.h5", "w") as h:
        for k in old:
            old.copy(k, h)
        h["ccf_rr"] = 0.5 * old["ccf"][:]
        h["ccf"][:, : old["ccf"].shape[1] // 2] *= 0.5  # a weaker negative side
        h.attrs.update(old.attrs)
    (data / "days").symlink_to(out / "2_cc" / "data" / "days")
    user = yaml.safe_load(path.read_text())
    user["data"]["wave"], user["disp"]["branch"] = "love", "stronger"
    user["disp"]["reference_file"] = str(path.parent / "curve.txt")
    user["data"]["station_file"] = str(path.parent / "stations.csv")
    love = tmp_path / "love.yaml"
    love.write_text(yaml.safe_dump(user))
    for folder, section in (("1_clean", "clean"), ("2_cc", "cc")):
        with Step(api.load_config(love), folder, ["data", section]):
            pass
    api.run("disp", love)
    cc = _check_measurements(love, tmp_path / "out", api.read_reference(love)["frequency_hz"])
    assert cc.ccf_rr.shape == cc.ccf.shape
    cfg = api.load_config(love)
    cfg["data"]["velocity_range_kms"] = None
    with pytest.raises(ConfigError, match="fill in data.velocity_range_kms"):
        api.measure_dispersion(cc.ccf[0], cc.fs, 5.0, [1.0, 2.0], [3.0, 2.5], config=cfg)


def test_velocities_of_a_model(chain):
    _, out = chain
    z, vs = np.loadtxt(out / "4_inv" / "data" / "start_model.csv", delimiter=",", skiprows=1).T
    fit = np.genfromtxt(out / "4_inv" / "data" / "start_fit.csv", delimiter=",", names=True)
    np.testing.assert_allclose(api.phase_velocity(z, vs, fit["period_s"]), fit["v_start_model_kms"], atol=2e-5)
    # Love waves of a layer over a half-space: tan(k h sqrt(c^2 / b1^2 - 1)) = mu2 nu2 / (mu1 nu1) (Aki & Richards 2002)
    from swant.inversion.dsurf_disp96 import brocher

    h, b1, b2, t = 0.1, 1.0, 2.0, np.linspace(1.0, 0.15, 90)  # thin against the earth's radius; two calls of surfdisp96
    r1, r2 = (float(brocher(np.array([b], np.float32))[1][0]) for b in (b1, b2))
    model = [0, h - 1e-4, h, 0.5], [b1, b1, b2, b2]
    c, u = (f(*model, t, wave="love") for f in (api.phase_velocity, api.group_velocity))
    k = 2 * np.pi / (t * c)
    n1, n2 = np.sqrt((c / b1) ** 2 - 1), np.sqrt(1 - (c / b2) ** 2)
    np.testing.assert_allclose(np.tan(k * h * n1) * r1 * b1**2 * n1, r2 * b2**2 * n2, rtol=0.02)
    w = 2 * np.pi / t
    np.testing.assert_allclose(u[1:-1], (np.gradient(w, k))[1:-1], rtol=0.01)
    assert np.isnan(api.phase_velocity([0, 1, 2], [2.5, 2.2, 2.0], [1.0], wave="love")).all()  # no trapped wave
    with pytest.raises(ValueError, match="rayleigh or love"):
        api.phase_velocity(*model, t, wave="Love")
