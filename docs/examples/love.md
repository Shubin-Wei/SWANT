# Love waves and Vsh

[中文](love.zh.md) | English

The array and the ground of the quick example, recorded on two horizontal channels: Love waves give Vsh, the velocity of shear waves that move horizontally.

| Data | Time, 8 cores | Memory | Disk |
|---|---|---|---|
| synthetic: records of two horizontal channels at 10 Hz, 36 stations; the starting model of the [quick example](quick.md) | 2 min | 1.0 GB | 0.5 GB |

## Run it

After the quick example, whose depth nodes and starting model are used, as [Measure Love waves](../howto/love_waves.md) recommends:

```bash
bash examples/methods/love/run.sh /path/to/quick /path/to/love 8
```

`swant init --wave love` is the only change in the chain: `swant cc` turns the channels into the transverse direction of each pair, `swant disp` measures Love waves and `swant inv` gives Vsh. `swant clean` warns that no azimuths are given; the channels here do point north and east.

## Result

![Love waves: measured against true velocities, recovery at each depth, true and recovered Vsh](../../examples/methods/love/figures/love.png)

*(a) Measured against true phase velocity, every pair and frequency. (b) Correlation and share of the amplitude recovered at each depth. (c–h) True and recovered Vsh perturbation.*

The phase velocities have a median error of 0.68 %. The model is good down to 0.2 km (r 0.8), weaker at 0.4 km (r 0.62), and carries little information below 0.6 km: Love waves do not reach as deep as Rayleigh waves of the same period. The Rayleigh model of the same array still shows the pluton at 1 km.

## See also

- [Measure Love waves](../howto/love_waves.md)
- [Channel azimuths](../howto/azimuths.md)
- [Methods 5b](../methods/5b_love_waves.md)
- [Vsv and Vsh/Vsv](joint.md)
- [Quick example](quick.md#the-true-model)
