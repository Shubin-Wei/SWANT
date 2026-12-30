"""The EMC-style export preserves the table, including missing rows and fixed half-space."""

import numpy as np
import xarray as xr

from swant import __version__
from swant.model_netcdf import write_model


def compare_model(csv, names, wave):
    table = np.genfromtxt(csv, delimiter=",", names=True)
    with xr.open_dataset(csv.with_suffix(".nc")) as model:
        assert set(model.data_vars) == set(names.values())
        assert model.attrs["wave"] == wave and model.attrs["software_version"] == __version__
        assert model.depth.attrs["positive"] == "down" and "fixed half-space" in model.depth.attrs["comment"]
        assert model.latitude.attrs["units"] == "degrees_north" and model.longitude.attrs["units"] == "degrees_east"
        indices = tuple(
            np.searchsorted(model[d], table[k])
            for d, k in (("depth", "depth_km"), ("latitude", "lat"), ("longitude", "lon"))
        )
        for d, k, i in zip(("depth", "latitude", "longitude"), ("depth_km", "lat", "lon"), indices):
            np.testing.assert_array_equal(model[d].values[i], table[k])
        for column, name in names.items():
            var = model[name]
            assert var.dims == ("depth", "latitude", "longitude")
            assert {"units", "long_name", "source"} <= set(var.attrs)
            np.testing.assert_array_equal(var.values[indices], table[column])
    assert csv.with_suffix(".nc").read_bytes()[:4] == b"CDF\x02"


def test_sparse_unordered_table_with_arbitrary_variables(tmp_path):
    path = tmp_path / "model.nc"
    table = dict(lon=[2, 1, 1], lat=[3, 4, 3], depth_km=[5, 0, 0], speed=[2.5, np.nan, 1.5], count=[0, 2, 3])
    variables = dict(
        speed=("vs", "Shear wave velocity", "km.s-1", "data-derived"), count=("count", "Number", "1", "data-derived")
    )
    write_model(path, table, variables, wave="love")
    with xr.open_dataset(path) as model:
        assert model.vs.dims == ("depth", "latitude", "longitude")
        assert model.attrs["node_offset"] == 0
        np.testing.assert_array_equal(model.longitude.attrs["actual_range"], [1, 2])
        assert model.depth.values.tolist() == [0, 5]
        assert model.vs.sel(depth=5, latitude=3, longitude=2) == 2.5
        assert model["count"].sel(depth=5, latitude=3, longitude=2) == 0
        assert model.vs.sel(depth=0, latitude=3, longitude=1) == 1.5
        assert np.isnan(model.vs).sum() == 6 and np.isnan(model["count"]).sum() == 5
        assert model.attrs["geospatial_lon_resolution"] == 1.0
    with xr.open_dataset(path, decode_cf=False) as raw:
        assert raw.vs.sel(depth=0, longitude=2, latitude=4) == raw.vs.attrs["_FillValue"]
        assert "_FillValue" not in raw.longitude.attrs
