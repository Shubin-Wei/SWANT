# 输入与输出文件

中文 | [English](files.md)

## 输入文件

### 台站表

UTF-8 编码的文本文件，第一行为列名，用逗号、制表符或空格分隔。

- **必填：** `station`、`longitude`、`latitude`，经纬度以度为单位。
- **可选：** `network`；`elevation`，以米为单位。记录中有同名台站时，必须给出 `network`。
- **台站搬动过：** 增加 `start` 和 `end` 两列，每个位置一行，写明使用的起止日期（UTC）。各行的时间不能重叠；还在使用的位置，`end` 留空，这时用逗号或制表符分隔。这些台站在结果中按时间顺序命名为 `NET.STA@1`、`NET.STA@2`。

### 只有方位角、没有响应

实测的水平通道方位角写进 StationXML，由 `data.response` 指定；ObsPy 和 MSNoise 也从这种文件取方位。文件里不需要响应：这时 SWANT 只用方向，记录按原样使用。用到的每个通道（含位置码）都要在文件里。方位角从真北起顺时针计；罗盘读数要加上磁偏角（东偏为正）。由表格生成（通道代码和位置码 `""` 改成与记录一致）：

```python
import csv
from obspy.core.inventory import Channel, Inventory, Network, Station

stations = []
for r in csv.DictReader(open("azimuths.csv")):  # network,station,longitude,latitude,azimuth （N 通道的方位角）
    place = dict(latitude=float(r["latitude"]), longitude=float(r["longitude"]), elevation=0.0)
    channels = [
        Channel(code, "", depth=0.0, azimuth=(float(r["azimuth"]) + turn) % 360, dip=0.0, **place)
        for code, turn in (("DPN", 0), ("DPE", 90))
    ]
    stations.append((r["network"], Station(r["station"], channels=channels, **place)))
networks = [Network(n, [s for m, s in stations if m == n]) for n in sorted({n for n, _ in stations})]
Inventory(networks).write("azimuths.xml", format="STATIONXML")
```

### 现成的互相关

只用于[从文件读入互相关](guide/data.zh.md#现成的互相关)（`correlations.folder`）。对文件的要求：

- 每个台对一个文件，一个目录只放一种分量。同一台对的相同文件只用一份；同一台对有两个不同的互相关时停止。
- `evla evlo stla stlo`：程序按位置在 `data.station_file` 中找台站，允许偏差为该台到最近邻台间距离的十分之一；不用文件头里的台名。台站不在表中的文件不用，个数写入日志。表中应保留文件涉及的全部台站，不用的写进 `data.exclude_stations`：表里台站少，允许的偏差就大，缺少的台站可能被认成旁边的台站。
- `b`：第一个采样点的时延（设了 `o` 时从 `o` 起算），且零时延处须有采样点。`b` < 0 为双边；`b` = 0 为单边或折叠后的互相关，两支都用它；此时 `stack.h5` 带属性 `one_sided`，`measurements.h5` 中两侧之差 `side_gap` 为 NaN。这样的文件分不清相反的两个方向：`disp.direction_correction` 会直接报错；`swant sources` 仍能找台阵附近的位置，但 `bands.csv` 中远处噪声的方位 `plane_azimuth_deg` 留空。
- 采样率一致。最短的文件限制 `cc.maxlag_s`。

NoisePy 和 ANCC 的文件符合这些要求。MSNoise 导出的文件头里没有位置和台名，须先补上四个坐标和 `b`，例如用 ObsPy 的 `SACTrace`。

### `swant disp` 的参考文件

- 一维模型（`disp.reference: model`）：深度 km、Vs km/s 两列，深度从 0 开始且严格递增，Vs 为正；逗号或空白分隔，可有表头。
- 三维模型：`swant inv` 的 `vs_model.csv`，先复制到结果文件夹以外。每个台对的参考速度取沿两台连线的平均。一维和三维模型都用 `inv.vp_vs_ratio` 计算相速度（[方法](manual/4_array_spectrum.zh.md)）。
- 曲线（`disp.reference: file`）：两列，频率（Hz）和相速度（km/s），用空格分隔，至少两行，注释以 `#` 开头。两点之间按对数插值，频率范围以外不使用。自己在谱上读出的点也可以写成这种文件。

用 `disp.fj_points` 给出参考点时，日志逐个写明它被移到了谱上的哪个峰。同一频率有几个点时，使用最后一个；`disp.fj_band_hz` 以外的点不使用。

## 输出文件

每一步写一个目录，里面都是同样的四部分：

```text
output/<步骤>/figures/     图，每张有 PNG 和 PDF 两份
output/<步骤>/params.yaml  设置、推导值及依据
output/<步骤>/log.txt      进度、警告、汇总
output/<步骤>/data/        结果：
  1_clean             days/*.h5, psd/*.h5, spectra.csv, station_noise.csv, stations_used.csv, availability.csv,
                      record_index.csv, input_files.csv
  2_cc                stack.h5, days/*.h5, spectrum.csv, spectral_lines.csv, station_days.csv
  3_disp              dispersion.csv, measurements.h5, reference.csv, reference_check.csv,
                      median_vs_reference.csv, two_leg_check.csv, rejections.csv, fj.h5
  4_inv               vs_model.csv, vs_model.nc, start_model.csv, start_fit.csv, residuals.csv, dsurftomo/
  5_orientation       orientation.csv, bands.csv, products.h5
  5_clock             clocks.csv, stations.csv, bands.csv
  5_sources           bands.csv, sources.csv, affected_paths.csv, maps.h5
  5_maps              maps.csv, fit.csv, stations.csv
  5_twostep           vs_model.csv, vs_model.nc, start_model.csv, start_fit.csv, point_residuals.csv, stations.csv
  5_lcurve            lcurve.csv
  5_starts            starts.csv, fits.csv
  5_resolution        resolution.csv, depth_kernels.csv, centre_kernels.h5
  5_checker_<size>km[_waves]  model.csv, recovery.csv
  5_checker_only_<box>, 5_checker_without_<box>  model.csv, recovery.csv, box.csv
  5_azimuthal         model.csv, model.nc, depths.csv, period_maps.csv, residuals.csv, noise.csv,
                      start_model.csv, start_fit.csv, dsurftomo/
  5_joint             vs_model.csv, vs_model.nc, anisotropic_model.csv, anisotropic_model.nc, fit.csv
  5_checker_joint_<size>km  recovery.csv, model_<case>.csv
```

几种情况下还有其他文件：

- 参考来自模型或文件时，`3_disp/data/reference_input_*` 是它的副本；使用 `disp.higher_mode_model` 时，`higher_mode_input_*` 是那个模型的副本。
- 从文件读入互相关时，`2_cc/data/phase_convention.csv` 列出对正负号约定的检查。
- 棋盘检验使用 `--flip-depth` 时，文件夹名加上 `_flip<深度>km`。

`4_inv/data/dsurftomo/` 中是 DSurfTomo 格式的输入文件，可以用原版程序重新计算。

### `1_clean`

`record_index.csv` 列出找到的全部记录和起止时间。`availability.csv` 给出每台每天的有效小时数。

`station_noise.csv` 每个台站一行：有效小时数，互相关频带内的噪声水平（dB，各天的中位数），它与全部台站中位数的差，以及各天之间的离散。日志最多列出五个明显偏离的台站。程序不会自动去掉台站。

### `2_cc`

`station_days.csv` 把每个台每天的互相关与该台其余各天的叠加在面波窗内比较：`similarity` 为各台对的中位数，波形相同时为 1。程序不剔除任何一天。数值低可能是台站移动、仪器停记、时钟误差或当地噪声变化（[用法](guide/correlation.zh.md#有问题的日期)）。不足两天时，文件中只有表头；从文件读入互相关时，不写这个文件。台站移动的距离远小于波长，或大部分时间都在移动后的位置时，看不出来。

### `3_disp`

`two_leg_check.csv` 每个频率一行，给出台对的相位走时与经过中间台的两段走时之和相差多少周（中间台从两端看偏离连线都不超过 1°）。`values` 为接受的速度个数，`checked` 为其中有中间台的个数，不足 10 个时后三列为空；`half_cycle_percent` 为相差半周以上的比例（[方法](manual/4_array_spectrum.zh.md)）。

`fj.h5` 保存参考曲线的谱和拾取。测线的参考沿线变化，或面阵分区取参考时，`local/` 中保存各个位置的谱、拾取和窗长。

### `4_inv`

`vs_model.csv` 每个节点一行：经度、纬度、深度、Vs、相对起始模型的变化 `dvs_percent`（%），以及数据的灵敏度 `dws`（导数加权和，derivative weight sum；0 表示没有数据）。最后一个深度代表它以下的半空间，不参与反演。反演 Love 波时，`vs_kms` 为 Vsh。日志中的网格每个方向多两个节点，它们是不写出的边界。

同一个模型另存为 `vs_model.nc`（NetCDF），坐标轴为 `depth`、`latitude`、`longitude`：

```python
import xarray as xr

model = xr.open_dataset("output/4_inv/data/vs_model.nc")
print(model["vs"].sel(depth=1.0, method="nearest"))
```

GMT 按序号取一个深度，从 0 数起：`gmt grdimage "vs_model.nc?vs[1]" …`。`swant twostep`、`swant joint` 和 `swant azimuthal` 写出同样格式的 NetCDF 文件。

### `5_maps`

`maps.csv` 每个周期、每个节点一行。`sigma_kms` 为由走时离散估计的速度随机误差，估计时以整个台站和台对为单位；其中不含平滑造成的偏差，实际误差更大。

### `5_twostep`

`vs_model.csv` 的列与 `4_inv` 相同。没有反演的节点（在台阵之外，或不足三个周期）Vs 为 `nan`，`dws` 为 0。`point_residuals.csv` 给出每个节点的拟合。

### `5_azimuthal`

`model.csv` 和 `model.nc` 保存 Vsv、各向异性强度（相速度峰到峰变化的一半，%）和快波方向（从北顺时针，0–180°）。`noise.csv` 为没有各向异性的数据反演出的强度，`depths.csv` 为各深度上两者的比较，`period_maps.csv` 为各周期的相速度和各向异性。

### `5_checker_only`、`5_checker_without`

`box.csv` 给出所选范围、其中的节点数和有数据的节点数，以及后者在真实模型和恢复模型中的 Vs 平均变化。

### `5_resolution`

`resolution.csv` 每行一个节点；加 `--errors` 时还有 Vs 的标准差 `sd_percent` 及其组成部分。图的看法见[平均核](guide/resolution.zh.md#平均核)。

### `5_joint`

- `vs_model.csv`：两种波共用一个 Vs 时的模型。
- `anisotropic_model.csv`：Vsv、Vsh、Vsh/Vsv，两者的 Voigt 平均 √((2 Vsv² + Vsh²)/3)，以及各向异性 200 (Vsh − Vsv)/(Vsh + Vsv)（%）。`ratio_*` 各列说明 Vsh/Vsv 能恢复多少、来自哪个深度（[方法](manual/6_inversion.zh.md)）。
- `fit.csv`：每种波、每个周期的相对走时残差，`rms_*` 为均方根，`mean_*` 为平均值（%）；`ratio_*` 为残差平方与该波单独反演时之比。

两个模型文件都有每种波的灵敏度 `dws_*`，0 表示这种波在该节点没有数据。

### 值被剔除的原因

`3_disp/log.txt` 按原因统计被剔除的值。一个值可以有几个原因，每个原因下都计一次。

| 原因 | 含义 |
|---|---|
| `no_data` | 该台对没有互相关 |
| `no_reference` | 该频率没有参考曲线（例如在 `disp.fj_band_hz` 之外） |
| `path_short` | 路径短于 `disp.min_wavelengths`（c）或 `disp.group_min_wavelengths`（U）个波长（c 用参考及实测速，U 用参考相速度） |
| `no_arrival` | 群速度窗内没有到时，或瞬时频率偏离滤波器中心太多 |
| `snr` | 信噪比低于 `disp.snr_min` |
| `cycle_ambiguous` | 定整周数的频率处路径超过 1/(2 `disp.reference_error`) 个波长，或该处群速度偏离参考超过 `disp.group_window` |
| `phase_slip` | 相位递推与预测值相差超过 `disp.slip_cycles` 周，或由相速度推出的群速度与实测不符 |
| `jackknife` | 刀切相对标准差超过 `disp.max_jackknife_rel` 或误差不可估 |
| `short_run` | 所在的连续段短于 `disp.min_points` 个频点 |
| `not_longest_run` | 该台对另有一段更长的合格段（每个台对每种速度只留一段） |
| `tomographic_residual` | 相走时与粗网格平滑慢度图不一致（[手册](manual/5_dispersion.zh.md)） |
| `source_direction` | 噪声方向造成的偏差在这条路径上无法确定（`disp.direction_correction`；[手册](manual/5_dispersion.zh.md)） |

`measurements.h5` 保存全部测量值，包括被剔除的。`reason` 和 `reason_u` 记录相速度和群速度被剔除的原因，0 表示接受。下面的例子列出一个台对在各频率的速度和原因，台站名按文件中 `sta1`、`sta2` 的顺序给出：

```python
import h5py
from swant.dispersion import reason_names

with h5py.File("output/3_disp/data/measurements.h5", "r") as h:
    pairs = list(zip(h["sta1"][:].astype(str), h["sta2"][:].astype(str)))
    q = pairs.index(("SY.Q001", "SY.Q020"))
    for f, c, r, u, ru in zip(h["freqs"][:], h["c"][q], h["reason"][q], h["u"][q], h["reason_u"][q]):
        print("%5.2f Hz  c %.3f %-24s U %.3f %s" % (f, c, " ".join(reason_names(r)), u, " ".join(reason_names(ru))))
```

### 现成的台对频散

**CSV 文件。** 列名为 `sta1,sta2,period_s,c_kms`。可以用 `frequency_hz` 代替 `period_s`；群速度写在 `u_kms` 列。误差 `sigma_kms`、`u_sigma_kms` 和信噪比 `snr` 可以不给。没有数值的地方留空。坐标和距离取自台站表。

**DSurfTomo 的 `surfdata.dat`。** 源行为 `# 纬度 经度 周期序号 波型 速度类型`，其后每行一个接收台：`纬度 经度 速度`。周期序号从 1 开始；波型 2 为瑞雷波，1 为 Love 波；速度类型 0 为相速度，1 为群速度。

**结果。** 与测量值合并时，`3_disp/data/` 中的 `measured_dispersion.csv` 和 `imported_dispersion.csv` 分别保存两部分，`dispersion.csv` 的 `external_c`、`external_u` 两列标出读入的值。只读入时，没有参考曲线和 `measurements.h5`。
