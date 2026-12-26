# Download records from open data centres

[中文](download.zh.md) | English

`swant download` fetches continuous records of permanent and open temporary networks from FDSN data centres, together with the instrument responses and a station table. It uses the mass downloader of ObsPy.

## When to use it

- You have no records of your own, or want to repeat a published study.
- You want to add permanent stations to your array.

If you already have records, give their folder to `swant init --raw`.

## Run it

List the stations and the estimated size first. Nothing is downloaded with `--list`:

```bash
swant download -o ci --start 2024-03-01 --end 2024-03-02 --network CI --station PASC,USC,DJJ,RIO,LGB,SRN --channel BHZ --provider EARTHSCOPE SCEDC --list
```

Repeat the command without `--list` to download. The dates are UTC days, both included. Choose the stations with `--network`, `--station` (wildcards allowed) and `--region WEST EAST SOUTH NORTH` in degrees; a network or a region is required.

The folder `ci` then holds:

| Name | Content |
|---|---|
| `waveforms/` | one miniSEED file per station and day |
| `responses/` | StationXML files |
| `stations.csv` | the stations with both records and responses |
| `download.log` | what was fetched and what was missing |

Continue with a configuration for these files:

```bash
swant init -o my.yaml --raw ci/waveforms --stations ci/stations.csv --response ci/responses --velocity 1 4 --out output
```

## Notes

- Repeating a command asks only for what is missing. Other dates can go into the same folder; use a new folder for another channel.
- A data centre may list a station whose records are kept elsewhere. Give several centres after `--provider`; they are tried in this order.
- The size in the list assumes compressed records. Uncompressed ones are 2–4 times larger.
- For Love waves add `--wave love`, which fetches both horizontal channels.
- `swant init` suggests `clean.fs_hz` from the station spacing. Lower it if you only need long periods.

## See also

- Example: [Open records of a regional network](../examples/regional.md)
- All options: [Parameters](../parameters.md#swant-download)
