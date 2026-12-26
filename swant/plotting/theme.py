"""One look for every matplotlib figure: the colours of each quantity, their range, the type, and the pieces of maps
and sections.  A draft next to style.py: nothing uses it yet.

Colour maps, one per quantity: VELOCITY absolute velocities, red slow, blue fast ("roma"); CHANGE signed quantities
around 0, red negative, blue positive ("vik", reversed): velocity perturbations and differences, correlations, radial
anisotropy; ENERGY normalised spectra, white to dark ("lajolla", reversed, begun at white and ended before black);
AMOUNT errors, resolution widths and other quantities from 0 up, light to dark in one hue ("acton").  They are the
scientific colour maps of Crameri (2023, version 8.0.1, MIT license, https://doi.org/10.5281/zenodo.1243862), the ones
GMT carries, at 33 points each, made to be read with colour vision deficiency too.
"""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402
from scipy.interpolate import PchipInterpolator, RectBivariateSpline  # noqa: E402

from ..geo import nice_number  # noqa: E402


def _colormap(name, table):
    return LinearSegmentedColormap.from_list(name, ["#" + c for c in table.split()], N=512)


VELOCITY = _colormap(
    "velocity",
    "7e1700 862c06 8f3c0c 964b12 9d5818 a3651e a97223 b07f2a b68c32 bd9a3c c4a949 "
    "cbb95c d0c971 d2d789 d1e2a0 cbe8b3 c1eac2 b2e9cd a1e5d4 8dddd7 78d2d7 63c5d5 "
    "52b8d1 44aacc 399dc7 3190c1 2b84bc 2677b7 226ab1 1e5dab 194fa5 11409f 033198",
)
CHANGE = _colormap(
    "change",
    "590008 670a07 741506 832106 942f06 a5400f b3531f bd6431 c37243 c97f55 cf8d67 "
    "d69c7b dcab8f e3bba4 e9cbb9 eedacf ebe6e2 dde6e9 c5dbe6 acccdd 92bdd2 79adc7 "
    "609dbc 478cb1 2f7da6 1b6d9c 0c5e92 055189 034481 023779 022b71 021f69 001261",
)
ENERGY = _colormap(
    "energy",
    "ffffff fffef1 fefadb fdf2bd f9e698 f6d56c f3cb60 f1c159 efb856 edaf54 eba753 "
    "ea9f53 e89752 e68f52 e58751 e37f50 e17650 df6d4f dc654e d75c4d cf544c c44e4a "
    "b74a48 a94645 9b4341 8c403c 7f3c36 72382f 653329 5a2f22 4f2c1d 452918 3c2614",
)
AMOUNT = _colormap(
    "amount",
    "f0eafa eee3f4 ecdbee ead3e8 e8cae1 e5c0da e3b6d2 e0acca dda1c2 da97b9 d78db0 "
    "d382a7 cf789e c86f97 be6a92 b36790 a76690 9c658f 92648f 87648e 7e638e 74628d "
    "6a608b 615b87 595481 534c7a 4d4472 473c6a 413362 3b2a5a 342152 2d1749 260d40",
)

INK, SOFT, FAULT = "#1a1a1a", "#6b6b6b", "#c00000"  # text and lines, secondary lines, faults (solid)
SERIES = ("#1a1a1a", "#c8501e", "#1b6d9c", "#7e638e")  # lines told apart by colour, in this order
WIDTH = 6.6  # inches, every figure: 121 pixels an inch where the text of a page is 800 pixels wide
FONTS = ["Arial", "Helvetica", "Nimbus Sans", "Liberation Sans", "DejaVu Sans"]


def apply():
    """Type and lines of the figures of WIDTH: 9 points and more, sans serif, ticks outside on two sides."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": FONTS,
            "mathtext.fontset": "custom",
            "mathtext.rm": "sans",
            "mathtext.it": "sans:italic",
            "mathtext.bf": "sans:bold",
            "text.color": INK,
            "font.size": 9,
            "axes.titlesize": 9.5,
            "axes.titlepad": 5,
            "axes.labelsize": 9.5,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "legend.frameon": False,
            "axes.linewidth": 0.7,
            "axes.edgecolor": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "xtick.major.width": 0.7,
            "ytick.major.width": 0.7,
            "xtick.major.size": 3,
            "ytick.major.size": 3,
            "xtick.minor.size": 1.8,
            "ytick.minor.size": 1.8,
            "lines.linewidth": 1.4,
            "lines.solid_capstyle": "round",
            "savefig.dpi": 300,
        }
    )


def sheet(rows, cols, ratio=1.0, bars=(), foot=False, notes=False, left=0.55, gap=0.14):
    """A figure of WIDTH with rows x cols panels of the proportions ratio (height / width; one, or one per row) -> (fig,
    axes [rows, cols], axes of the colour bars).  The height follows from the panels, so that nothing is squeezed or left
    empty whatever the shape of the array.  bars: the columns with a colour bar on their right, as high as the panel ->
    [rows, len(bars)]; foot: one bar below all -> that one; notes: room for a second line of the titles."""
    ratio = np.broadcast_to(ratio, rows)
    head, between, bottom, bar = 0.42 if notes else 0.27, 0.1, 1.0 if foot else 0.46, 0.68  # inches
    width = (WIDTH - left - 0.1 - gap * (cols - 1) - bar * len(bars)) / cols
    height = bottom + sum(width * ratio) + rows * (head + between)
    fig = plt.figure(figsize=(WIDTH, height))

    def place(x, y, w, h):
        return fig.add_axes((x / WIDTH, y / height, w / WIDTH, h / height))

    axs, caxs, y = np.empty((rows, cols), object), np.empty((rows, len(bars)), object), height - between / 2
    for r in range(rows):
        h = width * ratio[r]
        y -= head + h
        x = left
        for c in range(cols):
            axs[r, c] = place(x, y, width, h)
            x += width + gap
            if c in bars:
                caxs[r, list(bars).index(c)] = place(x - gap + 0.09, y, 0.1, h)
                x += bar
        y -= between
    if foot:
        caxs = place(WIDTH / 2 - 1.7, 0.42, 3.4, 0.11)
    return fig, axs, caxs


def title(ax, letter, text, note=""):
    """The panel's letter and what it shows above its left end, the numbers that belong to it on a second line."""
    text = "(%s)  %s" % (letter, text) if letter else text
    if note:
        ax.annotate(note, (0, 1), xytext=(0, 4), textcoords="offset points", xycoords="axes fraction", ha="left",
                    va="bottom", color=SOFT, fontsize=8.5)  # fmt: skip
    ax.set_title(text, loc="left", pad=16 if note else 5)


HALVES = 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0  # x 10^n, the half widths of the colour ranges


def velocity_range(*fields):
    """Colour range of absolute velocities at one depth or period, for all the fields drawn with it (a true and a
    recovered map, say): centred on their median, 10 % wider than 98 % of the values need, a round number each side.  The
    ground most of the map consists of is then in the light middle of the colours, and what departs from it shows."""
    v = np.concatenate([np.ravel(f)[np.isfinite(np.ravel(f))] for f in fields])
    middle = np.median(v)
    half = nice_number(1.1 * np.percentile(np.abs(v - middle), 98), "up", HALVES)
    step = nice_number(half / 5, "down", (1.0, 2.0, 5.0))
    middle = step * np.round(middle / step)
    return float("%.6g" % (middle - half)), float("%.6g" % (middle + half))


def change_range(*fields):
    """Colour range of a signed quantity, the same on both sides of 0: 10 % wider than 98 % of the values need, rounded."""
    v = np.concatenate([np.abs(np.ravel(f)[np.isfinite(np.ravel(f))]) for f in fields])
    half = nice_number(1.1 * np.percentile(v, 98), "up", HALVES)
    return -half, half


def section_range(field):
    """Colour range of absolute velocities in a section, where they grow with depth: 98 % of the values, ends rounded
    outwards."""
    lo, hi = np.percentile(field, (1, 99))
    step = nice_number((hi - lo) / 5, "nearest", (1.0, 2.0, 5.0))
    return float("%.6g" % (step * np.floor(lo / step))), float("%.6g" % (step * np.ceil(hi / step)))


def smooth(x, y, v, n=400):
    """The nodes v [x, y] on n x n points for drawing: cubic splines through the values of the nodes, kept within their
    extremes.  Only for the picture; numbers are computed from the nodes."""
    p, q = np.linspace(x[0], x[-1], n), np.linspace(y[0], y[-1], n)
    order = min(3, len(x) - 1), min(3, len(y) - 1)
    return p, q, np.clip(RectBivariateSpline(x, y, v, kx=order[0], ky=order[1])(p, q), v.min(), v.max())


def along(x, y, depth, v, start, end, zmax, n=(500, 240)):
    """The model v [x, y, depth] under the straight line start-end (x, y) -> (points of the line [n, 2], depths,
    values [n, depths]): splines through the nodes of each depth, monotone between the depths."""
    at = np.linspace(start, end, n[0])
    layers = [
        np.clip(RectBivariateSpline(x, y, v[:, :, k])(*at.T, grid=False), v[:, :, k].min(), v[:, :, k].max())
        for k in range(len(depth))
    ]
    z = np.linspace(depth[0], zmax, n[1])
    return at, z, PchipInterpolator(depth, np.array(layers))(z).T


def image(ax, x, y, v, cmap, lim):
    return ax.pcolormesh(x, y, v.T, cmap=cmap, vmin=lim[0], vmax=lim[1], shading="gouraud", rasterized=True)


def map_panel(ax, x, y, v, cmap, lim, stations=None, reach=None):
    """A map of the nodes v [x, y] in km or degrees at its true proportions, the stations as small open triangles;
    reach: (x0, x1, y0, y1) drawn."""
    im = image(ax, *smooth(x, y, v), cmap, lim)
    if stations is not None:
        station_marks(ax, stations)
    ax.set_aspect("equal")
    if reach is not None:
        ax.set(xlim=reach[:2], ylim=reach[2:])
    return im


def station_marks(ax, stations):
    """Triangles, smaller when there are many."""
    size = float(np.clip(24 / np.sqrt(len(stations)), 2.4, 4.6))
    ax.plot(*np.asarray(stations).T, "^", ms=size, mfc="w", mec=INK, mew=0.5, zorder=4)


def km_axes(ax, bottom=True, left=True):
    ax.xaxis.set_major_locator(MaxNLocator(4, steps=[1, 2, 5, 10]))
    ax.yaxis.set_major_locator(MaxNLocator(4, steps=[1, 2, 5, 10]))
    ax.tick_params(labelbottom=bottom, labelleft=left)
    ax.set(xlabel="East (km)" if bottom else "", ylabel="North (km)" if left else "")


def degree_axes(ax, bottom=True, left=True):
    """Longitudes and latitudes at the proportions they have in the middle of the map, the names of the ticks clear of
    each other and of the ends of the axes, where those of the next panel follow."""

    def name(letters):
        return FuncFormatter(lambda v, _: "%g°%s" % (abs(v), letters[int(v < 0)]))

    def ticks(limits, inches, apart):
        lo, hi = limits
        step = nice_number(apart * (hi - lo) / inches, "up", (1.0, 2.0, 5.0))
        inner = lo + 0.12 * (hi - lo), hi - 0.12 * (hi - lo)
        rows = [
            np.arange(np.ceil((inner[0] - s) / step), (inner[1] - s) / step + 1e-9) * step + s for s in (0, step / 2)
        ]
        return max(rows, key=len)

    ax.set_aspect(1 / np.cos(np.radians(np.mean(ax.get_ylim()))))
    box = ax.get_position()
    width, height = ax.figure.get_size_inches() * (box.width, box.height)
    ax.set_xticks(ticks(ax.get_xlim(), width, 0.6))
    ax.set_yticks(ticks(ax.get_ylim(), height, 0.4))
    ax.xaxis.set_major_formatter(name("EW"))
    ax.yaxis.set_major_formatter(name("NS"))
    ax.tick_params(labelbottom=bottom, labelleft=left)


def colorbar(im, cax, label, extend="both", ticks=None):
    """The colours of im in the axes cax of a sheet, with few ticks."""
    flat = cax.bbox.width > cax.bbox.height
    bar = cax.figure.colorbar(im, cax=cax, extend=extend, orientation="horizontal" if flat else "vertical",
                              ticks=MaxNLocator(5, steps=[1, 2, 2.5, 5, 10]) if ticks is None else ticks,
                              extendfrac=0.035)  # fmt: skip
    bar.set_label(label)
    bar.outline.set_linewidth(0.6)
    return bar


def scale_bar(ax, length, text):
    """A bar of the length (in the units of the axis) above the upper right corner, clear of the map, for maps without
    ticks."""
    x0, x1 = ax.get_xlim()
    share = length / (x1 - x0)
    ax.plot([1 - share, 1], [1.03, 1.03], color=INK, lw=2, solid_capstyle="butt", transform=ax.transAxes, clip_on=False)
    ax.annotate(text, (1 - share, 1.03), xytext=(-4, 0), textcoords="offset points", xycoords="axes fraction",
                ha="right", va="center", fontsize=8.5)  # fmt: skip


def section_line(ax, start, end, name="A"):
    """The line of a section on a map, its ends A and A\u2032 inside the frame; name="": a thin line without them."""
    ax.plot(*np.transpose([start, end]), color="w", lw=2.8 if name else 1.8, zorder=5)
    ax.plot(*np.transpose([start, end]), color=INK, lw=1.3 if name else 0.8, zorder=6)
    for p, text in ((start, name), (end, name + "\u2032")) if name else ():
        ax.text(*p, text, weight="bold", ha="center", va="center", zorder=7,
                bbox=dict(boxstyle="round,pad=0.15", fc="w", ec="none", alpha=0.9))  # fmt: skip


def section_panel(ax, distance, z, v, cmap, lim, name="A", stations=None, contours=None):
    """A section v [distance, depth], depth down, its ends named; stations: their distances along the line, drawn on
    the surface; contours: values of the labelled lines."""
    im = image(ax, distance, z, v, cmap, lim)
    if contours is not None:
        lines = ax.contour(distance, z, v.T, levels=contours, colors=INK, linewidths=0.6)
        ax.clabel(lines, fmt=lambda v: ("%g" % v).replace("-", "\u2212"), fontsize=8, inline_spacing=3)
    if stations is not None:
        ax.plot(stations, np.full(len(stations), z[0]), "v", ms=4, mfc="w", mec=INK, mew=0.6, clip_on=False, zorder=5)
    ax.set(xlim=(distance[0], distance[-1]), ylim=(z[-1], z[0]), ylabel="Depth (km)")
    if name:
        for x, side, text in ((0, "left", name), (1, "right", name + "\u2032")):
            ax.annotate(text, (x, 1), xytext=(0, 6), textcoords="offset points", xycoords="axes fraction", ha=side,
                        va="bottom", weight="bold")  # fmt: skip
    return im


def save(fig, path):
    fig.savefig(path)
    plt.close(fig)
    return path
