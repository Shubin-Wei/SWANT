# Velocity colours

[中文](velocity_colours.zh.md) | English

Four colour tables for velocities are built in. All of them run from red (slow) to blue (fast); the default is `lu2025`. The colours of the other quantities are fixed, so that a figure can be told by its colours.

![The same map of Vs in four colour tables](../figures/gallery/velocity_colours.svg)

*Vs at 0.4 km of the [two-minute example](../installation.md#a-two-minute-example) in the four tables.*

## Commands

```yaml
plots:
  velocity_colours: rdylbu      # lu2025, rdylbu, birkey2025, soft_rainbow, or a .cpt file
```

```bash
swant figures -c my.yaml        # draws the figures again, without computing anything
```

| Name | Source |
|---|---|
| `lu2025` | after [Lü et al. (2025)](https://doi.org/10.5194/se-16-807-2025) |
| `rdylbu` | ColorBrewer |
| `birkey2025` | after [Birkey et al. (2025)](https://doi.org/10.1029/2024JB030667) |
| `soft_rainbow` | a rainbow in soft colours |

## Notes

- Any GMT colour table can be used: give the path of its `.cpt` file. Its range is stretched to that of the map.
- `plots.contours` adds lines of equal velocity to the sections: `true`, or their interval in km/s.

[Parameters](../parameters.md#cores-plots)
