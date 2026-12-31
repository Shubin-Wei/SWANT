"""The figures of finished steps drawn again from their result files (swant figures), by the functions the steps
themselves call (swant.steps, Info.figures): for a change of plots.*, or of the program that draws."""

import os
import shutil

from .config import ConfigError, check_joint
from .plotting import gmt
from .step import FigureError, Step, StepError, _finished, _record, need
from .steps import STEPS, of


def finished(cfg, name):
    """The folders of a step with finished results; swant checker has one for each true model."""
    folders = [f for f in sorted(os.listdir(cfg["output_dir"])) if f.startswith(STEPS[name].folder)]
    return [f for f in folders if _record(cfg, f).get("status") == "finished"]


def check(cfg, folder):
    """StepError when the results in folder do not belong to the present settings or to the results they were made from."""
    info = STEPS[of(folder)]
    if info.inputs:
        need(cfg, folder)
        return
    before = STEPS[info.after].folder
    need(cfg, before)
    if of(folder) == "azimuthal":
        from .inversion import azimuthal_run

        azimuthal_run.outdated(cfg)
        return
    if _record(cfg, folder)["upstream"].get(before) != _finished(cfg, before):
        raise StepError("`swant %s` ran after `swant %s`: run `swant %s` again" % (info.after, of(folder), of(folder)))
    if "5_maps" in _record(cfg, folder)["upstream"] and _record(cfg, folder)["upstream"]["5_maps"] != _finished(
        cfg, "5_maps"
    ):
        raise StepError("`swant maps` ran after `swant %s`: run `swant %s` again" % (of(folder), of(folder)))
    if "love" in _record(cfg, folder)["upstream"]:  # swant joint and its checkerboard
        from .inversion import joint_run

        love = check_joint(cfg)
        joint_run.inverted(love)
        if why := joint_run.outdated(cfg, love, folder):
            raise StepError(
                "the results in %s are out of date (%s): run `swant %s` again" % (folder, "; ".join(why), of(folder))
            )


def draw(cfg, folder):
    if not gmt.available():
        raise FigureError("GMT is not installed (conda install -c conda-forge gmt pygmt): the figures there are kept")
    step = Step(cfg, folder, [])
    step.uses.append((cfg, [folder]))  # its results, read with others; its figures (params.yaml) alone
    if note := step._lock(open(os.path.join(step.dir, "params.yaml"), "a")):
        step.say(note)
    step.say("figures of %s" % step.dir)
    kept, step.figures = step.figures, step.figures + ".new"  # the old figures stay until the new ones are complete
    shutil.rmtree(step.figures, ignore_errors=True)
    os.makedirs(step.figures)
    try:
        step.draw_all()
        os.makedirs(kept, exist_ok=True)
        for name in os.listdir(kept):
            if name.endswith((".png", ".pdf")):
                os.remove(os.path.join(kept, name))
        for name in os.listdir(step.figures):
            os.replace(os.path.join(step.figures, name), os.path.join(kept, name))
    except FileNotFoundError as exc:
        made = _record(cfg, folder).get("swant_version", "before SWANT")
        raise StepError(
            "%s (the results are of version %s, which may not have written it): run `swant %s` again"
            % (str(exc).rstrip("."), made, of(folder))
        ) from exc
    except Exception as exc:
        raise FigureError(
            "%s not drawn again (%s: %s); the figures there are left as they were" % (kept, type(exc).__name__, exc)
        ) from exc
    finally:
        shutil.rmtree(step.figures)
        step._release()


def run(cfg, steps=None):
    """steps: names of STEPS, whose results must be up to date; None: every finished step, a note for those that are
    not; FigureError at the end when figures failed."""
    if unknown := set(steps or ()) - set(STEPS):
        raise ValueError("no step %s: one of %s" % (", ".join(sorted(unknown)), ", ".join(STEPS)))
    if not os.path.isdir(cfg["output_dir"]):
        raise StepError("%s not found: no results to draw" % cfg["output_dir"])
    failed = None
    for name in steps or STEPS:
        folders = finished(cfg, name)
        if steps and not folders:
            raise StepError("no finished results of `swant %s` in %s" % (name, cfg["output_dir"]))
        for folder in folders:
            try:
                try:
                    check(cfg, folder)
                except FileNotFoundError as exc:  # an input of the step
                    raise StepError("%s not found" % exc.filename) from exc
                draw(cfg, folder)
            except (StepError, ConfigError) as exc:
                if steps:
                    raise
                print("figures of %s left as they are: %s" % (folder, exc))
                failed = failed or (exc if isinstance(exc, FigureError) else None)
    if failed:
        raise failed
