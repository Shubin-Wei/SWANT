# Examples

[中文](README.zh.md) | English

Each folder is one example with one command, `run.sh`; its page on the website explains the commands and the results. Begin with `quick`.

| Folder | What it shows | Time, 8 cores |
|---|---|---|
| [`quick`](https://shubin-wei.github.io/SWANT/en/installation.html) | the four main steps, from records to a 3-D Vs model | 2 min |
| [`methods/resolution`](https://shubin-wei.github.io/SWANT/en/gallery/averaging_kernels.html) | averaging kernels: what a value of the model stands for | 20 s |
| [`methods/smoothing`](https://shubin-wei.github.io/SWANT/en/gallery/smoothing_weight.html) | smoothing weight, starting models and checkerboard | 9 min |
| [`methods/noise_direction`](https://shubin-wei.github.io/SWANT/en/gallery/noise_direction.html) | noise from one side, and its correction | 1.5 min |
| [`methods/noise_sources`](https://shubin-wei.github.io/SWANT/en/gallery/noise_sources.html) | a noise source inside the array | 3 min |
| [`methods/reference`](https://shubin-wei.github.io/SWANT/en/gallery/reference_curve.html) | the reference curve: right, wrong, from a model | 40 s |
| [`methods/existing_correlations`](https://shubin-wei.github.io/SWANT/en/gallery/existing_correlations.html) | correlations computed elsewhere, as SAC files | 1 min |
| [`methods/maps`](https://shubin-wei.github.io/SWANT/en/gallery/velocity_maps.html) | maps of phase velocity | 40 s |
| [`methods/group_velocity`](https://shubin-wei.github.io/SWANT/en/gallery/group_velocity.html) | group velocities in the inversion | 1.5 min |
| [`methods/waves`](https://shubin-wei.github.io/SWANT/en/gallery/wave_travel_times.html) | bodies about as small as the wavelength: rays and waves | 5.5 min |
| [`methods/love`](https://shubin-wei.github.io/SWANT/en/gallery/love.html) | Love waves and Vsh | 2 min |
| [`methods/joint`](https://shubin-wei.github.io/SWANT/en/gallery/radial_anisotropy.html) | both waves together: Vsv and Vsh/Vsv | 9 min |
| [`methods/python`](https://shubin-wei.github.io/SWANT/en/gallery/python.html) | your own figures from the results | 4 s |
| [`workflows/regional`](https://shubin-wei.github.io/SWANT/en/validation/published.html) | open records of a regional network, against published velocities | 3.5 min + download |
| [`workflows/areal`](https://shubin-wei.github.io/SWANT/en/gallery/dense_array.html) | a full areal array: 100 stations, 48 h of records | 35 min (14 cores) |
| [`workflows/line`](https://shubin-wei.github.io/SWANT/en/gallery/line.html) | a full line: 81 stations over 16 km | 30 min (14 cores) |

```bash
bash examples/quick/run.sh /path/to/quick 8      # a new folder for the data and results; number of cores
```

Most of the others continue from the results of `quick`; each `run.sh` says at its top what it takes. All but `regional` use synthetic data with a known answer. `scripts/` holds what they share.
