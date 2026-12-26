# Travel times of waves: bodies as small as the wavelength

[中文](wave_travel_times.zh.md) | English

By default travel times are computed along rays. A real wave passes around a small body and heals behind it, so its delay is smaller than a ray predicts, and the body comes out too weak. With `inv.travel_times: waves` the phase travel times are computed from the wave equation.

## When to use it

When structures up to about two wavelengths wide matter. For larger ones rays give nearly the same result much faster.

The table gives the true delay as a share of the delay along the ray, for a round body 5 % slower than its surroundings halfway between two stations:

| Diameter of the body | Path of 4 wavelengths | 6 wavelengths | 10 wavelengths |
|---|---|---|---|
| 0.5 wavelength | 30 % | 25 % | 19 % |
| 1 wavelength | 63 % | 51 % | 39 % |
| 2 wavelengths | 116 % | 100 % | 78 % |

It applies to phase velocities of Rayleigh and Love waves. It cannot be combined with `data.topography`, and group travel times always follow rays.

## What you need

| Data of the example | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: correlations of 36 stations as SAC files, 2 % noise | 5.5 min | 2.8 GB | 0.06 GB |

With your own data: a finished `swant disp`, and preferably an inversion with rays to compare with.

## How it works

On the map c of the phase velocity of one period a surface wave obeys (Wielandt 1993; Tape et al. 2007)

```math
\nabla^2 G + \frac{\omega^2}{c^2}\,G = -\delta(\mathbf{x}-\mathbf{x}_A)
```

G at station B is what the correlation of A and B converges to. SWANT solves this equation for every station and period, reads the travel time from the phase as in the measurement, and takes its exact derivative with respect to the map. Bending, diffraction and scattering are therefore part of the inversion. Depth sensitivities, smoothing and misfit stay the same ([Methods 6](../methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)).

## Steps

`bash examples/methods/waves/run.sh ../swant_waves 8` runs the same chain in one go. Begin in the folder of the repository, here called `SWANT`.

### 1. Make the data

```bash
conda activate swant
python examples/methods/waves/make_correlations.py ../swant_waves --cores 8
cd ../swant_waves
```

The ground has flat layers and two round bodies, 1.5 and 3 km wide, with Vs 15 % lower from the surface to 0.8 km. The travel times in the correlations come from the wave equation.

### 2. Measure

```bash
swant init -o rays.yaml --correlations ZZ --stations stations.txt --out rays \
    --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py rays.yaml plots.relief=null \
    correlations.convention=C disp.fmax_hz=2.5 inv.grid_km=0.4
swant cc   -c rays.yaml
swant disp -c rays.yaml
```

`inv.grid_km: 0.4` puts four nodes across the small body. `correlations.convention: C` states the [phase convention of the files](existing_correlations.md). To begin with records, use the first steps of [Rayleigh waves](rayleigh.md) instead.

Check the cycle counts now ([Measure dispersion](3_dispersion.md#check-the-reference-curve)). With waves a residual cannot exceed half a cycle, so a wrong count will not show in the residuals.

### 3. Invert with rays

```bash
swant inv -c rays.yaml
```

### 4. Invert with waves

```bash
mkdir -p waves
cp -r rays/{2_cc,3_disp} waves/
cp rays.yaml waves.yaml
python ../SWANT/examples/scripts/set_config.py waves.yaml output_dir=waves \
    inv.travel_times=waves
swant inv -c waves.yaml
```

The measurements are the same; only `inv.travel_times` differs. The iterations begin with rays and go on from their model with waves.

### 5. Test the resolution

```bash
swant checker -c waves.yaml --size 2 --waves
```

`--waves` also computes the data of the checkerboard with waves, as real data are. `swant maps`, `swant lcurve`, `swant resolution` and `swant joint` follow `inv.travel_times` too.

## Read the result

- **`waves/4_inv/log.txt`**: the line `end of the iterations` says whether they converged.
- **`slices.png`** of the two runs: large structures agree, small ones are stronger with waves. If a large structure differs, look at the cycle counts.
- Bodies below about 0.3 wavelengths can be detected, but a small strong one cannot be told from a wider weak one.

## If it does not look right

| What you see | What to change |
|---|---|
| small bodies still weak | a smaller `inv.weight`; with waves it brings out more of small bodies, with rays hardly |
| a large structure differs between the two runs | the cycle counts in `3_disp` |
| too slow, or too much memory | a coarser `inv.grid_km`, or fewer periods with `inv.band_hz` |

An array of 100 stations with 22 000 travel times on 81 × 81 nodes took about three times as long as with rays, and up to 17 GB.

## Compared with the true model

```bash
python ../SWANT/examples/methods/waves/plot.py rays.yaml waves.yaml times.csv waves.png
```

![True model, models with rays and with waves](../../examples/methods/waves/figures/waves_maps.png)

*True Vs perturbation at 0.4 km (a), and the models with rays (b) and with waves (c); circles: the true bodies.*

![Delays, and the velocity change in the bodies](../../examples/methods/waves/figures/waves.png)

*(a) Delay of the wave behind a body as a share of the delay along the ray. (b, c) Mean velocity change in each body against depth.*

| Mean change of Vs (%) at depth (km) | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 |
|---|---|---|---|---|---|
| Truth | −15 | −15 | −15 | bottom | 0 |
| 1.5 km body, rays | −15.0 | −10.9 | −6.0 | −2.5 | −0.2 |
| 1.5 km body, waves | −17.0 | −14.9 | −10.6 | −6.7 | −4.5 |
| 3 km body, rays | −16.0 | −15.2 | −12.0 | −7.2 | −3.6 |
| 3 km body, waves | −15.9 | −15.7 | −12.6 | −8.2 | −5.2 |

*SWANT 4.0.0.*

In the small body the waves recover the true change at 0.4 km and more of it at 0.6 km than the rays. In the 3 km body the two hardly differ. Neither shows the sharp bottom at 0.8 km: both smear it downwards, the waves more in the small body. The iterations took 50 s with waves and 25 s with rays.

## With your own data

Finish the inversion with rays first. Then copy the measurements and the configuration as in step 4 and set

```yaml
output_dir: output_waves
inv:
  travel_times: waves
```

`output_dir` and `inv` are already in the file: change these two values and leave the rest.

## See also

- Methods: [travel times of waves](../methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)
- [Smoothing weight](../howto/smoothing_weight.md), [Checkerboard](../howto/checkerboard.md)
- Settings: [Parameters](../parameters.md#inv-step-4)
