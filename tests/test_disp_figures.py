"""The images of the pair figures of swant disp (swant.plotting.disp_figures)."""

import numpy as np

from swant.plotting import disp_figures as F
from swant.plotting.style import plt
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


def test_an_image_fills_the_axes_with_its_first_samples_on_the_edges():
    fig, ax = plt.subplots(figsize=(3, 2), dpi=100)
    v = np.linspace(1, 3, 11)
    F._image(ax, np.tile(v[:, None], (1, 21)), (1, 3), "gray")  # the value is the velocity
    ax.set_xscale("log")
    ax.set_xlim(0.5, 5)
    ax.set_ylim(1, 3)
    fig.canvas.draw()
    shown = np.asarray(fig.canvas.buffer_rgba())[::-1, :, 0]
    for f, c in ((0.8, 1.2), (2.0, 2.0), (4.0, 2.7)):
        i, j = ax.transData.transform((f, c)).astype(int)
        assert abs(shown[j, i] / 255 - (c - 1) / 2) < 0.03
    plt.close(fig)
