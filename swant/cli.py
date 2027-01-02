"""Command line: swant download | example | init | the steps of swant.steps | figures | export-sac | check.

Run the steps one at a time and look at each step's log and figures before the next one (docs/tutorial/download.md).
"""

import argparse
import signal
import sys

from . import __version__
from .steps import STEPS


def required(info):
    """The options a command cannot do without, for the list of commands: of those that exclude each other the first."""
    return ["%s %s" % (flag, a["metavar"]) for flag, a in info.options if flag in info.one_of[:1]]


EPILOG = """steps (inspect each step's log and figures; see docs/tutorial/download.md):
  swant download -o DIR --start DAY --end DAY --network NET     (optional) open records from data centres
  swant example KIND -o DIR           (optional) records of an invented array, to try SWANT with
  swant init -o CONFIG --raw DIR --stations FILE --out DIR [--velocity SLOW FAST]
             (--correlations DIR instead of --raw: correlations computed elsewhere, then swant cc without swant clean)
%s
  swant figures -c CONFIG             draw the figures of the finished steps again
Set inv.weight after lcurve and rerun inv before resolution and checker.
Choose a checkerboard cell size (checker --size) at least twice the inversion grid spacing;
checker --recover, --only or --without a box tests the model of swant inv itself, or one anomaly of it.
swant joint takes the configuration of the Rayleigh waves; its checkerboard test: swant checker --joint.
""" % "\n".join(
    "  %-34s  %-36s -> OUT/%s" % (" ".join(["swant", name, "-c CONFIG", *required(info)]), info.text, info.folder)
    for name, info in STEPS.items()
)
CONFIG_HELP = {
    None: "configuration file (swant init writes one)",
    "joint": "configuration of the Rayleigh waves; joint.love_config names the other",
}


class Terminated(KeyboardInterrupt):
    """SIGTERM (kill, a batch system cancelling the job) or SIGHUP, stopped like Ctrl-C: the step is recorded as stopped
    and its worker processes are stopped with it (without a handler Python exits at once and leaves both behind)."""


def _terminate(signum, frame):
    raise Terminated(signal.Signals(signum).name)


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="swant",
        description="SWANT, Surface-Wave Ambient Noise Tomography: local dense arrays to regional networks.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version="swant %s" % __version__)
    sub = p.add_subparsers(dest="cmd", metavar="COMMAND")
    d = sub.add_parser(
        "download", help="download continuous records, responses and a station table (FDSN data centres)"
    )
    d.add_argument("-o", "--out", required=True, help="folder for the records, responses and station table")
    d.add_argument("--start", required=True, help="first UTC day, YYYY-MM-DD")
    d.add_argument("--end", required=True, help="last UTC day (included), YYYY-MM-DD")
    d.add_argument("--network", help='network codes, e.g. CI or "CI,AZ" (wildcards * ?)')
    d.add_argument("--station", help='station codes, e.g. "PAS,USC" (wildcards * ?)')
    d.add_argument("--region", nargs=4, type=float, metavar=("WEST", "EAST", "SOUTH", "NORTH"), help="degrees")
    d.add_argument(
        "--wave",
        choices=("rayleigh", "love"),
        default="rayleigh",
        help="rayleigh: one vertical channel per station (default); love: its two horizontal channels",
    )
    d.add_argument(
        "--channel",
        nargs="+",
        help="channels in order of preference; each station gives the first one it has (default: HHZ, BHZ, then others, "
        "docs/parameters.md); with --wave love patterns of both horizontals, e.g. HH[NE12]",
    )
    d.add_argument(
        "--provider",
        nargs="+",
        help="data centres by ObsPy name (e.g. SCEDC GEOFON) or address, the preferred one first (default: EarthScope)",
    )
    d.add_argument("--list", action="store_true", help="only list the stations and the estimated size")
    x = sub.add_parser(
        "example", help="make the noise records of an invented array over a known model, to try SWANT with"
    )
    x.add_argument(
        "kind",
        choices=("quick", "dense", "line"),
        help="quick: 36 stations 2 km apart, one day; dense: 100 stations 1.5 km apart, two days; line: 81 stations "
        "0.2 km apart, two days",
    )
    x.add_argument("-o", "--out", required=True, help="new folder for the records and the station table")
    x.add_argument("--cores", type=int, default=None, help="cores (default: auto)")
    i = sub.add_parser("init", help="write a configuration with the values suggested for an array")
    i.add_argument("-o", "--config", required=True, help="new configuration file to write")
    source = i.add_mutually_exclusive_group(required=True)
    source.add_argument("--raw", help="folder of the continuous records")
    source.add_argument(
        "--correlations",
        help="folder of correlations computed elsewhere (SAC, one file per pair): ZZ, or TT with --wave love",
    )
    i.add_argument("--stations", required=True, help="station table")
    i.add_argument("--out", required=True, help="output folder")
    i.add_argument("--response", help="response file or folder (data.response), e.g. of swant download")
    i.add_argument(
        "--velocity",
        nargs=2,
        type=float,
        metavar=("SLOW", "FAST"),
        help="slowest and fastest phase velocity expected (km/s); default 0.15 3.2 (Love waves 0.15 3.5), from stiff "
        "soil to crystalline upper crust, or 2.5 4.5 (Love waves 2.5 4.8) when the longest pair exceeds 100 km "
        "(docs/init_rules.md); refine after examining CC and dispersion results",
    )
    i.add_argument("--channel", default="*Z", help="channel codes of the vertical component (default *Z)")
    i.add_argument(
        "--wave",
        choices=("rayleigh", "love"),
        default="rayleigh",
        help="rayleigh: vertical component (default); love: transverse motion from two horizontal channels",
    )
    i.add_argument(
        "--horizontal",
        nargs=2,
        metavar=("FIRST", "SECOND"),
        help="with --wave love: channel codes of the two horizontal components (default *[N1] *[E2])",
    )
    i.add_argument(
        "--array",
        choices=("areal", "line"),
        default="areal",
        help="array layout: areal (default) or line",
    )
    i.add_argument(
        "--cores", type=int, default=None, help="cores for reading the record headers and later steps (default: auto)"
    )
    for name, info in STEPS.items():
        s = sub.add_parser(name, help=info.text, description=info.text if name == "maps" else None)
        s.add_argument("-c", "--config", required=True, help=CONFIG_HELP.get(name, CONFIG_HELP[None]))
        one = s.add_mutually_exclusive_group(required=True) if info.one_of else None
        for flag, arguments in info.options:
            (one if flag in info.one_of else s).add_argument(flag, **arguments)
        s.add_argument("--cores", type=int, default=None, help="override cores from the configuration")
    f = sub.add_parser("figures", help="draw the figures of finished steps again, e.g. after a change of plots.*")
    f.add_argument("-c", "--config", required=True, help=CONFIG_HELP[None])
    f.add_argument(
        "--steps", nargs="+", choices=STEPS, help="only those of these steps (default: of all finished ones)"
    )
    e = sub.add_parser("export-sac", help="write correlations as SAC files")
    e.add_argument("-c", "--config", required=True, help=CONFIG_HELP[None])
    e.add_argument("-o", "--out", required=True, help="folder for the SAC files")
    e.add_argument("--daily", action="store_true", help="write each daily sub-stack instead of the stack")
    e.add_argument("--stations", nargs="+", help="only pairs between these stations (full station names)")
    sub.add_parser("check", help="check that the programs SWANT needs are installed")
    a = p.parse_args(argv)
    if a.cmd is None:
        p.print_help()
        return 0
    signal.signal(signal.SIGTERM, _terminate)
    if signal.getsignal(signal.SIGHUP) is not signal.SIG_IGN:  # under nohup it stays ignored
        signal.signal(signal.SIGHUP, _terminate)
    try:
        return _run(a)
    except Terminated as exc:
        print("terminated (%s)" % exc, file=sys.stderr)
        return 128 + signal.Signals[str(exc)].value
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    except (ValueError, OSError, RuntimeError, MemoryError) as exc:  # a message for the user (OSError: files, disk)
        where = getattr(exc, "swant_log", None)
        print("swant %s: %s%s" % (a.cmd, exc, "\n  (full traceback in %s)" % where if where else ""), file=sys.stderr)
        return getattr(exc, "exit_status", 1)


def main_lant():
    """The command `lant`, the name before SWANT, kept for one release."""
    print(
        "lant is now called swant: use the command `swant` (`lant` will be removed in a later release)", file=sys.stderr
    )
    return main()


def _run(a):
    if a.cmd == "check":
        return check()
    if getattr(a, "cores", None) is not None and a.cores < 1:
        raise ValueError("--cores must be at least 1")
    if a.cmd == "download":
        from . import download

        download.run(a.out, a.start, a.end, a.network, a.station, a.region, a.channel, a.provider, list_only=a.list,
            wave=a.wave)  # fmt: skip
        return 0
    if a.cmd == "example":
        from . import example

        example.run(a.kind, a.out, a.cores)
        return 0
    if a.cmd == "init":
        from . import init

        if a.correlations:
            init.from_correlations(
                a.config, a.correlations, a.stations, a.out, a.velocity, a.cores, array=a.array, wave=a.wave
            )
            return 0
        init.run(
            a.config,
            a.raw,
            a.stations,
            a.out,
            a.velocity,
            a.channel,
            a.cores,
            array=a.array,
            response=a.response,
            wave=a.wave,
            horizontal=a.horizontal,
        )
        return 0
    from . import config

    cfg = config.load(a.config)
    if getattr(a, "cores", None) is not None:
        cfg["cores"] = a.cores
    if a.cmd == "export-sac":
        from . import export

        export.run(cfg, a.out, daily=a.daily, stations=a.stations)
    elif a.cmd == "figures":
        from . import redraw

        redraw.run(cfg, a.steps)
    else:
        from . import api

        api.run(a.cmd, cfg, **{k: v for k, v in vars(a).items() if k not in ("cmd", "config", "cores")})
    return 0


def check():
    import importlib

    ok = True
    for mod in ("numpy", "scipy", "numba", "h5py", "obspy", "yaml", "threadpoolctl", "xarray"):
        try:
            m = importlib.import_module(mod)
            print("  %-10s %s" % (mod, getattr(m, "__version__", "")))
        except ImportError:
            print("  %-10s MISSING" % mod)
            ok = False
    from .plotting import gmt

    v = gmt.available()
    print("  %-10s %s" % ("pygmt", v or "MISSING (no figures; conda install -c conda-forge gmt pygmt)"))
    ready = "ready" if v else "ready, but draws no figures without GMT"
    print("swant %s: %s" % (__version__, ready if ok else "a package is missing (see above)"))
    return 0 if ok else 1
