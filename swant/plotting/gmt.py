"""GMT through PyGMT for the figures: theme, relief, colour tables, placing panels, saving (PNG and PDF).

Relief (plots.relief): auto uses GMT's remote @earth_relief at the resolution the map needs, 3 arc seconds for a local array (downloaded and cached by GMT; needs internet), a file
name uses that grid, null draws no relief.  When the relief cannot be had the map is drawn without it and the log
says so.
"""

import functools
import math
import os
import tempfile

import numpy as np

from . import colours

FONT, BOLD = "Helvetica", "Helvetica-Bold"
THEME = dict(  # of axes; maps add MAP_FRAME
    FONT_ANNOT_PRIMARY="8p,%s" % BOLD,
    FONT_LABEL="9p,%s" % FONT,
    FONT_TITLE="10p,%s" % BOLD,
    MAP_FRAME_TYPE="plain",
    MAP_FRAME_PEN="0.7p",
    MAP_TICK_PEN="0.6p",
    MAP_TICK_LENGTH_PRIMARY="3p",
    MAP_ANNOT_OFFSET_PRIMARY="3p",
    MAP_LABEL_OFFSET="4p",
    PS_LINE_JOIN="round",
)
# GMT takes a colour like white@15 for a possible remote file and then asks its data server for news, which can take
# minutes when the server is slow; only the relief needs the server
OFFLINE = dict(GMT_DATA_UPDATE_INTERVAL="off")
MAP_FRAME = dict(  # a thin black and white frame, a chequered scale bar
    MAP_FRAME_TYPE="fancy", MAP_FRAME_WIDTH="2.2p", MAP_FRAME_PEN="0.6p", MAP_SCALE_HEIGHT="3.2p"
)


@functools.lru_cache(maxsize=None)
def available():
    """'PyGMT x, GMT y' or None when PyGMT (or the GMT library it needs) is missing."""
    try:
        import pygmt

        with pygmt.clib.Session() as lib:
            return "PyGMT %s, GMT %s" % (pygmt.__version__, lib.info["version"])
    except Exception:
        return None


def gmt_version():
    v = (available() or "GMT 0.0").split("GMT ")[-1]
    return tuple(int(x) for x in v.split(".")[:2])


def colorbar_fonts(length_cm, annot=9, label=10):
    """(GMT settings, extra colorbar options) for annotations and label of these sizes (points).  In modern mode GMT
    6.5 and 6.6 scale a colour bar's fonts by sqrt(length / 15 cm); the remedy the GMT developers give is to set the
    sizes divided by that factor, and GMT 6.7 adds -H, which turns the scaling off (GMT forum, "Multiple colorbars
    changes the annotation fontsize", 2024-2026)."""
    v = gmt_version()
    k = math.sqrt(length_cm / 15.0) if (6, 5) <= v < (6, 7) else 1.0
    fonts = dict(FONT_ANNOT_PRIMARY="%.3gp,%s" % (annot / k, FONT), FONT_LABEL="%.3gp,%s" % (label / k, FONT))
    return fonts, ({_unscaled(): True} if v >= (6, 7) else {})


def _unscaled():
    """The name PyGMT gives the option -H of colorbar: since 0.20 a long one."""
    import inspect

    import pygmt

    return "no_font_scaling" if "no_font_scaling" in inspect.signature(pygmt.Figure.colorbar).parameters else "H"


class Canvas:
    """A PyGMT figure whose plot origin is moved to absolute positions (cm from the first origin)."""

    def __init__(self, tmp):
        import pygmt

        self.fig = pygmt.Figure()
        self.x = self.y = 0.0
        self.tmp = tmp

    def cpt(self, name, table, lo, hi):
        """A continuous colour table over [lo, hi] from a list of colours or a colour table file (its range stretched to
        [lo, hi]) -> its file, in the figure's temporary folder."""
        import pygmt

        path = os.path.join(self.tmp, name + ".cpt")
        if hi <= lo:  # one value everywhere (a uniform model): a range of 1 % around it
            w = 0.005 * max(abs(lo), 1e-6)
            lo, hi = lo - w, hi + w
        if not isinstance(table, str):
            nodes = ["%.5f %s" % pair for pair in zip(np.linspace(0, 1, len(table)), table)]
            table = os.path.join(self.tmp, name + "_colours.cpt")
            with open(table, "w") as fh:
                fh.writelines("%s %s\n" % pair for pair in zip(nodes[:-1], nodes[1:]))
        # nodes without a value are drawn transparent, and with them all of the same colour: none of the tables has this
        # one, while the grey of GMT, 128/128/128, lies in those of greys
        with pygmt.config(COLOR_NAN="255/0/254"):
            pygmt.makecpt(cmap=table, series=[lo, hi], background=True, output=path)
        return path

    def at(self, x, y):
        if (x, y) != (self.x, self.y):
            self.fig.shift_origin(xshift="%.4fc" % (x - self.x), yshift="%.4fc" % (y - self.y))
            self.x, self.y = x, y
        return self.fig

    def colorbar(self, length_cm, annot=9, label=10, **kw):
        import pygmt

        fonts, extra = colorbar_fonts(length_cm, annot, label)
        with pygmt.config(**fonts):
            self.fig.colorbar(**kw, **extra)


RELIEF_SAMPLES = 1000  # nodes across the relief of a map: at least these, less than twice as many (resampled)


# spacing (degrees) of GMT's remote relief grids, finest first; a regional map at 3 arc seconds is gigabytes of tiles
REMOTE_RELIEF = {"03s": 3 / 3600, "15s": 15 / 3600, "30s": 30 / 3600, "01m": 1 / 60, "02m": 2 / 60, "05m": 5 / 60}


def relief_source(setting, region):
    """The relief grid of a map of region (W, E, S, N); auto: the coarsest with RELIEF_SAMPLES nodes across, or 03s."""
    if setting in (None, False, "none", "null"):
        return None
    if setting != "auto":
        return str(setting)
    if os.environ.get("SWANT_RELIEF"):
        return os.environ["SWANT_RELIEF"]
    enough = [name for name, step in REMOTE_RELIEF.items() if (region[1] - region[0]) / step >= RELIEF_SAMPLES]
    return "@earth_relief_" + (enough or ["03s"])[-1]


def relief(canvas, src, region):
    """dict(topo, shade, grey) of the relief cut to region (a little wider): the grid, its hill shading, and the colour
    table that draws the shading alone in light grey.  A grid with fewer than RELIEF_SAMPLES nodes across is smoothed
    (Gaussian, 5 nodes wide) and resampled (bicubic) to that, so that it shows no blocks; one with twice as many or
    more is thinned (Gaussian, 2 new nodes wide): a map cannot show them, and they make large files."""
    import pygmt

    W, E, S, N = region
    pad = 0.01
    topo = pygmt.grdcut(grid=src, region=[W - pad, E + pad, S - pad, N + pad])
    y, x = (topo[d].values for d in topo.dims)
    step = abs(float(x[1] - x[0]))
    if x[0] > W + step or x[-1] < E - step or min(y) > S + step or max(y) < N - step or np.isnan(topo.values).all():
        raise ValueError("it does not cover the map, %.4g to %.4g and %.4g to %.4g degrees" % (W, E, S, N))
    thin = x.size // RELIEF_SAMPLES
    gaussian = lambda width, **out: pygmt.grdfilter(
        grid=topo, filter="g%.10g" % (width * 111.195), distance="geo_flatearth1", **out
    )
    if not thin:  # zoomed in: the 1-arc-second steps and stripes of the DEM would show in the shading
        # through a file: of a grid in memory grdsample (GMT 6.6) fills the corners with whatever the memory held
        smooth = os.path.join(canvas.tmp, "relief.nc")
        gaussian(5 * step, outgrid=smooth)
        topo = pygmt.grdsample(grid=smooth, spacing=step / math.ceil(RELIEF_SAMPLES / x.size))
    elif thin > 1:
        topo = gaussian(2 * thin * step)[::thin, ::thin]
    shade = pygmt.grdgradient(grid=topo, azimuth=315, normalize="e0.4")
    return dict(topo=topo, shade=shade, grey=canvas.cpt("shade", colours.SHADE, -1, 1))


_failed_relief = set()  # remote sources unavailable in this process


def draw(cfg, make, out, log=print, region=None):
    """make(canvas, relief or None) draws the figure, with the relief of region (W, E, S, N) if possible, else without
    it (and said so) -> out.png and out.pdf (vector)."""
    import pygmt

    src = relief_source(cfg["plots"]["relief"], region) if region else None
    if src in _failed_relief:
        src = None
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    for attempt in [src, None] if src else [None]:
        with tempfile.TemporaryDirectory(prefix="swant_gmt_") as tmp:
            canvas = Canvas(tmp)
            ground = None
            try:
                ground = attempt and relief(canvas, attempt, region)
                with pygmt.config(**THEME, **OFFLINE):
                    make(canvas, ground)
                    for ending in (".png", ".pdf"):  # margin: descenders
                        canvas.fig.savefig(out + ending, dpi=int(cfg["plots"]["dpi"]), crop="+m0.1c")
                return out + ".png"
            except (pygmt.exceptions.GMTError, ValueError) as exc:
                # ValueError: a tile that is no grid, or, with the relief read, a mistake in the figure itself
                if attempt is None or (ground is not None and not isinstance(exc, pygmt.exceptions.GMTError)):
                    raise
                if ground is None and attempt.startswith(("@", "http://", "https://")):
                    _failed_relief.add(attempt)
                lines = [ln for ln in str(exc).splitlines() if ln.strip()] or ["?"]
                why = next((ln for ln in lines if "ERROR" in ln), lines[-1]).strip()
                log("  relief %s not available (%s): %s drawn without relief" % (attempt, why, os.path.basename(out)))


def region(lon, lat, pad=0.1, min_pad=0.005, min_aspect=0.4):
    """Map region around the points, the shorter side widened to min_aspect of the longer (a line is not a strip)."""
    W, E, S, N = min(lon), max(lon), min(lat), max(lat)
    px, py = max((E - W) * pad, min_pad), max((N - S) * pad, min_pad)
    W, E, S, N = W - px, E + px, S - py, N + py
    kx = np.cos(np.radians(0.5 * (S + N)))
    wx, wy = (E - W) * kx, N - S
    if wx < min_aspect * wy:
        d = 0.5 * (min_aspect * wy - wx) / kx
        W, E = W - d, E + d
    elif wy < min_aspect * wx:
        d = 0.5 * (min_aspect * wx - wy)
        S, N = S - d, N + d
    return W, E, S, N


def mercator_height(width, W, E, S, N):
    ys = lambda la: np.log(np.tan(np.pi / 4 + np.radians(la) / 2))
    return width * (ys(N) - ys(S)) / np.radians(E - W)


def nice_step(span, n=4, steps=(1, 2, 2.5, 5, 10)):
    raw = span / n
    p = 10 ** np.floor(np.log10(raw))
    for m in steps:
        if m * p >= raw:
            return m * p
    return 10 * p


def scale_km(W, E, S, N, part=1 / 3):
    """Length of the scale bar: up to that part of the map width, on 1-2-5 x 10^k km (any size of array)."""
    from ..geo import nice_number

    width_km = (E - W) * 111.195 * np.cos(np.radians(0.5 * (S + N)))
    return nice_number(width_km * part, "down", (1.0, 2.0, 5.0))


def ticks(lo, hi, n=4):
    """GMT annotation and tick intervals of a colour bar or axis over [lo, hi], about n numbers."""
    from ..geo import nice_number

    a = nice_number((hi - lo) / n, "nearest")
    return "a%gf%g" % (a, a / 5)


def geo_format(*steps):
    """GMT settings of the coordinates of a map: whole degrees, or as many decimals as the steps need (two at least).
    The format ddd.xxxF of GMT writes 35.025 as 35.25."""
    nd = max(len(("%.6f" % s).rstrip("0").split(".")[1]) for s in steps)
    number = "%%.%df" % (max(nd, 2) if nd else 0)
    return dict(FORMAT_GEO_MAP="DF", FORMAT_FLOAT_OUT=number, FORMAT_FLOAT_MAP=number)
