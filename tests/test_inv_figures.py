"""Unit tests for inversion and checkerboard plotting helpers."""

import numpy as np

from lant import config
from lant.inversion import project as P
from lant.plotting import inv_figures, style


def _write_line_project(tmp_path):
    """Minimal north-south line inversion project where one station lies outside the model grid."""
    pdir = tmp_path / "dsurftomo"
    pdir.mkdir()
    lons = np.array([10.00, 10.01, 10.02])
    lats = np.array([20.00, 20.02, 20.04])
    depths = np.array([0.0, 0.5, 1.0])
    g = dict(nx=len(lats) + 2, ny=len(lons) + 2, goxd=lats[-1] + 0.02, gozd=lons[0] - 0.01, dvxd=0.02, dvzd=0.01)
    inv = dict(weight=0.15, damping=0.03, vs_min=1.0, vs_max=4.0, iterations=1, outlier_mad=3.0)
    P.write_control(str(pdir / "DSurfTomo.in"), g, len(depths), 2, inv, {"phase": [0.5, 1.0]})
    (pdir / "surfdata.dat").write_text(
        "# 20.000000 10.010000 1 2 0\n"
        "20.040000 10.010000 2.000000\n"
        "# 20.000000 10.010000 2 2 0\n"
        "20.040000 10.010000 2.500000\n"
    )
    rows = []
    for z in depths:
        for la in lats:
            for lo in lons:
                rows.append((lo, la, z, 2.0 + 0.5 * z, 0.0, 1.0 if z < depths[-1] else 0.0))
    model = np.array(rows)
    sta = {
        "S1": dict(lon=10.01, lat=20.00, elev=0.0),
        "S2": dict(lon=10.01, lat=20.04, elev=0.0),
        "OUT": dict(lon=10.01, lat=20.08, elev=0.0),
    }
    return pdir, model, sta


def test_line_paths_masks_nan_outside_model_grid(tmp_path):
    style.apply()
    pdir, model, sta = _write_line_project(tmp_path)
    out = tmp_path / "paths"
    inv_figures.line_paths(str(pdir), model[model[:, 2] < 1.0], sta, str(out), 50)
    assert (tmp_path / "paths.png").is_file()


def test_inv_figures_make_logs_figure_name_and_exception_type(tmp_path, monkeypatch):
    pdir, model, sta = _write_line_project(tmp_path)
    data = tmp_path / "data"
    data.mkdir()
    np.savetxt(
        data / "vs_model.csv",
        model,
        delimiter=",",
        header="lon,lat,depth_km,vs_kms,dvs_percent,dws",
        comments="",
    )
    np.savetxt(
        data / "start_model.csv",
        np.c_[[0.0, 0.5, 1.0], [2.0, 2.25, 2.5]],
        delimiter=",",
        header="depth_km,vs_kms",
        comments="",
    )
    said = []

    class Step:
        def say(self, msg):
            said.append(msg)

        def path(self, name):
            return str(data / name)

        def fig(self, name):
            return str(tmp_path / name)

    cfg = config.defaults()
    cfg["data"]["array"] = "line"
    cfg["plots"]["dpi"] = 50
    cfg["plots"]["relief"] = None

    monkeypatch.setattr(inv_figures, "start_model", lambda *args: None)
    monkeypatch.setattr(inv_figures, "residuals", lambda *args: None)
    monkeypatch.setattr(inv_figures.ST, "used", lambda *args: sta)
    monkeypatch.setattr(inv_figures.maps, "sections", lambda *args, **kwargs: None)

    def fail_paths(*args):
        raise ValueError("bad range")

    monkeypatch.setattr(inv_figures, "line_paths", fail_paths)
    inv_figures.make(cfg, Step(), str(pdir))
    assert any("figures/paths.png (line paths and DWS) not drawn: ValueError: bad range" in m for m in said)
