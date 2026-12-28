# 命令

中文 | [English](commands.md)

SWANT 的每一步是一条命令：`swant 命令 -c 配置文件`。`swant 命令 --help` 列出全部选项。

## 主要步骤

| 命令 | 作用 | 结果目录 |
|---|---|---|
| `swant download` | 从公开数据中心下载记录、响应和台站表（[做法](tutorial/download.zh.md)） | 由 `-o` 指定 |
| `swant init` | 写配置文件，并按记录给出推荐值（[做法](prepare.zh.md)） | – |
| `swant clean` | 匹配台站，清理每日记录并降采样（[做法](tutorial/clean.zh.md)） | `1_clean` |
| `swant cc` | 计算并叠加台对的互相关（[做法](tutorial/correlate.zh.md)） | `2_cc` |
| `swant disp` | 测量相速度和群速度（[做法](tutorial/dispersion.zh.md)） | `3_disp` |
| `swant maps` | 单个周期的速度分布图（[做法](gallery/velocity_maps.zh.md)） | `5_maps` |
| `swant inv` | 由走时反演三维 Vs 模型（[做法](tutorial/inversion.zh.md)） | `4_inv` |
| `swant joint` | 瑞雷波和 Love 波联合反演（[做法](gallery/radial_anisotropy.zh.md)） | `5_joint` |

## 检验模型

| 命令 | 作用 | 结果目录 |
|---|---|---|
| `swant checker` | 棋盘测试（[做法](gallery/checkerboard.zh.md)） | `5_checker_<尺寸>km` |
| `swant resolution` | 平均核（[做法](gallery/averaging_kernels.zh.md)） | `5_resolution` |
| `swant lcurve` | 比较不同的平滑权重（[做法](gallery/smoothing_weight.zh.md)） | `5_lcurve` |
| `swant starts` | 换起始模型再反演（[做法](gallery/starting_models.zh.md)） | `5_starts` |

## 其他

| 命令 | 作用 | 结果目录 |
|---|---|---|
| `swant orient` | 核对水平通道的方位角（[做法](gallery/azimuths.zh.md)） | `5_orientation` |
| `swant clock` | 检查台站时钟误差（[做法](gallery/clocks.zh.md)） | `5_clock` |
| `swant sources` | 找台阵附近的噪声源（[做法](gallery/noise_sources.zh.md)） | `5_sources` |
| `swant figures` | 重画已完成步骤的图（[做法](#导出与重画)） | – |
| `swant export-sac` | 把叠加后的互相关写成 SAC 文件 | 由 `-o` 指定 |
| `swant check` | 检查安装（[做法](installation.zh.md)） | – |

## 选项说明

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

保留有间断的记录，也保留相距不到 1 km 的台站（ObsPy 默认会舍去）。响应文件包含该通道的全部时期。

### `swant lcurve`

`swant lcurve` 默认扫描 0.02、0.05、0.1、0.2、0.5、1、2 七个平滑权重，自定义 `--weights` 须给出至少三个不同正值。总耗时约为权重数乘一次反演耗时；仅在有已完成且配置匹配的反演后运行。比较 `5_lcurve/figures/lcurve.png` 与 `5_lcurve/data/lcurve.csv`；无拐角时调整扫描范围。原理见[手册](manual/6_inversion.zh.md)。

### `swant starts`

`swant starts` 换三个起始模型，重复 `4_inv` 的反演：整体快、整体慢 `--change`（%，默认 10），以及从地表到半空间的一条直线。其余与 `4_inv` 相同，用时约为三次反演。文献中没有找到统一的取值，10 是 SWANT 取的。见[做法](gallery/starting_models.zh.md)。

### `swant resolution`

`swant resolution` 读取已完成的 `4_inv`。选项：`--nodes N`（默认 500，最多计算的节点数）、`--errors`（另外给出 Vs 的标准差及其各部分，见[手册](manual/7_resolution.zh.md)）。各深度都保留，台阵下方的节点在水平方向均匀抽稀；增加节点对各深度的中位数和耗时影响很小。要求 `inv.damping` > 0，内存中存放一个（走时个数）² × 8 字节的矩阵，21 800 个走时为 3.8 GB。两个示例用 10 核分别耗时 40 秒（11 000 个走时）和 7 分钟（21 800 个走时、81 000 个节点）。原理见[手册](manual/7_resolution.zh.md)。

### `swant checker`

命令的选项：`--size KM`（必填；棋盘只说明所选格子能否分辨，应多试几个尺寸；至少为 `swant inv` 网格间距的 2 倍）、`--flip-depth KM [KM ...]`（图案在每个所给深度以下反号；不给时，面阵不反号，测线按深度节点自动取）、`--waves`（不论 `inv.travel_times` 怎样设，棋盘的相速度走时都按波计算；格子小于约两个波长时用；结果在 `5_checker_<size>km_waves`）、`--joint`（检验 `swant joint`，图案分别放在 Vsv 和 Vsh/Vsv 两者、只放前者、只放后者；两种波都跑完 `swant inv` 后用瑞雷波的配置运行；结果在 `5_checker_joint_<格子>km`）。见[手册](manual/7_resolution.zh.md)。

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
swant figures -c my.yaml                # 重画所有步骤的图
swant figures -c my.yaml --steps inv    # 只重画 swant inv 的图
```

`plots.*` 设置切片深度、色标范围、地形和图的分辨率。模型和测量结果都是普通表格和 HDF5 文件，格式见[文件](files.zh.md)，也可以用 [Python 函数](api.zh.md)读取。

### 现成频散

在配置中填 `dispersion.file` 和 `data.station_file`。运行 `swant disp -c my.yaml` 再运行 `swant inv -c my.yaml`。还需从互相关测量时，设 `dispersion.merge: true`，先运行上游步骤。见[现成频散](gallery/existing_dispersion.zh.md)。
