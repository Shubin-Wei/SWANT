"""Panels drawn with GMT for the figures that are no maps: linear and logarithmic axes, the axis of frequencies or
periods, images, dates and legends.  A panel lies at the present origin of the canvas (gmt.Canvas.at)."""

import datetime
import io

import numpy as np
from scipy.interpolate import RegularGridInterpolator

from ..geo import nice_number
from . import gmt as G
from .style import abscissa, by_period

PER_LETTER = 0.155  # cm: width of a letter of a legend, about


class Panel:
    """Axes of width x height cm over the limits x and y; log: "x", "y" or "xy"; down: y grows downwards."""

    def __init__(self, x, y, width, height, log="", down=False):
        self.x, self.y, self.width, self.height, self.log = x, y, width, height, log
        lx, ly = ("l" if a in log else "" for a in "xy")
        self.at = dict(
            region=[float(v) for v in (*x, *y)],
            projection="X%.3fc%s/%s%.3fc%s" % (width, lx, "-" if down else "", height, ly),
        )

    def _interval(self, axis, limits):
        if axis not in self.log:
            size = self.width if axis == "x" else self.height
            a = nice_number((limits[1] - limits[0]) / max(3, min(8, size / 1.2)), "up", (1.0, 2.0, 5.0))
            return "a%gf%g" % (a, a / (4 if ("%e" % a)[0] == "2" else 5))
        return "a3f3" if limits[1] / limits[0] < 5 else "a2f3"  # 1, 2, 3 ... or 1, 2, 5 x 10^k

    def frame(self, fig, xlabel="", ylabel="", left=True, bottom=True, x=None, y=None):
        """The frame with ticks and labels, on top of what was drawn; left, bottom: with the numbers of the axis; x, y: the
        intervals of an axis when it is not to choose them itself."""
        x, y = x or self._interval("x", self.x), y or self._interval("y", self.y)
        name = lambda text: "+l" + text if text else ""  # noqa: E731
        sides = ("W" if left else "w") + ("S" if bottom else "s") + "en"
        frame = [sides, "x" + x + name(xlabel if bottom else ""), "y" + y + name(ylabel if left else "")]
        fig.basemap(frame=frame, **self.at)

    def image(self, fig, x, y, v, cpt, n=(700, 500)):
        """The values v [x, y] at the increasing x and y in the colours of the table cpt, interpolated to n nodes, evenly
        spaced on the axes; blank outside x and y and where v is NaN."""
        import xarray as xr

        scale = [np.log10 if a in self.log else np.asarray for a in "xy"]
        lim = [f(np.array(v, float)) for f, v in zip(scale, (self.x, self.y))]
        nodes = [np.linspace(*lm, k) for lm, k in zip(lim, n)]
        values = RegularGridInterpolator((scale[0](x), scale[1](y)), v, bounds_error=False)
        fine = values(tuple(np.meshgrid(*nodes)))
        flat = self.at["projection"].replace("cl", "c")
        grid = xr.DataArray(fine, coords=dict(y=nodes[1], x=nodes[0]), dims=("y", "x"))
        fig.grdimage(grid, cmap=cpt, region=[*lim[0], *lim[1]], projection=flat, nan_transparent=True)

    def cells(self, fig, x, y, v, cpt):
        """The values v [x, y] at evenly spaced x and y (on the axes), each filling its cell; NaN: blank."""
        import xarray as xr

        flat = self.at["projection"].replace("cl", "c")
        lim, at = [], []
        for name, value, ends in (("x", x, self.x), ("y", y, self.y)):
            log = np.log10 if name in self.log else np.asarray
            lim += [float(e) for e in log(np.array(ends, float))]
            step = np.ptp(lim[-2:]) / len(value)
            at.append(lim[-2] + step * (np.arange(len(value)) + 0.5))
        grid = xr.DataArray(v.T, coords=dict(y=at[1], x=at[0]), dims=("y", "x"))
        grid.gmt.registration = 1  # pixels
        fig.grdimage(grid, cmap=cpt, region=lim, projection=flat, nan_transparent=True, interpolation="n")

    def grid(self, fig, x, y):
        """Pale lines at the values x and y, on top of an image."""
        for v in x:
            fig.plot(x=[v, v], y=self.y, pen="0.3p,gray80", **self.at)
        for v in y:
            fig.plot(x=self.x, y=[v, v], pen="0.3p,gray80", **self.at)

    def title(self, fig, text, side="L"):
        """A line above the left end, the middle or the right end (side L, C, R) of the panel."""
        fig.text(position="T" + side, justify="B" + side, text=text, font="9p,%s" % G.FONT, offset="0c/0.14c",
                 no_clip=True, **self.at)  # fmt: skip


def band_axis(f, width, y, height, **kw):
    """(panel, label of its x axis) for values at the frequencies f, drawn at style.abscissa(f): a logarithmic axis of
    frequencies, or of periods (style.by_period)."""
    x = abscissa(f)
    panel = Panel((x.min() / 1.02, x.max() * 1.02), y, width, height, log="x", **kw)
    return panel, "Period (s)" if by_period(f) else "Frequency (Hz)"


def rows(f, *values):
    """The abscissa of f in increasing order, and the values [frequency, ...] in the same order."""
    order = np.argsort(abscissa(f))
    return abscissa(f)[order], *(np.asarray(v)[order] for v in values)


def segments(canvas, name, lines):
    """Many lines [(x, y), ...] as one table for fig.plot(data=...); parts with NaN are left out."""
    path = "%s/%s.txt" % (canvas.tmp, name)
    with open(path, "w") as fh:
        for x, y in lines:
            fh.write(">\n")
            np.savetxt(fh, np.c_[x, y], fmt="%.6g")
    return path


def line(pen, text):
    return "S 0.3c - 0.5c - %s 0.7c %s" % (pen, text)


def symbol(kind, size, fill, pen, text):
    return "S 0.3c %s %gc %s %s 0.7c %s" % (kind, size, fill, pen, text)


def legend(panel, fig, entries, place="TR", ncol=1, inside=True):
    """The entries (line, symbol) in a corner of the panel, or above it at its left or right end (inside=False)."""
    import pygmt
    from pygmt.helpers import non_ascii_to_octal

    longest = max(len(e.split(maxsplit=7)[-1]) for e in entries)
    width = ncol * (0.95 + PER_LETTER * longest)
    spec = "".join("%s\n" % e for e in (["N %d" % ncol] if ncol > 1 else []) + entries)
    anchor = "j%s+j%s+o0.1c/0.1c" % (place, place) if inside else "j%s+jB%s+o0c/0.02c" % (place, place[1])
    with pygmt.config(FONT_ANNOT_PRIMARY="8p,%s" % G.FONT):
        fig.legend(io.StringIO(non_ascii_to_octal(spec)), position="%s+w%.2fc" % (anchor, width), box="+gwhite@20" if inside else False,
                   **panel.at)  # fmt: skip


def dates(canvas, name, t0, t1, n=6):
    """(axis x or y of Panel.frame, its label, the marks) for the times t0-t1 (s since 1970, UTC): at most about n marks at round hours,
    days or months, named by the date, and by the time when they are less than a day apart."""
    day, span = 86400.0, t1 - t0
    steps = [3600.0 * h for h in (1, 2, 3, 6, 12)] + [day * d for d in (1, 2, 5, 10)]
    step = next((s for s in steps if span / s <= n), None)
    utc = lambda t: datetime.datetime.fromtimestamp(t, datetime.UTC)  # noqa: E731
    if step:
        first = t0 // day * day  # days are counted from the first one
        at = first + np.arange(np.ceil((t0 - first) / step), (t1 - first) / step + 1e-9) * step
        form = "%Y-%m-%d" if step >= day else "%H:%M" if span <= day else "%m-%d %H:%M"
    else:
        first, form = utc(t0), "%Y-%m"
        k = np.arange(first.year * 12 + first.month - 1, first.year * 12 + first.month + int(span / day / 28) + 2)
        k = k[k % next(m for m in (1, 2, 3, 6, 12, 24, 60) if span / day / 30.4 / m <= n) == 0]
        at = np.array([datetime.datetime(q // 12, q % 12 + 1, 1, tzinfo=datetime.UTC).timestamp() for q in k])
        at = at[(at >= t0) & (at <= t1)]
    path = "%s/%s.txt" % (canvas.tmp, name)
    with open(path, "w") as fh:
        fh.writelines("%.3f a %s\n" % (t, utc(t).strftime(form)) for t in at)
    return "c" + path, "%s (UTC)" % utc(t0).strftime("%Y-%m-%d") if form == "%H:%M" else "Date (UTC)", at
