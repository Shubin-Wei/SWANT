"""Every step's folder, OUTPUT/<n_step>:

figures/      its figures
params.yaml   the settings it used (the sections of the configuration), the values it derived, each with the
              rule that gave it, the fixed constants of its methods with their basis, and its status (running,
              finished or stopped) with the times it started and finished (its results; the figures are drawn from
              them after that), when each earlier step finished (the results it used) and the versions of Python and
              the packages; a later step uses its results only when it finished, after the steps before it, with the
              settings of the present configuration
log.txt       everything it printed (standard output and errors), with the time, and its key numbers at the end;
              when it stops on an error, the full traceback
data/         its results, the input of the next steps (listed in each step's module)
"""

import datetime
import hashlib
import os
import sys
import time
import traceback
from contextlib import contextmanager

import yaml

from . import __version__, input_lists, lock, steps
from .plotting import gmt
from .steps import CHAIN


class _Tee:
    """A stream that also writes into the log; everything else (encoding, isatty, fileno ...) is the stream's."""

    def __init__(self, stream, fh):
        self.stream, self.fh = stream, fh

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def write(self, text):
        self.stream.write(text)
        if not self.fh.closed:
            self.fh.write(text)
        return len(text)

    def flush(self):
        self.stream.flush()
        if not self.fh.closed:
            self.fh.flush()


def data_dir(cfg, folder, *parts):
    """A result of the step folder (e.g. "2_cc"): OUTPUT/folder/data/parts."""
    return os.path.join(cfg["output_dir"], folder, "data", *parts)


def chain(cfg, folder):
    """The folders of the steps up to folder, in order; correlations read from files need no swant clean."""
    folders = list(CHAIN)[: list(CHAIN).index(folder) + 1]
    if cfg.get("dispersion", {}).get("file") and not cfg["dispersion"]["merge"] and "3_disp" in folders:
        return folders[folders.index("3_disp") :]
    return [f for f in folders if f != "1_clean"] if cfg["correlations"]["folder"] else folders


def step_inputs(cfg, folder):
    """Info.inputs of the step; swant disp with a model, as reference or of both modes, also depends on inv.vp_vs_ratio
    (the phase velocities of the model), the channels of swant clean on data.wave, and correlations read from files on the settings of
    swant.read_correlations."""
    out = dict(steps.STEPS[steps.of(folder)].inputs or {})
    if folder == "2_cc" and cfg["correlations"]["folder"]:
        return {
            "data": ["station_file", "wave", "exclude_stations"],
            "correlations": None,
            "cc": ["fmin_hz", "fmax_hz", "maxlag_s", "max_distance_km", "notch_hz"],
        }
    if folder == "1_clean" and cfg["data"]["wave"] == "love":
        out["data"] = [k for k in out["data"] if k != "channel"] + ["horizontal_channels"]
    if folder == "3_disp" and "dispersion" not in cfg:
        out.pop("dispersion", None)
    if folder == "3_disp" and cfg.get("dispersion", {}).get("file"):
        out["dispersion"] = None
        out["data"] = [*out["data"], "station_file", "wave", "exclude_stations"]
        if not cfg["dispersion"]["merge"]:
            return out
    if folder == "3_disp" and (cfg["disp"]["reference"] == "model" or cfg["disp"]["higher_mode_model"]):
        out["inv"] = ["vp_vs_ratio"]
    return out


class StepError(RuntimeError):
    pass


class FigureError(StepError):
    """The figures of a step could not be drawn; its results are complete."""

    exit_status = 3  # of the command line: 1 is a step without results


def files_sha1(files):
    h = hashlib.sha1()
    for f in files:
        h.update(f.encode())
        with open(f, "rb") as fh:
            h.update(hashlib.sha1(fh.read()).digest())
    return h.hexdigest()


def input_files(cfg, folder="1_clean"):
    """SHA-1 of the files a step reads besides the configuration: edited in place under the same name, they make its
    results out of date.  swant clean: the station table and the response files (its station coordinates are used by
    the later steps; swant cc where it reads the correlations); swant disp: a model or curve reference, the
    topography and the model of both modes; swant inv: a starting model."""
    from .waveforms import response_files

    d = cfg["data"]
    out = {}
    if folder == "3_disp" and cfg.get("dispersion", {}).get("file"):
        from .read_dispersion import input_paths

        out["dispersion.file"] = files_sha1(input_paths(cfg))
        out["data.station_file"] = files_sha1([d["station_file"]])
        if not cfg["dispersion"]["merge"]:
            return out
    if folder == "3_disp" and cfg["disp"]["reference"] != "fj":
        out["disp.reference_file"] = files_sha1([cfg["disp"]["reference_file"]])
    if folder == "3_disp" and d["topography"]:
        out["data.topography"] = files_sha1([d["topography"]])
    if folder == "3_disp" and cfg["disp"]["higher_mode_model"]:
        out["disp.higher_mode_model"] = files_sha1([cfg["disp"]["higher_mode_model"]])
    if folder in ("4_inv", "5_azimuthal") and cfg["inv"]["start_model_file"]:
        out["inv.start_model_file"] = files_sha1([cfg["inv"]["start_model_file"]])
    if folder != ("2_cc" if cfg["correlations"]["folder"] else "1_clean"):
        return out
    if d["station_file"]:  # (the later steps do not need the settings of swant clean)
        out["data.station_file"] = files_sha1([d["station_file"]])
    if d["response"] and folder == "1_clean":
        out["data.response"] = files_sha1(response_files(d["response"]))
    return out


def files_read(cfg, folder):
    """The files swant clean, or swant cc with correlations.folder, reads by the thousand, against those it read
    (input_lists.compare); None for the other steps."""
    e = cfg["correlations"]
    if folder == "1_clean":
        folders = [cfg["data"]["raw_dir"]]  # may be empty: the later steps do not need it
    elif folder == "2_cc" and e["folder"]:
        folders = [e["folder"], e["folder_rr"]]
    else:
        return None
    return input_lists.compare(data_dir(cfg, folder, input_lists.NAME), [f for f in folders if f])


def other_files(cfg, folders):
    """A note that files were added to or are gone from those the results in folders were made from, "" if not."""
    out = []
    for folder in folders:
        _, added, gone = files_read(cfg, folder) or ([], 0, 0)
        what = ["%d %s" % (n, text) for n, text in ((added, "added"), (gone, "of the files used are gone")) if n]
        if what:
            out.append("since `swant %s` ran, files below its input folder: %s" % (CHAIN[folder], ", ".join(what)))
    return "NOTE: %s; the results do not take account of it until it runs again" % "; ".join(out) if out else ""


def _widened(cleaned, now):
    """The data.* selection keys by which the present one (now) takes days or stations that swant clean (cleaned) left
    out; a narrower selection needs no new cleaning."""
    out = []
    if cleaned.get("start_date") is not None and (
        now["start_date"] is None or now["start_date"] < cleaned["start_date"]
    ):
        out.append("data.start_date")
    if cleaned.get("end_date") is not None and (now["end_date"] is None or now["end_date"] > cleaned["end_date"]):
        out.append("data.end_date")
    if not set(cleaned.get("exclude_stations") or []) <= set(now["exclude_stations"]):
        out.append("data.exclude_stations")
    return out


def _now():
    return datetime.datetime.now().isoformat(timespec="milliseconds")


def _environment():
    """Python, the packages the results depend on, and the machine."""
    import platform
    from importlib.metadata import version

    out = {"python": platform.python_version(), "platform": platform.platform()}
    return out | {name: version(name) for name in ("numpy", "scipy", "numba", "h5py", "obspy")}


def _record(cfg, folder):
    """The params.yaml of the step in folder, {} without one."""
    path = os.path.join(cfg["output_dir"], folder, "params.yaml")
    if not os.path.exists(path):
        return {}
    with open(path) as fh:
        return yaml.safe_load(fh)


def _finished(cfg, folder):
    """When the step in folder finished (its params.yaml), or why there is no such time."""
    rec = _record(cfg, folder)
    if not rec:
        return "not run"
    return rec.get("finished") if rec.get("status") == "finished" else rec.get("status", "unknown")


def other_versions(cfg, folders):
    """A note that the results in folders were made by another version of SWANT than this one, "" if none was.  They
    are used all the same: what changed between the versions, and whether it matters, is in the release notes."""
    made = {f: _record(cfg, f) for f in folders}
    other = [
        "%s by %s" % (f, rec.get("swant_version", "a version before SWANT"))
        for f, rec in made.items()
        if rec and rec.get("swant_version") != __version__
    ]
    if not other:
        return ""
    return (
        "NOTE: results of another version in %s (%s) are used by swant %s; to have all from one version run these steps"
        " again (what changed: the release notes)" % (cfg["output_dir"], ", ".join(other), __version__)
    )


class Step:
    """One step's folder, log, parameters and summary:

    with Step(cfg, "1_clean", ["data", "clean"]) as s:
        s.dir, s.fig(name), s.derive(key, value, rule), s.constant(key, value, basis), s.say(text), s.number(key, value)
        s.draw()  # last

    love: the configuration of the Love waves, whose results a joint step uses too.
    """

    def __init__(self, cfg, folder, sections, love=None, love_folder="4_inv"):
        self.cfg = cfg
        self.dir = os.path.join(cfg["output_dir"], folder)
        self.figures = os.path.join(self.dir, "figures")
        self.data = os.path.join(self.dir, "data")
        self.sections = sections
        self.derived = {}
        self.constants = {}
        self.numbers = {}
        self.warning = ""  # of the whole result: printed at the end, below the summary
        self.undrawn = []  # the errors of its figures
        self.status, self.started, self.finished = "running", _now(), None
        self.environment = _environment()
        after = steps.STEPS[steps.of(folder)].after
        before = chain(cfg, steps.STEPS[after].folder) if after else []
        if folder == "3_disp" and cfg.get("dispersion", {}).get("file") and not cfg["dispersion"]["merge"]:
            before = []
        self.uses = [(cfg, before)] + ([(love, chain(love, love_folder))] if love else [])
        self.upstream = {f: _finished(cfg, f) for f in before}
        if love:
            self.upstream["love"] = {f: _finished(love, f) for f in self.uses[1][1]}
        if love and love_folder == "1_clean":
            self.upstream["horizontal_selection"] = horizontal_selection(love)
        self.folder = folder
        self.files = input_files(cfg, folder)

    def _lock(self, alone):
        """Hold the open file alone, and with others the folders it reads -> a note where the file system has no locks."""
        logs = [os.path.join(cfg["output_dir"], f, "log.txt") for cfg, folders in self.uses for f in folders]
        self._locked = [alone, *(open(path) for path in logs if os.path.exists(path))]
        try:
            for fh in self._locked:
                if not lock.acquire(fh, exclusive=fh is alone):
                    self._release()
                    raise StepError(
                        "%s is in use by another run: %s. Wait until it ends, or stop it, and start again"
                        % (os.path.dirname(fh.name), lock.holders(fh.name) or "a process on another computer")
                    )
        except OSError as exc:
            return "NOTE: no locks on this file system (%s): do not run a step twice at the same time" % exc.strerror
        return ""

    def _release(self):
        for fh in self._locked:
            fh.close()

    def __enter__(self):
        os.makedirs(self.dir, exist_ok=True)
        self._log = open(os.path.join(self.dir, "log.txt"), "a")
        note = self._lock(self._log)  # before anything of an earlier run is touched
        os.makedirs(self.figures, exist_ok=True)
        os.makedirs(self.data, exist_ok=True)
        for name in os.listdir(self.figures):  # the figures of an earlier run of this step
            if name.endswith((".png", ".pdf")):
                os.remove(os.path.join(self.figures, name))
        if self._log.tell():  # the runs before this one stay above a dividing line
            self._log.write("\n%s\n" % ("=" * 116))
        self._out, self._err = sys.stdout, sys.stderr
        sys.stdout, sys.stderr = _Tee(sys.stdout, self._log), _Tee(sys.stderr, self._log)
        self.t0 = time.time()
        self.say(
            "swant %s %s, %s  (configuration %s)"
            % (__version__, os.path.basename(self.dir), datetime.date.today().isoformat(), self.cfg["_file"])
        )
        self._write_params()
        for text in (note, *(f(*used) for used in self.uses for f in (other_versions, other_files))):
            if text:
                self.say(text)
        return self

    def __exit__(self, kind, value, tb):
        dt = time.time() - self.t0
        if self.status == "running":
            self._end("finished" if kind is None else "stopped")
        if self.status == "finished":
            self.numbers["run time (s)"] = round(dt, 1)
            print("summary\n" + summary_text(self.numbers), end="", flush=True)
            if self.warning:
                self.say("WARNING: " + self.warning)
        if kind is None:
            self.say("done in %.0f s; figures in %s" % (dt, self.figures))
        else:
            self.say("STOPPED after %.0f s: %s" % (dt, value or "interrupted"))
            self._log.write("".join(traceback.format_exception(kind, value, tb)))
            value.swant_log = os.path.join(self.dir, "log.txt")  # where the command line points for the details
        sys.stdout, sys.stderr = self._out, self._err
        self._release()
        return False

    def _end(self, status):
        self.status, self.finished = status, _now()
        self._write_params()

    def draw(self):
        """The figures, from the results in data/, which are complete now: the step is finished whether or not they can
        be drawn."""
        self._end("finished")
        self.say("the results are complete; drawing the figures")
        name = steps.of(self.folder)
        try:
            self.draw_all()
        except Exception as exc:
            raise FigureError(
                "the results are complete, the figures are not (%s: %s): `swant figures -c CONFIG --steps %s` draws"
                " them without computing again" % (type(exc).__name__, exc, name)
            ) from exc

    def draw_all(self):
        """Every figure that can be drawn, then the error of the first that cannot."""
        steps.function(steps.STEPS[steps.of(self.folder)].figures)(self.cfg, self)
        if self.undrawn:
            raise self.undrawn[0]

    @contextmanager
    def figure(self, name):
        """with step.figure(name): draws figures/name.png and .pdf; when that fails the others are still drawn
        (draw_all).  Where GMT is not installed the results come without figures."""
        try:
            yield
        except Exception as exc:
            why = "%s: %s" % (type(exc).__name__, exc)
            if not gmt.available():
                why = "GMT is not installed (conda install -c conda-forge gmt pygmt)"
            else:
                self.undrawn.append(exc)
            self.say("  figures/%s.png not drawn: %s" % (name, why))

    def say(self, text):
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        print("[%s] %s" % (stamp, text), flush=True)

    def fig(self, name):
        return os.path.join(self.figures, name)

    def path(self, *parts):
        """A result file of this step: in its data/ folder."""
        return os.path.join(self.data, *parts)

    def derive(self, key, value, rule):
        """A value the step computed from the data: kept in params.yaml with its rule, and printed."""
        self.derived[key] = dict(value=value, rule=rule)
        self.say("%s = %s   (%s)" % (key, value, rule))
        self._write_params()
        return value

    def constant(self, key, value, basis):
        """A fixed constant of the method (not a setting): kept in params.yaml with its basis."""
        self.constants[key] = dict(value=value, basis=basis)
        self._write_params()

    def number(self, key, value):
        self.numbers[key] = value

    def _write_params(self):
        out = {s: self.cfg[s] for s in self.sections}
        for sec, keys in step_inputs(self.cfg, self.folder).items():
            if keys and sec not in out:  # single keys of another section (swant disp: inv.vp_vs_ratio)
                out[sec] = {k: self.cfg[sec][k] for k in keys}
        out["derived"] = self.derived
        if self.constants:
            out["constants"] = self.constants
        if self.files:
            out["input_files_sha1"] = self.files
        out["swant_version"] = __version__
        out["status"], out["started"], out["finished"] = self.status, self.started, self.finished
        out["upstream"] = self.upstream  # when each earlier step finished: which of its results this run used
        out["environment"] = self.environment
        path = os.path.join(self.dir, "params.yaml")
        with open(path + ".tmp", "w") as fh:
            yaml.safe_dump(_plain(out), fh, sort_keys=False, allow_unicode=True)
        os.replace(path + ".tmp", path)  # whole at any time, for other runs that read it and when this one is killed


def summary_text(numbers):
    """The step's numbers, one per line with the values aligned; a dict as indented lines below its key."""
    width = max([len(k) for k in numbers] + [len(k) + 2 for v in numbers.values() if isinstance(v, dict) for k in v])
    lines = []
    for key, value in numbers.items():
        if isinstance(value, dict):
            lines.append(key + ":")
            lines += ["  %-*s  %s" % (width - 1, k.replace("_", " ") + ":", _text(v)) for k, v in value.items()]
        else:
            lines.append("%-*s  %s" % (width + 1, key + ":", _text(value)))
    return "\n".join(lines) + "\n"


def _text(value):
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return "%s-%s" % tuple(_text(v) for v in value)
    return str(_plain(value))


def _plain(x):
    """numpy scalars and tuples -> plain YAML types."""
    import numpy as np

    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    return x


def horizontal_selection(love):
    """Selection of the horizontal records, including narrowing the cleaned result."""
    return _plain([love["output_dir"], *(love["data"][k] for k in ("start_date", "end_date", "exclude_stations"))])


def need_horizontal(cfg, rec):
    from .config import check_horizontal

    love = check_horizontal(cfg)
    if love is None:
        return
    try:
        need(love, "1_clean", "stations_used.csv")
    except StepError as exc:
        raise StepError("cc.horizontal_config (%s): %s; then run `swant cc` again" % (love["_file"], exc)) from exc
    if rec.get("upstream", {}).get("love", {}).get("1_clean") != _finished(love, "1_clean") or rec.get(
        "upstream", {}
    ).get("horizontal_selection") != horizontal_selection(love):
        raise StepError("horizontal cleaned data or selection changed (%s): run `swant cc` again" % love["_file"])


def need(cfg, folder, *parts):
    """A result of an earlier step (OUTPUT/folder/data/parts), when that step and every step before it finished,
    each after the one before it, with the settings of the present configuration; otherwise a message which step to
    run (again)."""
    path = data_dir(cfg, folder, *parts)
    started = None  # of the later step of the chain
    for f in reversed(chain(cfg, folder)):
        run = "run `swant %s`" % CHAIN[f]
        params = os.path.join(cfg["output_dir"], f, "params.yaml")
        if not os.path.exists(params):
            raise StepError("%s not found: %s first" % (params, run))
        with open(params) as fh:
            rec = yaml.safe_load(fh)
        if rec.get("status") != "finished":
            if who := lock.holders(os.path.join(os.path.dirname(params), "log.txt")):
                raise StepError("`swant %s` is still running: %s" % (CHAIN[f], who))
            raise StepError("the last `swant %s` did not finish (%s): %s again" % (CHAIN[f], params, run))
        changed = [
            "%s.%s%s"
            % (sec, k, "" if k in rec.get(sec, {}) else " (not recorded then)")  # a setting of a later version
            for sec, keys in step_inputs(cfg, f).items()
            for k in (keys or cfg[sec])
            if rec.get(sec, {}).get(k, [] if (sec, k) == ("disp", "exclude_pairs") else None) != _plain(cfg[sec][k])
        ]
        if f == "1_clean" and rec.get("data", {}).get("wave", "rayleigh") != cfg["data"]["wave"]:
            changed.append("data.wave")
        if f == "1_clean":
            changed += _widened(rec.get("data", {}), _plain(cfg["data"]))
        # (not recorded before SWANT 3.4.2, for swant disp before 3.6.0, for swant inv up to 3.11.0)
        was = rec.get("input_files_sha1", {})
        changed += ["%s (its contents)" % k for k, v in input_files(cfg, f).items() if k in was and was[k] != v]
        if read := files_read(cfg, f):
            if files := read[0]:
                changed.append("%d of the files it read (their size or time, e.g. %s)" % (len(files), files[0]))
        if changed:
            raise StepError("%s changed since `swant %s` ran: %s again" % (", ".join(changed), CHAIN[f], run))
        if f == "2_cc" and cfg["cc"].get("horizontal_config"):
            need_horizontal(cfg, rec)
        if started is not None and rec["finished"] > started:
            raise StepError("`swant %s` ran after the steps that use its results: run them again" % CHAIN[f])
        started = rec["started"]
    if not os.path.exists(path):
        raise StepError("%s not found: run `swant %s`" % (path, CHAIN[folder]))
    return path
