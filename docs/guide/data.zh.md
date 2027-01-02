# 1. 数据准备

中文 | [English](data.md)

SWANT 需要连续记录和一张台站表。`swant init` 读取两者，写出后面各步共用的配置文件。也可以从现成的[互相关函数](#现成的互相关)或[频散曲线](#现成的频散)开始。

本指南共八页，用同一套数据走完全部步骤：USArray 流动台阵在黄石地区的公开记录（台网 TA，[doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)），92 个台站，间距约 60 km，三个月，每秒一个采样点。每页先给出命令和结果图，再介绍其他数据需要的设置。这套数据约需 10 GB 磁盘空间；用 14 个核，除下载外，得到模型约需 15 分钟。

## 记录

- **分量。** 瑞雷波用垂直分量，Love 波用两个水平分量。
- **格式。** ObsPy 能读取的格式都可以，例如 miniSEED 和 SAC。文件放在同一个文件夹中，里面怎样分层都可以。
- **时间。** 各台必须在同一时段记录。几公里的密集台阵需要几天到几周，区域台网需要几个月。
- **仪器。** 仪器型号不同时，还需要仪器响应（StationXML、RESP 或 dataless SEED）。

## 下载

`swant download` 从 FDSN 数据中心下载公开的连续记录，同时保存仪器响应和台站表。本指南的数据这样下载：

```bash
swant download -o ta --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ
```

下载后，文件夹 `ta` 中有连续记录（1 GB）和 `swant init` 需要的全部内容。加 `--list` 只列出台站和数据量，不下载；`--wave love` 下载两个水平分量；`--provider` 指定数据中心。全部选项见[命令](../commands.zh.md#swant-download)。

:::{note}
下载中断时，重复同一条命令即可，只下载缺少的部分。如果某个数据中心限制请求次数或停止服务，SWANT 继续从其他中心下载，结束时给出提示，过一段时间再重复命令。
:::

## 台站表

带英文表头的文本文件，UTF-8 编码，用逗号或空格分隔，也可以用 StationXML 文件：

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

坐标以度为单位，高程以米为单位。代码必须与记录头段中的一致。台站代码没有重复时可以省略 `network`，`elevation` 也可以不写。台站搬动过时，写法见[台站表](../files.zh.md#台站表)。

## 配置文件

`swant init` 写出配置文件，给每个参数填上建议值，并显示日期、每天的台站数、各项建议值及其理由，以及需要的磁盘空间。

```bash
swant init -o yellowstone.yaml --raw ta/waveforms --stations ta/stations.csv \
    --response ta/responses --out output
```

在 `yellowstone.yaml` 中修改下面几项，原因见后面各页：

```yaml
disp:
  fmin_hz: 0.02       # 50 s
  fmax_hz: 0.15       # 6.7 s
inv:
  weight: 0.5
plots:
  section_lines: [[-114.7, 42.56, -108.27, 45.56], [-112.55, 46.47, -108.85, 42.39]]
```

`plots.section_lines` 给出每条垂直剖面两端的经纬度。这里一条沿蛇河平原，一条与之垂直，都经过黄石。

![地形图上的台站](../figures/regional/stations.svg)

*92 个台站，最长台间距 930 km。*

处理其他数据时，按情况加上选项：

- `--velocity 慢 快`：预期的最慢和最快相速度，单位 km/s。密集台阵都应当给出；不给时取 0.15–3.2，最长台间距超过 100 km 时取 2.5–4.5。
- `--array line`：台站排成一条线。
- `--wave love`：测量 Love 波。
- `--channel "*Z"`：记录中有多个通道。
- `--response 文件`：仪器型号不同。

## 要核对的设置

第一次运行之前，打开 `my.yaml` 核对下面几项，其余的可以不改。

- **日期**（`data.start_date`、`data.end_date`）：这段时间内多数台站有记录，首尾两天都包含在内。
- **速度范围**（`data.velocity_range_kms`）：包含当地的面波速度。范围较窄时，后面各步更快。
- **采样率**（`clean.fs_hz`）：记录的每个采样率都是它的整数倍。
- **频带**（`cc.fmin_hz`、`cc.fmax_hz`）：包含需要的周期，上限不超过 `clean.fs_hz` 的 0.4 倍。
- **子叠加的长度**（`cc.substack_hours`）：子叠加是一段时间内互相关的平均，用来估计误差。每个台对至少要有三个，屏幕上会显示估计值。

:::{tip}
**密集台阵。** 建议的采样率由相邻台站的距离得出，可能高于目标的需要，磁盘占用和计算时间也随之增加。波能反映的深度约为波长的三分之一，所以高于 v/(3z) 的频率没有用处，其中 z 是最浅的目标深度，v 是该处的速度。例如 0.05 km、0.7 km/s 对应约 5 Hz，取 `cc.fmax_hz: 10`、`clean.fs_hz: 25` 就够了。
:::

完整的配置文件见[参数](../parameters.zh.md)，建议值的规则见 [`swant init` 怎样给出建议](../init_rules.zh.md)。下一步是[预处理](cleaning.zh.md)。

## 现成的互相关

数据集提供的是互相关函数而不是连续记录时使用。`swant cc` 从 SAC 文件读取，每个台对一个文件，不需要运行 `swant clean`。

```bash
swant init -o my.yaml --correlations sac --stations stations.txt --out output
swant cc   -c my.yaml
swant disp -c my.yaml
swant inv  -c my.yaml
```

按数据说明，在 `my.yaml` 中写明文件里存的是什么：

```yaml
correlations:
  convention: minus_dC/dt       # C、minus_C、dC/dt 或 minus_dC/dt
```

`C` 是互相关函数，`minus_dC/dt` 是经验格林函数。对于 Love 波，加上 `--wave love`，用 `--correlations` 给出切向互相关，在 `correlations.folder_rr` 中给出径向互相关。需要的头段变量见[输入文件](../files.zh.md#现成的互相关)。

:::{warning}
约定填错会使所有走时偏移四分之一或半个周期，而频散曲线看起来仍然光滑。`swant cc` 会用数据检查约定，不一致时给出 `WARNING`。
:::

## 现成的频散

已经测得台站之间的相速度或群速度时使用，例如由地震测得的长周期频散。

```yaml
dispersion:
  file: curves.csv              # 列名 sta1、sta2、period_s，以及 c_kms（相速度）或 u_kms（群速度）
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

`file` 也可以是 DSurfTomo 的 `surfdata.dat`，同一文件夹中需有 `DSurfTomo.in`。只有群速度时设 `inv.data: group`。设 `dispersion.merge: true` 时，与 SWANT 由噪声测得的值合并；同一台对、同一周期两者都有时取平均，差别写在 `log.txt` 中。

:::{note}
文件中应当是整周数正确的基阶频散。没有波形，SWANT 无法检查这一点。
:::
