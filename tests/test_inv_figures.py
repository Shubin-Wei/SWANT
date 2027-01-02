"""Unit tests for inversion and checkerboard plotting helpers."""

import numpy as np
import pytest
import xarray as xr

from swant import config, step
from swant.inversion import project as P
from swant.plotting import colours, gmt, inv_curves, inv_figures, maps, sections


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


def with_curve(folder, wavelength):
    """The default settings with an inversion in the folder whose longest phase wavelength (km) is this."""
    data = folder / "4_inv" / "data"
    data.mkdir(parents=True)
    rows = "0.5,phase,9,2,2\n1,phase,9,%g,2\n4,group,9,%g,2\n" % (wavelength, wavelength)
    (data / "start_fit.csv").write_text("period_s,velocity,pairs,v_average_kms,v_start_model_kms\n" + rows)
    return dict(config.defaults(), output_dir=str(folder))


def test_figures_end_at_half_the_longest_wavelength(tmp_path):
    cfg = with_curve(tmp_path, 3.0)
    z = np.array([0, 0.5, 1, 1.5, 2, 3, 0.5])
    assert z[inv_figures.drawn(cfg, z)].tolist() == [0, 0.5, 1, 1.5, 0.5]
    assert inv_figures.drawn(cfg, z * 10).tolist() == [True, True, False, False, False, False, True]  # two nodes
    cfg["plots"]["slice_depths_km"] = [1, 2]
    assert z[inv_figures.drawn(cfg, z)].max() == 2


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

    cfg = with_curve(tmp_path, 3.0)
    cfg["data"]["array"] = "line"
    cfg["plots"]["dpi"] = 50
    cfg["plots"]["relief"] = None

    monkeypatch.setattr(inv_curves, "start_model", lambda *args: None)
    monkeypatch.setattr(inv_curves, "residuals", lambda *args: None)
    monkeypatch.setattr(inv_figures, "surfdata_stations", lambda *args: sta)

    def fail(*args, **kwargs):
        raise ValueError("bad range")

    drawn = []
    monkeypatch.setattr(inv_figures, "sections", fail)
    monkeypatch.setattr(inv_figures, "coverage", lambda *args: drawn.append(args))
    monkeypatch.setattr(gmt, "available", lambda: "PyGMT")
    inv_figures.make(cfg, Step())
    assert "  figures/sections.png not drawn: ValueError: bad range" in said
    assert {str(exc) for exc in Step.undrawn} == {"bad range"} and len(drawn) == 1  # the others are drawn


def test_depths_and_figures_of_the_slices():
    cfg, dep = config.defaults(), np.arange(12.0)
    assert inv_figures.slice_depths(cfg, dep) == [0, 2, 4, 7, 9, 11]
    cfg["plots"]["slice_depths_km"] = [0.4, 3.2, 3.9, 5, 6, 7, 8, 9]  # the nearest nodes, six in a figure
    figures = dict(inv_figures.sheets("slices", inv_figures.slice_depths(cfg, dep)))
    assert figures == {"slices": [0, 3, 4, 5, 6, 7], "slices_2": [8, 9]}


def test_a_section_goes_through_the_values_of_the_nodes():
    lon, lat, dep = np.linspace(10, 11, 5), np.linspace(20, 21, 5), np.array([0.0, 1.0, 3.0])
    v = np.add.outer(np.add.outer(lon, lat), dep)
    s, z, along = sections.along((lon, lat, dep, v), (10, 20), (11, 21), 3.0)
    np.testing.assert_allclose(along[0, [0, -1]], [30, 32])
    np.testing.assert_allclose(along[-1, [0, -1]], [33, 35])
    one = sections.along((np.array([0.0, s[-1]]), dep, np.array([dep, dep + 2])), (10, 20), (11, 21), 3.0)
    np.testing.assert_allclose(one[2] + 30, along)
    assert sections.directions((10, 20), (10.1, 21)) == ("S", "N")


def test_the_part_of_a_line_in_the_area_of_the_values():
    ring = np.array([(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)])
    line = "A", (-1, 1), (5, 1)
    np.testing.assert_allclose(maps.inside_ring(line, ring), np.array([1, 3]) / 6 * maps.line_length(line), atol=0.4)
    assert np.isnan(maps.inside_ring(("A", (3, 0), (3, 2)), ring)).all()  # beside it


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_sections_without_a_station_near_them(tmp_path):
    corners = {
        k: dict(lon=105 + 0.1 * i, lat=35 + 0.08 * j) for k, (i, j) in enumerate([(0, 0), (0, 1), (1, 0), (1, 1)])
    }
    lon, lat, dep = np.linspace(105, 105.1, 5), np.linspace(35, 35.08, 5), np.arange(3.0)
    lines = [("A", (105.02, 35.04), (105.08, 35.04))]
    assert len(sections.near(corners, *lines[0][1:])) == 0
    cfg = config.defaults()
    cfg["plots"].update(relief=None, dpi=50)
    model = lon, lat, dep, np.ones((5, 5, 3)) + dep
    rows = [sections.Section(line, model, colours.VELOCITY, (1, 3), "Vs (km/s)") for line in lines]
    sections.sections(cfg, rows, corners, str(tmp_path / "sections"))
    assert (tmp_path / "sections.png").exists() and (tmp_path / "sections.pdf").exists()


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_the_sections_of_a_figure_have_their_elevations_in_one_unit(tmp_path, monkeypatch):
    """The ground rises by 1.5 km along the first line and is level along the second."""
    x, y = np.arange(104.9, 105.2, 0.005), np.arange(34.9, 35.2, 0.005)
    rise = np.broadcast_to(15000 * (x - 104.9), (len(y), len(x)))
    grid = xr.DataArray(rise, coords=dict(lat=y, lon=x), dims=("lat", "lon"))
    grid.lat.attrs["units"], grid.lon.attrs["units"] = "degrees_north", "degrees_east"
    grid.to_netcdf(tmp_path / "rise.nc", engine="scipy")
    corners = {k: dict(lon=105 + 0.1 * (k % 2), lat=35 + 0.08 * (k // 2)) for k in range(4)}
    model = np.linspace(105, 105.1, 5), np.linspace(35, 35.08, 5), np.arange(3.0), np.ones((5, 5, 3)) + np.arange(3)
    lines = [("A", (105, 35.04), (105.1, 35.04)), ("B", (105.05, 35), (105.05, 35.08))]
    cfg = config.defaults()
    cfg["plots"].update(relief=str(tmp_path / "rise.nc"), dpi=50)
    rows = [sections.Section(line, model, colours.VELOCITY, (1, 3), "Vs (km/s)") for line in lines]
    units, draw = [], sections.ground
    monkeypatch.setattr(sections, "ground", lambda cv, el, unit, *a: (units.append(unit), draw(cv, el, unit, *a)))
    sections.sections(cfg, rows, corners, str(tmp_path / "both"))
    sections.sections(cfg, rows[1:], corners, str(tmp_path / "level"))
    assert units == ["km", "km", "m"]


def test_changes_are_relative_to_the_mean_under_the_stations(monkeypatch):
    """Depth 2 is 1 km/s faster everywhere and its eastern half 10 % more: no change at depth 1, +-5 % or so at 2."""
    lon, lat, dep = np.linspace(105, 105.1, 11), np.linspace(35, 35.08, 9), np.arange(2.0)
    v = np.ones((11, 9, 2)) * [2.0, 3.0]
    v[lon > 105.05, :, 1] *= 1.1
    corners = {k: dict(lon=105 + 0.1 * (k % 2), lat=35 + 0.08 * (k // 2)) for k in range(4)}
    drawn = []
    monkeypatch.setattr(inv_figures, "sections", lambda cfg, rows, *args, **kwargs: drawn.extend(rows))
    inv_figures.changes(config.defaults(), (lon, lat, dep, v), corners, "Vs", "x")
    change = drawn[0].model[3]
    np.testing.assert_allclose(change[:, :, 0], 0, atol=1e-9)
    np.testing.assert_allclose(change[-1, :, 1] - change[0, :, 1], 100 * 0.3 / v[:, :, 1].mean(), rtol=0.05)
    assert change[0, 0, 1] < 0 < change[-1, 0, 1] and drawn[0].limits[0] == -drawn[0].limits[1]
    v[5, 4, 1] = np.nan  # a node that swant twostep did not invert
    inv_figures.changes(config.defaults(), (lon, lat, dep, v), corners, "Vs", "x")
    assert np.isfinite(drawn[-1].limits).all() and np.isnan(drawn[-1].model[3]).sum() == 1


def test_the_sections_lie_where_they_are_asked_for_or_between_the_stations():
    cfg = config.defaults()
    corners = {
        k: dict(lon=105 + 0.1 * i, lat=35 + 0.08 * j) for k, (i, j) in enumerate([(0, 1), (1, 0), (2, 1), (1, 2)])
    }
    for _, a, b in maps.lines_of(cfg, corners):
        x, y = (np.abs(np.array([a[k], b[k]]) - c) / w for k, c, w in ((0, 105.1, 0.1), (1, 35.08, 0.08)))
        np.testing.assert_allclose(x + y, 1, atol=0.01)  # the ends are on the edge of the diamond
    cfg["plots"]["section_lines"] = [[105, 35, 105.2, 35.1], [105.1, 35, 105.1, 35.16]]
    assert maps.lines_of(cfg, corners) == [("A", (105, 35), (105.2, 35.1)), ("B", (105.1, 35), (105.1, 35.16))]


def test_the_range_of_one_value_everywhere():
    lo, hi = maps.rounded_range(5.0, 5.0)
    assert lo < 5 < hi
    lo, hi = maps.rounded_range(0.0, 0.0)
    assert lo <= 0 < hi


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_a_relief_that_ends_inside_the_map_is_refused(tmp_path):
    x, y = np.arange(105, 105.05, 0.001), np.arange(34.9, 35.2, 0.001)
    grid = xr.DataArray(
        np.random.default_rng(0).random((len(y), len(x))), coords=dict(lat=y, lon=x), dims=("lat", "lon")
    )
    grid.to_netcdf(tmp_path / "half.nc", engine="scipy")
    said = []
    cfg = config.defaults()
    cfg["plots"].update(relief=str(tmp_path / "half.nc"), dpi=50)
    corners = {k: dict(lon=105.01 + 0.1 * (k % 2), lat=35 + 0.08 * (k // 2)) for k in range(4)}
    maps.panels(cfg, [(np.array([105.01, 105.11]), np.array([35, 35.08]), np.eye(2))], ["a"], corners,
                str(tmp_path / "map"), colours.VELOCITY, (0, 1), "Vs (km/s)", log=said.append)  # fmt: skip
    assert "does not cover the map" in said[0] and (tmp_path / "map.png").exists()


def test_stations_lie_on_the_axis_of_a_long_section():
    """The last station of a line at its end, not beyond: both distances are those on the ellipsoid."""
    ends = {"A": dict(lon=0.0, lat=0.0), "B": dict(lon=10.0, lat=10.0)}
    at = sections.near(ends, (0.0, 0.0), (10.0, 10.0), whole=True)
    np.testing.assert_allclose(at, [0, maps.line_length(("", (0.0, 0.0), (10.0, 10.0)))], atol=1e-9)


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_the_median_of_the_final_model_is_that_of_all_nodes_with_data(tmp_path, monkeypatch):
    """Also of the nodes above others without data; and a model of one velocity has an axis."""
    z = [0.0, 1.0, 2.0, 3.0]

    class Step:
        path = fig = staticmethod(lambda name: str(tmp_path / name))
        say = staticmethod(print)

    drawn = []
    monkeypatch.setattr(inv_curves, "_layers", lambda z, v, f=inv_curves._layers: drawn.append(v) or f(z, v))
    for columns, deep in (([[2, 3, 4, 5], [4, 5, 6, 7], [5, 6, 7, 8]], 0.0), ([[2, 2, 2, 2]] * 3, 1.0)):
        rows = [
            (10 + 0.01 * j, 20.0, dep, v, 0.0, 1.0 if k == 0 or j == 0 else deep)
            for j, column in enumerate(columns)
            for k, (dep, v) in enumerate(zip(z, column))
        ]
        head = dict(delimiter=",", comments="")
        np.savetxt(tmp_path / "vs_model.csv", rows, header="lon,lat,depth_km,vs_kms,dvs_percent,dws", **head)
        np.savetxt(tmp_path / "start_model.csv", np.c_[z, columns[0]], header="depth_km,vs_kms", **head)
        inv_curves.start_model(Step, 50, "Vs", lambda z: z < 9)
        assert (tmp_path / "vs_model_1d.png").exists()
        (tmp_path / "vs_model_1d.png").unlink()
        np.testing.assert_allclose(drawn[-1], [4, 3, 4] if deep == 0 else [2, 2, 2])


def test_scale_bar_avoids_stations_in_bottom_corners():
    # Empty corners -> inside bottom left
    top = {f"S{i}": dict(lon=105.0 + 0.05 * i, lat=35.1) for i in range(4)}
    top["C"] = dict(lon=105.075, lat=35.0)
    assert maps.Frame(top, width=6.0).scale(name="0 km")[1:] == ("BL", False)
    # Bottom left occupied -> inside bottom right
    bl = dict(top, BL=dict(lon=105.0, lat=35.0))
    assert maps.Frame(bl, width=6.0).scale(name="0 km")[1:] == ("BR", False)
    # Both bottom corners occupied -> outside top right (or top left without panel title)
    both = dict(bl, BR=dict(lon=105.15, lat=35.0))
    assert maps.Frame(both, width=6.0).scale(name="0 km")[1:] == ("TR", True)
    assert maps.Frame(both, width=6.0).scale(name=None)[1:] == ("TL", True)


@pytest.mark.parametrize("nodes, most, drawn", [(6, None, 6), (9, None, 6), (6, 4, 3)])
def test_a_checkerboard_shows_the_depths_or_tells_which(tmp_path, monkeypatch, nodes, most, drawn):
    from swant.plotting import checker_figures

    seen, said = [], []

    class Step:
        say = staticmethod(said.append)
        path = fig = staticmethod(lambda name: str(tmp_path / name))

    monkeypatch.setattr(checker_figures, "inversion_stations", lambda cfg: {})
    monkeypatch.setattr(maps, "panels", lambda cfg, layers, names, *a, ncol, **k: seen.append((names, ncol)))
    z, y, x = np.meshgrid(np.arange(nodes), [35.0, 35.1], [105.0, 105.1], indexing="ij")
    v = np.where((x > 105) == (y > 35), 10.0, -10.0)
    m = np.c_[x.ravel(), y.ravel(), z.ravel(), v.ravel(), v.ravel()]
    checker_figures.draw(with_curve(tmp_path, 20.0), Step(), "checker", m, [("", 3, 4)], "dVs (%)", most)
    ((names, ncol),) = seen
    assert names[0] == "Input" and len(names) == 1 + drawn and names[-1] == "%d km" % (nodes - 1)
    assert ncol == (4 if len(names) > 6 else 3)
    assert len(said) == (drawn < nodes)
    if said:
        assert "maps at %d of the %d depths, 0, " % (drawn, nodes) in said[0]


def test_checker_recovery_titles(tmp_path):
    from swant.plotting import checker_figures

    class Step:
        def path(self, name):
            return str(tmp_path / name)

    assert checker_figures._recovery(Step(), "checker") == []
    (tmp_path / "recovery.csv").write_text(
        "depth_km,nodes_with_data,correlation,slope\n0.0000,100,0.950,0.845\n75.0000,90,0.849,0.353\n"
    )
    rows = checker_figures._recovery(Step(), "checker")
    assert checker_figures._slope(rows, "", 0.0) == pytest.approx(0.845)
    assert checker_figures._slope(rows, "", 75.0) == pytest.approx(0.353)
    assert checker_figures._slope(rows, "", 10.0) is None
    (tmp_path / "recovery.csv").write_text(
        "case,parameter,depth_km,nodes_with_data,correlation,slope,rms_error_percent,slope_min,slope_max\n"
        "both,vsv,0.2000,100,0.900,0.840,1.0,0.8,0.9\n"
        "both,gamma,0.2000,100,0.800,nan,1.0,nan,nan\n"
    )
    jrows = checker_figures._recovery(Step(), "pattern_both")
    assert checker_figures._slope(jrows, "Vsv", 0.2) == pytest.approx(0.84)
    assert checker_figures._slope(jrows, "Vsh/Vsv", 0.2) is None
