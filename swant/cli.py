"""Command line: swant download | init | clean | cc | disp | sources | maps | inv | lcurve | resolution | checker | joint | export-sac |
check.

Run the steps one at a time and look at each step's log and figures before the next one (docs/tutorial.md).
"""

import argparse
import signal
import sys

from . import __version__

STEPS = """steps (inspect each step's log and figures; see docs/tutorial.md):
  swant download -o DIR --start DAY --end DAY --network NET     (optional) open records from data centres
  swant init -o CONFIG --raw DIR --stations FILE --out DIR [--velocity SLOW FAST]
             (--correlations DIR instead of --raw: correlations computed elsewhere, then swant cc without swant clean)
  swant clean -c CONFIG               station-days cleaned and decimated    -> OUT/1_clean
  swant cc -c CONFIG                  cross-correlation and stack           -> OUT/2_cc
  swant disp -c CONFIG                phase and group velocities            -> OUT/3_disp
  swant sources -c CONFIG             (optional) local noise sources        -> OUT/5_sources
  swant maps -c CONFIG                (optional) velocity maps per period   -> OUT/5_maps
  swant inv -c CONFIG                 starting model and 3-D inversion      -> OUT/4_inv
  swant lcurve -c CONFIG              optional smoothing-weight sweep       -> OUT/5_lcurve
  swant resolution -c CONFIG          averaging kernels of the final model   -> OUT/5_resolution
  swant checker -c CONFIG --size KM   checkerboard resolution test          -> OUT/5_checker_*
  swant joint -c RAYLEIGH_CONFIG      Rayleigh + Love waves: Vsv, Vsh/Vsv   -> OUT/5_joint
                                      (its checkerboard test: swant checker --joint)
Set inv.weight after lcurve and rerun inv before resolution and checker.
Choose a checkerboard cell size at least twice the inversion grid spacing.
"""


class Terminated(KeyboardInterrupt):
    """SIGTERM (kill, a batch system cancelling the job) or SIGHUP, stopped like Ctrl-C: the step is recorded as stopped
    and its worker processes are stopped with it (without a handler Python exits at once and leaves both behind)."""


def _terminate(signum, frame):
    raise Terminated(signal.Signals(signum).name)


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="swant",
        description="SWANT, Surface-Wave Ambient Noise Tomography: local dense arrays to regional networks.",
        epilog=STEPS,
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
        "(docs/parameters.md); refine after examining CC and dispersion results",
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
    for name, text in (
        ("clean", "step 1: clean the records"),
        ("cc", "step 2: cross-correlation"),
        ("disp", "step 3: phase and group velocities"),
        ("sources", "local sources of the noise inside or beside the array (after disp)"),
        ("inv", "step 4: 3-D inversion"),
    ):
        s = sub.add_parser(name, help=text)
        s.add_argument("-c", "--config", required=True, help="configuration file (swant init writes one)")
        s.add_argument("--cores", type=int, default=None, help="override cores from the configuration")
    m = sub.add_parser("maps", help="phase and group velocity maps of every period, from the results of swant disp")
    m.add_argument("-c", "--config", required=True, help="configuration file (swant init writes one)")
    m.add_argument("--weight", type=float, default=None, help="smoothing weight (default: inv.weight)")
    m.add_argument("--cores", type=int, default=None, help="override cores from the configuration")
    k = sub.add_parser("checker", help="checkerboard resolution test of the inversion")
    k.add_argument("-c", "--config", required=True, help="configuration file (swant init writes one)")
    k.add_argument(
        "--size", type=float, required=True, help="cell size (km), at least twice the inversion grid spacing"
    )
    k.add_argument(
        "--flip-depth", type=float, default=None, help="reverse the pattern sign at and below this depth (km)"
    )
    k.add_argument(
        "--joint",
        action="store_true",
        help="test swant joint: patterns in Vsv and Vsh/Vsv, in Vsv only and in Vsh/Vsv only; run with the configuration of"
        " the Rayleigh waves after swant inv of both waves",
    )
    k.add_argument("--cores", type=int, default=None, help="override cores from the configuration")
    r = sub.add_parser("resolution", help="spatial resolution (averaging kernels) of the final model")
    r.add_argument("-c", "--config", required=True, help="configuration file (swant init writes one)")
    r.add_argument("--nodes", type=int, default=500, help="model nodes evaluated at most (default 500)")
    r.add_argument("--cores", type=int, default=None, help="override cores from the configuration")
    j = sub.add_parser("joint", help="joint inversion of Rayleigh and Love waves for Vsv and Vsh/Vsv")
    j.add_argument(
        "-c", "--config", required=True, help="configuration of the Rayleigh waves; joint.love_config names the other"
    )
    j.add_argument("--cores", type=int, default=None, help="override cores from the configuration")
    w = sub.add_parser("lcurve", help="L-curve of the smoothing weight inv.weight")
    w.add_argument("-c", "--config", required=True, help="configuration file (swant init writes one)")
    w.add_argument(
        "--weights",
        type=float,
        nargs="+",
        default=None,
        help="at least three distinct positive weights (default 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2)",
    )
    w.add_argument("--cores", type=int, default=None, help="override cores from the configuration")
    e = sub.add_parser("export-sac", help="write the stacked correlations as SAC files")
    e.add_argument("-c", "--config", required=True, help="configuration file (swant init writes one)")
    e.add_argument("-o", "--out", required=True, help="folder for the SAC files")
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
        return 1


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

        export.run(cfg, a.out)
    else:
        from . import api

        api.run(a.cmd, cfg, **{k: v for k, v in vars(a).items() if k not in ("cmd", "config", "cores")})
    return 0


def check():
    import importlib

    ok = True
    for mod in ("numpy", "scipy", "numba", "h5py", "obspy", "matplotlib", "yaml", "threadpoolctl"):
        try:
            m = importlib.import_module(mod)
            print("  %-10s %s" % (mod, getattr(m, "__version__", "")))
        except ImportError:
            print("  %-10s MISSING" % mod)
            ok = False
    from .plotting import gmt

    v = gmt.available()
    print("  %-10s %s" % ("pygmt", v or "MISSING (maps are not drawn; conda install -c conda-forge pygmt)"))
    print("swant %s: %s" % (__version__, "ready" if ok else "a package is missing (see above)"))
    return 0 if ok else 1
