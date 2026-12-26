# Love waves: 3-D Vsh

[中文](love.zh.md) | English

Love waves move the ground horizontally, across their direction of travel. From two horizontal channels SWANT measures them and inverts for Vsh, the velocity of shear waves that move horizontally.

## When to use it

- The stations have two horizontal channels with known azimuths.
- You want Vsh, or a second view of the shallow ground: at the same wavelength Love waves sense shallower depths than Rayleigh waves.
- You want radial anisotropy. Then run this tutorial and that on [Rayleigh waves](rayleigh.md), and combine them in the [joint inversion](joint.md).

## What you need

| Data of the example | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: one day of records of two horizontal channels at 10 Hz, 36 stations over 11 × 11 km | 2 min, and 2 min for the starting model | 1.0 GB | 0.5 GB |

With your own data: continuous records of both horizontal channels, a table of the stations, and the azimuths of the channels. Channels ending in N and E are taken as north and east; those ending in 1 and 2 need azimuths, from a StationXML file or the SAC header `cmpaz`.

## How it works

`swant cc` turns the two channels of each station into the direction across the path to the other station (transverse, T) and along it (radial, R). For noise from all sides the transverse correlation holds Love waves of power P<sub>L</sub> and a small part of the Rayleigh waves, P<sub>R</sub> (Aki 1957; Haney et al. 2012):

```math
\mathrm{TT} \propto P_L\,[J_0-J_2](k_L r) + P_R\,[J_0+J_2](k_R r)
```

The second term falls off faster with distance: with equal powers it is about 8 % of the first at two wavelengths and 4 % at four. For the reference curve SWANT combines TT and RR so that the Rayleigh waves cancel (Hu et al. 2020). Measurement and inversion are then those of Rayleigh waves, with the sensitivities of Love waves, and the unknown is Vsh. The details are in [Methods 5b](../methods/5b_love_waves.md) and [Methods 6](../methods/6_inversion.md#love-waves).

## Steps

`bash examples/methods/love/run.sh ../swant_quick ../swant_love 8` runs the same chain in one go, without the check of the azimuths. Begin in the folder of the repository, here called `SWANT`.

### 1. Make the data

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_love --wave love --cores 8
cd ../swant_love
```

The array and the ground are those of the [quick start](../quickstart.md#the-true-model), recorded on the channels HHN and HHE.

### 2. Write the configuration

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output \
    --wave love --velocity 0.6 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my_love.yaml plots.relief=null
```

`--wave love` is what makes this a run for Love waves. Love waves of the shallow layers can be slower than Rayleigh waves of the same frequency, hence the lower limit of 0.6 km/s. Each kind of wave needs its own configuration and output folder. The other settings: [Prepare the input](0_prepare.md).

### 3. Clean the records and check the azimuths

```bash
swant clean  -c my_love.yaml
swant orient -c my_love.yaml
```

`swant clean` warns that no azimuths are given and that N and E are taken as true north and east. A wrong azimuth mixes Rayleigh waves into the measurement, and no later figure shows it, so check the instruments against each other now. In `output/5_orientation/data/orientation.csv` the column `turn_deg` is the angle by which a station disagrees with the others, and `check` is empty where nothing is wrong. Here the largest angle is 2.6° and no station is marked. How to read other cases: [Azimuths of horizontal channels](../howto/azimuths.md).

### 4. Correlate and measure

```bash
swant cc   -c my_love.yaml
swant disp -c my_love.yaml
```

`output/2_cc` shows the transverse correlations, with some Rayleigh energy at short distances. In `output/3_disp/figures/fj_reference.png` the ridges are Love modes. Choose guide points and band from this figure, not from the run with Rayleigh waves.

In this example the ridge breaks up above about 1.8 Hz, and the log warns that the reference rises with frequency from 1.9 Hz. With your own data you would now end the reference where the ridge ends and measure again:

```yaml
disp:
  fj_band_hz: [0.48, 1.8]
```

### 5. Start from the Rayleigh model

More of the starting model remains in the result than with Rayleigh waves, because Love waves of the same period reach less deep. If the Rayleigh waves of the array have been inverted, take their depth nodes and starting model. Here they come from the [quick start](../quickstart.md):

```bash
[ -d ../swant_quick ] || bash ../SWANT/examples/quick/run.sh ../swant_quick 8
cp ../swant_quick/output/4_inv/data/start_model.csv rayleigh_start.csv
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' rayleigh_start.csv)
python ../SWANT/examples/scripts/set_config.py my_love.yaml \
    inv.start_model_file=rayleigh_start.csv inv.depths_km="[$DEPTHS]"
```

`inv.depths_km` holds the depths of the first column of the file.

### 6. Invert for Vsh

```bash
swant inv -c my_love.yaml
```

### 7. Test the resolution

```bash
swant checker    -c my_love.yaml --size 3
swant resolution -c my_love.yaml
```

They work as for Rayleigh waves: [Checkerboard](../howto/checkerboard.md), [Averaging kernels](../howto/averaging_kernels.md). The depth to which the pattern returns is usually smaller.

## Read the result

- **`4_inv/figures/start_model.png`** deserves a closer look than for Rayleigh waves. Where the red curve misses the measured averages, the error stays in the model.
- **`4_inv/figures/residuals.png`**: narrow and centred at zero after the inversion.
- **`4_inv/figures/slices.png`** and the sections show Vsh. The files keep the column name `vs_kms`.
- **`4_inv/log.txt`** gives the share of the measured velocities that are faster than the half-space. No model above it can fit these.

Where Vsh and Vsv differ, Love waves alone give a mixture of the two, close to Vsh. The [joint inversion](joint.md) separates them.

## If it does not look right

| What you see | What to change |
|---|---|
| `swant clean` stops because a channel has no azimuth | give a [StationXML file](../files.md#azimuths-without-responses) in `data.response` |
| other channel codes | `--horizontal "DPN" "DPE"` in `swant init` |
| no clear ridge, or a reference that rises with frequency | `disp.fj_band_hz`, `disp.fj_points`, or [a model as the reference](../howto/reference.md) |
| short paths faster than long ones | Rayleigh waves left in TT, up to about 0.6 % at two wavelengths for equal powers: `disp.min_wavelengths: 4` |
| the starting model misses the average curve | the starting model and depth nodes of the Rayleigh waves (step 5) |
| a large share of velocities faster than the half-space | deeper nodes in `inv.depths_km`, or the model of the Rayleigh waves |

The [correction for noise from one side](../howto/noise_direction.md), the [search for noise sources](../howto/noise_sources.md) and the [correction for the higher mode](../howto/higher_mode.md) are for Rayleigh waves.

## Compared with the true model

```bash
python ../SWANT/examples/methods/love/plot.py my_love.yaml love.png
```

![Love waves: measured against true velocities, recovery at each depth](../../examples/methods/love/figures/love.png)

*(a) Measured against true phase velocity, every pair and frequency. (b) Correlation and share of the amplitude recovered at each depth.*

![True and recovered Vsh at three depths](../../examples/methods/love/figures/love_maps.png)

*(a–c) True Vsh perturbation. (d–f) Recovered; dashed: the true outlines.*

| Depth (km) | 0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|---|
| Correlation with the truth | 0.83 | 0.82 | 0.63 | 0.53 | 0.62 | 0.55 | 0.50 |
| Share of the amplitude (slope) | 0.82 | 0.84 | 0.68 | 0.54 | 0.39 | 0.33 | 0.35 |

*SWANT 4.1.0, default settings of the example, nodes with data.*

The 4267 phase velocities have a median error of 0.68 %, and 95 % of them are within 2.9 %. The model is good down to 0.2 km and weaker below. The Rayleigh waves of the same array still show the pluton at 1 km; the Love waves do not.

## With your own data

```bash
swant init -o my_love.yaml --raw /path/to/records --stations stations.txt \
    --out output_love --wave love
```

Add `--response FILE` for a StationXML file with responses or azimuths, and `--array line` for a line. Then run steps 3 to 7. Records of three channels can stay in one folder: the run with Rayleigh waves takes the vertical channel, this one the horizontal ones.

## See also

- Methods: [Love waves](../methods/5b_love_waves.md), [inversion](../methods/6_inversion.md#love-waves)
- Settings: [Parameters](../parameters.md#data)
- [Joint inversion of Rayleigh and Love waves](joint.md)
