"""The figures of swant resolution, from small made-up results."""

import re
from contextlib import contextmanager

import h5py
import numpy as np
import pytest
from matplotlib.axes import Axes

from swant.plotting import errors_figure, maps, resolution_figure, style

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
    def figure(self, name, maps=False):
        yield


def write(folder, line=False, errors=True, apart=1):
    """Results of nodes 0.01 degrees apart, evaluated at every apart-th node of the stations."""
    lon, lat = np.arange(104.99, 105.075, 0.01).round(6), np.arange(34.99, 35.075, 0.01).round(6)
    grid = np.array([(x, y, z, 1 + z + 0.1 * (x > 105.03)) for z in (0, 1, 2, 3) for x in lon for y in lat])
    np.savetxt(folder / "vs_model.csv", grid, delimiter=",", header="lon,lat,depth_km,vs_kms", comments="")
    rows = [35.03] if line else lat[1:-1:apart]
    nodes = np.array(
        [(x, y, z, 1 + z, 1, 0.1, z, 1, 1, 2 + z) for z in (0, 1, 2) for x in lon[1:-1:apart] for y in rows]
    )
    header = "lon,lat,depth_km,vs_kms,h,o,c,t,s,sd_percent".split(",")
    keep = len(header) - (not errors)
    np.savetxt(folder / "resolution.csv", nodes[:, :keep], delimiter=",", header=",".join(header[:keep]), comments="")


def config(array):
    return dict(data=dict(array=array, wave="rayleigh"), plots=dict(slice_depths_km=None, vs_range_kms=None, dpi=60))


@pytest.mark.parametrize("depths, letters", [(2, "abcdef"), (4, "abcdef"), (6, "abcdefgh")])
def test_the_panels_are_lettered_without_gaps(tmp_path, monkeypatch, depths, letters):
    z, lon, lat = np.arange(depths), 105 + 0.01 * np.arange(-6, 7), 35 + 0.01 * np.arange(-6, 7)
    table = [(105, 35, k, 2, 1.5, 0.2, k, 1, 1) for k in z]
    np.savetxt(tmp_path / "resolution.csv", table, delimiter=",", header="x")
    np.savetxt(tmp_path / "depth_kernels.csv", np.c_[z, np.eye(depths)], delimiter=",", header="x")
    r = np.hypot(*np.meshgrid(lon - 105, lat - 35, indexing="ij"))
    with h5py.File(tmp_path / "centre_kernels.h5", "w") as h:
        h["lon"], h["lat"], h["depth_km"], h["node_lon_lat"] = lon, lat, z, (105.0, 35.0)
        h["kernels"] = np.eye(depths)[:, :, None, None] * np.exp(-((r / 0.01) ** 2))
    drawn = []
    monkeypatch.setattr(style, "save", lambda fig, out, dpi: drawn.append(fig))
    resolution_figure.draw(str(tmp_path), STATIONS, "x", 60)
    titles = [ax.get_title(loc="left") for ax in drawn[0].findobj(Axes)]
    assert "".join(sorted(re.match(r"\((.)\)", t)[1] for t in titles if t)) == letters


@pytest.mark.parametrize("array", ["areal", "line"])
def test_errors_are_drawn_only_when_calculated(tmp_path, monkeypatch, array):
    monkeypatch.setattr(errors_figure, "data_dir", lambda cfg, folder: str(tmp_path))
    drawn = []
    monkeypatch.setattr(style, "save", lambda fig, out, dpi: drawn.append(fig))
    monkeypatch.setattr(maps, "panels", lambda *a, **k: drawn.append(a))
    stations = LINE if array == "line" else STATIONS
    write(tmp_path, array == "line", errors=False)
    errors_figure.make(config(array), Results(tmp_path), stations)
    assert not drawn
    write(tmp_path, array == "line")
    errors_figure.make(config(array), Results(tmp_path), stations)
    assert len(drawn) == 1
    if array == "areal":
        _, images, labels, *_ = drawn[0]
        assert labels == ["Vs, 0 km", "Vs, 1 km", "Vs, 2 km", "Error, 0 km", "Error, 1 km", "Error, 2 km"]
        assert [np.ptp(v) < 1e-9 and v[0] for _, _, v in images[3:]] == pytest.approx([2, 3, 4])


def test_errors_are_not_drawn_beyond_their_nodes():
    v = np.ones((4, 4))
    v[0, 0] = np.nan
    x, y, fine = errors_figure.finer(np.arange(4.0), np.arange(4.0), v)
    outside = x + y < 1 - 1e-9
    assert np.isnan(fine[outside]).all() and np.allclose(fine[x + y > 1 + 1e-9], 1)


def test_one_evaluated_node_is_no_map(tmp_path, monkeypatch):
    monkeypatch.setattr(errors_figure, "data_dir", lambda cfg, folder: str(tmp_path))
    write(tmp_path, apart=100)
    step = Results(tmp_path)
    errors_figure.make(config("areal"), step, STATIONS)
    assert "too few nodes" in step.said[0]
