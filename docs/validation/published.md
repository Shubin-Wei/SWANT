# Published models

[中文](published.zh.md) | English

Measured data have no known truth. A published result is another estimate, with its own data, method and smoothing. Each figure shows the published result, that of SWANT and their difference, SWANT minus published.

## Western United States: phase velocities

**Data:** vertical records of 20 stations of the USArray Transportable Array around the Uinta Mountains, 1 Hz, December 2007 and January 2008 ([doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)). **Published:** the phase-velocity maps [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/) of Ekström (2017, [doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)), from the noise recorded by the whole network.

![Phase velocity at three periods: published, SWANT, difference](../figures/validation/usant15.svg)

*Phase velocity at three periods.*

| Period (s) | 8 | 10 | 12 | 15 | 20 | 25 |
|---|---|---|---|---|---|---|
| Pairs of stations | 142 | 165 | 160 | 142 | 120 | 73 |
| Along the paths, median difference (%) | −1.03 | −0.37 | −0.34 | −0.35 | −0.36 | −0.44 |
| Along the paths, spread (%) | 1.71 | 1.17 | 1.06 | 1.07 | 1.48 | 1.30 |
| Maps, median difference (%) | −0.61 | −0.16 | −0.13 | −0.14 | −0.16 | −0.35 |
| Maps, spread (%) | 2.46 | 1.43 | 1.19 | 0.88 | 0.91 | 0.96 |
| Maps, correlation | 0.91 | 0.89 | 0.85 | 0.79 | 0.69 | 0.70 |

The maps are compared at 108 points within the network. The spread is 1.48 times the median absolute deviation.

```bash
bash examples/workflows/regional/run.sh ../swant_regional 8     # downloads 0.15 GB
```

## Yellowstone: Vs

**Data:** the records of the [tutorial](../tutorial/download.md): 92 stations, October to December 2008. **Published:** the model US.2016 of Shen and Ritzwoller (2016, [doi:10.1002/2016JB012887](https://doi.org/10.1002/2016JB012887); data: [doi:10.17611/DP/EMCUS2016](https://doi.org/10.17611/DP/EMCUS2016), CC BY 4.0), from noise and earthquake surface waves and receiver functions.

![Vs at three depths: published, SWANT, difference](../figures/validation/yellowstone.svg)

*Vs at three depths.*

| Depth (km) | 5 | 10 | 15 | 20 | 30 | 40 | 50 | 75 |
|---|---|---|---|---|---|---|---|---|
| Vs, published (km/s) | 3.35 | 3.49 | 3.59 | 3.66 | 3.79 | 4.06 | 4.29 | 4.29 |
| Vs, SWANT (km/s) | 3.18 | 3.33 | 3.62 | 3.67 | 3.76 | 4.07 | 4.29 | 4.45 |
| Median difference (%) | −3.93 | −3.89 | 1.13 | 0.29 | −0.84 | 1.78 | 0.33 | 3.58 |
| Spread (%) | 2.99 | 2.13 | 1.48 | 1.37 | 1.20 | 2.29 | 1.77 | 1.56 |
| Correlation | 0.58 | 0.47 | 0.61 | 0.74 | 0.82 | 0.59 | 0.74 | 0.93 |

The values are means over the nodes between the stations. At 5 and 10 km, SWANT is about 4 % slower than US.2016 because the shortest period (6.7 s, wavelength about 20 km) does not resolve the steep velocity increase in the upper few kilometres that US.2016 constrains with receiver functions; the smoothing averages that shallow low velocity across 0–10 km (making 0 km faster and 5–10 km slower). Averaged over 0–15 km the two models agree to −0.4 % (median −0.1 % per node), and inverting the exact forward dispersion of US.2016 on the same 5 km nodes reproduces the same −4 to −5 % offset at 5–10 km; the measured phase velocities at 8–25 s agree with USANT15 to within 0.25 % (median). The commands are those of the [tutorial](../tutorial/download.md).

## Southern Tibet: radial anisotropy

**Data:** correlations of Rayleigh waves (59 stations) and Love waves (61 stations) published by Wang et al. (2026, data: [doi:10.5281/zenodo.18767697](https://doi.org/10.5281/zenodo.18767697), CC BY 4.0). **Published:** their model of Vs and radial anisotropy from adjoint tomography of the same correlations ([doi:10.1029/2026GL123600](https://doi.org/10.1029/2026GL123600)).

![Vs and radial anisotropy: published, SWANT, difference](../figures/validation/tibet.svg)

*Vs at 20 km, and radial anisotropy at 20 and 50 km. Red: Vsh > Vsv; blue: Vsh < Vsv.*

| Depth (km) | 6 | 10 | 15 | 20 | 30 | 40 | 50 |
|---|---|---|---|---|---|---|---|
| Vs, published (km/s) | 3.28 | 3.42 | 3.47 | 3.43 | 3.33 | 3.44 | 3.63 |
| Vs, SWANT (km/s) | 3.53 | 3.57 | 3.45 | 3.36 | 3.36 | 3.36 | 3.63 |
| Anisotropy, published (%) | 0.2 | 0.2 | 0.5 | 1.4 | 3.1 | 3.4 | 2.7 |
| Anisotropy, SWANT (%) | 1.7 | 3.6 | 3.0 | 2.5 | 1.2 | −1.6 | −4.7 |

The values are means over 559 nodes that rays of both waves cross. Below 30 km the two anisotropies have opposite signs. A change of the Love velocities by 1 % at 8–18 s changes the anisotropy at 50 km by 6.9 percentage points, so these data do not settle its sign there.

Radial anisotropy is 100 (Vsh − Vsv)/Vs in the paper, with the Voigt average Vs, and 200 (Vsh − Vsv)/(Vsh + Vsv) in SWANT; below 10 % the two differ by less than 0.2 percentage points. Depths are below the ground. The paper does not say where its depths start. They are taken to count from sea level and are shifted by 5 km: with the shift the model predicts the measured travel times to 0.7 % on average, without it they come out 1.0–1.9 % too short.

```bash
swant init -o rayleigh.yaml --correlations CCFs_ZZ --stations stations_zz.txt --out rayleigh --velocity 2.5 4.5
swant init -o love.yaml --correlations CCFs_TT --stations stations_tt.txt --out love --wave love --velocity 2.5 4.8
```

```yaml
# both files
correlations:
  convention: C
  positive_lag: evla_to_stla
cc:
  fmin_hz: 0.01
  fmax_hz: 0.4
  maxlag_s: 1000
# love.yaml: the starting model of the Rayleigh waves
disp:
  reference: model
  reference_file: start_rayleigh.csv
inv:
  start_model_file: start_rayleigh.csv
# rayleigh.yaml
joint:
  love_config: love.yaml
```

```bash
for wave in rayleigh love; do
    swant cc -c $wave.yaml
    swant disp -c $wave.yaml
    swant inv -c $wave.yaml
    [ $wave = love ] || cp rayleigh/4_inv/data/start_model.csv start_rayleigh.csv
done
swant joint -c rayleigh.yaml
```
