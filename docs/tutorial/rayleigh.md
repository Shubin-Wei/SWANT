# Rayleigh waves: 3-D Vs

[中文](rayleigh.zh.md) | English

Rayleigh waves on vertical records give the shear velocity Vs below the array. This tutorial goes from one day of records to a 3-D model and compares it with the true one.

## When to use it

- The stations have vertical channels. Horizontal ones are not needed.
- You want Vs. Where radial anisotropy is expected, the result is close to Vsv; add Love waves and use the [joint inversion](joint.md) to separate the two.

The array sets the depths you can reach: pairs of stations have to be at least two wavelengths apart, and a wavelength senses the ground down to about a third to a half of its length ([Designing an array](../basics/7_array_design.md)).

## What you need

| Data of the example | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: one day of vertical records at 10 Hz, 36 stations over 11 × 11 km | 2 min | 0.6 GB | 0.3 GB |

With your own data: continuous vertical records of all stations at the same time, and a table of the stations.

## How it works

Where noise comes from all sides, the correlation of the records of two stations a distance r apart has the spectrum (Aki 1957)

```math
C(r,\omega) \propto J_0\left(\frac{\omega r}{c}\right)
```

with c the phase velocity of the Rayleigh wave between them. SWANT reads c from the phase of this wave, for every pair and frequency (Lin et al. 2008). A reference curve from the whole array, picked on the frequency–Bessel (F-J) spectrum, tells how many whole cycles have passed.

The travel times t = r/c of all pairs and periods are then inverted together for Vs on a 3-D grid, without maps in between (Fang et al. 2015):

```math
\min\ \left\|W\,\frac{t_{\mathrm{obs}}-t(m)}{t_{\mathrm{obs}}}\right\|^2 + w^2\left\|D\,u\right\|^2 + d^2\left\|u\right\|^2,\qquad u=\frac{m-m_0}{m_0}
```

The first term fits the data, the second keeps the change u from the starting model m₀ smooth, the third keeps it small. The full form is in [Methods 6](../methods/6_inversion.md#direct-3-d-inversion).

## Steps

The commands below are those of `bash examples/quick/run.sh`, one at a time. Begin in the folder of the repository, here called `SWANT`.

### 1. Make the data

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_rayleigh --cores 8
cd ../swant_rayleigh
```

The folder now holds the records (`raw/`) and the station table (`stations.txt`). The ground has a basin, a fault zone and a buried pluton ([the true model](../quickstart.md#the-true-model)).

### 2. Write the configuration

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null
```

`swant init` derives the sampling rate, the band and the window lengths from the records, the array and the range of phase velocities (`--velocity`, in km/s). `set_config.py` replaces values in the file, as you can by hand; here it switches off the terrain on the maps, because the place is invented. What to check in the file: [Prepare the input](0_prepare.md).

### 3. From records to correlations

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
```

`swant clean` puts the records on one time grid and lowers the sampling rate. `swant cc` whitens them, so that no frequency dominates, correlates every pair and stacks. In `output/2_cc/figures/ccf_sections.png` the surface waves have to form a V. Details: [Clean the records](1_clean.md), [Correlate and stack](2_correlate.md).

### 4. Measure the velocities

```bash
swant disp -c my.yaml
```

Look at `output/3_disp/figures/fj_reference.png` before going on. The black line has to follow the fundamental mode, usually the lowest continuous ridge: a reference on another ridge puts all measurements on the wrong wave. How to correct it, and how to read the other figures: [Measure dispersion](3_dispersion.md).

![Phase velocities of all pairs](../figures/tutorial/phase_curves.png)

*Phase velocities of all pairs, their median, and the number of pairs at each frequency.*

### 5. Invert for Vs

```bash
swant inv -c my.yaml
```

The starting model, the depths and the grid come from the measured velocities: a 1-D model that fits the average curve, depth nodes down to about half the longest wavelength, and nodes a third of the median wavelength apart. The log ends with `end of the iterations: converged`.

To leave out frequencies with few or scattered measurements, set `inv.band_hz`, for example `[0.5, 2.0]`, before this step.

### 6. Test the resolution

```bash
swant checker    -c my.yaml --size 3
swant resolution -c my.yaml
```

The [checkerboard](../howto/checkerboard.md) shows which sizes of structure come back at which depths, and the [averaging kernels](../howto/averaging_kernels.md) over which volume each value of the model is an average.

## Read the result

Look at the figures in `output/4_inv/figures/` in this order.

**Starting model.** The curve of the starting model (red) passes through the measured averages (dots). If it does not, the 3-D inversion begins from a wrong level.

![Average dispersion and starting model](../figures/tutorial/start_model.png)

**Residuals.** After the inversion they are narrow and centred at zero. `data/residuals.csv` lists them for each period.

![Travel-time residuals](../figures/tutorial/residuals.png)

**Maps.** `slices.png` shows Vs at each depth. Each map has its own colour scale, so read the numbers before you compare two depths.

![Vs at eight depths](../figures/tutorial/slices.png)

**Sections.** `section_A.png` and `section_B.png` follow the dashed lines of the maps.

![Vertical section of Vs](../figures/tutorial/section.png)

**Paths.** `paths.png` shows the paths at some periods. The model rests on data where paths cross; elsewhere it comes from the smoothing. The values are in `data/vs_model.csv`.

Smoothing spreads anomalies, so they usually come out weaker than they are. Interpret structures larger than the resolution at their depth that stay when you change `inv.weight`.

## If it does not look right

| What you see | What to change |
|---|---|
| few measurements, or bundles of parallel curves | the reference: `disp.fj_points`, `disp.fj_band_hz` ([Measure dispersion](3_dispersion.md#check-the-reference-curve)) |
| one period fits much worse than its neighbours | check its measurements, or leave it out with `inv.band_hz` |
| the starting model misses the average curve | give a model of your site with `inv.start_model_file` |
| `NOT CONVERGED`, all iterations used | raise `inv.iterations` |
| speckles about as small as the station spacing | a larger `inv.weight` ([Smoothing weight](../howto/smoothing_weight.md)) |
| an almost uniform model that fits poorly | a smaller `inv.weight` |
| values pile up at the limits of Vs | widen `inv.vs_min_kms`, `inv.vs_max_kms`; look for wrong cycle counts first |

## Compared with the true model

```bash
python ../SWANT/examples/quick/plot.py my.yaml rayleigh.png
```

![Rayleigh-wave example: true and recovered Vs](../../examples/quick/figures/quick_maps.png)

*(a–c) True Vs perturbation. (d–f) Recovered; dashed: the true outlines.*

![Recovery against depth for four arrays and waves](../comparison/figures/recovery.png)

*Correlation with the true change (a) and share of its amplitude (b) against depth. Black: this example, SWANT 4.1.0, nodes with data; the others: Love waves and larger arrays.*

The basin, the fault zone and the pluton are in their places. The correlation is 0.71–0.83 down to 1 km and 0.65 at 1.5 km. Between half and three quarters of the strength comes back, and edges are blurred. Larger arrays, lines and measured data: [Results compared](../comparison.md).

## With your own data

1. Write the configuration with your files. Add `--response FILE` when the instruments differ, and leave out `--velocity` if you do not know the range:

   ```bash
   swant init -o my.yaml --raw /path/to/records --stations stations.txt \
       --out output
   ```

2. Run steps 3 to 6 and look at the figures of each step before the next.
3. For stations on a line add `--array line` ([Lines](line.md)). For stations tens of kilometres apart see [Regional networks](regional.md). With correlations instead of records begin at [Existing correlations](existing_correlations.md).

## See also

- Methods: [reference curve](../methods/4_reference.md), [measurement](../methods/5_dispersion.md), [inversion](../methods/6_inversion.md)
- Settings: [Parameters](../parameters.md#inv-step-4)
- [Assumptions and limitations](../limits.md)
