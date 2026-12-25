"""Paths over topography: travel times on surfaces whose shortest paths are known, their derivatives, the lengths of the
pairs, and the files of swant disp and swant inv."""

import numpy as np

from swant import topography
from swant.geo import km_per_degree
from swant.inversion import dsurf_forward as forward
from swant.inversion import dsurf_input
from swant.inversion import project as P

LAT0, LON0 = 30.0, 100.0
KX, KY = km_per_degree(LAT0)


def ground(h, half=16.0, step=0.1):
    """The Topography of h(x, y) (km, east and north of the centre) out to `half` km."""
    a = np.arange(-half, half + step / 2, step)
    return topography.Topography(LON0 + a / KX, LAT0 + a / KY, h(*np.meshgrid(a, a)))


def project(folder, surface, points, wavelength, kind="phase"):
    """A project with the first point as the source and the others as receivers, nodes 1 km apart."""
    folder.mkdir()
    places = [(round(LAT0 + y / KY, 6), round(LON0 + x / KX, 6)) for x, y in points]
    records = [dict(sta1=places[0], sta2=p, index={(P.KINDS[kind][1], 1): 2.0}) for p in places[1:]]
    P.write_surfdata(records, folder / "surfdata.dat")
    g = P.grid([(LAT0 + s / KY, LON0 + s / KX) for s in (-10.0, 10.0)], 1.0)
    inv = dict(weight=1, damping=1, vs_min=1, vs_max=5, iterations=1, outlier_mad=3, travel_times="rays")
    P.write_control(folder / "DSurfTomo.in", g, 2, len(points), inv, {kind: [1.0]})
    P.write_model(folder / "MOD", [0.0, 1.0], [2.0, 2.0], g)
    if surface:
        (folder.parent / "out" / "3_disp" / "data").mkdir(parents=True)
        curve = "# reference\nheader\n" + "".join("%g,%g,%g,,\n" % (1 / t, t, wavelength) for t in (0.5, 2.0))
        (folder.parent / "out" / "3_disp" / "data" / "reference.csv").write_text(curve)
        write_grid(folder.parent / "topo.nc", surface)
        cfg = dict(data=dict(topography=str(folder.parent / "topo.nc")), output_dir=str(folder.parent / "out"))
        P.write_topography(folder, cfg, g, {kind: [1.0]})
    return dsurf_input.read_project(folder)


def write_grid(path, t):
    from scipy.io import netcdf_file

    with netcdf_file(path, "w") as f:
        for name, v in (("lat", t.lat[::-1]), ("lon", t.lon)):  # north to south, as some grids
            f.createDimension(name, len(v))
            f.createVariable(name, "d", (name,))[:] = v
        f.createVariable("z", "f", ("lat", "lon"))[:] = 1000 * t.z[::-1]


def maps(project, velocity):
    """Kernels of the velocity map itself [ny, nx], dv / dmodel = 1."""
    c = project.control
    partials = np.zeros((1, c.ny, c.nx, c.nz))
    partials[..., 0] = 1.0
    return forward.Kernels(np.broadcast_to(velocity, (1, c.ny, c.nx)).copy(), partials)


RING = [(8 * np.cos(a), 8 * np.sin(a)) for a in np.radians(np.arange(0, 360, 15))]


def inclined(x, y):
    return 0.3 * x + 0.2 * y


def test_times_on_an_inclined_plane_are_those_of_the_straight_lines_on_it(tmp_path):
    p = project(tmp_path / "p", ground(inclined), [(0.3, -0.4), *RING], 1.0)
    r = forward.forward(p, kernels=maps(p, 2.0))
    lat, lon = (np.degrees(a) for a in p.measurements.receiver_arrays(*(r.rows - [1, 0, 0]).T)[:2])
    d = np.c_[(lon - LON0) * KX, (90 - lat - LAT0) * KY] - [0.3, -0.4]
    np.testing.assert_allclose(r.times, np.hypot(np.hypot(*d.T), inclined(*d.T)) / 2.0, rtol=5e-3)
    # a uniform change of the velocity changes every time by -T / v
    np.testing.assert_allclose(r.jacobian.sum(axis=1).A1, -r.times / 2.0, rtol=2e-3)


def test_level_ground_changes_nothing(tmp_path):
    times = []
    for name, surface in (("level", ground(lambda x, y: 0 * x + 1.2)), ("none", None)):
        p = project(tmp_path / name, surface, [(0.3, -0.4), *RING], 1.0)
        times.append(forward.forward(p, kernels=maps(p, 2.0)).times)
    np.testing.assert_allclose(times[0], times[1], rtol=1e-6)


def test_the_ground_is_smoothed_for_the_wavelength_and_group_paths_follow_its_change_with_frequency():
    width = 4.0  # km, of the undulations across a west-east line
    t = ground(lambda x, y: 0.2 * np.sin(2 * np.pi * x / width), step=0.05)
    pair = dict(lon1=[LON0 - 8 / KX], lat1=[LAT0], lon2=[LON0 + 8 / KX], lat2=[LAT0])
    freqs, c = np.array([0.5, 1.0, 2.0]), np.array([3.0, 2.5, 2.0])
    phase, group = (v[0] - 1 for v in topography.stretches(t, pair, freqs, c))
    x = 2.5 * (c / freqs) / width  # the Gaussian leaves exp(-x^2 / 2) of the height
    slope = 0.2 * 2 * np.pi / width * np.exp(-(x**2) / 2)
    np.testing.assert_allclose(phase, slope**2 / 4, rtol=0.03, atol=1e-6)
    np.testing.assert_allclose(group, slope**2 / 4 * (1 + 2 * x**2), rtol=0.06, atol=1e-5)


def test_grids_are_read_from_north_to_south_as_well(tmp_path):
    t = ground(lambda x, y: 0.1 * x - 0.05 * y, half=2.0)
    write_grid(tmp_path / "t.nc", t)
    got = topography.read(tmp_path / "t.nc")
    np.testing.assert_allclose(got.z, t.z, atol=1e-7)
    np.testing.assert_allclose(got.lat, t.lat)
    assert got.holds(LON0, LAT0) and not got.holds(LON0 + 1, LAT0)


def test_the_correction_is_called_unreliable_where_the_waves_do_not_follow_the_relief():
    class Log(list):
        say = list.append

        def derive(self, key, value, rule):
            self.append((key, value))

    freqs, whole = np.array([1.0, 2.0, 3.0]), np.array([1.02, 1.04])
    log = Log()
    topography.report(log, freqs, 1 + np.outer(whole - 1, [0.1, 0.4, 0.8]), whole)
    assert log[1] == ("topography_trusted_from_hz", 3.0) and "below 3 Hz" in log[2] and "2.70 %" in log[2]
    log = Log()
    topography.report(log, freqs, 1 + np.outer(whole - 1, [0.1, 0.2, 0.3]), whole)
    assert log[1][1] is None and "at all frequencies" in log[2]
    log = Log()
    topography.report(log, freqs, 1 + np.outer(whole - 1, [0.6, 0.7, 0.8]), whole)
    assert log[1][1] == 1.0 and len(log) == 2
