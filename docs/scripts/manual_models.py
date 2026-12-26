"""Figures of docs/manual on the inversion, its resolution and the design of an array (pages 6 to 8).

python docs/scripts/manual_models.py          about 2 minutes
"""

import numpy as np
from manual_common import DEPTH, VS, band, image, phase_velocity, save, square_array, title, uniform_noise
from manual_tomography import Tomography, checkerboard
from scipy.optimize import least_squares

from swant import api
from swant.inversion import waves
from swant.inversion.dsurf_bspline import gridder
from swant.plotting import colours

R = 6371.0  # km


def smoothing():
    """One dispersion curve with errors of 1 %, inverted with different weights of the smoothing."""
    freqs, error = np.geomspace(0.4, 5, 14), 0.01
    true = api.phase_velocity(DEPTH, VS, 1 / freqs)
    data = true * (1 + error * np.random.default_rng(3).normal(size=freqs.size))
    depth = np.r_[0, np.geomspace(0.05, 5, 22)]
    start = np.log(np.full(depth.size, 1.5))
    models, points = {}, []
    for weight in (0.03, 0.1, 0.3, 1, 3, 10, 30):

        def residuals(x, weight=weight):
            fit = (api.phase_velocity(depth, np.exp(x), 1 / freqs) / data - 1) / error
            return np.r_[np.nan_to_num(fit, nan=100), weight * np.diff(x) * 10]

        x = least_squares(residuals, start, diff_step=0.01, bounds=(np.log(0.1), np.log(6)), max_nfev=40).x
        rms = 100 * error * np.sqrt(np.mean(residuals(x)[: freqs.size] ** 2))
        models[weight] = np.exp(x)
        points.append((np.sqrt(np.sum(np.diff(x) ** 2)), rms))
        print("weight %g: misfit %.2f %%, roughness %.2f" % (weight, rms, points[-1][0]))
    points = np.array(points)

    def make(canvas):
        chosen = ((0.03, "too little"), (1, "in between"), (30, "too much"))
        for i, (weight, name) in enumerate(chosen):
            fig = canvas.at(4.1 * i, 0)
            left = "W" if i == 0 else "w"
            fig.basemap(
                region=[0, 6, 0, 3],
                projection="X3.7c/-7c",
                frame=[left + "Srt", "xa2f1+lVs (km/s)", "ya1f0.25+lDepth (km)"],
            )
            fig.plot(x=VS, y=DEPTH, pen="1.6p,black", label="true" if i == 2 else None)
            fig.plot(x=models[weight], y=depth, pen="1.6p,%s" % colours.RED, label="inverted" if i == 2 else None)
            title(fig, "abc"[i], name)
            if i == 2:
                fig.legend(position="JTR+jTR+o0.1c", box=False)
        fig = canvas.at(13.9, 0)
        fig.basemap(
            region=[0.15, 6, 0.4, 20], projection="X6cl/7cl", frame=["WSrt", "xa2f3+lRoughness", "ya1f3+lMisfit (%)"]
        )
        fig.plot(x=points[:, 0], y=points[:, 1], pen="0.8p,black,-")
        fig.plot(x=points[:, 0], y=points[:, 1], style="c0.2c", pen="0.8p,black", fill="white")
        for (x, y), weight in zip(points, models):
            fig.text(
                x=x,
                y=y,
                text="%g" % weight,
                justify="BL",
                offset="0.15c/0.08c",
                font="9p,Helvetica-Bold," + ("red" if weight == 1 else "black"),
            )
        title(fig, "d", "misfit and roughness")

    save("smoothing", make)


# a map of 1 km/s at a period of 1 s: a wavelength of 1 km; nodes 0.25 km apart
N, STEP = 60, 0.25
D = STEP / R
MAP = np.pi / 2 - (N - 3) / 2 * D, 2.0, D, D  # colatitude and longitude of the corner; across the equator, so flat


def station(x, y):
    return np.pi / 2 + y / R, MAP[1] + (N - 3) / 2 * D + x / R


def wave_time(velocity, length):
    """Travel time of the wave over `length` through the middle of the map, and its derivative (swant.inversion.waves)."""
    fine = gridder(np.float64, velocity, 8, 8)
    task = (velocity, fine, 1.0, np.array([station(-length / 2, 0)]), np.array([station(length / 2, 0)]), None)
    t, derivative = next(waves.phase_times([task], MAP, R, (8, 8, 8), 1))
    return t[0], derivative[0]


def rays_and_waves(length=8.0):
    """What a wave feels beside the ray, and the delay by a slow disc halfway along the path."""
    uniform = np.ones((N, N))
    _, derivative = wave_time(uniform, length)
    axis = (np.arange(N) - (N - 1) / 2) * STEP
    kernel = (
        -derivative.T / STEP**2
    )  # delay per area and relative slowness; [y, x]: the first index of the map is longitude
    # the disc: its share of each node
    fine = (np.arange(N * 10) - (N * 10 - 1) / 2) * STEP / 10
    x, y = np.meshgrid(fine, fine)
    sizes = np.array([0.3, 0.5, 0.75, 1, 1.5, 2, 3])
    share = []
    for size in sizes:
        disc = (np.hypot(x, y) < size / 2).reshape(N, 10, N, 10).mean(axis=(1, 3))
        delay = np.sum(disc * -derivative) * 0.05
        share.append(100 * delay / (0.05 * size))
        print("disc of %.2f wavelengths: %.0f %% of the delay along the ray" % (size, share[-1]))

    def make(canvas):
        top = np.percentile(np.abs(kernel[np.abs(axis) < 2][:, np.abs(axis) < 3]), 99)
        cpt = canvas.cpt("kernel", colours.CORRELATION, -top, top)
        fig = canvas.at(0, 0)
        box = dict(region=[-5, 5, -3, 3], projection="X11c/6.6c")
        fig.basemap(**box, frame=["WSrt", "xa2f1+lDistance (wavelengths)", "ya1f0.5+lDistance (wavelengths)"])
        image(fig, axis, axis, kernel, cpt)
        fig.basemap(**box, frame=["wsrt"])
        fig.plot(x=[-length / 2, length / 2], y=[0, 0], pen="0.8p,black,-")
        fig.plot(x=[-length / 2, length / 2], y=[0, 0], style="t0.35c", fill="black", pen="0.5p,white")
        title(fig, "a", "sensitivity of the travel time of a wave")
        canvas.colorbar(
            5,
            position="JBC+jTC+o0c/1.25c+w5c/0.25c+h",
            cmap=cpt,
            frame="xa1000+lEarlier       Effect of a slow spot       Later",
            annot=8,
            label=9,
        )
        fig = canvas.at(13.2, 0)
        fig.basemap(
            region=[0, 3.2, 0, 125],
            projection="X6.2c/6.6c",
            frame=["WSrt", "xa1f0.5+lDiameter of the disc (wavelengths)", "ya50f10+lDelay, % of that of the ray"],
        )
        fig.plot(x=[0, 3.2], y=[100, 100], pen="1.2p,gray50,-")
        fig.text(x=0.1, y=105, text="ray", font="9p,gray30", justify="LM")
        fig.plot(x=sizes, y=share, pen="1.4p,%s" % colours.BLUE)
        fig.plot(x=sizes, y=share, style="c0.18c", fill=colours.BLUE)
        title(fig, "b", "a slow disc on the path")

    save("rays_and_waves", make)


HALF = 8.0  # km, the array of the checkerboards covers -HALF to HALF


def wave_delays(t, slowness, wavelength=2.0, step=0.125):
    """Relative delays of the phase of a wave on the paths of t, to first order in the slowness change s:
    d ln G_AB = 2 k^2 s (i/4) H0(k r_A) H0(k r_B) / H0(k r) dA."""
    from scipy.special import hankel1

    k = 2 * np.pi / wavelength
    axis = np.arange(-1.5 * HALF, 1.5 * HALF, step) + step / 2
    x, y = np.meshgrid(axis, axis)
    s = slowness(x, y).ravel()
    field = {tuple(p): hankel1(0, k * np.maximum(np.hypot(x - p[0], y - p[1]).ravel(), step / 3)) for p in t.stations}
    change = np.array([np.sum(s * field[tuple(a)] * field[tuple(b)]) for a, b in zip(t.start, t.end)])
    return (0.5j * k**2 * change / hankel1(0, k * t.distance)).imag * step**2 / (k * t.distance)


def checkerboards():
    """Patterns of three sizes, recovered from travel times along rays and from those of waves 2 km long."""
    t = Tomography(square_array(8, 2 * HALF), 8.5, 69, shortest=4, weight=0.3)
    noise = 0.01 * np.random.default_rng(1).normal(size=t.distance.size)
    edge = lambda v: np.clip((HALF + 0.5 - np.abs(v)) / 0.5, 0, 1)  # flat outside the array
    columns = []
    for size in (4, 2, 1):
        pattern = lambda x, y, size=size: checkerboard(x, y, size, 0.08) * edge(x) * edge(y)
        true = pattern(t.x, t.y)
        row = [(true, "input, %g km" % size)]
        for name, data in (("rays", t.residuals(true)), ("waves", wave_delays(t, pattern))):
            found = t.invert(data + noise)
            share = 100 * np.sum((true * found)[t.seen]) / np.sum(true[t.seen] ** 2)
            print("%g km, %s: %.0f %%" % (size, name, share))
            row.append((found, "%s: %.0f %%" % (name, share)))
        columns.append(row)

    def make(canvas):
        cpt = canvas.cpt("change", colours.CHANGE, -8, 8)
        for i, column in enumerate(columns):
            for j, (slowness, name) in enumerate(column):
                fig = canvas.at(5.2 * i, 5.4 * (2 - j))
                box = dict(region=[-HALF, HALF, -HALF, HALF], projection="X4.6c/4.6c")
                fig.basemap(**box, frame="wsrt")
                image(fig, t.axis, t.axis, 100 * (1 / (1 + slowness) - 1), cpt)
                sides = ("W" if i == 0 else "w") + ("S" if j == 2 else "s") + "rt"
                fig.basemap(**box, frame=[sides, "xa5f1+lEast (km)", "ya5f1+lNorth (km)"])
                fig.plot(x=t.stations[:, 0], y=t.stations[:, 1], style="t0.16c", fill="black", pen="0.25p,white")
                title(fig, "abcdefghi"[3 * j + i], name)
        canvas.at(0, 0)
        canvas.colorbar(6, position="x7.5c/-1.4c+w6c/0.3c+h+jTC", cmap=cpt, frame="xa4+lVelocity change (%)")

    save("checkerboards", make)


def array_design():
    """What the aperture, the spacing and the days of recording decide."""
    looks = ((colours.RED, ""), (colours.BLUE, ",-"), ("black", ",.-"))
    wavelength = np.geomspace(0.1, 30, 300)
    reach = {}
    for width in (3, 6, 12):
        xy = square_array(7, width)
        i, j = np.triu_indices(len(xy), 1)
        r = np.hypot(*(xy[i] - xy[j]).T)
        reach[width] = np.array([100 * np.mean(r >= 2 * w) for w in wavelength])
        deepest = np.interp(-10, -reach[width], wavelength / 3)
        print(
            "width %g km: longest pair %.1f km, 10 %% of the pairs reach a depth of %.1f km" % (width, r.max(), deepest)
        )
    sizes = np.geomspace(0.4, 6, 14)
    recovered = {}
    for per_side in (6, 9, 14):
        t = Tomography(square_array(per_side, 12), 6.4, 81, weight=0.15)
        rng, found = np.random.default_rng(1), []
        for size in sizes:
            true = checkerboard(t.x, t.y, size, 0.08)
            got = t.invert(t.residuals(true) + 0.01 * rng.normal(size=t.distance.size))
            found.append(100 * np.sum((true * got)[t.seen]) / np.sum(true[t.seen] ** 2))
        recovered[12 / per_side] = found
        print("spacing %.1f km: half recovered at %.1f km" % (12 / per_side, np.interp(50, found, sizes)))
    hours, ratio = recording_time()

    def make(canvas):
        fig = canvas.at(0, 0)
        fig.basemap(
            region=[0, 3, 0, 100],
            projection="X5.4c/6c",
            frame=["WSrt", "xa1f0.5+lDepth, 1/3 wavelength (km)", "ya50f10+lPairs of two wavelengths (%)"],
        )
        for (width, y), (colour, dash) in zip(reach.items(), looks):
            fig.plot(x=wavelength / 3, y=y, pen="1.6p,%s%s" % (colour, dash), label="%g km" % width)
        fig.legend(position="JTR+jTR+o0.1c", box=False)
        title(fig, "a", "width of the array")
        fig = canvas.at(7, 0)
        fig.basemap(
            region=[0, 6, 0, 100],
            projection="X5.4c/6c",
            frame=["WSrt", "xa2f1+lSize of the pattern (km)", "ya50f10+lAmplitude recovered (%)"],
        )
        for (spacing, y), (colour, dash) in zip(recovered.items(), looks):
            fig.plot(x=sizes, y=y, pen="1.6p,%s%s" % (colour, dash), label="%.1f km" % spacing)
        fig.legend(position="JBR+jBR+o0.1c", box=False)
        title(fig, "b", "spacing of the stations")
        fig = canvas.at(14, 0)
        fig.basemap(
            region=[0.1, 50, 1, 50],
            projection="X5.4cl/6cl",
            frame=["WSrt", "xa1f3+lRecords (hours)", "ya1f3+lSignal-to-noise ratio"],
        )
        fig.plot(x=hours, y=ratio[-1] * np.sqrt(hours / hours[-1]), pen="1.2p,gray50", label="square root of time")
        fig.plot(x=hours, y=ratio, style="c0.2c", fill=colours.BLUE, label="0.5-1 Hz, 6 km")
        fig.legend(position="JBR+jBR+o0.1c", box=False)
        title(fig, "c", "length of the records")

    save("array_design", make)


def recording_time(low=0.5, high=1.0, distance=6.0):
    """Signal-to-noise ratio of a stack of random noise as it grows (median of 8 trials) -> (hours, ratio)."""
    fs, window = 10.0, 100.0
    f = np.fft.rfftfreq(int(fs * window), 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    use = band(f, low, high)
    inside = use > 0
    rng = np.random.default_rng(0)
    counts = np.unique(np.geomspace(4, 1500, 14).astype(int))
    lag = np.abs(window * np.fft.fftfreq(int(fs * window)))
    signal = np.abs(np.fft.irfft(uniform_noise(f, distance, c) * use)).max() * 360  # 180 sources, two parts each
    ratios = []
    for _ in range(8):
        total, done, row = np.zeros(f.size, complex), 0, []
        angle = rng.uniform(0, 2 * np.pi, 180)
        wave = np.exp(1j * np.outer((2 * np.pi * f / c)[inside], np.cos(angle)) * distance)
        for n in counts:
            size = n - done, inside.sum(), 180
            noise = rng.normal(size=size) + 1j * rng.normal(size=size)
            total[inside] += np.sum(np.conj(noise.sum(axis=2)) * np.einsum("wfs,fs->wf", noise, wave), axis=0)
            done = n
            x = np.fft.irfft(total / n * use)
            row.append(signal / np.sqrt(np.mean(x[(lag > 20) & (lag < 45)] ** 2)))
        ratios.append(row)
    return counts * window / 3600, np.median(ratios, axis=0)


if __name__ == "__main__":
    smoothing()
    rays_and_waves()
    checkerboards()
    array_design()
