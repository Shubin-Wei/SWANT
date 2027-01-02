# 命令

中文 | [English](commands.md)

SWANT 的每一步是一条命令：`swant 命令 -c 配置文件`。`swant 命令 --help` 列出全部选项。

## 主要步骤

| 命令 | 作用 | 结果目录 |
|---|---|---|
| `swant download` | 从公开数据中心下载记录、响应和台站表（[做法](tutorials/regional.zh.md#下载)） | 由 `-o` 指定 |
| `swant example` | 按已知模型合成一个虚构台阵的噪声记录（[做法](tutorials/dense.zh.md)） | 由 `-o` 指定 |
| `swant init` | 写配置文件，并按记录给出推荐值（[做法](prepare.zh.md)） | – |
| `swant clean` | 匹配台站，预处理每日记录并降采样（[做法](tutorials/regional.zh.md#预处理)） | `1_clean` |
| `swant cc` | 计算并叠加台对的互相关（[做法](tutorials/regional.zh.md#互相关)） | `2_cc` |
| `swant disp` | 测量相速度和群速度（[做法](tutorials/regional.zh.md#频散测量)） | `3_disp` |
| `swant maps` | 单个周期的速度图（[做法](features/dispersion.zh.md#相速度图与群速度图)） | `5_maps` |
| `swant inv` | 由走时反演三维 Vs 模型（[做法](tutorials/regional.zh.md#反演)） | `4_inv` |
| `swant twostep` | 由速度图逐点反演 Vs（[做法](features/inversion.zh.md#两步法反演)） | `5_twostep` |
| `swant joint` | 瑞雷波和 Love 波联合反演，得到径向各向异性（[做法](features/inversion.zh.md#径向各向异性)） | `5_joint` |
| `swant azimuthal` | 区域台网的 Vsv 和方位各向异性（[做法](features/inversion.zh.md#方位各向异性)） | `5_azimuthal` |

## 检验模型

| 命令 | 作用 | 结果目录 |
|---|---|---|
| `swant checker` | 棋盘检验（[做法](features/tests.zh.md#棋盘检验)），或检验单个异常（[做法](features/tests.zh.md#单个异常)） | `5_checker_<尺寸>km`、`5_checker_only_…`、`5_checker_without_…` |
| `swant resolution` | 平均核（[做法](features/tests.zh.md#平均核与误差)） | `5_resolution` |
| `swant lcurve` | 比较不同的平滑权重（[做法](features/tests.zh.md#平滑权重)） | `5_lcurve` |
| `swant starts` | 换起始模型再反演（[做法](features/tests.zh.md#起始模型)） | `5_starts` |

## 其他

| 命令 | 作用 | 结果目录 |
|---|---|---|
| `swant orient` | 核对水平通道的方位角（[做法](features/data.zh.md#水平分量的方位)） | `5_orientation` |
| `swant clock` | 检查台站时钟误差（[做法](features/data.zh.md#台站时钟)） | `5_clock` |
| `swant sources` | 找台阵附近的噪声源（[做法](features/correlation.zh.md#台阵附近的噪声源)） | `5_sources` |
| `swant figures` | 重画已完成步骤的图（[做法](#导出与重画)） | – |
| `swant export-sac` | 把叠加后的互相关写成 SAC 文件 | 由 `-o` 指定 |
| `swant check` | 检查安装（[做法](installation.zh.md)） | – |

## 选项说明

进行计算的命令都有 `--cores 个数`：最多使用的核数。不给时使用配置文件中的 `cores`；它为 `auto` 时，使用 80 % 的空闲核。

### `swant example`

`swant example 名称 -o 文件夹` 计算合成噪声记录和台站表，并写出真实模型 `true_model.csv`。

- `quick`：36 个台站，台间距 2 km，一天。用于[第一个例子](installation.zh.md#第一个例子)。
- `dense`：100 个台站，台间距 1.5 km，两天。用于教程[密集台阵](tutorials/dense.zh.md)。
- `line`：81 个台站排成一条线，台间距 0.2 km，两天。用于教程[测线](tutorials/line.zh.md)。

### `swant init`

必须给出 `-o`（要写的配置文件）、`--raw`（记录所在的文件夹）、`--stations`（台站表）和 `--out`（结果文件夹）。用其他程序的互相关函数时，以 `--correlations` 代替 `--raw`。其他选项见[准备数据](prepare.zh.md#配置文件)。

### `swant maps`

`--weight 数值`：平滑权重，不给时使用 `inv.weight`。

### `swant download`

选做；在命令行给出，不写入配置文件。

| 选项 | 默认 | 含义与依据 |
|---|---|---|
| `-o` | 必填 | 存放波形、响应和台站表的目录 |
| `--start`、`--end` | 必填 | 首末 UTC 日期，均包含在内 |
| `--network`、`--station` | 全部 | 代码，逗号分隔，可用通配符 `*`、`?`。台站很多时分几次请求 |
| `--region` | 无 | 西 东 南 北（度）。`--network` 和 `--region` 至少给一个 |
| `--channel` | HHZ, BHZ, MHZ, EHZ, LHZ, HLZ, BLZ, MLZ, ELZ, LLZ, SHZ, DPZ, GPZ, CPZ, EPZ, SPZ | 垂直通道，按优先顺序；每个台取它具有的第一个。地震计代码沿用 ObsPy 批量下载的顺序，另加节点台阵常用的检波器代码（`DPZ` 等） |
| `--wave` | rayleigh | `love`：下载同一仪器的两个水平通道，不下载垂直通道；这时 `--channel` 用 `HH[NE12]` 这样的通配符（默认为上述仪器，顺序相同） |
| `--provider` | EarthScope | 数据中心的 [ObsPy 名称](https://docs.obspy.org/packages/obspy.clients.fdsn.html)或网址，优先的在前 |
| `--list` | 关 | 只列出台站和估计的数据量（按台站一直有记录、压缩数据每个采样 2 字节计；不压缩的数据每个采样 4 或 8 字节，是估计值的 2–4 倍，台站信息里查不到数据中心存的是哪一种） |

数据中心限制请求（HTTP 429）或暂停服务（HTTP 503）时，SWANT 不再向它发请求，其余数据中心照常下载，并为已下载的数据写出台站表，最后给出提示。过一段时间再运行同一条命令，会接着下载剩下的部分。

保留有间断的记录，也保留相距不到 1 km 的台站（ObsPy 默认会舍去）。响应文件包含该通道的全部时期。

### `swant lcurve`

用几个平滑权重分别反演，比较残差和模型的粗糙程度（[方法](manual/6_inversion.zh.md)）。先完成 `swant inv`；用时约为一次反演乘以权重的个数。

`--weights`：要比较的权重，至少三个，默认为 0.02、0.05、0.1、0.2、0.5、1、2。曲线上看不出拐角时，换一组范围更大的值。

### `swant starts`

从另外三个起始模型重复 `swant inv`：整体加快、整体减慢，以及随深度线性增大（[做法](features/tests.zh.md#起始模型)）。用时约为三次反演。

`--change`：加快和减慢的百分数，默认 10。文献中没有统一的取值，这个值是约定的。

### `swant resolution`

计算 `swant inv` 所得模型的平均核（[方法](manual/7_resolution.zh.md)）。

- `--errors`：同时计算 Vs 的标准差和它的各个部分。
- `--nodes 个数`：最多计算多少个节点，默认 500。节点较多时，每个深度都保留，只在水平方向均匀抽取一部分。

所需内存随走时个数的平方增加：2.2 万个走时约需 4 GB，用 10 个核约需 7 分钟。

### `swant checker`

前四个选项中给一个。

- `--size KM`：这一格宽的棋盘，格宽至少为 `swant inv` 网格间距的 2 倍。棋盘只说明所选的格宽能否分辨，应多试几个。
- `--only 西 东 南 北 顶 底`：真实模型只含 `swant inv` 在这个范围（度、km）内的异常，其余为起始模型，用来看这个异常能恢复多少。
- `--without 西 东 南 北 顶 底`：真实模型为 `swant inv` 的模型，但这个范围内换成起始模型，用来看没有异常的地方会不会出现异常。
- `--recover`：真实模型为 `swant inv` 的整个模型。
- `--flip-depth KM [KM ...]`，与 `--size` 合用：图案在每个所给深度以下反号。不给时，面阵不反号，测线按深度节点自动取。
- `--waves`：不论 `inv.travel_times` 怎样设，真实模型的相速度走时都按波计算，格子小于约两个波长时用。结果目录名末尾加 `_waves`。
- `--joint`，与 `--size` 合用：检验 `swant joint`，图案分别放在 Vsv 和 Vsh/Vsv 两者、只放前者、只放后者。两种波都跑完 `swant inv` 后用瑞雷波的配置运行，结果在 `5_checker_joint_<尺寸>km`。

见[方法](manual/7_resolution.zh.md)。

## 从哪一步重跑

改了设置以后，从第一个用到它的步骤跑起，再依次跑后面的步骤。

| 改了什么 | 从哪一步重跑 |
|---|---|
| 记录、台站表、通道、响应、采样率，增加日期或台站 | `swant clean` |
| `cc.*`，减少日期或台站 | `swant cc` |
| 互相关频带超出去响应时保留的频带 | `swant clean` |
| 速度范围、`data.array`、`disp.*`、参考文件 | `swant disp` |
| `inv.*`、起始模型 | `swant inv` |
| 设了 `disp.reference: model` 或 `disp.higher_mode_model` 时的 `inv.vp_vs_ratio` | `swant disp` |
| 棋盘的格宽、反号深度或幅度 | `swant checker` |
| `plots.*` | 不用重跑，用 `swant figures` 重画 |

重跑会替换该步的结果和图。要比较两种设置，换一个 `output_dir`，或先把文件夹复制出去。

输入文件或前面的结果改过以后，后面的步骤会停下，并写明要重跑哪一步。

## 中断后继续

再运行同一条命令即可，`swant clean` 和 `swant cc` 会保留已经完成的日期。一步正常完成时打印 `done in ...`，`params.yaml` 中为 `status: finished`。

只有画图出错时，结果是完整的，之后用 `swant figures` 补画。因内存不足被系统中止时，减小 `cores` 再运行。

## 同时运行两份

只读取同一份结果的步骤可以同时运行，例如格宽不同的两个棋盘检验。要改动正在使用的结果时，这一步不会开始，并写明是哪个程序在用。

## 升级之后

旧版本的结果仍可使用。需要重跑哪一步，见[版本说明](changelog.zh.md)。

## 导出与重画

```bash
swant export-sac -c my.yaml -o sac      # 叠加互相关导出为 SAC
swant export-sac -c my.yaml -o daily --daily --stations NET.A NET.B   # 导出这些台站的每个子叠加
swant figures -c my.yaml                # 重画所有步骤的图
swant figures -c my.yaml --steps inv    # 只重画 swant inv 的图
```

加 `--daily` 时，每个台对一个文件夹，每个子叠加一个文件，以子叠加开始的 UTC 时刻命名（`YYYY-MM-DDTHHMMSS.sac`）。文件的参考时刻为子叠加的开始时刻，`b` 为第一个采样点的时延，`user0` 为段数。测量速度随时间变化的程序（如 [SeisMIC](https://petermakus.github.io/SeisMIC/)）可以读取这些文件。

`plots.*` 设置切片深度、色标范围、地形和图的分辨率。模型和测量结果都是普通表格、NetCDF 和 HDF5 文件，格式见[文件](files.zh.md)，也可以用 [Python 函数](api.zh.md)读取。

## 现成频散

在配置中填 `dispersion.file` 和 `data.station_file`。运行 `swant disp -c my.yaml` 再运行 `swant inv -c my.yaml`。还需从互相关测量时，设 `dispersion.merge: true`，先运行上游步骤。见[现成频散](features/data.zh.md#现成的频散)。
