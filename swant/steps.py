"""The steps of SWANT, registered in one place: the command line (swant.cli), swant.api, the checks that results are up
to date (swant.step) and `swant figures` read them here.

A step is added by one entry: its function run(cfg, **options) writes into the folder, inside `with Step(cfg, folder,
sections) as step`, and ends with step.draw(), which calls make(cfg, step) of its figure module: that draws from the
files there and nothing else.
"""

from importlib import import_module
from typing import NamedTuple


class Info(NamedTuple):
    folder: str  # in output_dir; swant checker adds the size or the kind of its true model
    after: str | None  # the step whose results it uses
    run: str  # module:function, called with the configuration and the options
    figures: str  # module:function, called with the configuration and the Step
    text: str
    options: tuple = ()  # of the command: (flag, arguments of argparse); in Python the name with "_"
    one_of: tuple = ()  # the flags of which the command needs exactly one
    inputs: dict | None = None  # {section: keys, None: all}: settings that make the results out of date when changed


BOX = ("WEST", "EAST", "SOUTH", "NORTH", "TOP", "BOTTOM")
STEPS = {
    "clean": Info(
        "1_clean",
        None,
        "clean:run",
        "plotting.clean_figures:make",
        "station-days cleaned and decimated",
        inputs={
            "data": ["raw_dir", "station_file", "channel", "response"],  # days and stations may narrow: step._widened
            "clean": None,
        },
    ),
    "cc": Info(
        "2_cc",
        "clean",
        "correlate:run",
        "plotting.cc_figures:make",
        "cross-correlation and stack",
        inputs={
            "data": ["response", "start_date", "end_date", "exclude_stations"],
            "correlations": ["folder"],  # null: computed from the cleaned days, not read
            "cc": None,
        },
    ),
    "orient": Info(
        "5_orientation",
        "clean",
        "orientation:run",
        "plotting.orientation_figure:make",
        "(optional) azimuths of the horizontals",
    ),
    "clock": Info(
        "5_clock",
        "cc",
        "clock:run",
        "plotting.clock_figure:make",
        "(optional) station clock errors",
    ),
    "disp": Info(
        "3_disp",
        "cc",
        "disp_run:run",
        "plotting.disp_figures:make",
        "phase and group velocities",
        inputs={
            "data": ["velocity_range_kms", "array", "topography"],
            "disp": None,
            "dispersion": ["file"],
        },  # array: a line has a reference per pair
    ),
    "sources": Info(
        "5_sources",
        "disp",
        "noise_sources:run",
        "plotting.source_figures:make",
        "(optional) local noise sources",
    ),
    "maps": Info(
        "5_maps",
        "disp",
        "inversion.period_maps:run",
        "plotting.maps_figures:make",
        "(optional) velocity maps per period with random errors (excluding smoothing bias)",
        (("--weight", dict(type=float, help="smoothing weight (default: inv.weight)")),),
    ),
    "twostep": Info(
        "5_twostep",
        "disp",
        "inversion.twostep:run",
        "plotting.twostep_figures:make",
        "(optional) 3-D Vs by 1-D inversion at each node of swant maps",
    ),
    "inv": Info(
        "4_inv",
        "disp",
        "inversion.run:run",
        "plotting.inv_figures:make",
        "starting model and 3-D inversion",
        inputs={"data": ["array"], "inv": None},
    ),
    "lcurve": Info(
        "5_lcurve",
        "inv",
        "inversion.lcurve:run",
        "plotting.inv_curves:lcurve",
        "(optional) smoothing-weight sweep",
        (
            (
                "--weights",
                dict(
                    type=float,
                    nargs="+",
                    help="at least three distinct positive weights (default 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2)",
                ),
            ),
        ),
    ),
    "starts": Info(
        "5_starts",
        "inv",
        "inversion.start_test:run",
        "plotting.inv_curves:starts",
        "(optional) other starting models",
        (
            (
                "--change",
                dict(
                    type=float,
                    default=10.0,
                    metavar="PERCENT",
                    help="how much faster and slower the starting models are (default 10)",
                ),
            ),
        ),
    ),
    "resolution": Info(
        "5_resolution",
        "inv",
        "inversion.resolution:run",
        "plotting.resolution_figure:make",
        "averaging kernels of the final model",
        (
            ("--nodes", dict(type=int, default=500, help="model nodes evaluated at most (default 500)")),
            ("--errors", dict(action="store_true", help="the standard deviation of Vs and its parts too")),
        ),
    ),
    "checker": Info(
        "5_checker",
        "inv",
        "inversion.checker:run",
        "plotting.checker_figures:make",
        "checkerboard or recovery test",
        (
            (
                "--size",
                dict(
                    type=float,
                    metavar="KM",
                    help="checkerboard: cell size (km), at least twice the inversion grid spacing",
                ),
            ),
            (
                "--flip-depth",
                dict(
                    type=float,
                    nargs="+",
                    metavar="KM",
                    help="reverse the sign of the pattern at each of these depths (default: a line array at depths from "
                    "the depth nodes, an areal one nowhere)",
                ),
            ),
            (
                "--joint",
                dict(
                    action="store_true",
                    help="test swant joint: patterns in Vsv and Vsh/Vsv, in Vsv only and in Vsh/Vsv only; run with the "
                    "configuration of the Rayleigh waves after swant inv of both waves",
                ),
            ),
            (
                "--waves",
                dict(action="store_true", help="phase travel times of waves, not rays, through the true model"),
            ),
            (
                "--recover",
                dict(action="store_true", help="recovery test: the true model is the final model of swant inv"),
            ),
            (
                "--only",
                dict(
                    type=float,
                    nargs=6,
                    metavar=BOX,
                    help="recovery test: of the model of swant inv only the anomaly in this box (degrees, km), the "
                    "starting model elsewhere: how much of it comes back",
                ),
            ),
            (
                "--without",
                dict(
                    type=float,
                    nargs=6,
                    metavar=BOX,
                    help="recovery test: the model of swant inv with the starting model in this box: does an anomaly "
                    "appear where there is none",
                ),
            ),
        ),
        one_of=("--size", "--recover", "--only", "--without"),
    ),
    "azimuthal": Info(
        "5_azimuthal",
        "disp",
        "inversion.azimuthal_run:run",
        "plotting.azimuthal_figures:make",
        "(optional) Rayleigh waves of regional networks: Vsv and azimuthal anisotropy",
    ),
    "joint": Info(
        "5_joint",
        "inv",
        "inversion.joint_run:run",
        "plotting.joint_figures:make",
        "Rayleigh + Love waves: Vsv, Vsh/Vsv",
    ),
}
CHAIN = {s.folder: name for name, s in STEPS.items() if s.inputs}  # the steps every result rests on, in order


def of(folder):
    """The step that writes a folder."""
    return next(name for name, s in STEPS.items() if folder == s.folder or folder.startswith(s.folder + "_"))


def function(entry):
    """module:function of STEPS, imported only now: a step needs no other step's modules."""
    module, name = entry.split(":")
    return getattr(import_module("swant." + module), name)
