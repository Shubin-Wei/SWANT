"""The figures of swant resolution, from small made-up results."""

import re

import h5py
import numpy as np
import pytest
from matplotlib.axes import Axes

from swant.plotting import resolution_figure, style

STATIONS = {k: dict(lon=105 + 0.03 * (k % 3), lat=35 + 0.03 * (k // 3)) for k in range(9)}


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
