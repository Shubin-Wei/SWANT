"""The public Python functions of SWANT (docs/api.md):

  load_config, run, redraw                                   a configuration, one step run from a script, its figures
  read_correlations, read_dispersion, read_reference,
  read_model, read_maps                                      the results of the steps as NumPy arrays
  measure_dispersion, fj_spectrum                            one pair, or an array, measured from its correlations
  phase_velocity, group_velocity                             Rayleigh and Love velocities of a 1-D model

They call the functions the commands use and keep their names and arguments between releases.  Everything else in the
package is internal and may change without notice.  Units: km, s, Hz and km/s; longitudes and latitudes in degrees.
The modules of the steps are imported by the functions that need them.
"""

import os
import warnings
from typing import NamedTuple

import numpy as np

__all__ = [
    "load_config",
    "run",
    "redraw",
    "read_correlations",
    "read_dispersion",
    "read_reference",
    "read_model",
    "read_maps",
    "measure_dispersion",
    "fj_spectrum",
    "phase_velocity",
    "group_velocity",
]


class Correlations(NamedTuple):
    """Stacked correlations of all pairs (read_correlations)."""

    lag: np.ndarray
    ccf: np.ndarray
    pairs: np.ndarray
    fs: float
    ccf_rr: np.ndarray | None


class Model(NamedTuple):
    """A 3-D model on its nodes (read_model)."""

    lon: np.ndarray
    lat: np.ndarray
    depth: np.ndarray
    values: dict


class Maps(NamedTuple):
    """Velocity maps of several periods (read_maps)."""

    lon: np.ndarray
    lat: np.ndarray
    period: np.ndarray
    values: dict


class PairDispersion(NamedTuple):
    """Phase and group velocities of one pair (measure_dispersion)."""

    frequency: np.ndarray
    c: np.ndarray
    u: np.ndarray
    snr: np.ndarray
    reason: np.ndarray
    reason_u: np.ndarray


def load_config(path):
    """Read a configuration file and check it.

    Parameters
    ----------
    path : str or path-like
        YAML file, as written by ``swant init``.

    Returns
    -------
    dict
        The settings by section, e.g. ``cfg["cc"]["maxlag_s"]``: those left out of the file have their defaults, paths
        are absolute.  Values may be changed before the configuration is given to the other functions, which check
        them as those of the file.

    Raises
    ------
    swant.config.ConfigError
        An unknown key or a value of the wrong kind; the other functions raise it for a changed configuration.  What a
        step needs is checked when it runs.

    Examples
    --------
    >>> cfg = load_config("my.yaml")
    """
    from . import config

    return config.load(path)


def _config(config):
    if not isinstance(config, dict):
        return load_config(config)
    from . import config as C

    return C.from_dict(config)


def run(step, config, **options):
    """Run one step as the command ``swant STEP`` does, with the same files, figures, log and messages.

    Parameters
    ----------
    step : {"clean", "cc", "orient", "clock", "disp", "sources", "maps", "twostep", "inv", "lcurve", "starts",
        "resolution", "checker", "azimuthal", "joint"}
        The step.
    config : str, path-like or dict
        Configuration file, or what `load_config` returned (``cfg["cores"] = 8`` in the place of ``--cores 8``).
    **options
        Those of the command:

        - checker: one of ``size`` (km, a checkerboard), ``recover`` (True: the model of ``swant inv``), ``only`` and
          ``without`` (a box: west, east, south, north in degrees, top, bottom in km); ``waves`` (True: travel times of
          waves through the true model); with ``size`` also ``flip_depth`` (km, one or several) and ``joint`` (True:
          the test of ``swant joint``)
        - resolution: ``nodes`` (model nodes evaluated at most, default 500), ``errors`` (True: the standard deviation of
          Vs too)
        - lcurve: ``weights`` (at least three smoothing weights)
        - starts: ``change`` (percent by which the starting models are faster and slower, default 10)
        - maps: ``weight`` (smoothing weight, default ``inv.weight``)

    Raises
    ------
    swant.config.ConfigError, swant.step.StepError, RuntimeError, ...
        Where the command would print a message and stop.  A `swant.step.FigureError` leaves complete results: only
        the figures could not be drawn (`redraw` draws them).

    Notes
    -----
    The results are in the step's folder of ``output_dir``; an earlier run of the step is overwritten.

    Examples
    --------
    >>> run("checker", "my.yaml", size=5)
    """
    from .steps import STEPS, function

    if step not in STEPS:
        raise ValueError("step must be one of %s: %r" % (", ".join(STEPS), step))
    cfg = _config(config)
    if step == "sources" and cfg["dispersion"]["file"]:
        raise ValueError("swant sources needs correlations and SWANT measurements; unavailable with dispersion.file")
    function(STEPS[step].run)(cfg, **options)


def redraw(config, steps=None):
    """Draw the figures of finished steps again from their result files, as the command ``swant figures`` does.

    Parameters
    ----------
    config : str, path-like or dict
        Configuration file, or what `load_config` returned; the section ``plots`` may differ from that of the run.
    steps : sequence of str
        Names as for `run`; default all finished steps, those with results that are out of date left out with a message.

    Raises
    ------
    swant.step.StepError
        A step of ``steps`` has no finished results, or they are out of date.

    Examples
    --------
    >>> cfg = load_config("my.yaml")
    >>> cfg["plots"]["slice_depths_km"] = [0.5, 1, 2]
    >>> redraw(cfg, ["inv"])
    """
    from . import redraw as figures

    figures.run(_config(config), steps)


def _result(source, folder, name):
    """The result file source itself, or that of the run of a configuration, when it is up to date (step.need)."""
    from .step import chain, need, other_versions

    if not isinstance(source, dict) and str(source).endswith(os.path.splitext(name)[1]):
        return source
    cfg = _config(source)
    if name == "reference.csv" and cfg["dispersion"]["file"] and not cfg["dispersion"]["merge"]:
        raise ValueError("imported dispersion has no waveform reference curve; read dispersion.csv instead")
    path = need(cfg, folder, name)
    if note := other_versions(cfg, chain(cfg, folder)):
        warnings.warn(note, stacklevel=3)
    return path


def read_correlations(source):
    """Read the stacked correlations of ``swant cc``.

    Parameters
    ----------
    source : str, path-like or dict
        A configuration (file, or from `load_config`), whose results must be up to date, or a file ``stack.h5``.

    Returns
    -------
    Correlations
        Named tuple of

        - ``lag`` [nlag]: lag times (s), from -maxlag to +maxlag.  Positive lags: waves travelling from station 1 to
          station 2.
        - ``ccf`` [npair, nlag]: the cross-correlations C themselves (not their derivatives, the Green's function), of
          the vertical component, or for Love waves of the transverse one; notches (cc.notch_hz) applied.
        - ``pairs`` [npair]: structured array with the columns sta1, sta2, lon1, lat1, lon2, lat2, dist_km, az_deg
          (azimuth from station 1 to 2, clockwise from north) and count (segments stacked; 0: no data, ccf is zero).
        - ``fs``: sampling rate (Hz).
        - ``ccf_rr`` [npair, nlag]: the radial correlations of Love waves, None without them.

    Examples
    --------
    >>> lag, ccf, pairs, fs, _ = read_correlations("my.yaml")
    """
    import h5py

    with h5py.File(_result(source, "2_cc", "stack.h5"), "r") as h:
        columns = {k: h[k][:] for k in ("lon1", "lat1", "lon2", "lat2", "dist_km", "az_deg", "count")}
        columns = {k: h[k][:].astype(str) for k in ("sta1", "sta2")} | columns
        pairs = np.empty(len(columns["sta1"]), [(k, v.dtype) for k, v in columns.items()])
        for k, v in columns.items():
            pairs[k] = v
        ccf, fs = h["ccf"][:], float(h.attrs["fs"])
        ccf_rr = h["ccf_rr"][:] if "ccf_rr" in h else None
    half = ccf.shape[1] // 2
    return Correlations(np.arange(-half, half + 1) / fs, ccf, pairs, fs, ccf_rr)


def read_dispersion(source):
    """Read the accepted phase and group velocities of ``swant disp``.

    Parameters
    ----------
    source : str, path-like or dict
        A configuration (file, or from `load_config`), whose results must be up to date, or a file ``dispersion.csv``.

    Returns
    -------
    numpy.ndarray
        Structured array, a row per pair and frequency, with the columns of the file: sta1, sta2, lon1, lat1, lon2,
        lat2, dist_km, frequency_hz, period_s, c_kms and sigma_kms (phase velocity and its jackknife error), u_kms and
        u_sigma_kms (group velocity), snr.  NaN where only the other velocity was accepted, or without an error.

    Examples
    --------
    >>> table = read_dispersion("my.yaml")
    """
    from .inversion.run import read_table

    return read_table(_result(source, "3_disp", "dispersion.csv"))


def read_reference(source):
    """Read the reference curve of ``swant disp``.

    Parameters
    ----------
    source : str, path-like or dict
        A configuration (file, or from `load_config`), whose results must be up to date, or a file ``reference.csv``.

    Returns
    -------
    numpy.ndarray
        Structured array, a row per measurement frequency, increasing, with the columns of the file: frequency_hz,
        period_s, c_ref_kms and u_ref_kms (phase and group velocity), fj_pick_kms (maximum of the F-J spectrum).  NaN
        where undefined.  Where each pair has a reference of its own (a line array, a 3-D reference model), this is
        their median; those of the pairs are in ``measurements.h5``, c_ref and u_ref.

    Examples
    --------
    >>> ref = read_reference("my.yaml")
    """
    # the first line says what the reference is
    return np.genfromtxt(_result(source, "3_disp", "reference.csv"), delimiter=",", skip_header=1, names=True)


def read_model(source, joint=False, azimuthal=False):
    """Read a 3-D model of ``swant inv`` or ``swant joint`` as arrays.

    Parameters
    ----------
    source : str, path-like or dict
        A configuration (file, or from `load_config`), whose inversion must be up to date, or a model file:
        ``vs_model.csv`` or ``anisotropic_model.csv``.
    joint : bool
        With a configuration (that of the Rayleigh waves): the model of ``swant joint`` with Vsv and Vsh/Vsv, not that
        of ``swant inv``.  A warning says when one of the two waves was inverted again after ``swant joint``.

    azimuthal : bool
        Read the Vsv, strength, fast direction and interpretation flags of swant azimuthal.

    Returns
    -------
    Model
        Named tuple of ``lon`` [nlon], ``lat`` [nlat] and ``depth`` [ndepth] (km), all increasing, and ``values``, a
        dict of arrays [nlon, nlat, ndepth] by the names of the columns of the file:

        - swant inv: vs_kms (Vsh from Love waves), dvs_percent (change from the starting model), dws (sum of the
          derivatives of the data; 0: no data)
        - swant joint: vsv_kms, vsh_kms, vsh_vsv, vs_voigt_kms, anisotropy_percent, dws_rayleigh, dws_love;
          ratio_share, ratio_depth_centre_km, ratio_depth_thickness_km (the share of vsh_vsv that comes back and the
          depths it comes from; NaN in the half-space)

        The last depth is the fixed half-space.

    Examples
    --------
    >>> lon, lat, depth, values = read_model("my.yaml")
    """
    from . import config as C
    from .inversion import joint_run
    from .inversion.project import grid_model
    from .step import chain, data_dir, need, other_versions

    if joint and azimuthal:
        raise ValueError("select joint or azimuthal")
    if azimuthal:
        from .inversion.azimuthal_run import FOLDER
        from .redraw import check

        if not isinstance(source, dict) and str(source).endswith(".csv"):
            path = source
        else:
            cfg = _config(source)
            check(cfg, FOLDER)
            path = data_dir(cfg, FOLDER, "model.csv")
    elif joint:
        cfg = _config(source)
        need(cfg, "4_inv")
        path = data_dir(cfg, "5_joint", "anisotropic_model.csv")
        love = C.check_joint(cfg)
        folders = [*chain(cfg, "4_inv"), "5_joint"]
        notes = joint_run.outdated_note(cfg, love), other_versions(cfg, folders)
        for note in filter(None, notes):
            warnings.warn(note, stacklevel=2)
    else:
        path = _result(source, "4_inv", "vs_model.csv")
    table = np.genfromtxt(path, delimiter=",", names=True)
    columns = {k: table[k] for k in table.dtype.names}
    nodes = [columns.pop(k) for k in ("lon", "lat", "depth_km")]
    grids = {k: grid_model(np.c_[(*nodes, v)]) for k, v in columns.items()}
    return Model(*next(iter(grids.values()))[:3], {k: g[3] for k, g in grids.items()})


def read_maps(source, velocity="phase", azimuthal=False):
    """Read the velocity maps of ``swant maps`` as arrays.

    Parameters
    ----------
    source : str, path-like or dict
        A configuration (file, or from `load_config`), whose ``swant disp`` must be up to date, or a file ``maps.csv``.
        Run ``swant maps`` again after ``swant disp``: this order is not checked.
    velocity : {"phase", "group"}
        The kind of velocity.
    azimuthal : bool
        Read swant azimuthal period_maps.csv, with phase speed, strength, fast direction and interpretation flags.

    Returns
    -------
    Maps
        Named tuple of ``lon`` [nlon], ``lat`` [nlat] and ``period`` [nperiod] (s), all increasing, and ``values``, a
        dict of arrays [nlon, nlat, nperiod] by the names of the columns of the file: v_kms, dv_percent (change from
        the median velocity of the pairs at that period), resolution_km and centre_offset_km (NaN outside the array),
        dws (sum of the derivatives of the data; 0: no data), and sigma_kms when present (random error, excluding smoothing bias).

    Examples
    --------
    >>> lon, lat, period, values = read_maps("my.yaml", "group")
    """
    from .inversion.project import grid_model
    from .inversion.run import read_table
    from .step import chain, data_dir, need, other_versions

    if azimuthal:
        if velocity != "phase":
            raise ValueError("swant azimuthal takes phase velocities only")
        if isinstance(source, dict) or not str(source).endswith(".csv"):
            from .inversion.azimuthal_run import FOLDER
            from .redraw import check

            cfg = _config(source)
            check(cfg, FOLDER)
            source = data_dir(cfg, FOLDER, "period_maps.csv")
        table = read_table(source, ())
    elif isinstance(source, dict) or not str(source).endswith(".csv"):
        cfg = _config(source)
        need(cfg, "3_disp")
        source = data_dir(cfg, "5_maps", "maps.csv")
        if note := other_versions(cfg, [*chain(cfg, "3_disp"), "5_maps"]):
            warnings.warn(note, stacklevel=2)
    if not azimuthal:
        table = read_table(source, ("velocity",))
        table = table[table["velocity"] == velocity]
    if not len(table):
        raise ValueError("no %s velocity in %s" % (velocity, source))
    nodes = [table[k] for k in ("lon", "lat", "period_s")]
    grids = {k: grid_model(np.c_[(*nodes, table[k])]) for k in table.dtype.names[(3 if azimuthal else 4) :]}
    return Maps(*next(iter(grids.values()))[:3], {k: g[3] for k, g in grids.items()})


def measure_dispersion(ccf, fs, distance, freqs, c_ref, u_ref=None, config=None):
    """Measure the phase and group velocities of one station pair, as ``swant disp`` does.

    Parameters
    ----------
    ccf : array_like [2 L + 1]
        Two-sided cross-correlation C of the pair (not its derivative), zero lag in the middle, positive lags for waves
        from station 1 to station 2: a row of ``read_correlations(...).ccf``.
    fs : float
        Sampling rate (Hz).
    distance : float
        Distance between the stations (km).
    freqs : array_like [nf]
        Frequencies to measure (Hz), increasing.
    c_ref : array_like [nf]
        Reference phase velocity (km/s) at freqs, which fixes the number of cycles; NaN: not measured there.
    u_ref : array_like [nf], optional
        Reference group velocity (km/s), around which the arrival is looked for; by default that of c_ref.
    config : str, path-like or dict, optional
        Configuration with the settings of the measurement (section ``disp``) and the wave (``data.wave``); by default
        the default settings, for Rayleigh waves.

    Returns
    -------
    PairDispersion
        Named tuple of arrays over freqs: ``frequency`` (Hz), ``c`` and ``u``, the phase and group velocities (km/s),
        ``snr``, and ``reason`` and ``reason_u``, 0 where c and u are accepted, otherwise the reasons as a bit mask
        (``swant.dispersion.reason_names``).  c and u keep their rejected values; NaN: not measured.

    Notes
    -----
    What ``swant disp`` takes from the sub-stacks and from the other pairs is left out: the jackknife errors and
    disp.max_jackknife_rel, disp.tomographic_qc and disp.direction_correction.

    Examples
    --------
    >>> m = measure_dispersion(ccf[0], fs, pairs["dist_km"][0], ref["frequency_hz"], ref["c_ref_kms"])
    """
    from . import config as C
    from .disp_pairs import one_sided, side_of
    from .disp_run import settings
    from .dispersion import measure_pair
    from .reference import group_velocity as reference_group_velocity
    from .signal import branches

    cfg = C.defaults() if config is None else _config(config)
    p = settings(cfg) | dict(max_jackknife_rel=None)
    if p["branch"] == "stronger":  # its signal window
        C.require(cfg, "data.velocity_range_kms")
    ccf, freqs, c_ref = (np.asarray(x, float) for x in (ccf, freqs, c_ref))
    u_ref = reference_group_velocity(freqs, c_ref) if u_ref is None else np.asarray(u_ref, float)
    pos, neg = (x[0] for x in branches(ccf[None], fs, (ccf.size // 2) / fs))
    fast_slow = [float(v) for v in cfg["data"]["velocity_range_kms"] or []][::-1]
    signal = one_sided(pos, neg, side_of(pos, neg, distance, fs, fast_slow, freqs[0], p["branch"]))
    m = measure_pair(signal, np.empty((0, signal.size)), distance, fs, freqs, c_ref, u_ref, p)
    return PairDispersion(freqs, *(m[k] for k in PairDispersion._fields[1:]))


def fj_spectrum(ccf, fs, distance, freqs, velocities, method="mfj", ccf_rr=None):
    """Compute the frequency-Bessel (F-J) spectrum of the correlations of an array, as ``swant disp`` does.

    Parameters
    ----------
    ccf : array_like [npair, 2 L + 1]
        Two-sided cross-correlations of pairs with data, zero lag in the middle: vertical, or transverse with ccf_rr.
        Their two sides are averaged, so the sign of the lag does not matter.
    fs : float
        Sampling rate (Hz).
    distance : array_like [npair]
        Distances (km), of at least two different values.
    freqs, velocities : array_like [nf], [nv]
        Frequencies (Hz) and phase velocities (km/s) of the spectrum.
    method : {"mfj", "fj"}
        Modified F-J (Hankel function, default) or F-J (Bessel function), as disp.fj_method.
    ccf_rr : array_like [npair, 2 L + 1], optional
        Radial correlations of the pairs: the spectrum is then that of the Love waves (ccf: transverse).

    Returns
    -------
    numpy.ndarray [nf, nv]
        The spectrum, negative values set to 0: largest along the dispersion curves of the modes.  Not normalised.

    Examples
    --------
    >>> image = fj_spectrum(ccf, fs, pairs["dist_km"], ref["frequency_hz"], np.arange(0.5, 5, 0.01))
    """
    from . import fj

    if method not in ("mfj", "fj"):
        raise ValueError("method must be mfj or fj: %r" % (method,))
    freqs, velocities = np.asarray(freqs, float), np.asarray(velocities, float)

    def spectra(x):
        x = np.asarray(x)
        half = x.shape[1] // 2
        if method == "mfj":
            return fj.causal_spectra_at(x, fs, half / fs, freqs)
        return fj.spectrum_at(x, np.arange(-half, half + 1) / fs, freqs)

    X = spectra(ccf) if ccf_rr is None else np.stack([spectra(ccf), spectra(ccf_rr)], axis=-1)
    return fj.image(X, np.asarray(distance, float), freqs, velocities, kind="ZZ" if ccf_rr is None else "TT-RR")


def phase_velocity(depth, vs, periods, wave="rayleigh", vp_vs=None):
    """Compute the phase velocities of the fundamental Rayleigh or Love mode of a 1-D model.

    Parameters
    ----------
    depth : array_like [nz]
        Depths of the nodes (km), from 0, increasing; at most 50.
    vs : array_like [nz]
        S velocity at the nodes (km/s), Vsh for Love waves: linear between them, constant below the last.  A layer
        boundary is two nodes close together.
    periods : array_like [nt]
        Periods (s), in any order.
    wave : {"rayleigh", "love"}
        The wave.
    vp_vs : float, optional
        Vp/Vs; by default Vp from Vs by Brocher (2005).  The density is always Brocher's.

    Returns
    -------
    numpy.ndarray [nt]
        Phase velocities (km/s); NaN where there is no mode.

    Notes
    -----
    The forward calculation of the inversion: surfdisp96 of DSurfTomo in a spherical earth.

    Examples
    --------
    >>> c = phase_velocity([0, 0.5, 1, 2], [0.8, 1.2, 1.8, 2.5], [0.5, 1, 2])
    """
    return _mode_velocity(depth, vs, periods, wave, vp_vs, igr=0)


def group_velocity(depth, vs, periods, wave="rayleigh", vp_vs=None):
    """Compute the group velocities of the fundamental Rayleigh or Love mode of a 1-D model.

    Parameters and returned array as those of `phase_velocity`.

    Examples
    --------
    >>> u = group_velocity([0, 0.5, 1, 2], [0.8, 1.2, 1.8, 2.5], [0.5, 1, 2], wave="love")
    """
    return _mode_velocity(depth, vs, periods, wave, vp_vs, igr=1)


def _mode_velocity(depth, vs, periods, wave, vp_vs, igr):
    from .inversion import start_model

    if wave not in ("rayleigh", "love"):
        raise ValueError("wave must be rayleigh or love: %r" % (wave,))
    t = np.atleast_1d(np.asarray(periods, float))
    v = np.empty(t.size)
    for i in range(0, t.size, start_model.MAX_PERIODS):
        part = slice(i, i + start_model.MAX_PERIODS)
        v[part] = start_model.phase_velocity(depth, vs, t[part], igr=igr, vp_vs=vp_vs or 0.0, wave=wave)
    v[v <= 0] = np.nan
    return v
