# 准备数据

中文 | [English](prepare.md)

SWANT 需要连续记录和一张台站表。`swant init` 读取这两样，写出一份带建议值的配置文件。

用 [`swant download`](tutorial/download.zh.md) 下载的记录可以直接用。手里是别的程序算好的互相关时，见[读入现成的互相关](gallery/existing_correlations.zh.md)。

## 记录

- **分量。** 瑞雷波用垂直分量，[Love 波](gallery/love.zh.md)用两个水平分量。
- **格式。** ObsPy 能读的都可以，如 miniSEED、SAC。文件夹结构和文件名不限。
- **时间。** 各台要在同一时段记录。几公里的密集台阵需要几天到几周，区域台网需要几个月。
- **仪器。** 仪器型号不同时，还需要仪器响应（StationXML、RESP 或 dataless SEED）。

## 台站表

带表头的文本文件，用逗号或空格分隔，也可以用 StationXML：

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

坐标以度为单位，高程以米为单位。代码要与记录头段一致。台站代码不重复时可以省略 `network`，`elevation` 可以不写。台站搬动过时，写法见[台站表](files.zh.md#台站表)。

## 配置文件

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

| 选项 | 什么时候用 |
|---|---|
| `--velocity 慢 快` | 知道相速度范围（km/s）时。不写时取 0.15–3.2，最长台对超过 100 km 时取 2.5–4.5 |
| `--array line` | 台站排成一条线 |
| `--wave love` | 测 Love 波 |
| `--channel "*Z"` | 记录里有多个通道 |
| `--response 文件` | 仪器型号不同 |

`swant init` 会显示日期、每天的台站数、各项建议值及其理由，以及所需的磁盘空间。

## 要核对的设置

第一次运行之前，打开 `my.yaml` 核对下面几项，其他的可以不动。

| 设置 | 核对什么 |
|---|---|
| `data.start_date`、`data.end_date` | 这段时间里多数台站有记录；首尾两天都包含在内 |
| `data.velocity_range_kms` | 包含当地的面波速度；范围窄一些，后面各步更快 |
| `clean.fs_hz` | 记录的每个采样率都是它的整数倍，并且不高于目标所需（见下） |
| `cc.fmin_hz`、`cc.fmax_hz` | 包含想用的周期，上限低于 `clean.fs_hz` 的 0.4 倍 |
| `cc.substack_hours` | 每个台对至少有三个子叠加；屏幕上有估计值 |
| `plots.relief` | 地图不要地形时设为 `null` |

**密集台阵。** 建议的采样率由相邻台站的距离推出，可能远高于目标所需，磁盘占用和计算时间也随之增加。波能反映的深度约为波长的三分之一，所以远高于 v/(3z) 的频率没有用处，其中 z 是想看的最浅深度，v 是该处的速度。例如 0.05 km、0.7 km/s 对应约 5 Hz，取 `cc.fmax_hz: 10`、`clean.fs_hz: 25` 就够了。[算例](init_rules.zh.md#算例)给出完整的计算。

[`example.yaml`](../examples/example.yaml) 是一份完整的配置文件。每项设置见[参数](parameters.zh.md)，建议值的规则见 [`swant init` 怎样给出建议](init_rules.zh.md)。

下一步：按[教程](tutorial/clean.zh.md)运行各步。

```{toctree}
:hidden:

init_rules.zh
```
