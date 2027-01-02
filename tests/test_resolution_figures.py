"""The figures of swant resolution, from small made-up results."""

from contextlib import contextmanager

import h5py
import numpy as np
import pytest

from swant.plotting import gmt, kernels_figure, maps, resolution_figure

STATIONS = {k: dict(lon=105 + 0.03 * (k % 3), lat=35 + 0.03 * (k // 3)) for k in range(9)}
LINE = {k: dict(lon=105 + 0.01 * k, lat=35.03) for k in range(7)}


class Results:
    """What the figures use of a Step."""

    def __init__(self, folder):
        self.folder, self.said = folder, []
        self.say = self.said.append

    def path(self, name=""):
        return str(self.folder / name)

    fig = path

    @contextmanager
    def figure(self, name):
        yield


def write(folder, line=False, errors=True, apart=1):
    """Results at every apart-th node of the stations, the nodes 0.01 degrees apart."""
    lon, lat = np.arange(105, 105.065, 0.01).round(6), np.arange(35, 35.065, 0.01).round(6)
    nodes = [
        (x, y, z, 2 + z, 3 + z) for z in (0, 1, 2) for x in lon[::apart] for y in ([35.03] if line else lat[::apart])
    ]
    header = ["lon", "lat", "depth_km", "horizontal_resolution_km", "sd_percent"]
    keep = len(header) - (not errors)
    np.savetxt(
        folder / "resolution.csv", np.array(nodes)[:, :keep], delimiter=",", header=",".join(header[:keep]), comments=""
    )


def config(array):
    plots = dict(
        slice_depths_km=None, vs_range_kms=None, sections=True, section_lines=None, contours=False, dpi=60, relief=None
    )
    return dict(data=dict(array=array, wave="rayleigh"), plots=plots)


@pytest.fixture
def drawn(monkeypatch):
    """The figures asked for: {name: the layers of the maps, or the rows of the sections}."""
    out = {}
    monkeypatch.setattr(kernels_figure, "draw", lambda *a: None)
    monkeypatch.setattr(resolution_figure, "drawn", lambda cfg, depth: depth < 9)
    monkeypatch.setattr(
        maps, "panels", lambda cfg, layers, names, sta, to, *a, **k: out.update({to.split("/")[-1]: layers})
    )
    monkeypatch.setattr(
        resolution_figure, "sections", lambda cfg, rows, sta, to, **k: out.update({to.split("/")[-1]: rows})
    )
    return out


@pytest.mark.parametrize("array", ["areal", "line"])
def test_errors_are_drawn_only_when_calculated(tmp_path, monkeypatch, drawn, array):
    stations = LINE if array == "line" else STATIONS
    monkeypatch.setattr(resolution_figure, "inversion_stations", lambda cfg: stations)
    kinds = ["_sections"] if array == "line" else ["", "_sections"]
    write(tmp_path, array == "line", errors=False)
    resolution_figure.make(config(array), Results(tmp_path))
    assert list(drawn) == ["resolution_length" + kind for kind in kinds]
    write(tmp_path, array == "line")
    resolution_figure.make(config(array), Results(tmp_path))
    assert list(drawn) == [name + kind for name in ("resolution_length", "errors") for kind in kinds]
    for row in drawn["errors_sections"]:
        np.testing.assert_allclose(
            row.model[-1].reshape(-1, 3)[::50], [[3, 4, 5]] * len(row.model[-1].reshape(-1, 3)[::50])
        )
        assert row.limits[0] == 0
    if array == "areal":
        assert [(float(g.min()), float(g.max())) for g in drawn["errors"]] == [pytest.approx((v, v)) for v in (3, 4, 5)]


def test_no_colour_where_a_depth_has_no_value(tmp_path, monkeypatch, drawn):
    """One depth without the values of the northern half of the nodes: blank there, from halfway to the
    nearest nodes with a value (0.005 degrees) on, on its map and in the sections."""
    monkeypatch.setattr(resolution_figure, "inversion_stations", lambda cfg: STATIONS)
    write(tmp_path)
    table = np.genfromtxt(tmp_path / "resolution.csv", delimiter=",", names=True)
    names, middle = table.dtype.names, np.median(table["lat"])
    depths = np.unique(table["depth_km"])
    table["horizontal_resolution_km"][(table["depth_km"] == depths[1]) & (table["lat"] > middle)] = np.nan
    np.savetxt(tmp_path / "resolution.csv", table, delimiter=",", header=",".join(names), comments="")
    resolution_figure.make(config("areal"), Results(tmp_path))
    north = [bool(np.isfinite(g.sel(lat=slice(middle + 0.006, None))).any()) for g in drawn["resolution_length"]]
    assert north == [True, False, True]
    for row in drawn["resolution_length_sections"]:
        length = np.nan_to_num(np.diff(row.shown).ravel())
        assert length[0] == length[2]
        _, (_, south), (_, north) = row.line
        if abs(north - south) > 0.01:
            assert length[1] < 0.9 * length[0]
        else:  # along the last nodes with a value
            assert length[1] == length[0]


def test_values_as_far_as_the_stations_but_not_around_a_node_without_one():
    x, y = (q.ravel() for q in np.meshgrid(np.arange(6.0), np.arange(6.0), indexing="ij"))
    keep = x + y > 0  # without the first corner
    table = np.rec.fromarrays([x[keep], y[keep], x[keep]], names="lon,lat,v")
    lon, lat, v = resolution_figure.surface(table, "v", np.c_[x, y], np.array([(-1, -1), (6, -1), (6, 6), (-1, 6)]))
    assert (lon[0], lon[-1], lat[0], lat[-1]) == (-1, 6, -1, 6)
    beside = (lon[:, None] < 0.49) & (lat < 0.49)
    assert np.isnan(v[beside]).all() and np.isfinite(v[(lon[:, None] > 0.51) | (lat > 0.51)]).all()
    middle = (lon > 1.5) & (lon < 3.5)
    np.testing.assert_allclose(v[middle][:, middle], np.repeat(lon[middle, None], middle.sum(), axis=1), atol=1e-2)
    assert np.allclose(v[lon > 5.8][:, middle], 5, atol=0.1)  # beyond the nodes: the nearest value


def test_one_evaluated_node_is_no_map(tmp_path, monkeypatch, drawn):
    monkeypatch.setattr(resolution_figure, "inversion_stations", lambda cfg: STATIONS)
    write(tmp_path, apart=100)
    step = Results(tmp_path)
    resolution_figure.make(config("areal"), step)
    assert "too few nodes" in step.said[0] and not drawn


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
@pytest.mark.parametrize("array, depths", [("areal", 2), ("areal", 6), ("line", 4)])
def test_the_averaging_kernels_are_drawn(tmp_path, array, depths):
    z, lon, lat = np.arange(depths), 105 + 0.01 * np.arange(-6, 7), 35 - 0.01 * np.arange(-6, 7)
    names = "lon,lat,depth_km,horizontal_resolution_km,depth_centre_km,depth_thickness_km"
    np.savetxt(
        tmp_path / "resolution.csv", [(105, 35, k, 1.5, k, 1) for k in z], delimiter=",", header=names, comments=""
    )
    r = np.hypot(*np.meshgrid(lon - 105, lat - 35, indexing="ij"))
    with h5py.File(tmp_path / "centre_kernels.h5", "w") as h:
        h["lon"], h["lat"], h["depth_km"], h["node_lon_lat"] = lon, lat, z, (105.0, 35.0)
        h["layer_km"] = np.r_[0.5, np.ones(depths - 1)]
        h["kernels"] = np.eye(depths)[:, :, None, None] * np.exp(-((r / 0.01) ** 2))
    kernels_figure.draw(config(array), str(tmp_path), LINE if array == "line" else STATIONS, str(tmp_path / "x"))
    assert (tmp_path / "x.png").exists() and (tmp_path / "x.pdf").exists()
