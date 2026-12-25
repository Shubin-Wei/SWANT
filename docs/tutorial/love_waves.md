# Love waves (optional)

[中文](love_waves.zh.md) | English

Stations with two horizontal channels also give Love waves. Rayleigh and Love waves are two separate runs: one configuration and one output folder each, from the same records and station table.

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
```

Then run steps 1 to 3 with `-c my_love.yaml`. After step 1 run `swant orient -c my_love.yaml`: it names the stations whose azimuths disagree with those of the others, whose channels are exchanged, or that have a dead channel. Compare them with the field notes and correct them before going on ([methods section 5b](../methods/5b_love_waves.md#checking-the-azimuths-swant-orient)). The differences are:

- **Channels**: `data.horizontal_channels` gives the codes of the two channels (default `*[N1]` and `*[E2]`; `--horizontal FIRST SECOND` for others, e.g. `--horizontal "DPN" "DPE"`). Channels ending in N and E are taken as north and east. Those ending in 1 and 2 need their azimuths, from a StationXML file given with `--response` or the SAC header `cmpaz`; `swant clean` stops and names the stations without one. `swant orient` cannot see a turn of the whole array, so check how the instruments were oriented.
- **`2_cc`**: the figures show the transverse correlations. `stack.h5` holds them as `ccf`, and the radial ones as `ccf_rr`. Some Rayleigh energy remains at short distances. There is no `noise_direction.png`.
- **`3_disp`**: the F-J spectrum uses both components, which removes the Rayleigh waves, so its ridges are Love modes. `disp.direction_correction` is not available. Guide points, band and quality settings are chosen as in [step 3](3_dispersion.md), from the Love figures: Love velocities and suitable bands differ from those of Rayleigh waves.

From a data centre, `swant download ... --wave love` fetches both horizontal channels with the responses that hold their azimuths. The basis is in [methods section 5b](../methods/5b_love_waves.md).

The Love-wave travel times are inverted with `swant inv -c my_love.yaml` for Vsh. If the Rayleigh waves of the array have been inverted, use their starting model and depths ([methods section 6](../methods/6_inversion.md#love-waves)). To combine both waves, go on to the [joint inversion](joint_inversion.md).
