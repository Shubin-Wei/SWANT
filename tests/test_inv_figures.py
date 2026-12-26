"""Unit tests for inversion and checkerboard plotting helpers."""

import numpy as np
import pytest

from swant import config, step
from swant.inversion import project as P
from swant.plotting import inv_figures, maps, style


def _write_line_project(tmp_path):
    """Minimal north-south line inversion project where one station lies outside the model grid."""
    pdir = tmp_path / "dsurftomo"
    pdir.mkdir()
    lons = np.array([10.00, 10.01, 10.02])
    lats = np.array([20.00, 20.02, 20.04])
    depths = np.array([0.0, 0.5, 1.0])
    g = dict(nx=len(lats) + 2, ny=len(lons) + 2, goxd=lats[-1] + 0.02, gozd=lons[0] - 0.01, dvxd=0.02, dvzd=0.01)
    inv = dict(weight=0.15, damping=0.03, vs_min=1.0, vs_max=4.0, iterations=1, outlier_mad=3.0, travel_times="rays")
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
    sub = model[model[:, 2] < 1.0].copy()
    sub[0, 5] = np.nan  # NaN DWS inside the grid must be masked before percentile
    out = tmp_path / "paths"
    inv_figures.line_paths(str(pdir), sub, sta, str(out), 50)
    assert (tmp_path / "paths.png").is_file()


def test_clip_section_line_trims_endpoints_to_grid_bounds():
    lon = np.array([10.0, 10.2])
    lat = np.array([20.0, 20.4])
    clipped = maps.clip_section_line(("A", (10.1, 20.6), (10.1, 19.8)), lon, lat)
    assert clipped[0] == "A"
    np.testing.assert_allclose(clipped[1], (10.1, 20.4))
    np.testing.assert_allclose(clipped[2], (10.1, 20.0))
    inside = ("A", (10.05, 20.1), (10.15, 20.3))
    assert maps.clip_section_line(inside, lon, lat) == inside
    with pytest.raises(ValueError, match="does not intersect"):
        maps.clip_section_line(("A", (9.0, 20.1), (9.5, 20.3)), lon, lat)


def test_surfdata_stations_returns_only_stations_with_inversion_data(tmp_path):
    pdir, _, _ = _write_line_project(tmp_path)
    sta = inv_figures.surfdata_stations(str(pdir))
    assert len(sta) == 2
    assert {(s["lon"], s["lat"]) for s in sta.values()} == {(10.01, 20.0), (10.01, 20.04)}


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
        undrawn, figure = [], step.Step.figure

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
    monkeypatch.setattr(inv_figures, "surfdata_stations", lambda *args: sta)

    def fail_paths(*args):
        raise ValueError("bad range")

    monkeypatch.setattr(inv_figures, "line_paths", fail_paths)
    sections = []
    monkeypatch.setattr(inv_figures.maps, "sections", lambda *args, **kwargs: sections.append(args))
    inv_figures.make(cfg, Step())
    assert "  figures/paths.png not drawn: ValueError: bad range" in said
    assert [str(exc) for exc in Step.undrawn] == ["bad range"] and len(sections) == 1  # the others are drawn
