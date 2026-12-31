"""Geographic 3-D model export in the EarthScope EMC / CF convention."""

from pathlib import Path

import numpy as np

from . import __version__

# Column -> (NetCDF name, long_name, units, source). DWS is the sum of absolute
# derivatives of weighted relative travel-time residuals with respect to velocity.
VARIABLES = {
    "vs_kms": ("vs", "Shear wave velocity", "km.s-1", "data-derived"),
    "dvs_percent": ("dvs_percent", "Velocity change relative to the starting model", "%", "100 * (vs / start - 1)"),
    "dws": ("dws", "Derivative weight sum", "s.km-1", "data-derived"),
    "dws_rayleigh": ("dws_rayleigh", "Derivative weight sum of Rayleigh waves", "s.km-1", "data-derived"),
    "dws_love": ("dws_love", "Derivative weight sum of Love waves", "s.km-1", "data-derived"),
    "vsv_kms": ("vsv", "Vertically polarized shear wave velocity", "km.s-1", "data-derived"),
    "vsh_kms": ("vsh", "Horizontally polarized shear wave velocity", "km.s-1", "vsv * vsh_vsv"),
    "vsh_vsv": ("vsh_vsv", "Ratio of horizontally to vertically polarized shear wave velocity", "1", "data-derived"),
    "vs_voigt_kms": ("vs_voigt", "Voigt mean shear wave velocity", "km.s-1", "sqrt((2 * vsv**2 + vsh**2) / 3)"),
    "anisotropy_percent": (
        "anisotropy_percent",
        "Radial shear wave anisotropy",
        "%",
        "200 * (vsh - vsv) / (vsh + vsv)",
    ),
    "strength_percent": (
        "strength_percent",
        "Azimuthal anisotropy strength, half peak-to-peak",
        "%",
        "50 * hypot(Gc/L, Gs/L)",
    ),
    "fast_direction_deg": (
        "fast_direction_deg",
        "Fast direction clockwise from north (0 to 180 degrees)",
        "degrees",
        "0.5 * atan2(Gs, Gc)",
    ),
    "azimuth_bins": ("azimuth_bins", "Number of occupied azimuth bins out of 12", "1", "path azimuth coverage"),
    "false_strength_percent": (
        "false_strength_percent",
        "Strength recovered from isotropic synthetic data",
        "%",
        "no-anisotropy test",
    ),
    "false_p95_percent": (
        "false_p95_percent",
        "95th percentile of false strength at this depth",
        "%",
        "no-anisotropy test, coverage > 10 bins",
    ),
    "below_false_p95": (
        "below_false_p95",
        "Strength at or below false signal 95th percentile",
        "1",
        "strength <= false_p95",
    ),
    "interpretable": (
        "interpretable",
        "Sufficient coverage and strength above false signal at distinguishable depth",
        "1",
        "0 or 1",
    ),
    "ratio_share": ("ratio_share", "Recovered share of Vsh/Vsv", "1", "depth averaging kernels"),
    "ratio_depth_centre_km": (
        "ratio_depth_centre_km",
        "Centre depth of Vsh/Vsv sensitivity",
        "km",
        "depth averaging kernels",
    ),
    "ratio_depth_thickness_km": (
        "ratio_depth_thickness_km",
        "Thickness of Vsh/Vsv sensitivity",
        "km",
        "depth averaging kernels",
    ),
}


def write_model(path, table, variables, *, wave, fixed_half_space=False):
    """Write a table of lon, lat, depth_km and model columns to NetCDF-3.

    ``table`` maps column names to 1-D arrays. ``variables`` maps each model
    column to (NetCDF name, long_name, units, source). Coordinates are sorted
    and absent rows are left missing. No interpolation or coverage mask is applied.
    """
    import xarray as xr

    dims = ("depth", "latitude", "longitude")
    axes = [np.asarray(table[k], dtype=float) for k in ("depth_km", "lat", "lon")]
    coords, indices = zip(*(np.unique(a, return_inverse=True) for a in axes))
    shape = tuple(len(a) for a in coords)
    if not all(np.isfinite(a).all() and a.size for a in axes):
        raise ValueError("model coordinates must be finite and non-empty")
    if len(np.unique(np.ravel_multi_index(indices, shape))) != len(axes[0]):
        raise ValueError("duplicate model coordinates")
    if set(variables) != set(table) - {"lon", "lat", "depth_km"}:
        raise ValueError("NetCDF variable descriptions must cover all model columns")

    ds = xr.Dataset(coords=dict(zip(dims, coords)))
    ds.depth.attrs.update(long_name="Depth below surface", units="km", positive="down", axis="Z")
    for name, axis, units in (("latitude", "Y", "degrees_north"), ("longitude", "X", "degrees_east")):
        ds[name].attrs.update(long_name=name.capitalize(), standard_name=name, units=units, axis=axis)
    ds.attrs.update(
        title="SWANT three-dimensional shear wave model",
        Conventions="CF-1.8",
        source="SWANT " + __version__,
        software="SWANT",
        software_version=__version__,
        wave=wave,
        grid_ref="latitude_longitude",
        data_layout="vertex",
        node_offset=0,  # GMT: gridline registration (values at vertices)
        geospatial_vertical_positive="down",
    )
    for dim, prefix in zip(dims, ("vertical", "lat", "lon")):
        a = ds[dim].values
        ds[dim].attrs["actual_range"] = a[[0, -1]]
        ds.attrs.update(
            {
                "geospatial_" + prefix + "_min": float(a[0]),
                "geospatial_" + prefix + "_max": float(a[-1]),
                "geospatial_" + prefix + "_units": ds[dim].attrs["units"],
            }
        )
        if dim != "depth" and len(a) > 1:
            ds.attrs["geospatial_" + prefix + "_resolution"] = float((a[-1] - a[0]) / (len(a) - 1))
    if fixed_half_space:
        ds.depth.attrs["comment"] = "The deepest node is the fixed half-space, not an inverted layer."

    encoding = {dim: {"_FillValue": None} for dim in dims}
    for column, (name, long_name, units, source) in variables.items():
        values = np.full(shape, np.nan)
        values[indices] = table[column]
        ds[name] = (dims, values, dict(long_name=long_name, units=units, source=source))
        encoding[name] = {"_FillValue": 9.969209968386869e36}
    ds.to_netcdf(path, engine="scipy", format="NETCDF3_64BIT", encoding=encoding)


def write_csv_model(csv_path, wave, *, fixed_half_space=True):
    """Export exactly the values and coordinates written to a SWANT model CSV."""
    csv_path = Path(csv_path)
    with csv_path.open() as fh:
        names = fh.readline().strip().split(",")
        rows = np.loadtxt(fh, delimiter=",", ndmin=2)
    table = dict(zip(names, rows.T))
    variables = {k: VARIABLES[k] for k in names if k not in ("lon", "lat", "depth_km")}
    if "vs_kms" in variables and wave == "love":
        variables["vs_kms"] = ("vs", "Horizontally polarized shear wave velocity (Vsh)", "km.s-1", "data-derived")
    write_model(csv_path.with_suffix(".nc"), table, variables, wave=wave, fixed_half_space=fixed_half_space)
