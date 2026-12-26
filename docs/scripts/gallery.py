"""The pictures of the gallery and the home page: one size, no axes, the colours of SWANT.

python docs/scripts/gallery.py RUNS [NAME ...]      RUNS: a folder with the work folders of the examples, each under
                                                    the name of its example (quick, love, joint, areal, line ...)
"""

import sys
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np
from obspy.io.sac import SACTrace
from scipy.interpolate import RegularGridInterpolator

from swant import api
from swant.plotting import style as T

DOCS = Path(__file__).parents[1]
sys.path[:0] = [str(DOCS.parent / "examples" / part) for part in ("scripts", "methods/noise_direction")]
import arrays  # noqa: E402
import make_correlations  # noqa: E402  the noise of the noise direction example
import panels  # noqa: E402

RUNS = Path(sys.argv[1])
FRAME = -5.8, 5.8, -4.35, 4.35  # km, of the maps of the small arrays


def model(run, step="4_inv", file="vs_model.csv"):
    """-> x, y (km), depth, the columns [x, y, depth]."""
    lon, lat, depth, values = api.read_model(RUNS / run / step / "data" / file)
    return *panels.grid_km(lon, lat), depth, values


def change(run):
    x, y, depth, values = model(run)
    return x, y, depth, panels.percent(values["vs_kms"], x, y, depth, values["dws"] > 0)


def near(values, v):
    return int(np.argmin(np.abs(np.asarray(values) - v)))


def velocity(ax, x, y, v, stations, frame=FRAME):
    use = np.ix_((x > frame[0]) & (x < frame[1]), (y > frame[2]) & (y < frame[3]))
    T.map_panel(ax, x, y, v, T.VELOCITY, T.velocity_range(v[use]), stations, frame)


def vs_map(run, depth, array="quick", frame=FRAME):
    def draw(ax):
        x, y, z, values = model(run)
        velocity(ax, x, y, values["vs_kms"][:, :, near(z, depth)], arrays.stations(array)[0], frame)

    return draw


def period_map(kind, period):
    def draw(ax):
        maps = api.read_maps(RUNS / "quick" / "output" / "5_maps" / "data" / "maps.csv", kind)
        x, y = panels.grid_km(maps.lon, maps.lat)
        velocity(ax, x, y, maps.values["v_kms"][:, :, near(maps.period, period)], arrays.stations("quick")[0])

    return draw


def anisotropy(ax):
    x, y, z, values = model("joint/rayleigh", "5_joint", "anisotropic_model.csv")
    ratio = 100 * (values["vsh_vsv"][:, :, near(z, 0.2)] - 1)
    T.map_panel(ax, x, y, ratio, T.CHANGE, (-15, 15), arrays.stations("quick")[0], FRAME)


def bodies(ax):
    x, y, z, values = model("waves/waves")
    v = values["vs_kms"][:, :, near(z, 0.4)]
    T.map_panel(ax, x, y, 100 * (v / np.median(v) - 1), T.CHANGE, (-20, 20), arrays.stations("quick")[0], FRAME)


def section(ax):
    x, y, z, v = change("line/part2/output")
    stations = (arrays.stations("line")[0] - arrays.LINE_CENTRE) @ arrays.LINE_ALONG
    ends = arrays.on_line(np.array([stations.min(), stations.max()]))
    _, deep, found = T.along(x, y, z[:-1], v, *ends, 2.0)
    s = np.linspace(stations.min(), stations.max(), len(found))
    T.section_panel(ax, s, deep, found, T.CHANGE, (-30, 30), "", stations[::4])


def network(ax):
    lon, lat, z, values = api.read_model(RUNS / "regional" / "output" / "4_inv" / "data" / "vs_model.csv")
    _, _, pairs, _, _ = api.read_correlations(RUNS / "regional" / "output" / "2_cc" / "data" / "stack.h5")
    stations = np.unique([(p["lon" + k], p["lat" + k]) for p in pairs for k in "12"], axis=0)
    velocity(ax, lon, lat, values["vs_kms"][:, :, near(z, 5)], stations, (-111.7, -108.2, 39.4, 41.6))
    ax.set_aspect("auto")


def spectrum(ax):
    folder = RUNS / "quick" / "output" / "3_disp" / "data"
    with h5py.File(folder / "fj.h5") as h:
        f, c, energy = h["freqs"][:], h["c"][:], h["image"][:]
    ref = api.read_reference(folder / "reference.csv")
    T.image(ax, np.log(f), c, energy / energy.max(axis=1, keepdims=True), T.ENERGY, (0, 1))
    for color, width in (("w", 5), (T.INK, 2.4)):
        ax.plot(np.log(ref["frequency_hz"]), ref["c_ref_kms"], color=color, lw=width)
    ax.set(xlim=np.log(f[[0, -1]]), ylim=(0.8, 3.6))


def direction(ax):
    ax.set_axis_off()
    ax = ax.figure.add_axes((0.08, 0.06, 0.84, 0.88), projection="polar", theta_offset=np.pi / 2, theta_direction=-1)
    azimuth = np.radians(np.arange(361))
    energy = make_correlations.energy(np.arange(361))
    ax.fill(azimuth, energy, color=T.BLUE, alpha=0.3)
    ax.plot(azimuth, energy, color=T.BLUE, lw=2.4)
    ax.set_xticks(np.radians(np.arange(0, 360, 45)), [])
    ax.set_yticks(ax.get_yticks()[1::2], [])


def source(ax):
    with h5py.File(RUNS / "noise_sources" / "output" / "5_sources" / "data" / "maps.h5") as h:
        band = h[sorted(k for k in h if isinstance(h[k], h5py.Group))[0]]
        axis, fit = band["axis_km"][:], band["b"][:]
        middle = arrays.to_xy(*h["middle_lon_lat"][:].reshape(2, 1))[0]
    T.image(ax, middle[0] + axis, middle[1] + axis, fit.T, T.AMOUNT, (0, np.nanmax(fit)))
    T.station_marks(ax, arrays.stations("quick")[0])
    ax.set(xlim=FRAME[:2], ylim=FRAME[2:], aspect="equal")


def two_forms(ax):
    for folder, color, ls in (("sac_c", T.INK, "-"), ("egf", T.RED, "--")):
        sac = SACTrace.read(str(RUNS / "existing_correlations" / folder / "SY.Q012_SY.Q021.sac"))
        f = np.fft.rfftfreq(len(sac.data), sac.delta)
        band = np.fft.irfft(np.fft.rfft(sac.data) * np.exp(-(((f - 1.0) / 0.35) ** 2)), len(sac.data))
        ax.plot(sac.b + sac.delta * np.arange(len(band)), band / np.abs(band).max(), color=color, ls=ls, lw=2.2)
    ax.set(xlim=(2, 9))


def weights(ax):
    """The same slice with three weights, a third of the picture each."""
    ax.set_axis_off()
    for n, run in enumerate(("smoothing/weight_0.02", "quick/output", "smoothing/weight_1")):
        x, y, z, v = change(run)
        part = ax.figure.add_axes((n / 3, 0, 1 / 3, 1), xticks=[], yticks=[])
        T.map_panel(part, x, y, v[:, :, near(z, 0.4)], T.CHANGE, (-30, 30), None, (-1.0, 3.6, -5.2, 5.15))
        part.set_aspect("auto")


def kernel(ax):
    with h5py.File(RUNS / "quick" / "output" / "5_resolution" / "data" / "centre_kernels.h5") as h:
        k, z, node = h["kernels"][:], h["depth_km"][:], h["node_lon_lat"][:]
        x, y = panels.grid_km(h["lon"][:], h["lat"][:])
    at = [float(v[0]) for v in panels.grid_km(node[:1], node[1:])]
    v = k[near(z, 1.0)][:, :, near(y, at[1])]
    fine, deep = np.linspace(at[0] - 2.6, at[0] + 2.6, 300), np.linspace(0, z[-1], 300)
    v = RegularGridInterpolator((z, x), v / np.abs(v).max(), method="cubic")(
        tuple(np.meshgrid(deep, fine, indexing="ij"))
    )
    T.image(ax, fine, deep, v.T, T.CHANGE, (-1, 1))
    ax.plot(at[0], 1.0, "+", color="w", ms=16, mew=2.4)
    ax.set(xlim=fine[[0, -1]], ylim=(z[-1], 0))


def record_section(ax):
    lag, ccf, pairs, fs, _ = api.read_correlations(RUNS / "quick" / "output" / "2_cc" / "data" / "stack.h5")
    f = np.fft.rfftfreq(len(lag), 1 / fs)
    wave = np.fft.irfft(np.fft.rfft(ccf, axis=1) * np.exp(-(((f - 0.9) / 0.35) ** 2)), len(lag), axis=1)
    for d in np.arange(1.2, 12.5, 0.75):
        use = np.abs(pairs["dist_km"] - d) < 0.375
        trace = np.mean(wave[use] / np.abs(wave[use]).max(axis=1, keepdims=True), axis=0)
        ax.plot(lag, d + 0.75 * trace, color=T.INK, lw=1)
    ax.set(xlim=(-10, 10), ylim=(0.2, 13))


PICTURES = dict(
    quick=vs_map("quick/output", 0.4), love=vs_map("love/output", 0.2), joint=anisotropy, maps=period_map("phase", 1.0),
    group_velocity=period_map("group", 1.0), waves=bodies,
    areal=vs_map("areal/part2/output", 0.4, "areal", (-7.8, 7.8, -5.85, 5.85)), line=section, regional=network,
    existing_correlations=two_forms, reference=spectrum, noise_direction=direction, noise_sources=source,
    smoothing=weights, resolution=kernel, python=record_section,
)  # fmt: skip
for name in sys.argv[2:] or PICTURES:
    fig = plt.figure(figsize=(3.2, 2.4))
    ax = fig.add_axes((0, 0, 1, 1))
    PICTURES[name](ax)
    ax.set(xticks=[], yticks=[], xlabel="", ylabel="")
    for spine in ax.spines.values():
        spine.set_visible(False)
    path = DOCS / "figures" / "gallery" / (name + ".png")
    fig.savefig(path, dpi=200)  # 640 x 480 pixels
    plt.close(fig)
