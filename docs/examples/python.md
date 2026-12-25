# Draw your own figures in Python

[中文](python.zh.md) | English

SWANT's figures are for checking. For a paper you will want your own. This example draws four kinds of figure from the results with `swant.api`, NumPy, SciPy and Matplotlib only, in one script that is made to be copied.

| Data | Time, 1 core | Memory | Disk |
|---|---|---|---|
| the results of the [quick example](quick.md), or of any areal array | 4 s | 0.2 GB | 1 MB |

## Run it

After the quick example, or on the configuration of your own areal array:

```bash
bash examples/methods/python/run.sh /path/to/quick /path/to/figures
python examples/methods/python/my_figure.py my.yaml my_figure.png --depth 0.4 --from -4.5 -2 --to 4.5 1.5
```

The core of it is short. This much draws the model at 1 km:

```python
import matplotlib.pyplot as plt
import numpy as np
from swant import api

cfg = api.load_config("/path/to/quick/config.yaml")
lon, lat, depth, model = api.read_model(cfg)       # model["vs_kms"][longitude, latitude, depth]
k = np.argmin(abs(depth - 1.0))
plt.pcolormesh(lon, lat, model["vs_kms"][:, :, k].T, cmap="viridis_r", shading="gouraud")
plt.colorbar(label="Vs (km/s) at %g km" % depth[k])
plt.savefig("vs_1km.png")

curves = api.read_dispersion(cfg)                  # a table: sta1, sta2, frequency_hz, c_kms, u_kms, ...
print(len(curves), "velocities, columns:", curves.dtype.names)
```

## What you should see

![Correlations, phase velocities, a map slice and a vertical section, drawn from Python](../../examples/methods/python/figures/my_figure.png)

*(a) Correlations averaged in bins of distance, with the arrival times of two velocities. (b) Phase velocities of all pairs, their median, and the reference. (c) Vs at 0.4 km; triangles: stations. (d) Vs along the black line.*

The four numbered blocks of `my_figure.py` are independent: keep the one you need. Change the band of the correlations (`BAND`), the lines of constant velocity (`SPEEDS`), the depth and the ends of the section to suit your array.

## What not to trust

- Places without rays. The script leaves nodes with `dws` 0 out of the range of the colours, but draws the whole model; the area with stations is what counts.
- Fine steps in a smooth picture. The colours between the nodes are interpolated and hold no information of their own.

**See also**: [Python functions](../api.md) · [Output files](../files.md#output-files)
