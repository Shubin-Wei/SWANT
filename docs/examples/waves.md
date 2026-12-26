# Bodies as small as the wavelength

[中文](waves.zh.md) | English

A wave passes around a small body and heals behind it, which a ray does not. This example puts two slow bodies, 1.5 and 3 km wide, below the array and inverts the same measurements with the travel times of rays and of waves.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: correlations of 36 stations as SAC files, 2 % noise | 5.5 min | 2.8 GB | 0.06 GB |

## Run it

```bash
bash examples/methods/waves/run.sh /path/to/waves 8
```

The ground has the layers of the [quick example](quick.md#the-true-model) and two round bodies, Vs 15 % lower from the surface to 0.8 km. The travel times in the data come from the wave equation on the map of phase velocity of each frequency (`make_correlations.py`). The setting is `inv.travel_times`: `rays` (the default) or `waves`.

## Result

![True model, models with rays and with waves, delays, and the velocity change in the bodies](../../examples/methods/waves/figures/waves.png)

*(a–c) True Vs perturbation at 0.4 km, and the models with rays and with waves; circles: the true bodies. (d) Delay of the wave behind a body as a share of the delay along the ray, for the paths through its middle. (e, f) Mean velocity change in each body against depth.*

- When the wavelength is twice the diameter or more, the wave is delayed by 60 % or less of what the ray predicts (d). An inversion with rays therefore finds the body too weak at the depths that such waves sense.
- In the small body rays recover −11 % at 0.4 km and −6 % at 0.6 km, and waves −15 % and −11 %; the truth is −15 %. In the 3 km body the two hardly differ (e, f).
- Both models smear the lower edge of the bodies downwards.
- The iterations with waves took 50 s, those with rays 25 s.

## See also

- [Image bodies as small as the wavelength](../howto/wave_travel_times.md)
- [Methods 6](../methods/6_inversion.md#travel-times-of-waves-invtravel_times-waves)
- [Smoothing weight and checkerboard](smoothing.md)
