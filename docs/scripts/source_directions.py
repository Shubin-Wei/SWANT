"""The figure of docs/manual/3_correlation: the part of every source direction in the correlation of two stations.

python docs/scripts/source_directions.py        writes docs/figures/manual/source_directions.svg
"""

import tempfile
from pathlib import Path

import numpy as np
import pygmt
import xarray as xr
from scipy.special import j0
from web import svg

from swant import api
from swant.plotting import colours, gmt

FIGURE = Path(__file__).parents[1] / "figures/manual/source_directions.svg"

# The ground: soft sediment over rock, depth (km) and Vs (km/s), linear between the nodes.
DEPTH = np.array([0, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5])
VS = np.array([0.6, 0.75, 0.9, 1.05, 1.3, 1.55, 1.8, 2.2, 2.5, 2.9, 3.1, 3.2])


def phase_velocity(freqs):
    """Phase velocity (km/s) of the Rayleigh waves of the ground, from its values at 60 frequencies."""
    f = np.geomspace(0.1, 10, 60)
    return np.interp(freqs, f, api.phase_velocity(DEPTH, VS, 1 / f))


def band(freqs, low, high):
    """A band from low to high (Hz) with smooth edges half an octave wide."""
    x = np.log2(np.maximum(freqs, 1e-9))
    up = np.clip((x - np.log2(low)) * 2 + 1, 0, 1)
    down = np.clip((np.log2(high) - x) * 2 + 1, 0, 1)
    return np.sin(np.pi / 2 * np.minimum(up, down)) ** 2


def title(fig, letter, text):
    """(a) and a few words above the upper left corner of the panel."""
    fig.text(
        position="TL",
        justify="BL",
        offset="0c/0.18c",
        no_clip=True,
        text="(%s) %s" % (letter, text),
        font="9p,%s" % gmt.BOLD,
    )


def source_directions(distance=6.0):
    """The part of each source direction in the correlation of two stations, and the sum of all directions."""
    fs, window = 10.0, 60.0
    f = np.fft.rfftfreq(int(fs * window), 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    use = band(f, 0.5, 1.5)
    n = 4 * 2 * (f.size - 1)  # four times finer than the samples
    lag = (np.arange(n) - n // 2) / fs / 4
    angle = np.arange(0, 180.5, 0.5)
    k = 2 * np.pi * f / c
    parts = np.exp(-1j * k * distance * np.cos(np.radians(angle))[:, None]) * use
    traces = np.fft.fftshift(np.fft.irfft(parts, n), axes=1)
    total, even = traces.mean(axis=0), np.fft.fftshift(np.fft.irfft(j0(2 * np.pi * f * distance / c) * use, n))

    def make(canvas):
        fig = canvas.at(0, 3.6)
        cpt = canvas.cpt("amplitude", colours.CORRELATION, -0.8, 0.8)
        fig.basemap(
            region=[-12, 12, 0, 180],
            projection="X14c/-6.5c",
            frame=["Wsrt", "xa5f1", "ya45f15+lSource direction (\\260)"],
        )
        picture = xr.DataArray(traces / np.abs(traces).max(), coords={"y": angle, "x": lag}, dims=("y", "x"))
        fig.grdimage(picture, cmap=cpt, interpolation="b")
        fig.basemap(region=[-12, 12, 0, 180], projection="X14c/-6.5c", frame=["wsrt"])
        for y, x, text in ((10, 11.6, "in line, beyond A"), (90, 11.6, "broadside"), (170, 11.6, "in line, beyond B")):
            fig.text(x=x, y=y, text=text, justify="RM", font="9p", fill="white@30")
        title(fig, "a", "correlation of A and B for a source in one direction")
        fig = canvas.at(0, 0)
        fig.basemap(region=[-12, 12, -1.2, 1.2], projection="X14c/2.6c", frame=["wSrt", "xa5f1+lLag time (s)"])
        fig.plot(x=[-12, 12], y=[0, 0], pen="0.4p,gray70")
        fig.plot(x=lag, y=total / np.abs(total).max(), pen="1.1p,black")
        title(fig, "b", "sum of all directions")
        canvas.at(14.7, 3.6)
        canvas.colorbar(4.5, position="JBL+jBL+o0c/1c+w4.5c/0.3c+v", cmap=cpt, frame="xa0.4+lAmplitude")

    print("sum against J0: largest difference %.1g" % np.abs(total - even).max())
    with tempfile.TemporaryDirectory() as tmp, pygmt.config(**gmt.THEME):
        canvas = gmt.Canvas(tmp)
        canvas.fig.shift_origin(xshift="3c", yshift="3c")  # room for the labels left of and below the first panel
        make(canvas)
        canvas.fig.savefig(tmp + "/figure.pdf", crop="+m0.1c")
        svg(Path(tmp, "figure.pdf"), FIGURE)


if __name__ == "__main__":
    source_directions()
