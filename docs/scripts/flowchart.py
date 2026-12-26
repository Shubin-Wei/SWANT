"""The flow chart of the home page, for wide and narrow windows (site.css shows one of the two), with links to the pages.

python docs/scripts/flowchart.py        writes docs/figures/flowchart.html and flowchart.zh.html
"""

from html import escape
from pathlib import Path

DOCS = Path(__file__).parents[1]

# name: page, command, results, title in English and in Chinese
MAIN = {
    "init": ("tutorial/0_prepare", "swant init", "config.yaml", "Records and stations", "记录和台站表"),
    "clean": ("tutorial/1_clean", "swant clean", "1_clean: days/*.h5", "Clean the records", "清洗记录"),
    "cc": ("tutorial/2_correlate", "swant cc", "2_cc: stack.h5", "Correlate and stack", "互相关与叠加"),
    "disp": ("tutorial/3_dispersion", "swant disp", "3_disp: dispersion.csv", "Measure dispersion", "测量频散"),
    "inv": ("tutorial/rayleigh", "swant inv", "4_inv: vs_model.csv", "Invert for 3-D Vs", "反演三维 Vs"),
}
OPTIONAL = {
    "download": ("tutorial/download", "swant download", "waveforms/, stations.csv", "Open records", "下载公开记录"),
    "existing": (
        "tutorial/existing_correlations",
        "swant init --correlations",
        "config.yaml",
        "Existing correlations",
        "现成的互相关",
    ),
    "orient": ("howto/azimuths", "swant orient", "5_orientation", "Channel azimuths", "水平通道的方位"),
    "maps": ("tutorial/velocity_maps", "swant maps", "5_maps: maps.csv", "Velocity maps", "速度分布图"),
    "sources": ("howto/noise_sources", "swant sources", "5_sources", "Noise sources", "附近的噪声源"),
    "joint": ("tutorial/joint", "swant joint", "5_joint", "Joint inversion", "联合反演"),
    "lcurve": ("howto/smoothing_weight", "swant lcurve", "5_lcurve", "Smoothing weight", "平滑权重"),
    "starts": ("howto/starting_models", "swant starts", "5_starts", "Starting model", "起始模型"),
    "checker": ("howto/checkerboard", "swant checker", "5_checker_<size>km", "Checkerboard", "棋盘检验"),
    "resolution": ("howto/averaging_kernels", "swant resolution", "5_resolution", "Averaging kernels", "平均核"),
}
TESTS = "lcurve", "starts", "checker", "resolution"
DOWN = "download", "init", "clean", "orient", "existing", "cc", "disp", "maps", "sources", "inv", "joint", *TESTS
LABEL = "Steps of SWANT, each with a link to its page", "SWANT 的各个步骤，每一步都链接到说明页"


def box(name, x, y, w, h, zh, beside=False):
    """A step: title, command and results below each other, or the results beside the command."""
    page, command, results, *titles = (MAIN | OPTIONAL)[name]
    lines = [
        ("title", titles[zh], x + 10, y + 19, "start"),
        ("command", command, x + 10, y + 37, "start"),
        ("results", results, *((x + w - 10, y + 37, "end") if beside else (x + 10, y + 54, "start"))),
    ]
    text = "".join('<text class="%s" x="%g" y="%g" text-anchor="%s">%s</text>' % (kind, tx, ty, at, escape(what))
                   for kind, what, tx, ty, at in lines)  # fmt: skip
    return '<a class="%s" href="%s%s.html"><rect x="%g" y="%g" width="%g" height="%g" rx="4"/>%s</a>' % (
        "main" if name in MAIN else "optional", page, ".zh" if zh else "", x, y, w, h, text)  # fmt: skip


def line(path, main=False):
    return '<path class="%s" marker-end="url(#flow-%s)" d="%s"/>' % (*["main" if main else "optional"] * 2, path)


def wide(zh):
    """The main steps in a row, the optional ones below the step they follow, the tests of the model on the right."""
    W, H, STEP, TOP = 172, 64, 204, 94
    height = TOP + 3 * H + 34
    out = [box(name, i * STEP, TOP, W, H, zh) for i, name in enumerate(MAIN)]
    out += [line("M%g %gh%g" % (i * STEP + W, TOP + H / 2, STEP - W - 2), main=True) for i in range(4)]
    for name, i, w in ("download", 0, W), ("existing", 2, 190):
        out += [box(name, i * STEP - (w - W) / 2, 0, w, H, zh), line("M%g %gv%g" % (i * STEP + W / 2, H, TOP - H - 2))]
    for name, i, row in ("orient", 1, 0), ("maps", 3, 0), ("sources", 3, 1), ("joint", 4, 0):
        x, y = i * STEP, TOP + H + 20 + row * (H + 14)
        out += [box(name, x + 22, y, W - 22, H, zh), line("M%g %gV%gh12" % (x + 8, TOP + H, y + H / 2))]
    for k, name in enumerate(TESTS):
        x, y = 5 * STEP, k * (height - H) / 3
        out += [box(name, x, y, W, H, zh), line("M%g %gh15V%gh15" % (x - STEP + W, TOP + H / 2, y + H / 2))]
    return 5 * STEP + W, height, out


def narrow(zh):
    """The same from top to bottom."""
    W, H, h, out, y, last = 350, 48, 44, [], 0, None
    for name in DOWN:
        if name in MAIN:
            if last is not None:
                out.append(line("M12 %gV%g" % (last, y - 2), main=True))
            out.append(box(name, 0, y, W, H, zh, beside=True))
            last, y = y + H, y + H + 16
        else:
            out.append(box(name, 44, y, W - 44, h, zh, beside=True))
            before = name in ("download", "existing")  # it leads to the next step, the others follow the last one
            out.append(line("M60 %gv%g" % (y + h, 14) if before else "M28 %gV%gh14" % (last, y + h / 2)))
            y += h + (16 if before else 10)
    return W, y - 10, out  # without the gap below the last box


def chart(zh):
    out = []
    for layout in wide, narrow:
        w, h, parts = layout(zh)
        out += [
            '<svg class="flowchart %s" viewBox="-1 -1 %g %g" role="group" aria-label="%s">'
            % (layout.__name__, w + 2, h + 2, LABEL[zh]),
            *parts,
            "</svg>",
        ]
    heads = "".join(
        '<marker id="flow-%s" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0 0L8 4L0 8z"/></marker>' % kind
        for kind in ("main", "optional")
    )
    return "\n".join(['<svg class="flowchart-arrows" width="0" height="0"><defs>%s</defs></svg>' % heads, *out, ""])


if __name__ == "__main__":
    for zh, name in enumerate(("flowchart.html", "flowchart.zh.html")):
        (DOCS / "figures" / name).write_text(chart(zh), encoding="utf-8")
