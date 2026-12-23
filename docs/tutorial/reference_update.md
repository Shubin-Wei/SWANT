# Updating the reference curve (optional)

[中文](reference_update.zh.md) | English

If F-J is clear over only part of the measurement band, restrict the reference to that band and complete the first inversion. To extend measurements, copy the resulting `output/4_inv/data/start_model.csv` to a file beside the configuration (outside `output_dir`), then set:

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

You can also supply a trusted external 1-D Vs model, or a manually picked phase-velocity curve with `reference: file`. See [Input and output files](../files.md#reference-files-for-swant-disp) for file formats. Use a saved copy of the 3-D `vs_model.csv` as a model reference at most once, when strong lateral variation makes a 1-D reference unsuitable for some pairs. Use consistent `inv.vp_vs_ratio` settings for the model reference and inversion ([methods, section 4](../methods/4_reference.md)). Remeasure, inspect the new dispersion, then rerun inversion and resolution tests.
