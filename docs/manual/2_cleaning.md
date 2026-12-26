# 2. Cleaning the records

[中文](2_cleaning.zh.md) | English

`swant clean` brings the records of all stations into one form: the same time grid, no offset, one sampling rate. It writes one file per day. Nothing is removed for its amplitude at this stage.

![A record before and after cleaning, and the filter used](../figures/manual/cleaning.svg)

*(a) A record with a gap; the offset of the recorder changes across it. (b) The same minute after `swant clean`, reduced from 100 to 20 samples per second. Grey: samples marked as not valid. (c) The low-pass filter applied before the reduction. Synthetic record.*

## One time grid

A correlation compares two stations at the same instant. Every UTC day of every station is therefore placed on one grid of exact sample times. A record that is off this grid by more than 5 % of a sample is moved onto it by Lanczos interpolation.

A record belongs to a station when its network and station codes match the station table. Records that match no station are listed in the log.

## Offsets and gaps

The mean level of a recorder means nothing for waves, and it can jump when recording restarts, as in (a). The median of each gap-free piece is subtracted. The median is used and not the mean, because a few large values hardly move it.

Gaps stay gaps. They are neither interpolated nor filled with zeros, because both would create a signal that was never recorded.

## Fewer samples

Records are often sampled far more finely than the analysis needs. The step reduces them to `clean.fs_hz` samples per second.

A sampling rate fₛ can hold frequencies up to fₛ/2, the *Nyquist frequency*. Higher frequencies do not disappear when samples are dropped. They return at wrong, lower frequencies (*aliasing*), so they have to be removed first. SWANT uses a Butterworth filter of order 8, run forwards and backwards so that it does not shift the waves in time. It passes the share

```math
A(f) = \frac{1}{1+(f/f_c)^{16}}, \qquad f_c = 0.8\,\frac{f_s}{2}
```

of the amplitude at the frequency f: half at f<sub>c</sub>, about 3 % at the new Nyquist frequency, as in (c). The highest frequency of the correlation has to stay at or below f<sub>c</sub>, which is 0.4 fₛ. In other words, sample at least 2.5 times as fast as the highest frequency you need.

Near a gap the filter would use samples that do not exist. The samples within 1 s, or within 50 new samples if that is longer, on each side of a gap are therefore marked as not valid. This is the grey zone in (b), which is wider than the gap itself.

## Instrument response

An instrument delays and scales each frequency in its own way. If all instruments are of the same type, the delays cancel in the correlation, and no correction is needed. If the types differ, give the response files in `data.response`: the records are then converted to ground velocity.

The division by the response would blow up noise at frequencies where the instrument is nearly deaf. A filter that is flat inside the correlation band and falls to zero outside prevents this ([Bensen et al. 2007](https://doi.org/10.1111/j.1365-246X.2007.03374.x), section 2.1).

A vertical sensor that points downwards is multiplied by −1. Its orientation is read from the response file or from the SAC header.

For Love waves the two horizontal channels are turned to north and east; see [page 5](5_dispersion.md#love-waves).

## In the figures of the program

- **Station map.** All stations are present and in the right place. A station far away from the others usually has a wrong coordinate.
- **Spectrum before and after.** The two curves agree within the band of the correlation and separate only above the filter.
- **Table `availability.csv`.** The hours of valid data agree with the deployment.

How to run the step: [tutorial, cleaning](../tutorial/clean.md). Settings: [Parameters](../parameters.md).

## Literature

- Processing of noise records: [Bensen et al. (2007)](https://doi.org/10.1111/j.1365-246X.2007.03374.x)
- The same order, reduction before response removal, in NoisePy: [Jiang & Denolle (2020)](https://doi.org/10.1785/0220190364)
