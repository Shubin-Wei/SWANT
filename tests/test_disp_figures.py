"""The images of the pair figures of swant disp (swant.plotting.disp_figures)."""

import os
import socket
import subprocess
import sys

import numpy as np
import pytest

from swant.plotting import disp_figures as F
from swant.plotting import gmt
from swant.plotting.axes import Panel
from swant.signal import analytic_bank


def test_the_filtered_signal_at_times_between_the_samples():
    fs, freqs = 20.0, np.geomspace(0.5, 2.5, 30)  # 8 samples per period at the highest
    x = np.random.default_rng(1).standard_normal((1, 1200))
    fine = 32  # the exact values between the samples: the band-limited signal, resampled
    exact = analytic_bank(
        np.fft.irfft(np.fft.rfft(x, 4096), 4096 * fine)[:, : 1200 * fine] * fine, fs * fine, freqs, 20
    )
    k = np.arange(37 * fine, 1000 * fine, 777)
    got, largest = F.at_times(x, fs, freqs, 20, np.tile(k / (fs * fine), (30, 1)))
    assert np.abs(got - exact[0][:, k]).max() < 0.02 * largest.max()
    np.testing.assert_allclose(largest[:, 0], np.abs(exact[0]).max(axis=1), rtol=0.02)


def test_an_image_lies_at_its_values_on_a_logarithmic_axis(tmp_path):
    from PIL import Image

    if not gmt.available():
        pytest.skip("PyGMT or GMT missing")
    f, v = np.geomspace(0.5, 5, 21), np.linspace(1, 3, 11)
    ax = Panel((0.5, 5), (1, 3), 6, 4, log="x")

    def make(canvas, relief):
        grey = canvas.cpt("grey", ["#000000", "#ffffff"], 1, 3)
        ax.image(canvas.fig, f, v, np.tile(v, (21, 1)) + (f[:, None] > 2), grey)  # the velocity, 1 more above 2 Hz

    out = gmt.draw({"plots": {"dpi": 100, "relief": None}}, make, str(tmp_path / "image"))
    shown = np.asarray(Image.open(out).convert("L"), float)[4:-4, 4:-4]  # without the margin of 0.1 cm
    for x, c, want in ((0.8, 1.2, 1.2), (1.5, 2.5, 2.5), (4.0, 1.6, 2.6)):
        i = int(np.log10(x / 0.5) * (shown.shape[1] - 1))
        j = int((3 - c) / 2 * (shown.shape[0] - 1))
        assert abs(shown[j, i] / 255 * 2 + 1 - want) < 0.06


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_a_lone_hour_fills_its_cell(tmp_path):
    from PIL import Image

    v = np.full((10, 4), np.nan)
    v[3] = 1.0
    ax = Panel((0, 10), (0.1, 10), 5, 3, log="y")
    make = lambda cv, relief: ax.cells(cv.fig, np.arange(10) + 0.5, np.geomspace(0.1, 10, 4), v,
                                       cv.cpt("dark", ["#000040", "#ffff80"], 1, 3))  # fmt: skip
    out = gmt.draw({"plots": {"dpi": 200, "relief": None}}, make, str(tmp_path / "cells"))
    dark = np.asarray(Image.open(out).convert("L"), float) < 128
    assert abs(dark.any(axis=0).sum() - 0.5 / 2.54 * 200) <= 3 and abs(dark.any(axis=1).sum() - 3 / 2.54 * 200) <= 3


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_a_figure_without_relief_does_not_ask_the_data_server_of_gmt(tmp_path):
    script = """
import sys
from swant.plotting import gmt

def make(canvas, relief):
    fig = canvas.at(1, 1)
    fig.basemap(region=[0, 1, 0, 1], projection="X4c", frame="af")
    fig.text(x=0.5, y=0.5, text="name", fill="white@15")

gmt.draw({"plots": {"dpi": 50, "relief": None}}, make, sys.argv[1])
"""
    (tmp_path / "gmt").mkdir()  # no catalogue of an earlier day
    with socket.create_server(("127.0.0.1", 0)) as server:  # accepts, and never answers
        server.settimeout(0.2)
        url = "http://127.0.0.1:%d" % server.getsockname()[1]
        env = dict(os.environ, GMT_DATA_SERVER=url, GMT_USERDIR=str(tmp_path / "gmt"), no_proxy="127.0.0.1")
        subprocess.run([sys.executable, "-c", script, str(tmp_path / "map")], env=env, check=True)
        with pytest.raises(TimeoutError):
            server.accept()
    assert (tmp_path / "map.png").exists()


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
@pytest.mark.parametrize("astray", [False, True])
def test_the_phase_curves_show_the_reference_within_the_velocities_of_the_data(tmp_path, monkeypatch, astray):
    limits, band_axis = [], F.band_axis
    monkeypatch.setattr(F, "band_axis", lambda f, w, y, h: limits.append(y) or band_axis(f, w, y, h))
    freqs = np.array([0.1, 0.2, 0.3, 0.4])
    v = np.tile([np.nan, 3.0, 2.9, np.nan], (5, 1))
    ref = np.array([3.6, 3.1, 2.8, -9.0 if astray else 2.4])
    cfg = {"data": {"wave": "rayleigh", "velocity_range_kms": [0.8, 4.0]}, "plots": {"dpi": 50, "relief": None}}
    F.curves(cfg, freqs, [(v, np.isfinite(v), ref)] * 2, str(tmp_path / "curves"))
    (lo, hi), (slow, fast) = limits  # group velocities, whose reference is not drawn, and phase velocities
    assert 2.8 < lo < 2.9 and 3.0 < hi < 3.1
    assert fast > 3.6 and (2.5 < slow < 2.8 if astray else 2.0 < slow < 2.4)


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_failed_remote_relief_is_tried_once(tmp_path, monkeypatch):
    attempted, messages = [], []

    def fail(canvas, src, region):
        attempted.append(src)
        raise ValueError("grid unavailable")

    monkeypatch.setattr(gmt, "_failed_relief", set(), raising=False)
    monkeypatch.setattr(gmt, "relief", fail)
    region = (0, 1, 0, 1)

    def make(canvas, ground):
        assert ground is None
        canvas.fig.basemap(region=region, projection="X2c", frame="af")

    for k, src in enumerate(("@unavailable", "@unavailable", "missing.nc", "missing.nc", "@another")):
        gmt.draw({"plots": {"relief": src, "dpi": 50}}, make, str(tmp_path / str(k)), messages.append, region)
    assert attempted == ["@unavailable", "missing.nc", "missing.nc", "@another"]
    assert len(messages) == 4


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_a_mistake_in_a_figure_is_not_taken_for_missing_relief(tmp_path, monkeypatch):
    monkeypatch.setattr(gmt, "relief", lambda *a: {})

    def make(canvas, ground):
        raise ValueError("no finite values")

    messages = []
    with pytest.raises(ValueError, match="no finite values"):
        gmt.draw({"plots": {"relief": "@here", "dpi": 50}}, make, str(tmp_path / "x"), messages.append, (0, 1, 0, 1))
    assert not messages


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_the_colour_of_no_value_is_in_no_table(tmp_path):
    path = gmt.Canvas(str(tmp_path)).cpt("grey", ["#000000", "#ffffff"], 0, 1)
    nan = [ln.split()[1] for ln in open(path) if ln.startswith("N")]
    assert nan == ["255/0/254"]  # drawn transparent, as every node of that colour


@pytest.mark.skipif(not gmt.available(), reason="needs PyGMT")
def test_imported_curves_use_the_same_axis_for_each_pair(tmp_path, monkeypatch):
    from types import SimpleNamespace

    (tmp_path / "dispersion.csv").write_text(
        "sta1,sta2,frequency_hz,c_kms,u_kms\nA,B,0.4,3.1,\nA,B,0.5,3,\nA,C,2,2.5,\nA,C,3,2.4,\n"
    )
    segments, seen = F.segments, []

    def capture(canvas, name, lines):
        seen.extend(lines)
        return segments(canvas, name, lines)

    monkeypatch.setattr(F, "segments", capture)
    cfg = {"dispersion": {"merge": False}, "data": {"wave": "rayleigh"}, "plots": {"dpi": 50, "relief": None}}
    step = SimpleNamespace(path=lambda name: str(tmp_path / name), fig=lambda name: str(tmp_path / name), say=print)
    F.imported_curves(cfg, step)
    np.testing.assert_array_equal(seen[0][0], [0.4, 0.5])
    np.testing.assert_array_equal(seen[1][0], [2, 3])
