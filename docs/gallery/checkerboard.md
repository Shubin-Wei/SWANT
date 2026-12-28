# Checkerboard

[中文](checkerboard.zh.md) | English

`swant checker` puts a pattern of fast and slow cells into the model, computes the travel times along the paths of the data, adds noise and inverts them. Where the pattern comes back, the paths can resolve structures of this size; with rays, do not go below about one wavelength.

![Input pattern and recovered checkerboard at several depths](../figures/gallery/checkerboard.svg)

*First map: input pattern with cells 3 km wide. The others: the pattern recovered at several depths, with the share of the amplitude that comes back; 36 stations over 11 × 11 km.*

## Commands

```bash
swant checker -c my.yaml --size 1.5                    # cells of 1.5 km, after swant inv
swant checker -c my.yaml --size 3
swant checker -c my.yaml --size 3 --flip-depth 0.5     # the pattern reverses at 0.5 km
swant checker -c my.yaml --size 1.5 --waves            # travel times from the wave equation
swant checker -c rayleigh.yaml --size 3 --joint        # of the joint inversion
```

Cells must be at least twice the horizontal grid spacing, which `4_inv/log.txt` gives in the line `grid:`. Each run writes its own folder `5_checker_…`; `data/recovery.csv` gives for each depth the correlation with the input and the share of its amplitude.

## Notes

- The result holds for one size of cells. Test the size of the structures to be interpreted.
- The pattern can come back at depth through the vertical smoothing alone. `--flip-depth` shows whether depths are told apart. For a line the pattern reverses with depth by default.
- For cells narrower than about two wavelengths use `--waves`. Here 3 km cells at 1.5 km depth come back with 0.62 of their amplitude with rays and 0.36 with waves.
- The test takes the measurements as correct; it does not replace a look at the dispersion curves.

[Tutorial](../tutorial/checks.md) · [Manual](../manual/7_resolution.md) · [Options](../commands.md#swant-checker)
