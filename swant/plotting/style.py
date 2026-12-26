"""One look for every figure: the colours of each quantity and their ranges, the type, the axes of periods and
frequencies, and the pieces of maps and sections drawn with matplotlib.  The GMT maps (gmt.py) take colours and type from here.

Colour maps, one per quantity, after the figures of ambient noise tomography in GRL and JGR: VELOCITY absolute
velocities, dark red, orange, yellow, pale, sky blue, dark blue from slow to fast; CHANGE signed quantities around 0, red
negative, white, blue positive: velocity perturbations and differences, correlations, radial anisotropy, averaging
kernels; ENERGY normalised spectra, white, light blue, yellow, red; AMOUNT errors, resolution widths and other quantities
from 0 up, pale yellow to dark red.  33 points each, interpolated in the OKLab colour space.
"""

import os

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
    "8c0a14 a10215 b40516 c51319 d5231d e13623 e94a29 ee5f30 f37338 f8873f fa9e46 "
    "fbb44e fdc758 ffd66c ffe58c fef2ac f6f8c4 e7f7d2 d2f1dc bbe8e2 a6dee7 91d4ea "
    "7ac7ea 64bae8 4fabe5 3e9be1 3488dc 2e76d3 2966c5 2456b6 1f47a6 1a3896 152a86",
)
CHANGE = _colormap(
    "change",
    "7a0012 8c0014 9d0017 ad011b ba1520 c52525 cf332a d84030 e14d38 eb5d44 f27355 "
    "f58c6a f7a582 fabc9b ffd7bf fff1e6 ffffff e9fbff cbecf9 aedbef 96cdeb 7ec0e7 "
    "67b2e3 51a4de 3f96d8 3186d2 2876cb 2466c3 2057b7 1c4aa9 193e98 163386 142a72",
)
ENERGY = _colormap(
    "energy",
    "ffffff fefeff fbfdfe f6fbfe f1f9fd e8f4fc daeefa c9e6f7 b9e0f4 abdbf1 a2daef "
    "99dae8 91dbde 8cdbd2 8ddcc5 98ddb6 b7e3a0 dae986 f3eb72 fce56b ffd860 ffc752 "
    "fdb542 fda235 fe8a2f fb6e2d f4522c e63e2a d53025 c52121 b3131d a00918 8c0a14",
)
AMOUNT = _colormap(
    "amount",
    "fffdf0 fffce6 fffadc fff8d2 fff6c7 fff3bd feefb2 feeca7 fee79b fee18d ffdb7f "
    "ffd472 fecd68 fdc761 fcbf5c fcb756 fcaf50 fca54a fc9b44 fb913d fa8637 f97932 "
    "f76c2f f45d2c ef4f2a e84128 de3725 d32d22 c7231f ba1a1c ac1119 9c0b17 8c0a14",
)

INK, SOFT, GREY = "#1a1a1a", "#6b6b6b", "0.55"  # text and lines, secondary text, secondary lines
RED, BLUE = "#c5281c", "#1f6fae"  # lines told apart from black ones; red: slow, blue: fast where both are velocities
SERIES = (INK, "#c8501e", "#1b6d9c", "#7e638e")  # lines told apart by colour, in this order
PERIOD_HZ = 1.0  # figures whose highest frequency is at most this use the period as their main axis
WIDTH = 6.6  # inches, of the figures of the documentation: 121 pixels an inch where the text of a page is 800 wide
FONTS = ["Arial", "Helvetica", "Nimbus Sans", "Liberation Sans", "DejaVu Sans"]


def apply(size=13):
    """Type of the size (points) of the numbers, sans serif, ticks outside on two sides; 9: figures of WIDTH."""
    k = size / 9
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": FONTS,
            "mathtext.fontset": "custom",
            "mathtext.rm": "sans",
            "mathtext.it": "sans:italic",
            "mathtext.bf": "sans:bold",
            "text.color": INK,
            "font.size": size,
            "axes.titlesize": 9.5 * k,
            "axes.titlepad": 5,
            "axes.labelsize": 9.5 * k,
            "xtick.labelsize": size,
            "ytick.labelsize": size,
            "legend.fontsize": size,
            "legend.frameon": False,
            "axes.linewidth": 0.7 * k**0.5,
            "axes.edgecolor": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "xtick.major.width": 0.7 * k**0.5,
            "ytick.major.width": 0.7 * k**0.5,
            "xtick.major.size": 3 * k,
            "ytick.major.size": 3 * k,
            "xtick.minor.size": 1.8 * k,
            "ytick.minor.size": 1.8 * k,
            "lines.solid_capstyle": "round",
            "savefig.dpi": 300,
        }
    )


def by_period(f):
    """Whether values at the frequencies f (Hz; or the ends of a band) are drawn against period: when the middle of the band
    (on a logarithmic axis) is below 1 Hz.  Long-period (regional) surface waves are described by their period, those of
    local arrays by their frequency."""
    return bool(np.sqrt(np.min(f) * np.max(f)) < PERIOD_HZ)


def abscissa(f):
    """The frequencies f (Hz) as the x values of freq_axis: periods (s) when by_period."""
    f = np.asarray(f, float)
    return 1 / f if by_period(f) else f


def band_text(lo, hi, period):
    """A band lo-hi (Hz) for titles: "5\u201310 s" (period) or "1\u20132 Hz (0.5\u20131 s)"."""
    t = "%g\u2013%g s" % (float("%.2g" % (1 / hi)), float("%.2g" % (1 / lo)))
    return t if period else "%g\u2013%g Hz (%s)" % (float("%.3g" % lo), float("%.3g" % hi), t)


def reciprocal_axis(ax, label):
    """The reciprocal of a logarithmic period or frequency axis on the top axis."""
    inverse = lambda x: 1 / np.clip(x, 1e-6, None)  # noqa: E731
    sec = ax.secondary_xaxis("top", functions=(inverse, inverse))
    lo, hi = sorted(1 / np.array(ax.get_xlim()))
    ticks = nice_log_ticks(lo, hi)
    sec.set_xticks(ticks)
    sec.set_xticklabels(["%g" % v for v in ticks])
    sec.minorticks_off()
    sec.tick_params(direction="in", pad=3)
    sec.set_xlabel(label, labelpad=5)
    ax.tick_params(axis="x", which="both", top=False)
    return sec


def nice_log_ticks(lo, hi):
    """1, 2, 5 x 10^n within [lo, hi]; 1-9 x 10^n when that leaves fewer than three."""
    for subs in ((1, 2, 5), range(1, 10)):
        t = [m * 10.0**e for e in range(int(np.floor(np.log10(lo))) - 1, int(np.ceil(np.log10(hi))) + 1) for m in subs]
        t = [v for v in t if lo * 0.999 <= v <= hi * 1.001]
        if len(t) >= 3:
            return t
    return t


def freq_axis(ax, f, top=True):
    """Logarithmic axis over the frequencies f, of the values abscissa(f): frequency with the period on the top axis,
    or period (by_period) with the frequency on the top axis; labelled 0.5, 1, 2, 5 ..."""
    names = ("Period (s)", "Frequency (Hz)") if by_period(f) else ("Frequency (Hz)", "Period (s)")
    x = abscissa(f)
    log_axis(ax.xaxis)
    ax.set_xlim(x.min() / 1.02, x.max() * 1.02)
    ax.set_xlabel(names[0])
    if top:
        reciprocal_axis(ax, names[1])


def log_axis(axis):
    """Logarithmic axis labelled with plain numbers (0.5, 1, 2, 5 ...) instead of powers of ten."""
    from matplotlib.ticker import FuncFormatter, NullFormatter

    axis.axes.set_xscale("log") if axis is axis.axes.xaxis else axis.axes.set_yscale("log")
    axis.set_major_locator(_PlainLogLocator())
    axis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    axis.set_minor_formatter(NullFormatter())


def plain_log(axis):
    """Plain numbers on an axis that is already logarithmic."""
    from matplotlib.ticker import FuncFormatter, NullFormatter

    axis.set_major_locator(_PlainLogLocator())
    axis.set_major_formatter(FuncFormatter(lambda v, _: "%g" % v))
    axis.set_minor_formatter(NullFormatter())


def _PlainLogLocator():
    """Ticks at 1, 2, 5 x 10^n; over less than a decade (where that leaves one or two ticks) at 1-9 x 10^n."""
    from matplotlib.ticker import LogLocator

    class Locator(LogLocator):
        def tick_values(self, vmin, vmax):
            lo, hi = sorted((vmin, vmax))
            self._subs = np.array([1.0, 2.0, 5.0]) if hi / max(lo, 1e-30) > 4 else np.arange(1.0, 10.0)
            return super().tick_values(vmin, vmax)

    return Locator(subs=(1.0, 2.0, 5.0))


def sheet(rows, cols, ratio=1.0, bars=(), foot=False, notes=False, left=0.55, gap=0.14, bottom=0.46, between=0.1):
    """A figure of WIDTH with rows x cols panels of the proportions ratio (height / width; one, or one per row) -> (fig,
    axes [rows, cols], axes of the colour bars).  The height follows from the panels, so that nothing is squeezed or left
    empty whatever the shape of the array.  bars: the columns with a colour bar on their right, as high as the panel ->
    [rows, len(bars)]; foot: one bar below all -> that one; notes: room for a second line of the titles; bottom: inches below the panels;
    between: inches between the rows, more where each has a label of its own."""
    ratio = np.broadcast_to(ratio, rows)
    head, bar = 0.42 if notes else 0.27, 0.68  # inches
    bottom = 1.0 if foot else bottom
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
    """Colour range of absolute velocities, for all the fields drawn with it (a true and a recovered map, say): 98 % of
    the values, ends rounded outwards.  The median, which is the ground most of a map consists of, stays in the middle
    third of the colours, where they are light: the side of the few values is made half as wide as the other at least."""
    v = np.concatenate([np.ravel(f)[np.isfinite(np.ravel(f))] for f in fields])
    lo, middle, hi = np.percentile(v, (1, 50, 99))
    if hi <= lo:  # one velocity everywhere
        return float(0.99 * lo), float(1.01 * lo)
    lo, hi = min(lo, middle - (hi - middle) / 2), max(hi, middle + (middle - lo) / 2)
    step = nice_number((hi - lo) / 10, "nearest", (1.0, 2.0, 5.0))
    return float("%.6g" % (step * np.floor(lo / step))), float("%.6g" % (step * np.ceil(hi / step)))


def change_range(*fields):
    """Colour range of a signed quantity, the same on both sides of 0: 10 % wider than 98 % of the values need, rounded."""
    v = np.concatenate([np.abs(np.ravel(f)[np.isfinite(np.ravel(f))]) for f in fields])
    half = nice_number(1.1 * np.percentile(v, 98), "up", HALVES)
    return -half, half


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
    size = float(np.clip(20 / np.sqrt(len(stations)), 2.2, 3.8))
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
    limits = np.sort([ax.get_xlim(), ax.get_ylim()], axis=1).T
    inset = 0.055 * (limits[1] - limits[0])  # the letters stay inside the frame
    for p, text in ((start, name), (end, name + "\u2032")) if name else ():
        p = np.clip(p, limits[0] + inset, limits[1] - inset)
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


def save(fig, out, dpi=300):
    """out without extension -> out.png, without empty margins."""
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fig.savefig(out + ".png", dpi=dpi, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return out + ".png"
