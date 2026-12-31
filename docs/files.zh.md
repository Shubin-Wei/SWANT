# 输入与输出文件

中文 | [English](files.md)

## 输入文件

### 台站表

必填列为 `station longitude latitude`（经纬度为度），`network`、`elevation`（米）可选。省略台网时，记录中同名台站只能来自一个台网。仪器搬迁时添加 `start`、`end` 两列（UTC 日期或 ISO 日期时间），每一位置一行，时间段不得重叠。开放端留空，使用 CSV 或制表符分隔可保留空字段。同一代码重复出现的台站按时间顺序命名为 `NET.STA@1`、`@2` 等。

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

只用于[从文件读入互相关](gallery/existing_correlations.zh.md)（`correlations.folder`）。对文件的要求：

- 每个台对一个文件，一个目录只放一种分量。同一台对的相同文件只用一份；同一台对有两个不同的互相关时停止。
- `evla evlo stla stlo`：程序按位置在 `data.station_file` 中找台站，允许偏差为该台到最近邻台距离的十分之一；不用文件头里的台名。台站不在表中的文件不用，个数写入日志。表中应保留文件涉及的全部台站，不用的写进 `data.exclude_stations`：表里台站少，允许的偏差就大，缺少的台站可能被认成旁边的台站。
- `b`：第一个采样点的时延（设了 `o` 时从 `o` 起算），且零时延处须有采样点。`b` < 0 为双边；`b` = 0 为单边或折叠后的互相关，两支都用它；此时 `stack.h5` 带属性 `one_sided`，`measurements.h5` 中两侧之差 `side_gap` 为 NaN。这样的文件分不清相反的两个方向：`disp.direction_correction` 会直接报错；`swant sources` 仍能找台阵附近的位置，但 `bands.csv` 中远处噪声的方位 `plane_azimuth_deg` 留空。
- 采样率一致。最短的文件限制 `cc.maxlag_s`。

NoisePy 和 ANCC 的文件符合这些要求。MSNoise 导出的文件头里没有位置和台名，须先补上四个坐标和 `b`，例如用 ObsPy 的 `SACTrace`。

### `swant disp` 的参考文件

- 一维模型（`disp.reference: model`）：深度 km、Vs km/s 两列，深度从 0 开始且严格递增，Vs 为正；逗号或空白分隔，可有表头。
- 三维模型：swant inv 的 `vs_model.csv` 副本，每个台对采用沿直线路径的慢度平均后取倒数作为参考相速度（Levshin & Ritzwoller 2001）。一维与三维模型的正演均采用 `inv.vp_vs_ratio`（[手册](manual/4_array_spectrum.zh.md)）。
- 曲线（`disp.reference: file`）：空白分隔的频率 Hz、相速度 km/s 两列，至少两行，频率唯一且为正、速度为正，注释以 `#` 开头。端点之间按 ln f 对 ln c 插值，端点外不外推。可将人工拾取点保存为此格式。

设置引导点后，日志逐点报告移到的频率行、峰值速度、速度偏移及该行候选峰数。同一行多个点时后一个优先，日志还标明哪些点被覆盖、哪些点在 `disp.fj_band_hz` 之外而没有用。

## 输出文件

每一步写一个目录，里面都是同样的四部分：

```text
output/<步骤>/figures/     图，每张有 PNG 和 PDF 两份
output/<步骤>/params.yaml  设置、推导值及依据
output/<步骤>/log.txt      进度、警告、汇总
output/<步骤>/data/        结果：
  1_clean             days/*.h5, psd/*.h5, spectra.csv, station_noise.csv, stations_used.csv, availability.csv,
                      record_index.csv, input_files.csv
  2_cc                stack.h5, days/*.h5, spectrum.csv, spectral_lines.csv
  3_disp              dispersion.csv, measurements.h5, reference.csv, reference_check.csv,
                      median_vs_reference.csv, rejections.csv, fj.h5
  4_inv               vs_model.csv, start_model.csv, start_fit.csv, residuals.csv, dsurftomo/
  5_orientation       orientation.csv, bands.csv, products.h5
  5_clock             clocks.csv, stations.csv, bands.csv
  5_sources           bands.csv, sources.csv, affected_paths.csv, maps.h5
  5_maps              maps.csv, fit.csv, stations.csv
  5_twostep           vs_model.csv, start_model.csv, start_fit.csv, point_residuals.csv, stations.csv
  5_lcurve            lcurve.csv
  5_starts            starts.csv, fits.csv
  5_resolution        resolution.csv, depth_kernels.csv, centre_kernels.h5
  5_checker_<size>km[_waves]  model.csv, recovery.csv
  5_azimuthal         model.csv, model.nc, depths.csv, period_maps.csv, residuals.csv, noise.csv
  5_joint             vs_model.csv, anisotropic_model.csv, fit.csv
  5_checker_joint_<size>km  recovery.csv, model_<case>.csv
```

采用 model/file 参考时，`3_disp/data/reference_input_*` 保存输入副本；使用 `disp.higher_mode_model` 时，`3_disp/data/higher_mode_input_*` 保存该模型的副本。从文件读入互相关时另有 `2_cc/data/phase_convention.csv`。棋盘使用 `--flip-depth` 时目录另加 `_flip<depth>km` 后缀，多个深度以 `-` 相连。主要数组为 HDF5，表格为 CSV；`swant export-sac` 可导出叠加后的互相关。`4_inv/data/dsurftomo/` 为 DSurfTomo 格式工程。

### `1_clean`

`record_index.csv` 列出找到的全部记录，`start`、`end` 两列为 Unix 秒，另有对应的 UTC 字符串列。`availability.csv` 给出每台每天的有效小时数。

`station_noise.csv` 每个匹配台站一行：有效数据小时数、可算噪声谱的小时数、每日相关频带内噪声水平的中位数（dB）、与全阵中位数的差、跨天的稳健标准差（1.4826 倍中位绝对差，dB，少于两天时留空）。日志最多列出五个偏离全阵中位数超过三倍稳健标准差的台站。不自动剔除台站。

### `4_inv`

日志中的纬度 × 经度节点数包括固定的外圈边界。每层 `vs_model.csv` 只输出内部水平节点（如 38 × 38 对应每层 36 × 36 行）；最后深度为固定半空间。

### `5_resolution`

`resolution.csv` 每行一个节点；加 `--errors` 时还有 Vs 的标准差 `sd_percent` 及其组成部分。图的看法见[平均核](gallery/averaging_kernels.zh.md)。

### `5_joint`

结果在 `5_joint/data`：`vs_model.csv`（一个 Vs）；`anisotropic_model.csv`（Vsv、Vsh、Vsh/Vsv、Voigt 平均 √((2 Vsv² + Vsh²)/3)、各向异性 200 (Vsh − Vsv)/(Vsh + Vsv)，单位 %），两个文件都带每种波的 DWS（`dws_*`，0 表示该波在此节点没有数据），后者还给出 Vsh/Vsv 能收回的份额和所来自的深度（`ratio_*`，[手册](manual/6_inversion.zh.md)）；`fit.csv`（按波、按周期：相对走时残差（预测 − 观测）的均方根 `rms_*` 和平均值 `mean_*`，单位 %；`ratio_*` 为加权均方与该波单独反演之比）。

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

`measurements.h5` 保存全部台对和频率的测量及 `reason`（相速度）、`reason_u`（群速度）位掩码。`reason_names` 将其转换为原因名；通过条件为掩码为 0 且该速度有限。被剔除的测量值仍保存，无法测量时为 NaN。以下为逐台对查询，替换成文件中实际 `sta1`、`sta2` 的名称及顺序：

```python
import h5py
from swant.dispersion import reason_names

with h5py.File("output/3_disp/data/measurements.h5", "r") as h:
    pairs = list(zip(h["sta1"][:].astype(str), h["sta2"][:].astype(str)))
    q = pairs.index(("SY.S001", "SY.S012"))
    for f, c, r, u, ru in zip(h["freqs"][:], h["c"][q], h["reason"][q], h["u"][q], h["reason_u"][q]):
        print("%5.2f Hz  c %.3f %-24s U %.3f %s" % (f, c, " ".join(reason_names(r)), u, " ".join(reason_names(ru))))
```

### 现成的台对频散

CSV 表头为 `sta1,sta2,period_s,c_kms`（也可用 `frequency_hz`、`u_kms`）。可选 `sigma_kms,u_sigma_kms,snr`，空白代表缺值。坐标和距离由台站表确定。DSurfTomo 数据的源行是 `# lat lon period_index wave kind`，接收行是 `lat lon velocity`；波型 2 为瑞雷波、1 为 Love 波，速度类型 0 为相速度、1 为群速度。编号从对应周期表的 1 开始。合并时 `3_disp/data/measured_dispersion.csv` 和 `imported_dispersion.csv` 保存两套输入，dispersion.csv 的可选数值列 `external_c,external_u` 标记反演时明确给定的周期。只读入时另写 `stations_used.csv`，没有波形参考和测量文件。
