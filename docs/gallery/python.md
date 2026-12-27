# Figures with Python

[中文](python.zh.md) | English

`swant.api` reads the results as NumPy arrays, for figures of your own. The example draws Vs at one depth and along one section with PyGMT.

![Vs at one depth and along a section](../figures/gallery/python.svg)

*Left: Vs at 0.4 km with the stations. Right: Vs along the black line.*

## Commands

```bash
python examples/methods/python/my_figure.py ../swant_quick/config.yaml my_figure.pdf
```

```{literalinclude} ../../examples/methods/python/my_figure.py
:language: python
```

For your own results, copy the file and change the depth and the two ends of the section at its top.

## Notes

- The other results are read in the same way: `api.read_correlations`, `api.read_dispersion`, `api.read_reference`, `api.read_maps`. [Python functions](../api.md) lists them all.
- [Files](../files.md#output-files) describes the columns of every table.
