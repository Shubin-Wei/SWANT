"""Figures of docs/manual on records, noise and correlations (pages 2, 3 and 5).

python docs/scripts/manual_waves.py
"""

import tempfile
from pathlib import Path

import numpy as np
import obspy
from manual_common import band, image, phase_velocity, save, title, uniform_noise
from scipy.signal import butter, sosfreqz

from swant import api, records, waveforms
from swant.plotting import colours

ANGLES = np.radians(np.arange(0, 360, 1))


def cleaning():
    """A minute of one record, with a gap across which the offset changes, before and after swant clean."""
    raw_fs, fs = 100, 20
    rng = np.random.default_rng(3)
    n = 600 * raw_fs
    f = np.fft.rfftfreq(n, 1 / raw_fs)
    shape = band(f, 0.15, 8) / np.maximum(f, 0.1) ** 0.5 + 0.12 * band(f, 12, 40)
    x = np.fft.irfft(np.fft.rfft(rng.normal(size=n)) * shape, n)
    start, gap = obspy.UTCDateTime(2020, 1, 1), (298, 306)  # s
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "raw").mkdir()
        x = np.round(1000 * x / x.std())
        x[: gap[0] * raw_fs] += 6000
        x[gap[1] * raw_fs :] += 1500
        for i, j in ((0, gap[0] * raw_fs), (gap[1] * raw_fs, n)):
            head = dict(network="XX", station="A", channel="HHZ", sampling_rate=raw_fs, starttime=start + i / raw_fs)
            obspy.Trace(x[i:j].astype(np.int32), head).write("%s/raw/%d.mseed" % (tmp, i), format="MSEED")
        rows, _ = records.build_index(tmp + "/raw", tmp + "/index.csv", log=lambda text: None)
        y, ok = waveforms.read_day(rows, start.timestamp, fs, None, None, set())
        raw = [(t.times() + (t.stats.starttime - start), t.data) for t in obspy.read(tmp + "/raw/*")]
    t = np.arange(y.size) / fs
    window = (270, 335)

    def make(canvas):
        fig = canvas.at(0, 4.6)
        fig.basemap(region=[*window, -3, 11], projection="X16c/3c", frame=["Wsrt", "xa10f5", "ya5f1+lCounts (1000)"])
        for at, x in raw:
            use = (at >= window[0]) & (at <= window[1])
            fig.plot(x=at[use], y=x[use] / 1000, pen="0.5p,black")
        fig.text(x=sum(gap) / 2, y=4, text="gap", font="9p", justify="CM")
        title(fig, "a", "record of the instrument, 100 samples per second")
        fig = canvas.at(0, 0)
        fig.basemap(
            region=[*window, -5, 5], projection="X16c/3c", frame=["WSrt", "xa10f5+lTime (s)", "ya5f1+lCounts (1000)"]
        )
        for low, high in runs(~ok):
            low, high = max(low / fs, window[0]), min(high / fs, window[1])
            if low < high:
                fig.plot(x=[low, high, high, low], y=[-5, -5, 5, 5], fill="gray90")
        for i, j in runs(ok):
            fig.plot(x=t[i:j], y=y[i:j] / 1000, pen="0.5p,%s" % colours.BLUE)
        fig.text(x=sum(gap) / 2, y=0, text="not valid", font="9p", justify="CM")
        title(fig, "b", "after swant clean, 20 samples per second")
        # the low-pass before the decimation, applied forwards and backwards
        nyquist = fs / 2
        at, h = sosfreqz(butter(8, 0.8 * nyquist, fs=raw_fs, output="sos"), 2000, fs=raw_fs)
        fig = canvas.at(18.2, 0)
        fig.basemap(
            region=[0, 20, 0, 1.05],
            projection="X6c/7.6c",
            frame=["WSrt", "xa5f1+lFrequency (Hz)", "ya0.5f0.1+lAmplitude passed"],
        )
        fig.plot(x=[nyquist, nyquist], y=[0, 1.05], pen="0.8p,gray50,-")
        fig.text(x=nyquist + 0.4, y=0.9, text="new Nyquist", font="8p,gray30", justify="LM")
        fig.plot(x=at, y=np.abs(h) ** 2, pen="1.4p,%s" % colours.BLUE)
        title(fig, "c", "low-pass before decimation")

    save("cleaning", make)


def runs(mask):
    edge = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]))
    return zip(edge[::2], edge[1::2])


def source_directions(distance=6.0):
    """The part of each source direction in the correlation of two stations, and the sum of all directions."""
    fs, window = 10.0, 60.0
    f = np.fft.rfftfreq(int(fs * window), 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    use = band(f, 0.5, 1.5)
    n = 4 * 2 * (f.size - 1)  # four times finer than the samples
    lag = (np.arange(n) - n // 2) / fs / 4
    angle = np.arange(0, 180.5, 0.5)
    k = 2 * np.pi * f / c
    parts = np.exp(-1j * k * distance * np.cos(np.radians(angle))[:, None]) * use
    traces = np.fft.fftshift(np.fft.irfft(parts, n), axes=1)
    total, even = traces.mean(axis=0), np.fft.fftshift(np.fft.irfft(uniform_noise(f, distance, c) * use, n))

    def make(canvas):
        fig = canvas.at(0, 3.6)
        cpt = canvas.cpt("amplitude", colours.CORRELATION, -0.8, 0.8)
        fig.basemap(
            region=[-12, 12, 0, 180],
            projection="X14c/-6.5c",
            frame=["Wsrt", "xa5f1", "ya45f15+lSource direction (\\260)"],
        )
        image(fig, lag, angle, traces / np.abs(traces).max(), cpt)
        fig.basemap(region=[-12, 12, 0, 180], projection="X14c/-6.5c", frame=["wsrt"])
        for y, x, text in ((10, 11.6, "in line, beyond A"), (90, 11.6, "broadside"), (170, 11.6, "in line, beyond B")):
            fig.text(x=x, y=y, text=text, justify="RM", font="9p", fill="white@30")
        title(fig, "a", "correlation of A and B for a source in one direction")
        fig = canvas.at(0, 0)
        fig.basemap(region=[-12, 12, -1.2, 1.2], projection="X14c/2.6c", frame=["wSrt", "xa5f1+lLag time (s)"])
        fig.plot(x=[-12, 12], y=[0, 0], pen="0.4p,gray70")
        fig.plot(x=lag, y=total / np.abs(total).max(), pen="1.1p,black")
        title(fig, "b", "sum of all directions")
        canvas.at(14.7, 3.6)
        canvas.colorbar(4.5, position="JBL+jBL+o0c/1c+w4.5c/0.3c+v", cmap=cpt, frame="xa0.4+lAmplitude")

    print("sum against J0: largest difference %.1g" % np.abs(total - even).max())
    save("source_directions", make)


def energies(centre=90.0):
    """Noise energy by the direction it comes from, mean 1: varying smoothly 4.5 times, and 80 % of it in 45 degrees."""
    away = np.abs((np.degrees(ANGLES) - centre + 180) % 360 - 180)
    smooth = 1 + 3.5 * np.cos(np.radians(away) / 2) ** 4
    beam = 0.8 * (away <= 22.5) / np.sum(away <= 22.5) + 0.2 / ANGLES.size
    return smooth / smooth.mean(), beam / beam.mean()


def measured_velocity(noise, azimuth, wavelengths, frequency=1.0):
    """Phase velocity (km/s) that swant measures at one frequency on a path of this azimuth and length."""
    fs, n = 20.0, 3001
    f = np.fft.rfftfreq(n, 1 / fs)
    c = phase_velocity(np.maximum(f, 0.1))
    distance = wavelengths * phase_velocity(frequency) / frequency
    delay = np.cos(ANGLES - np.radians(azimuth))
    use = (f > 0.2) & (f < 4)
    spectrum = np.zeros(f.size, complex)
    spectrum[use] = np.exp(1j * np.outer(2 * np.pi * f[use] * distance / c[use], delay)) @ noise / noise.sum()
    freqs = frequency * np.geomspace(0.6, 1.6, 21)  # the middle one is the frequency
    m = api.measure_dispersion(np.fft.fftshift(np.fft.irfft(spectrum, n)), fs, distance, freqs, phase_velocity(freqs))
    return m.c[10] if m.reason[10] == 0 else np.nan


def one_side(wavelengths=4):
    azimuths = np.arange(0, 181, 5)
    even = measured_velocity(np.ones(ANGLES.size), 0, wavelengths)
    error = [np.array([100 * (measured_velocity(e, a, wavelengths) / even - 1) for a in azimuths]) for e in energies()]
    looks = (
        ("a", colours.BLUE, "s0.17c", "smooth variation", 5.1),
        ("b", colours.RED, "c0.17c", "a 45\\260 sector", 0),
    )

    def make(canvas):
        for e, (letter, colour, _, name, y) in zip(energies(), looks):
            fig = canvas.at(0, y)
            top = 1.05 * e.max()
            fig.basemap(region=[0, 360, 0, top], projection="P3.4c+a+t0", frame=["xf30", "N"])
            fig.text(x=[0, 90, 180, 270], y=[1.13 * top] * 4, text=list("NESW"), font="9p", no_clip=True)
            fig.plot(x=np.degrees(ANGLES), y=e, fill=colour + "@55", pen="1p," + colour, close=True)
            fig.text(
                position="TC",
                justify="BC",
                offset="0c/0.65c",
                no_clip=True,
                text="(%s) %s" % (letter, name),
                font="9p,Helvetica-Bold",
            )
        fig = canvas.at(5.6, 0)
        fig.basemap(
            region=[0, 180, -15, 15],
            projection="X10c/8.5c",
            frame=["WSrt", "xa45f15+lAzimuth of the path (\\260)", "ya5f1+lError of the phase velocity (%)"],
        )
        fig.plot(x=[0, 180], y=[0, 0], pen="0.5p,gray60")
        for err, (letter, colour, mark, name, _) in zip(error, looks):
            print(
                "%s: %.2f to %.2f %%, not measured on %d of %d"
                % (name, np.nanmin(err), np.nanmax(err), np.isnan(err).sum(), err.size)
            )
            fig.plot(x=azimuths, y=err, style=mark, fill=colour, no_clip=True, label="energy of (%s)" % letter)
        fig.legend(position="JTL+jTL+o0.2c", box=False)
        title(fig, "c", "paths of %d wavelengths" % wavelengths)

    save("noise_direction", make)


if __name__ == "__main__":
    cleaning()
    source_directions()
    one_side()
