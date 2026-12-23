# 从公开数据中心下载（选做）

中文 | [English](download.md)

`swant download` 用 ObsPy 的批量下载功能，从 FDSN 数据中心取得固定台网或公开流动台网的垂直分量连续记录。先列出台站和估计的数据量：

```bash
swant download -o ci --start 2024-03-01 --end 2024-03-02 --network CI --station PASC,USC,DJJ,RIO,LGB,SRN --channel BHZ --provider EARTHSCOPE SCEDC --list
```

去掉 `--list` 再运行即开始下载。起止日为 UTC 日期，均包含在内。用 `--network`、`--station`（可用通配符）和 `--region 西 东 南 北`（度）选台，台网和区域至少给一个。目录 `ci` 中有 `waveforms/`（每台每日一个 miniSEED 文件）、`responses/`（StationXML）、`stations.csv` 和 `download.log`。结束时打印得到的台站数，以及接着使用的 `swant init` 命令：

```bash
swant init -o my.yaml --raw ci/waveforms --stations ci/stations.csv --response ci/responses --velocity 1 4 --out output
```

- 重复同一命令只请求缺少的部分；也可把另一时段下载到同一目录。`stations.csv` 给出每个台从首个到最后一个下载日的时间。换通道时使用新目录。
- 数据中心列出的台站，波形可能存在另一个中心。本例中三个台的记录在 EarthScope，另外三个在 SCEDC。各中心按给出的顺序尝试，见[参数](../parameters.zh.md#swant-download)。
- 核对 `clean.fs_hz`：init 按台站间距给出建议；只用长周期时可以低得多，台站稀又要测高频时应调高。

加上 `--wave love` 时下载两个水平通道，见[Love 波](love_waves.zh.md)。全部选项见[参数](../parameters.zh.md#swant-download)。
