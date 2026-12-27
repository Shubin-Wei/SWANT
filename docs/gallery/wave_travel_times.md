# Travel times from the wave equation

[中文](wave_travel_times.zh.md) | English

By default travel times follow rays. A real wave heals behind a small body, so its delay is smaller than that of a ray, and the body comes out too weak. With `inv.travel_times: waves` SWANT solves the wave equation on the velocity map of each period.

![True model, model with rays and model with waves](../figures/gallery/wave_travel_times.svg)

*Change of Vs at 0.4 km: true, with rays, with waves. Circles: the two true bodies, 1.5 and 3 km wide and 15 % slower. The small one is as wide as the wavelength.*

## Commands

Invert with rays first. Then copy the measurements and invert again:

```yaml
output_dir: output_waves
inv:
  travel_times: waves
```

```bash
mkdir -p output_waves
cp -r output/{1_clean,2_cc,3_disp} output_waves/   # no 1_clean with correlations from files
swant inv     -c waves.yaml                    # a copy of my.yaml with the settings above
swant checker -c waves.yaml --size 2 --waves   # the test data are computed with waves too
```

The example starts from synthetic correlations and takes 5.5 min with 8 cores:

```bash
bash examples/methods/waves/run.sh ../swant_waves 8
```

## Notes

- Use it for structures up to about two wavelengths wide. For larger ones both give the same, and rays are faster: 25 s against 50 s here.
- For a round body halfway between two stations six wavelengths apart, the delay is 25 % of that of the ray when the body is half a wavelength wide, 51 % at one wavelength and 100 % at two.
- Put about four grid nodes across the smallest structure (`inv.grid_km`).
- Check the count of cycles beforehand ([Measure dispersion](../tutorial/dispersion.md#reference-curve)). With waves no residual exceeds half a cycle, so the residuals do not show a wrong count.
- 100 stations on 81 × 81 nodes need up to 17 GB of memory. It cannot be combined with `data.topography`, and group velocities always follow rays.

[Comparison with the true model](../validation/synthetic.md#travel-times-from-the-wave-equation) · [Manual](../manual/6_inversion.md) · [Parameters](../parameters.md#inv-step-4)
