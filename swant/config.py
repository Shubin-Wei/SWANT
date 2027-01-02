"""The configuration file: defaults, loading and checks.

The defaults are the values in config_template.yaml, which is also the documented list of every setting: a key that
is not in the template is an error (a typing mistake cannot silently fall back to a default).  Relative paths are
taken relative to the configuration file.  Each step checks only the keys it uses (`require`), so a configuration
can be filled in step by step.
"""

import copy
import datetime
import difflib
import math
import os

import numpy as np
import yaml

TEMPLATE = os.path.join(os.path.dirname(__file__), "config_template.yaml")
PATH_KEYS = [
    ("output_dir",),
    ("data", "raw_dir"),
    ("data", "station_file"),
    ("data", "response"),
    ("data", "topography"),
    ("correlations", "folder"),
    ("correlations", "folder_rr"),
    ("dispersion", "file"),
    ("dispersion", "control_file"),
    ("disp", "reference_file"),
    ("disp", "higher_mode_model"),
    ("inv", "start_model_file"),
    ("joint", "love_config"),
    ("cc", "horizontal_config"),
]


# what correlations read from files hold, and the turn (degrees) that puts on the phase of an arrival at positive lags
# exp(-i (k r - w t)), against the cross-correlation C itself (Yao et al. 2006: the Green's function is -dC/dt)
CONVENTIONS = {"C": 0, "minus_C": 180, "dC/dt": 90, "minus_dC/dt": -90}


# km/s, the largest Vs of a model: above it the relations of Brocher (2005) give a medium with a negative bulk modulus
# (Vp < 1.155 Vs), above 8 km/s a negative Vp and density, with which the search for a phase velocity does not end
VS_LIMIT = 6.8


class ConfigError(ValueError):
    pass


# keys that hold a number when given (their template value is null); every key whose template value is a number
# must hold one as well, and the elements of these lists are numbers
NUMBERS = [
    "clean.fs_hz", "cc.fmin_hz", "cc.fmax_hz", "cc.maxlag_s", "cc.segment_s", "cc.max_distance_km", "disp.fmin_hz",
    "disp.fmax_hz", "disp.fj_max_distance_km", "disp.fj_window_wavelengths", "disp.fj_areal_window_wavelengths", "disp.max_jackknife_rel", "inv.grid_km", "inv.vs_min_kms",
    "inv.vs_max_kms", "inv.vp_vs_ratio",
]  # fmt: skip
NUMBER_LISTS = [
    "data.velocity_range_kms", "cc.notch_hz", "disp.fj_band_hz", "disp.fj_points", "inv.band_hz", "inv.depths_km",
    "plots.vs_range_kms", "plots.slice_depths_km", "plots.section_lines",
]  # fmt: skip


class _UniqueKeys(yaml.SafeLoader):
    """yaml.safe_load that stops on a key given twice in one mapping (YAML would keep the last one silently)."""


def _mapping(loader, node, deep=False):
    seen = set()
    for k, _ in node.value:
        key = loader.construct_object(k, deep=deep)
        if key in seen:
            raise ConfigError("key '%s' is given twice (line %d)" % (key, k.start_mark.line + 1))
        seen.add(key)
    return loader.construct_mapping(node, deep)


_UniqueKeys.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _check_numbers(cfg):
    """The numeric settings are finite numbers (not text, not .nan or .inf), whole numbers where the template has one
    (a sub-stack length of 2.9 h would be taken as 2), and the lists of NUMBER_LISTS lists of them."""
    tpl = defaults()
    keys = set(NUMBERS)
    for sec, values in tpl.items():
        if isinstance(values, dict):
            keys |= {"%s.%s" % (sec, k) for k, v in values.items() if _is_number(v)}
    keys |= {k for k, v in tpl.items() if _is_number(v)}
    # null only where the template has null (SWANT derives the value); a number of the template has to stay one
    bad = [k for k in sorted(keys) if not _is_number(get(cfg, k)) and (get(cfg, k) is not None or k not in NUMBERS)]

    def flat(v):
        return [x for e in v for x in flat(e)] if isinstance(v, (list, tuple)) else [v]

    lists = [k for k in NUMBER_LISTS if get(cfg, k) is not None]
    bad += [k for k in lists if not isinstance(get(cfg, k), (list, tuple))]
    bad += [k for k in lists if not all(_is_number(x) for x in flat(get(cfg, k)))]
    if bad:
        given = ("%s: a list of numbers is needed" if k in NUMBER_LISTS else "%s: a number is needed" for k in bad)
        raise ConfigError("; ".join(g % k + ", not %r" % (get(cfg, k),) for g, k in zip(given, bad)))
    whole = [k for k in sorted(keys) if type(get(tpl, k)) is int and not float(get(cfg, k)).is_integer()]
    if whole:
        raise ConfigError("%s must be whole numbers" % ", ".join(whole))


def _check_dates(cfg):
    """data.start_date, end_date: YYYY-MM-DD (YAML reads it as a date; text in quotes is converted), the first not
    after the last.  swant cc compares the dates with the names of the cleaned days."""
    d = cfg["data"]
    for k in ("start_date", "end_date"):
        v = d[k]
        if isinstance(v, str) and len(v) == 10:
            try:
                v = datetime.date.fromisoformat(v)
            except ValueError:
                pass
        if v is not None and not (isinstance(v, datetime.date) and not isinstance(v, datetime.datetime)):
            raise ConfigError("data.%s must be a day YYYY-MM-DD (or null): %r" % (k, d[k]))
        d[k] = v
    if None not in (d["start_date"], d["end_date"]) and d["start_date"] > d["end_date"]:
        raise ConfigError("data.start_date is after data.end_date")


def template_text():
    with open(TEMPLATE) as fh:
        return fh.read()


def defaults():
    return yaml.safe_load(template_text())


def _merge(base, over, where=""):
    if not isinstance(over, dict):
        raise ConfigError("'%s' must be a mapping (key: value)" % (where.rstrip(".") or "the file"))
    for k, v in over.items():
        if k not in base:
            close = difflib.get_close_matches(str(k), [str(b) for b in base], n=1, cutoff=0.7)
            raise ConfigError(
                "unknown key '%s%s'%s (the template swant/config_template.yaml lists every key)"
                % (where, k, "; did you mean '%s'?" % close[0] if close else "")
            )
        if isinstance(base[k], dict):
            _merge(base[k], v, where + k + ".")
        else:
            base[k] = v
    return base


def get(cfg, key):
    """cfg value of a dotted key such as 'clean.fs_hz'."""
    v = cfg
    for part in key.split("."):
        v = v[part]
    return v


def load(path):
    """Configuration file -> dict (defaults filled in, paths absolute)."""
    if not os.path.exists(path):
        raise ConfigError("configuration file %s not found (write one with `swant init`)" % path)
    with open(path) as fh:
        try:
            user = yaml.load(fh, Loader=_UniqueKeys) or {}
        except yaml.YAMLError as exc:
            raise ConfigError("%s is not valid YAML: %s" % (path, exc)) from exc
    return complete(user, path)


def from_dict(cfg):
    """A configuration changed or made in Python -> a new one, checked as the file is: every key is one of the
    template and holds the kind of value it needs, keys left out have their defaults, and relative paths start from the
    folder of the file it was loaded from (without one, from the working folder)."""
    from .step import _plain

    cfg = _plain(cfg)  # NumPy numbers and arrays, tuples; a copy
    return complete(cfg, cfg.pop("_file", "settings made in Python"))


def complete(user, path):
    """The settings of the file path (user) -> the configuration: defaults filled in, values checked, paths absolute."""
    cfg = _merge(defaults(), user)
    base = os.path.dirname(os.path.abspath(path))
    if cfg["plots"]["relief"] is not None and not isinstance(cfg["plots"]["relief"], str):
        raise ConfigError("plots.relief must be auto, a grid file or null")
    paths = PATH_KEYS + ([("plots", "relief")] if cfg["plots"]["relief"] != "auto" else [])  # auto: GMT's own
    lines = cfg["plots"]["section_lines"]
    if lines is not None and not (
        isinstance(lines, list) and lines and all(isinstance(q, list) and len(q) == 4 and q[:2] != q[2:] for q in lines)
    ):
        raise ConfigError("plots.section_lines must be a list of [lon, lat, lon, lat], the two ends of each section")
    for key in paths:
        d = cfg
        for part in key[:-1]:
            d = d[part]
        if d[key[-1]] == "":
            raise ConfigError("%s is empty: give a path, or null" % ".".join(key))
        if d[key[-1]] is not None:
            d[key[-1]] = os.path.normpath(os.path.join(base, os.path.expanduser(str(d[key[-1]]))))
    _check_numbers(cfg)
    if cfg["plots"]["dpi"] <= 0:
        raise ConfigError("plots.dpi must be positive")
    _check_dates(cfg)
    for key, unit in (("cores", "a positive whole number"), ("checker.noise", "a standard deviation in s (>= 0)")):
        v = get(cfg, key)
        if v != "auto" and not (_is_number(v) and (v >= 0 if key == "checker.noise" else v >= 1 and v == int(v))):
            raise ConfigError("%s must be auto or %s" % (key, unit))
    ex = cfg["data"]["exclude_stations"]
    if not isinstance(ex, list) or not all(isinstance(n, str) for n in ex):
        raise ConfigError(  # a bare string would be taken letter by letter, 001 read by YAML as the number 1
            'data.exclude_stations must be a list of station names in quotes, e.g. ["XX.A01", "XX.A02"]'
        )
    pairs = cfg["disp"]["exclude_pairs"]
    if not isinstance(pairs, list) or not all(
        isinstance(pair, list) and len(pair) == 2 and all(isinstance(name, str) for name in pair) and pair[0] != pair[1]
        for pair in pairs
    ):
        raise ConfigError('disp.exclude_pairs must be a list of two different station names, e.g. [["NET.A", "NET.B"]]')
    if not isinstance(cfg["dispersion"]["merge"], bool):
        raise ConfigError("dispersion.merge must be true or false")
    if cfg["dispersion"]["merge"] and not cfg["dispersion"]["file"]:
        raise ConfigError("dispersion.merge needs dispersion.file")
    cfg["_file"] = os.path.abspath(path)
    return cfg


def require(cfg, *keys):
    """Stop with one message listing every required key that is still empty."""
    missing = [k for k in keys if get(cfg, k) is None]
    if missing:
        raise ConfigError(
            "%s: fill in %s (the comments in the file say what each one is; `swant init` suggests values)"
            % (cfg.get("_file", "configuration"), ", ".join(missing))
        )


def _check_band(cfg):
    f0, f1 = float(cfg["cc"]["fmin_hz"]), float(cfg["cc"]["fmax_hz"])
    if not 0 < f0 < f1:
        raise ConfigError("cc.fmin_hz must be positive and below cc.fmax_hz")
    return f0, f1


def check_fs(fs, fmax, where="clean.fs_hz"):
    if fmax > 0.4 * fs:
        raise ConfigError(
            "cc.fmax_hz %g Hz is above 0.4 x %s = %g Hz: the anti-alias low-pass (0.8 x Nyquist) cuts it"
            % (fmax, where, 0.4 * fs)
        )


def _check_array(cfg):
    if cfg["data"]["array"] not in ("areal", "line"):
        raise ConfigError("data.array must be areal or line")
    if cfg["data"]["wave"] not in ("rayleigh", "love"):
        raise ConfigError("data.wave must be rayleigh or love")
    pair = cfg["data"]["horizontal_channels"]
    if not (isinstance(pair, (list, tuple)) and len(pair) == 2 and all(isinstance(p, str) for p in pair)):
        raise ConfigError('data.horizontal_channels must be two channel patterns, e.g. ["*[N1]", "*[E2]"]')


def check_samples(cfg, fs):
    """The correlation settings at the sampling rate fs of the cleaned days: a lag of at least one sample, and at
    least three frequencies of a segment's spectrum inside the band (the cosine edges of the band are zero at its first
    and last frequency: with two, every correlation would be zero)."""
    c = cfg["cc"]
    n = int(round(float(c["segment_s"]) * fs))
    lag = int(round(float(c["maxlag_s"]) * fs))
    if lag < 1:
        raise ConfigError("cc.maxlag_s %g s is shorter than one sample at %g Hz" % (float(c["maxlag_s"]), fs))
    if n <= 2 * lag:
        raise ConfigError(
            "at %g Hz cc.segment_s rounds to %d samples and cc.maxlag_s to %d: the circular correlation needs "
            "at least %d samples for distinct lags. Increase cc.segment_s or reduce cc.maxlag_s"
            % (fs, n, lag, 2 * lag + 1)
        )
    f = np.arange(n // 2 + 1) * fs / n
    nband = int(np.count_nonzero((f >= float(c["fmin_hz"])) & (f <= float(c["fmax_hz"]))))
    if nband < 3:
        raise ConfigError(
            "cc.fmin_hz-cc.fmax_hz holds %d frequencies of a %g s segment (steps of %.3g Hz): widen the band or "
            "lengthen cc.segment_s" % (nband, float(c["segment_s"]), fs / n)
        )


def check_clean(cfg):
    """Settings of swant clean; the correlation band is needed only to remove responses (the pre-filter)."""
    if cfg["correlations"]["folder"]:
        raise ConfigError("correlations.folder is set: there are no records to clean, start with `swant cc`")
    require(cfg, "output_dir", "data.raw_dir", "data.station_file", "clean.fs_hz")
    _check_array(cfg)
    if float(cfg["clean"]["fs_hz"]) <= 0:
        raise ConfigError("clean.fs_hz must be positive")
    if cfg["data"]["response"]:
        require(cfg, "cc.fmin_hz", "cc.fmax_hz")
        check_fs(float(cfg["clean"]["fs_hz"]), _check_band(cfg)[1])


def check_cc(cfg):
    """Consistency of the correlation settings, with the reason of each rule (the sampling rate is that of the
    cleaned days, checked by swant cc)."""
    require(cfg, "output_dir", "cc.fmin_hz", "cc.fmax_hz", "cc.maxlag_s", "cc.segment_s", "data.velocity_range_kms")
    _check_array(cfg)
    check_velocity_range(cfg)  # the correlation figures draw the arrivals of these velocities
    c = cfg["cc"]
    f0, _ = _check_band(cfg)
    lag, seg = float(c["maxlag_s"]), float(c["segment_s"])
    if lag <= 0:
        raise ConfigError("cc.maxlag_s must be positive")
    if seg <= 2 * lag:
        raise ConfigError(
            "cc.segment_s %g s is not longer than 2 x cc.maxlag_s: the correlation of a segment computed with the FFT "
            "is circular and its lags would wrap around (at 2 x, the lags -maxlag and +maxlag are one sample)" % seg
        )
    if seg * f0 < 2:
        raise ConfigError("cc.segment_s %g s holds fewer than 2 periods of cc.fmin_hz" % seg)
    if not 0 <= float(c["overlap"]) < 1:
        raise ConfigError("cc.overlap must be in [0, 1)")
    if int(c["substack_hours"]) < 1 or 24 % int(c["substack_hours"]):
        raise ConfigError("cc.substack_hours must divide 24 (1, 2, 3, 4, 6, 8, 12 or 24)")
    if float(c["max_over_std"]) < 0:
        raise ConfigError("cc.max_over_std must be >= 0 (0: no segment left out for its amplitude)")
    if c["stack_method"] not in ("robust", "linear"):
        raise ConfigError("cc.stack_method must be robust or linear")
    _check_stack(cfg)


def _check_stack(cfg):
    """The settings of the stack, computed or read: pairs and notches."""
    c = cfg["cc"]
    if c["max_distance_km"] is not None and float(c["max_distance_km"]) <= 0:
        raise ConfigError("cc.max_distance_km must be positive (or null: all pairs)")
    nh = c["notch_hz"]
    if nh is not None:
        if not (isinstance(nh, (list, tuple)) and all(isinstance(q, (list, tuple)) and len(q) == 2 for q in nh)):
            raise ConfigError("cc.notch_hz must be null or a list of [f_Hz, half_width_Hz] pairs")
        if not all(float(fc) > 0 and float(hw) > 0 for fc, hw in nh):
            raise ConfigError("cc.notch_hz: frequencies and half-widths must be positive")


def check_correlations(cfg):
    """Settings of swant cc when it reads correlations from files."""
    e = cfg["correlations"]
    require(cfg, "output_dir", "data.station_file", "data.velocity_range_kms", "cc.fmin_hz", "cc.fmax_hz")
    if e["convention"] not in CONVENTIONS:
        raise ConfigError(
            "correlations.convention must be one of %s: what was done to the cross-correlation C before it was written"
            " (https://shubin-wei.github.io/SWANT/en/parameters.html). A wrong one shifts every travel time by a quarter or half a period; it is not guessed"
            % ", ".join(CONVENTIONS)
        )
    if e["positive_lag"] not in ("evla_to_stla", "stla_to_evla"):
        raise ConfigError("correlations.positive_lag must be evla_to_stla or stla_to_evla")
    if e["folder_rr"] and cfg["data"]["wave"] != "love":
        raise ConfigError("correlations.folder_rr is for Love waves (data.wave: love)")
    _check_array(cfg)
    check_velocity_range(cfg)
    _check_band(cfg)
    _check_stack(cfg)


def check_velocity_range(cfg):
    v = cfg["data"]["velocity_range_kms"]
    if not (isinstance(v, (list, tuple)) and len(v) == 2 and 0 < float(v[0]) < float(v[1])):
        raise ConfigError("data.velocity_range_kms must be [slowest, fastest] in km/s")


def check_vp_vs(cfg):
    r = cfg["inv"]["vp_vs_ratio"]
    if r is not None and not float(r) >= math.sqrt(2):
        raise ConfigError("inv.vp_vs_ratio must be at least 1.414 (a Poisson ratio >= 0), or null: Brocher (2005)")


def _only_tt(cfg):
    return cfg["correlations"]["folder"] and not cfg["correlations"]["folder_rr"]


def _check_outside_output(cfg, key):
    out = os.path.realpath(cfg["output_dir"]) + os.sep
    if os.path.realpath(cfg["disp"][key]).startswith(out):
        raise ConfigError(
            "disp.%s is inside output_dir, where later runs rewrite it (swant inv: vs_model.csv): "
            "use a copy beside the configuration" % key
        )


def _check_higher_mode(cfg):
    from .reference import is_3d

    path = cfg["disp"]["higher_mode_model"]
    if cfg["data"]["wave"] == "love" or cfg["disp"]["direction_correction"] or cfg["data"]["topography"]:
        raise ConfigError(
            "disp.higher_mode_model is for Rayleigh waves in even noise over level ground: set it to null with "
            "data.wave: love, disp.direction_correction: true or data.topography"
        )
    if not os.path.isfile(path):
        raise ConfigError("disp.higher_mode_model not found: %s" % path)
    if not is_3d(path):
        raise ConfigError(
            "disp.higher_mode_model must be a 3-D model (a copy of 4_inv/data/vs_model.csv): the phase between the two "
            "modes on a path follows its own velocities, which a 1-D model does not give"
        )
    _check_outside_output(cfg, "higher_mode_model")
    check_vp_vs(cfg)


def check_disp(cfg):
    require(cfg, "output_dir", "data.velocity_range_kms")
    check_velocity_range(cfg)
    _check_array(cfg)
    d = cfg["disp"]
    if d["fj_correlations"] not in (None, "ZR-RZ"):
        raise ConfigError("disp.fj_correlations must be null or ZR-RZ")
    if d["fj_correlations"] == "ZR-RZ":
        if d["reference"] != "fj" or cfg["data"]["array"] != "areal" or d["fj_areal_window_wavelengths"] is None:
            raise ConfigError(
                "disp.fj_correlations: ZR-RZ needs disp.reference: fj, data.array: areal and disp.fj_areal_window_wavelengths"
            )
        if cfg["data"]["wave"] != "rayleigh":
            raise ConfigError("disp.fj_correlations: ZR-RZ is for Rayleigh waves")
    if cfg["dispersion"]["file"]:
        require(cfg, "data.station_file")
        output = os.path.realpath(cfg["output_dir"])
        for key in ("file", "control_file"):
            path = cfg["dispersion"][key]
            if path and os.path.commonpath([output, os.path.realpath(path)]) == output:
                raise ConfigError("keep dispersion.%s outside output_dir, so SWANT cannot overwrite it" % key)
        if cfg["data"]["topography"]:
            raise ConfigError(
                "dispersion.file cannot be used with data.topography: the distance convention of imported velocities must be known"
            )
        for key in ("direction_correction", "higher_mode_model"):
            if d[key]:
                raise ConfigError("disp.%s needs waveforms and cannot be used with dispersion.file" % key)
        if not cfg["dispersion"]["merge"]:
            defaults_disp = defaults()["disp"]
            for key in d:
                if (key.startswith("fj_") or key in ("reference", "reference_file")) and d[key] != defaults_disp[key]:
                    raise ConfigError(
                        "disp.%s needs measured correlations; dispersion.file alone has no F-J spectrum or reference"
                        % key
                    )
            return
    if d["reference"] not in ("fj", "model", "file"):
        raise ConfigError("disp.reference must be fj, model or file")
    if d["fj_method"] not in ("mfj", "fj"):
        raise ConfigError("disp.fj_method must be mfj or fj")
    if d["alpha_mode"] not in ("wavelength", "distance"):
        raise ConfigError("disp.alpha_mode must be wavelength or distance")
    if not isinstance(d["phase_match_isolate"], bool):
        raise ConfigError("disp.phase_match_isolate must be true or false")
    if not isinstance(d["tomographic_qc"], bool):
        raise ConfigError("disp.tomographic_qc must be true or false")
    if not isinstance(d["direction_correction"], bool):
        raise ConfigError("disp.direction_correction must be true or false")
    if d["direction_correction"] and cfg["data"]["array"] == "line":
        raise ConfigError(
            "disp.direction_correction needs an areal array: a line does not show where the noise comes from"
        )
    if d["direction_correction"] and cfg["data"]["wave"] == "love":
        raise ConfigError(
            "disp.direction_correction is for Rayleigh waves on the vertical component: the transverse correlations "
            "also hold Rayleigh waves from the side, and do not give the directions of the Love waves by themselves"
        )
    if d["higher_mode_model"]:
        _check_higher_mode(cfg)
    if d["branch"] not in ("symmetric", "stronger"):
        raise ConfigError("disp.branch must be symmetric or stronger")
    if d["reference"] == "fj" and cfg["data"]["wave"] == "love" and _only_tt(cfg):
        raise ConfigError(
            "no radial-radial correlations (correlations.folder_rr): the F-J spectrum of the transverse ones alone also"
            " holds the Rayleigh waves and can follow them, so it is no reference. Give one: disp.reference: model with"
            " the Vs model of the Rayleigh waves (a copy of their 4_inv/data/start_model.csv), or file with a curve"
        )
    if d["reference"] != "fj" and not d["reference_file"]:
        raise ConfigError("disp.reference = %s needs disp.reference_file" % d["reference"])
    if d["reference"] != "fj" and not os.path.isfile(d["reference_file"]):
        raise ConfigError("disp.reference_file not found: %s" % d["reference_file"])
    if d["reference"] != "fj":
        _check_outside_output(cfg, "reference_file")
    if d["reference"] == "model":  # the phase velocities of the reference model
        check_vp_vs(cfg)
    if d["fj_smoothness"] < 0:
        raise ConfigError("disp.fj_smoothness must be non-negative")
    if d["fj_window_wavelengths"] is not None and d["fj_window_wavelengths"] < 1:
        raise ConfigError("disp.fj_window_wavelengths must be at least 1 (or null: one curve for the whole line)")
    if d["fj_areal_window_wavelengths"] is not None and d["fj_areal_window_wavelengths"] < 1:
        raise ConfigError(
            "disp.fj_areal_window_wavelengths must be at least 1 (or null: one curve for the whole array)"
        )
    band = d["fj_band_hz"]
    if band is not None and not (
        isinstance(band, (list, tuple))
        and len(band) == 2
        and all(_is_number(f) for f in band)
        and 0 < band[0] < band[1]
    ):
        raise ConfigError("disp.fj_band_hz must be [lowest, highest] frequency in Hz (or null)")
    p = d["fj_points"]
    if p is not None and not (
        isinstance(p, (list, tuple)) and p and all(isinstance(q, (list, tuple)) and len(q) == 2 for q in p)
    ):
        raise ConfigError("disp.fj_points must be a list of [frequency_Hz, c_kms] pairs, e.g. [[1.0, 2.5], [4.0, 1.4]]")
    if p is not None and not all(float(f) > 0 and float(v) > 0 for f, v in p):
        raise ConfigError("disp.fj_points: frequencies and velocities must be positive")
    band = [float(f) for f in (d["fmin_hz"], d["fmax_hz"]) if f is not None]
    if any(f <= 0 for f in band) or (len(band) == 2 and band[0] >= band[1]):
        raise ConfigError("disp.fmin_hz must be positive and below disp.fmax_hz (or null: from the correlation band)")
    if float(d["snr_min"]) < 0:
        raise ConfigError("disp.snr_min must be >= 0 (0: no limit)")
    if float(d["slip_cycles"]) <= 0:
        raise ConfigError("disp.slip_cycles must be positive")
    if not 0 < float(d["reference_error"]) <= 0.5:
        raise ConfigError("disp.reference_error must be in (0, 0.5]")
    if not 0 < float(d["group_window"]) < 1:
        raise ConfigError("disp.group_window must be in (0, 1)")
    if d["fj_max_distance_km"] is not None and float(d["fj_max_distance_km"]) <= 0:
        raise ConfigError("disp.fj_max_distance_km must be positive (or null: all pairs)")
    if float(d["min_wavelengths"]) <= 0 or float(d["group_min_wavelengths"]) <= 0:
        raise ConfigError("disp.min_wavelengths and disp.group_min_wavelengths must be positive")
    if int(d["min_points"]) < 2:
        raise ConfigError("disp.min_points must be >= 2")


def check_level_ground(cfg, what):
    if cfg["data"]["topography"]:
        raise ConfigError("%s is for level ground: without data.topography" % what)


def check_inv(cfg):
    require(cfg, "output_dir")
    _check_array(cfg)
    v = cfg["inv"]
    if v["data"] not in ("phase", "group", "both"):
        raise ConfigError("inv.data must be phase, group or both")
    if v["travel_times"] not in ("rays", "waves"):
        raise ConfigError("inv.travel_times must be rays or waves")
    if v["travel_times"] == "waves":
        check_level_ground(cfg, "inv.travel_times: waves")
    least = v.get("min_pairs")
    if least is not None and (type(least) is not int or least < 5):
        raise ConfigError("inv.min_pairs must be an integer >= 5 (or null: from the number of pairs)")
    if int(v["iterations"]) < 1:
        raise ConfigError("inv.iterations must be at least 1")
    if float(v["weight"]) < 0 or float(v["damping"]) < 0:
        raise ConfigError("inv.weight and inv.damping must be >= 0 (0: no smoothing / no damping)")
    if float(v["outlier_mad"]) <= 0:
        raise ConfigError("inv.outlier_mad must be positive")
    b = v["band_hz"]
    if b is not None and not (isinstance(b, (list, tuple)) and len(b) == 2 and 0 < float(b[0]) < float(b[1])):
        raise ConfigError("inv.band_hz must be [lowest, highest] frequency in Hz (or null: all measurements)")
    if v["grid_km"] is not None and float(v["grid_km"]) <= 0:
        raise ConfigError("inv.grid_km must be positive (or null: from the wavelengths)")
    z = v["depths_km"]
    if z is not None and not (len(z) >= 2 and float(z[0]) == 0 and all(b > a for a, b in zip(z[:-1], z[1:]))):
        raise ConfigError("inv.depths_km must start at 0 and increase (or null: from the wavelengths)")
    lo, hi = v["vs_min_kms"], v["vs_max_kms"]
    if any(v is not None and float(v) <= 0 for v in (lo, hi)) or (None not in (lo, hi) and float(hi) <= float(lo)):
        raise ConfigError("inv.vs_min_kms must be positive and below inv.vs_max_kms")
    if hi is not None and float(hi) > VS_LIMIT:
        raise ConfigError("inv.vs_max_kms must be at most %g km/s, the limit of Brocher's (2005) relations" % VS_LIMIT)
    check_vp_vs(cfg)
    q = v["qs"]
    if q is not None and not _is_number(q):
        pairs = isinstance(q, (list, tuple)) and q and all(isinstance(p, (list, tuple)) and len(p) == 2 for p in q)
        if (
            not pairs
            or not all(_is_number(x) for p in q for x in p)
            or q[0][0] < 0
            or any(b[0] <= a[0] for a, b in zip(q[:-1], q[1:]))
        ):
            raise ConfigError(
                "inv.qs must be a number or [[depth_km, Qs], ...] with increasing depths from 0 or deeper (or null)"
            )
    if q is not None and not min([q] if _is_number(q) else [p[1] for p in q]) > 1:
        raise ConfigError("inv.qs: the quality factor must be above 1")
    f = v["qs_reference_hz"]
    if f is not None and not (_is_number(f) and f > 0):
        raise ConfigError("inv.qs_reference_hz must be a positive number (or null: 1 Hz)")
    for key in ("sections", "contours"):
        if not isinstance(cfg["plots"][key], bool):
            raise ConfigError("plots.%s must be true or false" % key)


def check_horizontal(cfg):
    """Configuration of the cleaned horizontal records used for ZR and RZ, or None."""
    path = cfg["cc"]["horizontal_config"]
    if path is None:
        return None
    if cfg["data"]["wave"] != "rayleigh" or cfg["correlations"]["folder"]:
        raise ConfigError("cc.horizontal_config needs Rayleigh-wave correlations computed from records")
    love = load(path)
    if love["data"]["wave"] != "love" or love["correlations"]["folder"]:
        raise ConfigError("cc.horizontal_config: %s must be a Love-wave configuration using cleaned records" % path)
    require(love, "output_dir")
    if cfg["clean"]["fs_hz"] != love["clean"]["fs_hz"]:
        raise ConfigError("cc.horizontal_config: clean.fs_hz must be the same in both configurations (%s)" % path)
    if bool(cfg["data"]["response"]) != bool(love["data"]["response"]):
        raise ConfigError(
            "cc.horizontal_config: data.response must be given in both configurations or neither (%s)" % path
        )
    return love


def check_azimuthal(cfg):
    """Areal Rayleigh phase travel times of rays only."""
    for section, key, value, reason in (
        ("data", "wave", "rayleigh", "only Rayleigh-wave kernels are implemented"),
        ("data", "array", "areal", "a line cannot constrain azimuthal anisotropy"),
        ("inv", "data", "phase", "only phase-velocity kernels are implemented"),
        ("inv", "travel_times", "rays", "azimuthal kernels are for rays"),
    ):
        if cfg[section][key] != value:
            raise ConfigError("swant azimuthal: %s; set %s.%s: %s" % (reason, section, key, value))
    check_inv(cfg)
    for key in ("weight", "damping"):
        if not _is_number(cfg["azimuthal"][key]) or cfg["azimuthal"][key] < 0:
            raise ConfigError("azimuthal.%s must be a finite number >= 0" % key)


def check_joint(cfg):
    """The settings of swant joint, and that the two runs fit together -> the configuration of the Love waves."""
    if cfg["data"]["wave"] != "rayleigh":
        raise ConfigError(
            "swant joint is started with the configuration of the Rayleigh waves; %s has data.wave: %s (name it in"
            " joint.love_config of the other one)" % (cfg["_file"], cfg["data"]["wave"])
        )
    j = cfg["joint"]
    if j["love_config"] is None:
        raise ConfigError(
            "%s: fill in joint.love_config, the configuration file of the Love waves of the same array (data.wave: love,"
            " an output_dir of its own, run up to `swant inv`)" % cfg["_file"]
        )
    if float(j["gamma_weight"]) < 0 or float(j["gamma_damping"]) < 0:
        raise ConfigError("joint.gamma_weight and joint.gamma_damping must be >= 0")
    love = load(j["love_config"])
    if love["data"]["wave"] != "love":
        raise ConfigError("joint.love_config: %s has data.wave: %s, not love" % (love["_file"], love["data"]["wave"]))
    for c in (cfg, love):
        check_inv(c)
        if c["inv"]["data"] != "phase":
            raise ConfigError(
                "swant joint takes phase velocities only; %s has inv.data: %s. Set inv.data: phase there and run"
                " `swant inv` again" % (c["_file"], c["inv"]["data"])
            )
    same = ("data.array", "data.topography", "inv.vp_vs_ratio", "inv.qs", "inv.qs_reference_hz")
    for section, key in (k.split(".") for k in same):  # inv.travel_times may differ: each wave has its own (joint.py)
        a, b = cfg[section][key], love[section][key]
        if a != b:
            raise ConfigError(
                "%s.%s is %s for the Rayleigh waves and %s for the Love waves (%s): swant joint needs the same in both;"
                " change one and run its `swant inv` again" % (section, key, a, b, love["_file"])
            )
    return love


def check_checker(cfg, size, flip=None, waves=False):
    """The resolution test: the inversion's settings, the cell size, the pattern's amplitude and noise."""
    check_inv(cfg)
    if not size > 0:
        raise ConfigError("swant checker --size must be a positive cell size in km")
    if flip is not None and not np.all(np.atleast_1d(flip) > 0):
        raise ConfigError("swant checker --flip-depth must be positive depths in km")
    if waves:
        check_level_ground(cfg, "swant checker --waves")
    k = cfg["checker"]
    if not 0 < float(k["amplitude"]) < 1:
        raise ConfigError("checker.amplitude must be a fraction of the starting model in (0, 1), e.g. 0.1")


def snapshot(cfg, sections):
    """The parts of the configuration a step used (for its params.yaml)."""
    out = {}
    for s in sections:
        out[s] = copy.deepcopy(cfg[s])
    return out
