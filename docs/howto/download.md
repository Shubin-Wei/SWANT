# Download records from open data centres

[中文](download.zh.md) | English

## What it does

`swant download` fetches continuous vertical records of permanent or open temporary networks from FDSN data centres with ObsPy's mass downloader. List the stations and the estimated size first:

```bash
swant download -o ci --start 2024-03-01 --end 2024-03-02 --network CI --station PASC,USC,DJJ,RIO,LGB,SRN --channel BHZ --provider EARTHSCOPE SCEDC --list
```

`--list` only shows the stations and the size.

## When to use it

- You have no records of your own, want to add a permanent network to your array, or want to repeat a published study.
- Not for records you already have: give their folder to `swant init --raw`.

## How to run it

Run it again without `--list` to download. Both dates are UTC days and included. Select stations by `--network`, `--station` (wildcards allowed) and `--region WEST EAST SOUTH NORTH` (degrees); a network or a region is required. The folder `ci` then holds `waveforms/` (one miniSEED file per station and day), `responses/` (StationXML), `stations.csv` and `download.log`. The last lines name the stations found and the `swant init` command that uses them:

```bash
swant init -o my.yaml --raw ci/waveforms --stations ci/stations.csv --response ci/responses --velocity 1 4 --out output
```

Repeating the command requests only what is missing, and another period can be added to the same folder. `stations.csv` gives the time from the first to the last downloaded day of each station. Use a new folder for another choice of channels.

With `--wave love` the command fetches both horizontal channels, see [Love waves](love_waves.md). All options are in [Parameters](../parameters.md#swant-download).

## What to look at

- The last lines on the screen, and `download.log`: how many of the listed stations have both waveforms and responses. Only these are in `stations.csv`.
- After `swant init`, the number of stations with records on each day; after `swant clean`, the station map and `availability.csv` ([tutorial, step 1](../tutorial/1_clean.md)).

## Limits

- A centre may list stations whose records another centre holds. In this example EarthScope has the records of three stations and SCEDC those of the other three. Centres are tried in the order given; see [Parameters](../parameters.md#swant-download).
- Check `clean.fs_hz`: init suggests a rate from the station spacing; long periods alone need far less, and high frequencies between widely spaced stations need more.
- The size shown is for compressed records at 2 bytes per sample; uncompressed ones take 2–4 times as much.

## See also

- Example: [Open records of a regional network](../examples/regional.md)
- Options, order of the channels and of the data centres: [Parameters](../parameters.md#swant-download)
- What was downloaded and processed as a test: [What has been tested](../tests.md)
