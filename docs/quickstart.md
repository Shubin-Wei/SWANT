# Quick start

[中文](quickstart.zh.md) | English

This page takes a small array from raw records to a 3-D Vs model in about three minutes on 8 cores. The data are synthetic: one day of noise at 36 stations about 2 km apart, over ground with a basin, a dipping fault zone and a buried pluton.

## Make the data

After [installing](installation.md) SWANT, run in the folder of the repository:

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_quick --cores 8
cd ../swant_quick
```

The new folder holds the records (`raw/`) and the station table (`stations.txt`), about 0.3 GB.

## Write the configuration

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null   # the place is invented: no terrain on the maps
```

`swant init` reads the records and the stations and writes `my.yaml`, with a suggested value and a comment for every setting.

## Run the four steps

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

Every step writes its figures to `output/<step>/figures/`.

`swant cc` turns noise into waves: in `ccf_sections.png` two arrivals move away from zero lag as the distance between the stations grows.

![Correlations against distance in four frequency bands](figures/tutorial/ccf_sections.png)

`swant disp` measures how fast these waves travel at each frequency. In `fj_reference.png` the black curve follows the bright ridge of the fundamental mode.

![F-J spectrum with the reference curve](figures/tutorial/fj_reference.png)

`swant inv` turns the velocities into Vs at depth. `slices.png` shows the basin in the south-west, the fault zone from south to north-east and, from 0.6 km down, the fast pluton in the north.

![Vs at eight depths](figures/tutorial/slices.png)

## Compare with the true model

```bash
python ../SWANT/examples/quick/plot.py my.yaml quick.png
```

This draws the recovered model beside the one the data were made from; the [example page](examples/quick.md) shows the figure.

## Use your own records

You need two things:

- continuous records in a format that ObsPy reads (miniSEED, SAC and others), in any folder layout;
- a station table with the columns `station longitude latitude` (`network` and `elevation` are optional), or StationXML.

```bash
swant init -o my.yaml --raw /path/to/records --stations stations.txt --out output
```

Add `--array line` for a line, and `--velocity SLOW FAST` (km/s) if you know the range of phase velocities at your site. Open `my.yaml`, check the dates and the frequency band, and run the four steps as above.

## Next steps

- [Tutorial](tutorial.md): what to look at after each step and which settings to change
- [Gallery](gallery.md): more examples
- [Download records from open data centres](howto/download.md)
