# Existing dispersion

[中文](existing_dispersion.zh.md) | English

Use accepted fundamental-mode dispersion between stations, including earthquake two-station measurements at long periods. The station table supplies the positions. Start with a configuration file, for example:

```yaml
output_dir: output
data:
  station_file: stations.txt
  velocity_range_kms: [2.5, 4.5]
dispersion:
  file: dispersion_input.csv
```

## Commands

```bash
swant disp -c my.yaml
swant inv -c my.yaml
```

Use `data.wave: love` for Love waves and `inv.data: group` for group-only data. For DSurfTomo, set `dispersion.file: surfdata.dat`; its period vectors come from the adjacent DSurfTomo.in (or `dispersion.control_file`).

To convert a whitespace table with columns station1 station2 period phase_velocity in km/s to CSV:

```python
import csv

with open("curves.txt") as src, open("dispersion_input.csv", "w") as out:
    writer = csv.writer(out)
    writer.writerow(["sta1", "sta2", "period_s", "c_kms"])
    writer.writerows(line.split() for line in src if line.strip())
```

## Notes

- Keep the input file outside the output folder. A standard SWANT CSV on its native measurement grid uses the original period selection on read-back; a simple input CSV or DSurfTomo file retains its supplied periods, subject to the existing minimum number of pairs and 60-period limit.
- To combine longer-period measurements with noise, run the usual upstream steps and set `dispersion.merge: true`. Common station pairs at the same period and of the same velocity kind are averaged; the log gives their signed differences (median, standard deviation and number). Other periods are preserved. No interpolation or extrapolation is used. The figure `3_disp/figures/dispersion.png` shows each source in a different colour and the median of the combined observations.
- The two sources should have compatible distance conventions, wave types, units and mode identifications. Quality control of the supplied measurements remains the responsibility of their source. See [Limits](../limits.md#imported-curves).

[Parameters](../parameters.md#dispersion-existing-station-pair-dispersion) · [Files](../files.md#existing-station-pair-dispersion)
