# 准备数据

中文 | [English](prepare.md)

SWANT 需要连续记录和一张台站表。`swant init` 读取两者，写出带有建议值的配置文件。

## 记录的来源

**自己的记录。** 把文件放在同一个文件夹中，里面怎样分层都可以，再写一张[台站表](#台站表)。

**公开数据中心的记录。** `swant download` 一次下载记录、仪器响应和台站表：

```bash
swant download -o data --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ \
    --start 2008-10-01 --end 2008-12-31
```

下载的文件夹包含 `swant init` 需要的全部内容。教程[区域台网](tutorials/regional.zh.md#下载)就从这样的数据开始。

**其他程序得到的互相关函数或频散曲线。** 它们可以代替前几步，见[数据](features/data.zh.md)。

## 记录

- **分量。** 瑞雷波用垂直分量，Love 波用两个水平分量。
- **格式。** ObsPy 能读取的格式都可以，例如 miniSEED 和 SAC。
- **时间。** 各台必须在同一时段记录。几公里的密集台阵需要几天到几周，区域台网需要几个月。
- **仪器。** 仪器型号不同时，还需要仪器响应（StationXML、RESP 或 dataless SEED）。

## 台站表

带英文表头的文本文件，UTF-8 编码，用逗号或空格分隔，也可以用 StationXML 文件：

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

坐标以度为单位，高程以米为单位。代码必须与记录头段中的一致。台站代码没有重复时可以省略 `network`，`elevation` 也可以不写。台站搬动过时，写法见[台站表](files.zh.md#台站表)。

## 配置文件

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

按数据的情况加上选项：

- `--velocity 慢 快`：预期的最慢和最快相速度，单位 km/s。密集台阵都应当给出；不给时取 0.15–3.2，最长台间距超过 100 km 时取 2.5–4.5。
- `--array line`：台站排成一条线。
- `--wave love`：测量 Love 波。
- `--channel "*Z"`：记录中有多个通道。
- `--response 文件`：仪器型号不同。

`swant init` 会显示日期、每天的台站数、各项建议值及其理由，以及需要的磁盘空间。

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

完整的配置文件见[参数](parameters.zh.md)，建议值的规则见 [`swant init` 怎样给出建议](init_rules.zh.md)。接下来按[教程](tutorials/regional.zh.md#预处理)运行各步。

```{toctree}
:hidden:

init_rules.zh
```
