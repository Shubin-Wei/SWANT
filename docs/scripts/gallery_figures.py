"""The figures of the gallery that SWANT does not draw itself.

    python docs/scripts/gallery_figures.py RUNS OUT [NAME ...]

RUNS holds the folders the examples were run into: quick, group_velocity, waves, noise_direction, existing_correlations
(examples/*/run.sh).  OUT keeps the figures as PDF; docs/figures/gallery gets them as SVG.
"""

import runpy
import subprocess
import sys
from pathlib import Path

import compare as C
import h5py
import numpy as np
from obspy.io.sac import SACTrace

EXAMPLES = Path(__file__).parents[2] / "examples"
sys.path.insert(0, str(EXAMPLES / "scripts"))
import panels  # noqa: E402
import truth  # noqa: E402

from swant import api  # noqa: E402
from swant.plotting import colours, maps  # noqa: E402
from swant.plotting import gmt as G  # noqa: E402

RUNS, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
RED, BLUE = colours.RED, colours.BLUE


def model(path):
    """The Vs model of a run at the depth nearest z: a function of z -> (lon, lat, Vs), and the range of Vs there."""
    cfg, places = C.run(RUNS / path)
    lon, lat, depth, values = api.read_model(C.result(cfg, "4_inv", "vs_model.csv"))
    at = lambda z: (lon, lat, values["vs_kms"][:, :, int(np.argmin(np.abs(depth - z)))])
    ring = maps.hull_ring(*np.array([(s["lon"], s["lat"]) for s in places.values()]).T)
    return cfg, places, at, lambda z: maps.image(*at(z), ring)


def limits(*images):
    lo, hi = np.nanpercentile(np.stack(images), (1, 99))
    return np.floor(lo * 20) / 20, np.ceil(hi * 20) / 20


def velocity_colours(out):
    cfg, places, at, image = model("quick/config.yaml")
    names = list(colours.VELOCITY)
    maps.panels(cfg, [at(0.4)] * 4, names, places, out, [colours.VELOCITY[n] for n in names], limits(image(0.4)),
                "Vs (km/s)", ncol=2)  # fmt: skip


def group_velocity(out):
    models = [model(p) for p in ("quick/config.yaml", "group_velocity/group.yaml", "group_velocity/both.yaml")]
    layers, names, ranges = [], [], []
    for z in (0, 0.4):
        same = limits(*(m[3](z) for m in models))
        for name, m in zip(("Phase", "Group", "Both"), models):
            layers.append(m[2](z))
            names.append("%s, %g km" % (name, z))
            ranges.append(same)
    cfg, places = models[0][:2]
    maps.panels(cfg, layers, names, places, out, colours.velocity(cfg), ranges, "Vs (km/s)", ncol=3)


def wave_travel_times(out):
    example = runpy.run_path(EXAMPLES / "methods/waves/make_correlations.py")
    layers, ends = [], []
    for name in ("rays", "waves"):
        cfg, places, at, _ = model("waves/%s.yaml" % name)
        lon, lat, v = at(0.4)
        x, y = np.meshgrid(*panels.grid_km(lon, lat), indexing="ij")
        beside = (example["inside"](x, y) == 0) & (np.hypot(x, y) < 7)
        layers.append((lon, lat, 100 * (v / np.median(v[beside]) - 1)))
        ends = lon[0], lon[-1], lat[0], lat[-1]
    fine = np.linspace(*ends[:2], 300), np.linspace(*ends[2:], 300)
    x, y = np.meshgrid(*panels.grid_km(*fine), indexing="ij")
    layers.insert(0, (*fine, example["vs_percent"](x, y, 0.4)))

    def circles(k, cv, m):
        for a, b, d in example["BODIES"]:
            t = np.linspace(0, 2 * np.pi, 100)
            x = np.interp(a + d / 2 * np.cos(t), panels.grid_km(*fine)[0], fine[0])
            y = np.interp(b + d / 2 * np.sin(t), panels.grid_km(*fine)[1], fine[1])
            cv.fig.plot(x=x, y=y, pen="0.8p,black,4_2", **m.at)

    maps.panels(cfg, layers, ("True", "Rays", "Waves"), places, out, colours.CHANGE, (-20, 20), "Change of Vs (%)",
                one_bar=True, overlay=circles)  # fmt: skip


def axes(cv, place, size, region, x, y, log=""):
    """The axes of a graph (cm; log: "l" for a logarithmic x axis) -> what its lines and points take."""
    here = dict(region=region, projection="X%gc%s/%gc" % (size[0], log, size[1]))
    cv.at(*place).basemap(frame=["WSrt", x, y], **here)
    return here


def existing_correlations(out):
    work = RUNS / "existing_correlations"

    def make(cv, relief):
        here = axes(cv, (2, 2), (6.5, 5), [0, 10, -1.1, 1.5], "xa2f1+lLag (s)", "ya0.5f0.25+lAmplitude, normalised")
        for folder, text, pen in (("sac_c", "C", "1.2p,black"), ("egf", "-dC/dt", "1.2p,%s,5_2" % RED)):
            sac = SACTrace.read(str(work / folder / "SY.Q012_SY.Q021.sac"))
            f = np.fft.rfftfreq(len(sac.data), sac.delta)
            band = np.fft.irfft(np.fft.rfft(sac.data) * np.exp(-(((f - 1.0) / 0.35) ** 2)), len(sac.data))  # 0.5-1.5 Hz
            lag = sac.b + sac.delta * np.arange(len(band))
            show = (lag >= 0) & (lag <= 10)
            cv.fig.plot(x=lag[show], y=(band / np.abs(band).max())[show], pen=pen, label=text, **here)
        cv.fig.legend(position="JTL+jTL+o0.15c", box=False)
        here = axes(
            cv, (10.3, 2), (6.5, 5), [0.45, 3, -3, 34], "xa2f3+lFrequency (Hz)", "ya10f5g50+lVelocity error (%)", "l"
        )
        for path, text, colour in (("right.yaml", "Right convention", BLUE), ("wrong.yaml", "Wrong convention", RED)):
            table, error, _ = truth.errors(C.result(api.load_config(work / path), "3_disp", "dispersion.csv"))
            f, n = np.unique(table["frequency_hz"], return_counts=True)
            f = f[n >= 20]
            q = np.array([np.percentile(error[table["frequency_hz"] == v], [16, 50, 84]) for v in f])
            cv.fig.plot(x=np.r_[f, f[::-1]], y=np.r_[q[:, 0], q[::-1, 2]], fill=colour, transparency=80, **here)
            cv.fig.plot(x=f, y=q[:, 1], pen="1.6p," + colour, label=text, **here)
        cv.fig.legend(position="JTR+jTR+o0.15c", box=False)

    G.draw(C.SETTINGS, make, out)


def noise_direction(out):
    source = runpy.run_path(EXAMPLES / "methods/noise_direction/make_correlations.py")["energy"]
    work = RUNS / "noise_direction"
    runs = {n: api.load_config(work / ("%s.yaml" % n)) for n in ("measured", "corrected")}
    with h5py.File(C.result(runs["corrected"], "3_disp", "measurements.h5")) as h:
        energy, azimuth = h["noise_energy"][:], h["noise_azimuth_deg"][:]
    estimated = np.median(energy[np.isfinite(energy).all(axis=1)], axis=0)
    theta = np.arange(0, 361)
    true = source(theta)

    def make(cv, relief):
        here = dict(region=[0, 360, 0, 3.6], projection="P5c+a")
        cv.at(2, 2).basemap(frame=["xg90", "yg1"], **here)
        cv.fig.text(x=[0, 90, 180, 270], y=[4] * 4, text=list("NESW"), font="10p,Helvetica-Bold", no_clip=True, **here)
        cv.fig.plot(x=theta, y=true / true[:-1].mean(), pen="1.4p,black", label="True", **here)
        cv.fig.plot(
            x=np.r_[azimuth, azimuth[0]],
            y=np.r_[estimated, estimated[0]],
            pen="1.4p," + BLUE,
            label="Estimated",
            **here,
        )
        cv.fig.legend(position="JBC+jTC+o0c/0.6c", box=False)
        here = axes(
            cv,
            (9.3, 2),
            (7.5, 5),
            [0, 180, -3, 3],
            "xa45f15+lAzimuth of the path (@.)",
            "ya1f0.5g3+lVelocity error (%)",
        )
        for (name, cfg), colour, text in zip(
            runs.items(), (RED, BLUE), ("Before the correction", "After the correction")
        ):
            table, error, path = truth.errors(C.result(cfg, "3_disp", "dispersion.csv"))
            waves = path["distance"] * table["frequency_hz"] / table["c_kms"]
            use = (waves >= 2) & (waves < 3)
            bins = (path["azimuth"][use] % 180 // 20).astype(int)
            q = np.array([np.percentile(error[use][bins == b], [16, 50, 84]) for b in range(9)])
            x = np.arange(10, 180, 20) + (3 if name == "corrected" else -3)
            data = np.c_[x, q[:, 1], q[:, 1] - q[:, 0], q[:, 2] - q[:, 1]]
            cv.fig.plot(x=x, y=q[:, 1], pen="1.2p," + colour, label=text, **here)
            cv.fig.plot(data=data, style="c0.17c", fill=colour, error_bar="y+a+w0p+p0.8p," + colour, **here)
        cv.fig.legend(position="JTR+jTR+o0.15c", box=False)

    G.draw(C.SETTINGS, make, out)


def topography(out):
    """A path over a sine-shaped ground of 0.3 rms slope, and by how much the velocity from the map distance is too low:
    the length of the ground over the map for normally distributed slopes, whose rms along a path is 1/sqrt(2) of the rms of
    the gradient."""
    s = np.linspace(-6, 6, 2001)
    weight = np.exp(-(s**2) / 2)
    slopes = np.linspace(0, 0.5, 51)
    longer = np.array([np.sum(weight * np.sqrt(1 + (a * s) ** 2 / 2)) / weight.sum() for a in slopes])

    def make(cv, relief):
        here = axes(cv, (2, 2), (8, 3), [0, 10, 0, 2.2], "xa2f1+lDistance on the map (km)", "ya1f0.5+lHeight (km)")
        x = np.linspace(0, 10, 500)
        ground = 0.9 + 0.3 * np.sqrt(2) / (2 * np.pi / 5) * np.sin(2 * np.pi * x / 5)
        cv.fig.plot(x=np.r_[0, x, 10], y=np.r_[0, ground, 0], fill="gray85", **here)
        on = (x >= 1) & (x <= 9)
        cv.fig.plot(x=[1, 9], y=[1.75, 1.75], pen="1.4p,%s,5_3" % BLUE, **here)
        cv.fig.plot(x=x[on], y=ground[on], pen="2p," + RED, **here)
        ends = x[on][[0, -1]], ground[on][[0, -1]]
        cv.fig.plot(x=ends[0], y=ends[1], style="i0.35c", fill="black", offset="0c/0.18c", **here)
        cv.fig.text(x=5, y=1.95, text="on the map", font="9p,Helvetica," + BLUE, **here)
        cv.fig.text(x=5, y=0.35, text="along the ground", font="9p,Helvetica," + RED, **here)
        here = axes(
            cv, (12, 2), (5.5, 5), [0, 0.5, -6, 0], "xa0.1f0.05+lRms slope of the ground", "ya1f0.5+lVelocity error (%)"
        )
        cv.fig.plot(x=slopes, y=100 * (1 / longer - 1), pen="1.6p,black", **here)

    G.draw(C.SETTINGS, make, out)


def attenuation(out):
    """Constant Q: c(f) = c(1 Hz) (1 + ln f / (pi Q)) (Aki and Richards 2002, eq. 5.94)."""
    f = np.geomspace(0.1, 10, 50)

    def make(cv, relief):
        here = axes(
            cv, (2, 2), (9, 5.5), [0.1, 10, -4, 4], "xa1f3+lFrequency (Hz)", "ya2f1g10+lChange of velocity (%)", "l"
        )
        for q, colour in ((20, RED), (50, "black"), (80, BLUE)):
            cv.fig.plot(x=f, y=100 * np.log(f) / (np.pi * q), pen="1.6p," + colour, label="Q = %d" % q, **here)
        cv.fig.legend(position="JTL+jTL+o0.2c", box=False)

    G.draw(C.SETTINGS, make, out)


def python(out):
    script = EXAMPLES / "methods" / "python" / "my_figure.py"
    subprocess.run([sys.executable, script, RUNS / "quick" / "config.yaml", out + ".pdf"], check=True)


FIGURES = (velocity_colours, group_velocity, wave_travel_times, existing_correlations, noise_direction, topography,
           attenuation, python)  # fmt: skip
for figure in FIGURES:
    name = figure.__name__
    if name in (sys.argv[3:] or [name]):
        figure(str(OUT / name))
        C.svg(str(OUT / name), "gallery/%s.svg" % name)
