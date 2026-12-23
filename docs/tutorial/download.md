# Records from open data centres (optional)

[中文](download.zh.md) | English

`swant download` fetches continuous vertical records of permanent or open temporary networks from FDSN data centres with ObsPy's mass downloader. List the stations and the estimated size first:

```bash
swant download -o ci --start 2024-03-01 --end 2024-03-02 --network CI --station PASC,USC,DJJ,RIO,LGB,SRN --channel BHZ --provider EARTHSCOPE SCEDC --list
```

Run it again without `--list` to download. Both dates are UTC days and included. Select stations by `--network`, `--station` (wildcards allowed) and `--region WEST EAST SOUTH NORTH` (degrees); a network or a region is required. The folder `ci` then holds `waveforms/` (one miniSEED file per station and day), `responses/` (StationXML), `stations.csv` and `download.log`. The last lines name the stations found and the `swant init` command that uses them:

```bash
swant init -o my.yaml --raw ci/waveforms --stations ci/stations.csv --response ci/responses --velocity 1 4 --out output
```

- Repeating the command requests only what is missing, and another period can be added to the same folder. `stations.csv` gives the time from the first to the last downloaded day of each station. Use a new folder for another choice of channels.
- A centre may list stations whose records another centre holds. In this example EarthScope has the records of three stations and SCEDC those of the other three. Centres are tried in the order given; see [Parameters](../parameters.md#swant-download).
- Check `clean.fs_hz`: init suggests a rate from the station spacing; long periods alone need far less, and high frequencies between widely spaced stations need more.

With `--wave love` the command fetches both horizontal channels, see [Love waves](love_waves.md). All options are in [Parameters](../parameters.md#swant-download).
