# Both waves together: radial anisotropy

[中文](joint.zh.md) | English

Rayleigh waves sense mostly Vsv, Love waves Vsh. `swant joint` inverts the travel times of both together for Vsv and the ratio γ = Vsh/Vsv at every node. A ratio different from 1 is radial anisotropy.

## When to use it

- You want Vsv, Vsh or radial anisotropy.
- Both waves can be measured on the same array, and the azimuths of the horizontal channels [have been checked](../howto/azimuths.md).

Dividing the models of two separate inversions does not give γ: the two waves sense different depths, so their ratio differs from 1 even where the ground is isotropic.

## What you need

| Data of the example | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: correlations as SAC files (ZZ, TT and RR), 36 stations, 2 % noise | 9 min | 0.7 GB | 0.1 GB |

With your own data: finished runs of [Rayleigh waves](rayleigh.md) and [Love waves](love.md), from records of three channels or from correlations.

## How it works

Rayleigh waves depend on Vsv. Love waves depend on both velocities: in a layer of thickness h the displacement u obeys

```math
\omega^2\int\rho\,u^2\,\mathrm{d}z = k^2\int\rho\,V_{sh}^2\,u^2\,\mathrm{d}z + \int\rho\,V_{sv}^2\,u'^2\,\mathrm{d}z
```

`swant joint` first finds one isotropic Vs for both waves, and from there releases Vsv and γ at every node (Moschetti et al. 2010). γ itself is smoothed and drawn towards 1, so it departs from 1 only where the data ask for it. Each wave counts by how well it can be fitted alone. Methods: [6b](../methods/6b_joint_inversion.md).

## Steps

`bash examples/methods/joint/run.sh ../swant_joint 8` runs the same chain in one go. Begin in the folder of the repository, here called `SWANT`.

### 1. Make the data

```bash
conda activate swant
python examples/methods/joint/make_correlations.py ../swant_joint
cd ../swant_joint
```

The layers and structures are those of the [quick start](../quickstart.md#the-true-model). Vsh is 10 % higher than Vsv in one circular area, over the basin, and 10 % lower in another, across the fault zone, both from the surface to 1 km. The correlations come from theory; for a run that begins with records, replace steps 2 and 3 by the tutorials of the two waves.

### 2. Rayleigh waves

```bash
swant init -o rayleigh.yaml --correlations ZZ --stations stations.txt \
    --out rayleigh --velocity 0.6 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py rayleigh.yaml plots.relief=null \
    correlations.convention=C disp.fmax_hz=4 inv.grid_km=0.7 \
    joint.love_config=love.yaml
swant cc   -c rayleigh.yaml
swant disp -c rayleigh.yaml
swant inv  -c rayleigh.yaml
```

- `correlations.convention: C` states the [phase convention of the files](existing_correlations.md).
- `disp.fmax_hz: 4`: above it the ridge of the F-J spectrum breaks up.
- `inv.grid_km: 0.7` is a third of the station spacing; the automatic grid is finer and takes longer.
- `joint.love_config` names the configuration of the Love waves. The joint inversion reads it from here.

### 3. Love waves

```bash
swant init -o love.yaml --correlations TT --stations stations.txt --out love \
    --wave love --velocity 0.6 3.4 --cores 8
START=rayleigh/4_inv/data/start_model.csv
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' $START)
python ../SWANT/examples/scripts/set_config.py love.yaml plots.relief=null \
    correlations.convention=C disp.fmax_hz=4 inv.grid_km=0.7 \
    correlations.folder_rr=RR \
    inv.start_model_file=$START inv.depths_km="[$DEPTHS]"
swant cc   -c love.yaml
swant disp -c love.yaml
swant inv  -c love.yaml
```

`correlations.folder_rr` gives the radial correlations, with which the Rayleigh waves are removed from the reference curve. The Love waves start from the model of the Rayleigh waves.

Two warnings appear in this example:

- `swant cc`: the Love data do not decide between the phase conventions. The velocities then rest on `correlations.convention` alone, which is known here.
- `swant disp`: the reference disagrees with the group velocities at 1.3–3.8 Hz, by up to 14.5 %. It has left the ridge there. With your own data, end the reference where the ridge ends with `disp.fj_band_hz` and measure again.

In both configurations `inv.data` has to be `phase`, and `data.array`, `data.topography`, `inv.vp_vs_ratio`, `inv.qs` and `inv.qs_reference_hz` have to be the same.

### 4. Invert both waves

```bash
swant joint -c rayleigh.yaml
```

Grid, depths, starting model and smoothing are those of the Rayleigh waves. Run it again after a new `swant inv` of either wave. For the part with one Vs the log may say `NOT CONVERGED`. That is no fault here: one Vs cannot fit both waves.

### 5. Test the resolution

```bash
swant checker -c rayleigh.yaml --size 2 --joint
```

The figure `recovery.png` in the folder that the log names shows how much of an anomaly of γ is recovered at each depth, and how much of one in Vsv is taken for γ.

## Read the result

First ask whether the data need anisotropy, and only then look at the map.

1. **`5_joint/figures/fit.png`** compares three fits at each period: each wave alone, one Vs for both, and Vsv with γ. If one Vs fits nearly as well as each wave alone, the data do not need anisotropy.
2. If one Vs fits clearly worse, look at the sign of the mean residuals. Negative for Rayleigh and positive for Love waves means Vsh > Vsv, the reverse Vsh < Vsv.
3. With γ the fit has to return to nearly that of each wave alone.
4. **`5_joint/figures/anisotropy.png`** is the map of γ. Read it where both waves have data and the checkerboard comes back. The log and `anisotropic_model.csv` tell from [which depths each value comes](../methods/6b_joint_inversion.md#how-deep-the-ratio-can-be-read).

Small departures of γ from 1 have other causes than anisotropy. Do not interpret:

- values within 3 % of 1, or within 6 % when Vp/Vs and density are not known independently;
- values within about 9 % of 1 when most of the noise comes from one narrow sector;
- the top of slow basins near the surface, and the deepest nodes;
- places crossed by one kind of wave only (dashed outline in the figure);
- highs and lows that come and go with `joint.gamma_weight` or `inv.weight`.

A stack of thin layers of different velocity also gives Vsh > Vsv, so γ alone does not prove aligned minerals or cracks.

## If it does not look right

| What you see | What to change |
|---|---|
| one wave fits badly even with γ | its measurements: higher modes, cycle counts, azimuths |
| γ has one sign over the whole area | the reference curves of both waves, and the depth scale of the starting model |
| highs and lows as small as the station spacing | a larger `joint.gamma_weight`; compare several values |
| γ stays at 1 at depth | longer periods of both waves are needed; smaller weights do not help |

## Compared with the true model

```bash
python ../SWANT/examples/methods/joint/plot.py rayleigh.yaml joint.png
```

![Joint inversion: fit, and Vsh/Vsv at depth](../../examples/methods/joint/figures/joint.png)

*(a) Misfit of the travel times: each wave alone, one Vs for both, Vsv with Vsh/Vsv. (b) Vsh/Vsv against depth, medians of the two areas and of the rest.*

![True and recovered Vsh/Vsv at three depths](../../examples/methods/joint/figures/joint_maps.png)

*(a–c) True Vsh/Vsv. (d–f) Recovered; dashed: the true outlines.*

| Relative misfit (%) | Each wave alone | One Vs | Vsv and Vsh/Vsv |
|---|---|---|---|
| Rayleigh waves | 1.34 | 1.51 | 1.36 |
| Love waves | 2.00 | 2.91 | 2.20 |

| Median Vsh/Vsv at depth (km) | 0 | 0.2 | 0.3 | 0.5 | 0.75 |
|---|---|---|---|---|---|
| Area with 1.10 | 1.113 | 1.113 | 1.085 | 1.030 | 0.999 |
| Area with 0.90 | 0.877 | 0.917 | 0.915 | 0.904 | 0.908 |
| Rest, with 1.00 | 0.969 | 1.021 | 1.022 | 1.007 | 0.991 |

*SWANT 4.0.0.*

One Vs cannot fit both waves; with γ free the misfit is close to that of each wave alone. Both areas are in the right place with nearly the right strength down to 0.3 km. Below, the +10 % fades and is gone at 0.75 km, while the −10 % reaches below its true base at 1 km. Outside the two areas the medians differ from 1 by up to 0.03.

In a [comparison with a published model](../comparison/published.md#southern-tibet-radial-anisotropy) the deepest nodes even had the opposite sign.

## With your own data

Make both runs into separate folders, add the name of the Love configuration to that of the Rayleigh waves, and invert:

```yaml
joint:
  love_config: my_love.yaml
```

```bash
swant joint   -c my.yaml
swant checker -c my.yaml --size 2 --joint
```

## See also

- Methods: [joint inversion](../methods/6b_joint_inversion.md), [Love waves](../methods/5b_love_waves.md)
- Settings: [Parameters](../parameters.md#joint-swant-joint); files: [Output files](../files.md#5_joint)
