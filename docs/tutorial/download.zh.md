# 从公开数据中心下载记录

中文 | [English](download.md)

`swant download` 从 FDSN 数据中心下载固定台网或公开流动台网的连续记录，同时取得仪器响应并生成台站表。下载由 ObsPy 的批量下载功能完成。

## 什么时候用

- 没有自己的记录，或想重做一项已发表的研究。
- 想给自己的台阵加上固定台。

已经有记录时，把所在文件夹交给 `swant init --raw` 即可。

## 怎么跑

先列出台站和估计的数据量，加 `--list` 时不下载：

```bash
swant download -o ci --start 2024-03-01 --end 2024-03-02 --network CI \
    --station PASC,USC,DJJ,RIO,LGB,SRN --channel BHZ \
    --provider EARTHSCOPE SCEDC --list
```

去掉 `--list` 再运行即开始下载。起止日为 UTC 日期，均包含在内。用 `--network`、`--station`（可用通配符）和 `--region 西 东 南 北`（度）选台，台网和区域至少给一个。

下载后 `ci` 目录里有：

| 名称 | 内容 |
|---|---|
| `waveforms/` | 每台每日一个 miniSEED 文件 |
| `responses/` | StationXML 文件 |
| `stations.csv` | 波形和响应都齐全的台站 |
| `download.log` | 下载了什么、缺了什么 |

接着为这些文件生成配置：

```bash
swant init -o my.yaml --raw ci/waveforms --stations ci/stations.csv \
    --response ci/responses --velocity 1 4 --out output
```

## 注意

- 重复同一命令只请求缺少的部分。另一时段可以下载到同一目录，换通道时使用新目录。
- 数据中心列出的台站，波形可能存在别的中心。可以在 `--provider` 后给出几个中心，程序按顺序尝试。
- 列出的数据量按压缩记录估计，没有压缩的记录大 2–4 倍。
- 测量 Love 波时加 `--wave love`，下载两个水平通道。
- `swant init` 按台间距建议 `clean.fs_hz`。只用长周期时可以调低。

## 相关页面

- 用在：[区域台网](regional.zh.md)
- 全部选项：[参数](../parameters.zh.md#swant-download)
