# 教程：从原始记录到三维模型

中文 | [English](tutorial.md)

按顺序运行每一步，检查结果后再继续。以下命令中，`raw` 是波形目录，`stations.txt` 是台站表，`output` 是结果目录。新项目使用新的结果目录。

每步有自己的文件夹，其中 `figures/` 为质控图，`data/` 为结果和下一步的输入，`log.txt` 为进度和警告，`params.yaml` 记录设置、推导值、版本、依赖和完成状态。

## 0. 准备输入和配置

- 垂直分量连续记录，ObsPy 能读的任意格式（如 miniSEED、SAC），目录结构不限。
- 带表头的台站表（CSV 或空白分隔），或 StationXML。例如：

  ```text
  network station longitude latitude elevation
  XX S001 10.12345 0.12345 0
  ```

  台网和台站代码须与记录头一致，台网列可省略。若仪器在测量期间搬迁，添加 `start`、`end` 两列（UTC 日期或 ISO 日期时间，留空表示开放端），每个位置一行。重复代码按时间顺序命名为 `XX.S001@1`、`@2` 等。
- 根据工区地质或已有测量估计的 Rayleigh 波最慢和最快**相速度**（km/s）。

```bash
lant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 2.5 --cores 2
```

将速度范围换成适合工区的值。线状测线设置 `data.array: line`（也可用 init 选项 `--array line`），面状台阵使用默认的 `areal`。

继续前打开 `my.yaml`。

- **REQUIRED（必填）：** 核对输入输出路径及速度范围，示例命令已提供这些值。
- **REVIEW（需核对）：** 核对通道、台阵形式、日期和仪器响应。不同仪器混用时提供响应文件。检查清洗数据量估计和目标频带。降低 `clean.fs_hz` 时，须保证所有原始采样率是其整数倍，且 `cc.fmax_hz` 不超过其 0.4 倍。建议的频率上限是采样限制。检查 `cc.maxlag_s`、`cc.segment_s` 和 `cc.substack_hours`：每个台对需至少三个有效子叠加才能估计刀切误差。
- **ADVANCED（高级）：** 首次运行保留处理默认值。检查后续结果时再考虑调整参考曲线、反演频带、Vp/Vs 和模型网格。`--cores 2` 同时将后续步骤使用的 `cores: 2` 写入配置。省略 `--cores` 时配置保持 `cores: auto`。将 `cores` 设为适合本机的值；不需要在线地形时可设 `plots.relief: null`。

### 没有先验速度测量时

根据地质图估计台阵内最软的场地类型。经典 NEHRP 场地分类（[FEMA 450，2003，§3.5.1](https://www.wbdg.org/FFC/DHS/ARCHIVES/fema450_1.pdf#page=65)）中，A 类（硬岩）、B 类（岩石）、C 类（密实土/软岩）、D 类（硬土）的 Vs30（地表以下 30 m 走时平均剪切波速）下限分别是 1500、760、360、180 m/s。取对应下限乘约 0.9 作为最慢 Rayleigh 波相速度的初估值（分别为 1.35、0.684、0.324、0.162 km/s）。E 类 Vs30 低于 180 m/s，没有正的下限，F 类需场地专项评价，这两类需结合当地浅层速度资料。0.9 是均匀弹性半空间中 Rayleigh 波速与剪切波速之比的近似值（泊松比为 0.25 时为 0.9194，见 [Rayleigh 方程](https://web.ics.purdue.edu/~nowack/geos557/lecture15b-dir/lecture15b.htm)）。Vs30 只是目标波长所对应速度的粗略估计。

最快速度可取上地壳几公里深处结晶岩的 Vs（约 3.3–3.6 km/s）乘 0.9，约为 3.0–3.2 km/s。例如 [Brocher（2005），表 1 和式 6](https://doi.org/10.1785/0120050077) 给出 Vp 为 6.00、6.25、6.50 km/s 时，Vs 分别为 3.27、3.40、3.53 km/s。其 [USGS OFR 2005-1317，式 22](https://pubs.usgs.gov/of/2005/1317/of2005-1317.pdf#page=22) 在 4 km 深的花岗岩中取 Vp = 6.20 km/s。若地质图提示更宽的速度范围，相应放宽初值。

以合成台阵为例：50 台位于 B 类岩石场地，中位最近台距 0.15 km，最长台距 10 km，原始采样率 200 Hz，目标深度约 0.05–1 km。

- 首轮速度取 0.68–3.2 km/s。最长路径需至少容纳两个波长，故相速度测量的低频约为 2 × 3.2 / 10 = 0.64 Hz。考虑 FTAN 高斯滤波器带宽并按 init 规则向下取整：0.64 × (1 − √(ln 2 / 5)) ≈ 0.402 Hz，故取 `cc.fmin_hz: 0.4`。
- 用 z ≈ λ/3 = c/(3f) 估计深度尺度。目标深浅两端对应的频率量级为 0.68/(3 × 0.05) = 4.53 Hz 和 3.2/(3 × 1) = 1.07 Hz。考虑不确定性和滤波器边缘，首轮互相关频带留宽些，取 0.4–10 Hz。10 Hz 时慢端波长为 0.068 km，0.15 km 台距可容纳两个波长，低频则需较长路径。init 日志按 v_slow/(3 fmax) 至 v_fast/(3 fmin) 给出建议互相关频带对应的近似深度范围，修改后的频带对应 0.023–2.67 km。深度敏感核很宽，实际可用频散频带通常比互相关频带窄。
- 取 `clean.fs_hz: 25`（200/8）、`cc.fmax_hz: 10`（0.4 × 25）。按 init 公式，50 台完整记录 5 天，200 Hz 清洗样点需 50 × 5 × 86400 × 200 × 4 字节 ≈ 17.28 GB，25 Hz 需 2.16 GB，为原来的八分之一。首轮可按下文先选几天试算。
- 初始时延建议值 10/(0.6 × 0.68) + 4/0.4 ≈ 34.5 s，向上取整得 `cc.maxlag_s: 40`，由 max(2.5 × 40, 10/0.4) 得 `cc.segment_s: 100`。慢端速度放低会使时延和段长增加，向低频拓宽频带（降低 `cc.fmin_hz`）也会增加二者。按两个波长条件，快端速度放高则使 init 建议的低频边界升高。

对初选数据依次运行下文的清洗、互相关和频散步骤。由 `ccf_sections.png` 到时斜率及 `fj_reference.png` 基阶脊（第 3 节）读出实际速度。修改 `data.velocity_range_kms`，重跑互相关更新图件，再重跑频散。仅改速度范围可复用逐日互相关。如需缩短时延或收窄处理频带，相应修改 `cc.maxlag_s`、`cc.segment_s`、`cc.fmin_hz` 和 `cc.fmax_hz`，再重跑互相关和频散。若改动 `clean.fs_hz`、日期扩大到未清洗的日期或频带扩大到去响应预滤波器平顶之外，先重跑清洗。若只需收窄测量频带，修改 `disp.fmin_hz` 和 `disp.fmax_hz` 后重跑频散即可。

init 日志列出选中的布设时间（台站日数最多的连续日期）、每个 UTC 日有记录的台站数、各建议值及其计算规则。每日台站数和子叠加可用性均根据记录头估计，尚未经过质控；仅有部分日记录的台站也计入当天。

若只用连续 N 个 UTC 日，从逐日台站数中选出连续 N 天、缺台较少的一段，在 `my.yaml` 中修改 `data.start_date` 和 `data.end_date`。起止日期均包含在内，结束日为开始日之后 N − 1 天。例如 `2026-01-10` 至 `2026-01-14` 为五天。缩短日期范围后重新核对 `cc.substack_hours`，确保有足够的重叠记录使每个台对至少有三个有效子叠加。清洗后检查 `availability.csv` 中实际有效的记录时长。完整生成的配置见 [example.yaml](../examples/example.yaml)，各字段解释见[参数](parameters.zh.md)。

## 1. 清洗记录

```bash
lant clean -c my.yaml
```

按台站表匹配记录、放在 UTC 日采样网格上、清洗和低通滤波。缺数仍为缺数。如提供响应文件，则去仪器响应到地面速度。

| 检查 `output/1_clean/` 中的文件 | 判断方法及处理 |
|---|---|
| `figures/stations.png` | 台站表内的所有台站应在预期位置。红色三角表示有清洗数据的台站，空心圆表示未使用的台站。坐标错位时检查坐标，未使用的台站核对日志。 |
| `data/availability.csv`、`log.txt` | 检查有效记录小时数和匹配情况。日志逐个列出未使用的台站、原因及记录索引或清洗涉及的 UTC 日期。若一分钟内没有新的台站日读完，日志列出正在读取的 UTC 日期和台站。排查缺天、时钟、无法读取的文件或多个传感器。按需调整日期或排除持续异常的台站。 |

`data/days/` 中的每日 HDF5 数组及 `data/stations_used.csv` 是互相关的输入。

## 2. 互相关和叠加

```bash
lant cc -c my.yaml
```

每段无缺数记录去趋势，用峰值与台站日各段 RMS 中位数之比筛选（默认阈值 20），保留段加窗、谱白化、互相关。子叠加保留时间信息用于误差估计。

| 检查 `output/2_cc/` 中的文件 | 判断方法及处理 |
|---|---|
| `figures/ccf_sections.png` | 各频带相干到时应随台距增大而远离零时延，大体落在两条速度提示线之间。记录能看到面波的最大台距供 F-J 使用。反复出现的竖条纹可能是窄带干扰；核对谱图和日志的谱线警告。高频远台距信号弱较常见。 |
| `figures/ccf_spectrum.png` | 有数据台对的中位振幅谱（实线）及局部背景（虚线）显示窄谱峰。红色标记为检出的谱线，红色阴影为建议的零增益阻带。确认谱峰相对宽带信号很窄后，将日志给出的 `cc.notch_hz` 建议列表（或从中选取个别谱线）填入 `cc` 节中的 `notch_hz`，再重跑互相关。施加陷波时，蓝色斜线为实际阻带，蓝线为陷波后的中位谱。检查谱峰是否压低、阻带及余弦过渡带外的谱形是否保持，再在 `ccf_sections.png` 中核对面波到时随台距的变化。 |
| `figures/ccf_time_*.png` | 检查示例台对的叠加、各子叠加和累计 SNR。叠加波形上的灰色阴影为正、负时延两支的信号窗，取预期最快和最慢速度的到时之间；蓝色阴影为图中可见的晚时延噪声窗，从最慢到时之后该频带最低频率的两个周期处开始。SNR 采用对称分量，噪声标准差从该起点（不超过 0.85 × `cc.maxlag_s`）算到完整的最大时延。到时稳定且 SNR 增长表明结果具有重复性。排查异常日期、时钟或仪器故障，再考虑排除台站或缩短日期范围。 |
| `figures/noise_direction.png` | 玫瑰图显示各能量传播方向的分支 SNR 中位数（噪声源在反方向）。明显波瓣提示方向性偏差。没有足够长的台对时某些频带可无图。 |
| `log.txt` | 检查台站和台对数、剔段比例和谱线警告。剔段率高时检查波形及该台站的互相关。 |

**何时去掉日期、台站或改分支**：lant 不按互相关的好坏去掉整个台站或整天，下表是按现有输出判断的办法。去掉日期用 `data.start_date`、`data.end_date`，去掉台站用 `data.exclude_stations`，两者都在本步重跑即可，不必重新清洗。

| 现象 | 先看 | 处理 |
|---|---|---|
| 个别台站剔段多：日志 `segments not used ... per station` 一行给出中位数、最大的台站和超过 50 % 的台站 | 该台在 `1_clean/data/availability.csv` 中的逐日小时数，以及含该台的互相关 | 只在个别日子异常时去掉那些天；时钟、仪器或记录重叠这类持续问题，排除该台 |
| 示例台对的累计 SNR 在加入某几天后不再增长，或个别子叠加的到时与其余不同（`ccf_time_*.png`） | 这几天在 `availability.csv` 中的台站数和小时数；日志 `robust stack` 一行的降权比例 | 稳健叠加已压低离群的子叠加。同一批日子在多个台对上都异常时，去掉这些天 |
| 某频带玫瑰图有明显波瓣，各频带方向不同（`noise_direction.png`、日志 `noise direction` 各行） | 该频带两支都有信号的台对是否仍占多数 | 保留 `disp.branch: symmetric`：对称分量同时用两支的能量，方向性偏差两支都改正不了（方法第 8 节）。只有多数台对弱支无信号、对称分量测不出时，才用 `stronger` |
| 相速度与群速度的通过比例差别大（下一步 `rejections.png`） | 两者各自的剔除原因 | 两者分别质控：群速度要求 3 个波长，相速度另有整周数和跳周检查。`inv.data` 默认只用相速度 |
| 某频带在剖面上看不到随台距移动的到时 | 该频带在 `ccf_time_*.png` 中的 SNR | 不必重跑互相关：频散一步会以 `snr` 等原因剔除，反演频段用 `inv.band_hz` 选 |

叠加结果为 `data/stack.h5`，子叠加在 `data/days/*.h5`。所需日期和台站已清洗的情况下，可在本步调整日期及排除台站，复用已有清洗结果。

若需要将互相关交给其他程序，可导出 SAC；若只需重画互相关图，可另存到新目录：

```bash
lant export-sac -c my.yaml -o sac
python -m lant.plotting.cc_figures -c my.yaml -o cc_redrawn
```

## 3. 测量频散

```bash
lant disp -c my.yaml
```

默认由改进 F-J 谱构建参考曲线，然后测量每个台对的基阶相速度和群速度。运行前先看 `2_cc/figures/ccf_sections.png`：`disp.fj_max_distance_km` 只限制参与 F-J 谱的台对，随后的两台法测量仍对全部台对进行（因此日志 `log.txt` 中 F-J 台对数与测量台对数不同）。由于 F-J 积分按台距 r 加权，波已不可见的台距主要增加噪声；将它设为参考最需要的频带里还能看到面波的台距（若高频可见台距短得多导致高频脊模糊，按第 1 条限制 `disp.fj_band_hz` 或改用模型参考）。首次运行保留 `disp.branch: symmetric`。方向性噪声可能使任一分支的结果存在偏差。

按以下顺序检查 `output/3_disp/` 中的结果。

1. **`figures/fj_reference.png`** —— 黑色参考曲线须沿物理上合理的基阶脊。

   ![F-J 参考谱判读示例](figures/fj_guide.png)

   - **识别基阶：** 每个频率上最慢的连续脊是基阶；上方更快的脊是高阶模式（如图 a 的 0.7–2.5 Hz 和图 b 的 0.7–1.5 Hz）。
   - **何时给引导点 `disp.fj_points`：** 若自动拾取跳到高阶，或像测线示例第一部分 0.7 Hz 以下那样滑入低速噪声瓣，在 `disp.fj_points` 中给出基阶脊上的一个或多个 `[frequency_Hz, phase_velocity_km/s]` 点。图上每个红色 `+` 会用短线连到实心圆标出的实际吸附峰，日志 `log.txt` 为每个引导点打印一行，给出吸附到的频率行、峰速度、偏移量及该行候选峰个数（如 `[0.45, 2.6]` 吸附到 0.46 Hz 行的 2.88 km/s，+0.28 km/s，5 个峰中最近）。若吸附到意外的峰或行，把引导点移到基阶脊上清晰的峰附近。
   - **何时限频 `disp.fj_band_hz`：** 若基阶脊在高频变模糊、中断或出现空间假频（如图 b 的 2 Hz 以上，未截断时拾取值上翘），将 `disp.fj_band_hz` 限在清晰频段（如 `[0.32, 2.0]`）。
   - **何时改用 `disp.reference: model`（或 `file`）：** 若 F-J 清晰频段只覆盖测量频带的一部分，先反演清晰频段再用保存的模型作一次模型参考（见下文）；若线状测线存在空间混叠或谱上没有连续基阶脊，用可信的外部一维 Vs 模型（`disp.reference: model`，两列深度和 Vs，单位 km 和 km/s）或手工拾取的参考曲线（`disp.reference: file`，频率 Hz 和相速度 km/s），文件填在 `disp.reference_file` 中。
2. **`figures/phase_curves.png`、`figures/group_curves.png`** —— 目标频带内应有连贯曲线、合理的中位数及足够的台对。偏离参考曲线很大或突然跳变可能表示整周数错误。对照 16–84% 范围及 `data/median_vs_reference.csv`；偏离超过假设的 `disp.reference_error` 是警讯。即使吻合也可能隐藏整周数错误。
3. **`figures/rejections.png`** —— 查看剔除比例。每个频率、每种速度的图中，有互相关的台对各计一次，归入通过或按检查顺序（`lant/dispersion.py` 中 `REASONS` 的顺序）遇到的第一个剔除原因，因此各项比例之和为 100%。日志按所有适用原因计数，同一个剔除值可能计入多项。低频常受路径长度限制，高频受 SNR 限制，整周不确定性和跳周（包括相速度推导出的群速度与实测群速度不一致）限制相速度测量。弄清原因前保留质控阈值。刀切误差缺失或偏大时检查子叠加的时长和质量。
4. **`figures/pair_*.png`** —— 相速度拾取应沿连续相位峰，群速度拾取应沿连贯能量脊。结合波形检查到时窗。

**按台对查剔除原因**：`measurements.h5` 中每个台对、每个频率都存有测量值和剔除原因的位掩码，`lant.dispersion.reason_names` 把掩码换成原因名（为空即通过）。台对的两个台名与 `dispersion.csv` 中的顺序相同。例如：

```python
import h5py
from lant.dispersion import reason_names

with h5py.File("output/3_disp/data/measurements.h5", "r") as h:
    pairs = list(zip(h["sta1"][:].astype(str), h["sta2"][:].astype(str)))
    q = pairs.index(("SY.S001", "SY.S012"))
    for f, c, r, u, ru in zip(h["freqs"][:], h["c"][q], h["reason"][q], h["u"][q], h["reason_u"][q]):
        print("%5.2f Hz  c %.3f %-24s U %.3f %s" % (f, c, " ".join(reason_names(r)), u, " ".join(reason_names(ru))))
```

被剔除的值也照样存着（测不出时为 nan）。原因按检查顺序为：

| 原因 | 含义 |
|---|---|
| `no_data` | 该台对没有互相关 |
| `no_reference` | 该频率没有参考曲线（例如在 `disp.fj_band_hz` 之外） |
| `path_short` | 路径短于 `disp.min_wavelengths`（c）或 `disp.group_min_wavelengths`（U）个波长 |
| `no_arrival` | 群速度窗内没有到时，或瞬时频率偏离滤波器中心太多 |
| `snr` | 信噪比低于 `disp.snr_min` |
| `cycle_ambiguous` | 定整周数的频率处路径超过 1/(2 `disp.reference_error`) 个波长，或该处群速度偏离参考超过 `disp.group_window` |
| `phase_slip` | 相位递推与预测值相差超过 `disp.slip_cycles` 周，或由相速度推出的群速度与实测不符 |
| `jackknife` | 刀切误差超过 `disp.max_jackknife_rel` |
| `short_run` | 所在的连续段短于 `disp.min_points` 个频点 |
| `not_longest_run` | 该台对另有一段更长的合格段（每个台对只留一段） |

**四个频带参数的关系**：

- `cc.fmin_hz`–`cc.fmax_hz` 是谱白化和互相关的频带，改它要重跑 `lant cc`。
- `disp.fmin_hz`–`disp.fmax_hz` 是测量频率；默认由互相关频带向内收（方法第 5 节）。
- `disp.fj_band_hz` 只限定 F-J 参考曲线，但参考之外的频率记为 `no_reference`，相速度和群速度都不测，所以它也限定了能测的频段。每个台对的连续段只能落在参考频段之内，短于 `disp.min_points` 的段被剔除（`short_run`）。整周数在每段的最低频率处由参考确定（方法第 5 节第 6 步）：抬高 `fj_band_hz` 的下端，起点频率随之升高，路径上的波长数增多，超过 1/(2 `disp.reference_error`) 个波长的台对被剔除（`cycle_ambiguous`）。
- `inv.band_hz` 只从 `dispersion.csv` 中选反演用的测量，不改变测量本身，改它不必重跑频散。

**跨次的半周变化**：重跑时日志 `against the previous dispersion.csv` 一行给出两次都接受的相速度中，相走时变化超过半个周期的个数和比例，即整周数变了的值。这些值取决于参考，至少有一次是错的，多出现在长路径和参考改动大的频率。参考的改动有依据时（如引导点纠正了跳到高阶的拾取，或换成更可信的模型参考），以新结果为准。在两个都说得通的参考之间切换就有不少值变动时，说明这些台对的整周数定不准：增大 `disp.reference_error`（假设参考误差更大，只接受更短的路径）或用 `inv.band_hz` 避开这些频率。用三维模型作参考时只更新一次（见下文）。

修改参考设置后重跑频散。`data/dispersion.csv` 包含通过质控的测量（每个台对、频率一行，被剔除的速度留空）；`measurements.h5` 包含测量值及剔除标记；`reference.csv` 记录参考曲线。

若 F-J 参考只覆盖可测频带的一段清晰部分，先反演这段的测量值。为扩展测量频带，保存该次模型的副本，并设置：

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

此处 `reference_model.csv` 为 `output/4_inv/data/vs_model.csv` 的副本，放在配置文件旁。参考曲线正演与反演采用相同材料假设（包括 `inv.vp_vs_ratio`）。以它为参考再测量一次频散，然后重新反演。多次更新模型参考会使接受的测量值偏向模型。

## 4. 反演走时

```bash
lant inv -c my.yaml
```

默认反演相走时。由频散中位数拟合一维起始模型；未指定网格间距或深度节点时自动推导。从频散曲线的可靠部分选择 `inv.band_hz`。若已知浅部地层干燥，可在拟合模型前根据物理依据选择 `inv.vp_vs_ratio`（见[方法第 8 节](methods.zh.md#8-局限)）。

| 检查 `output/4_inv/` 中的文件 | 判断方法及处理 |
|---|---|
| `figures/start_model.png`、`data/start_fit.csv` | 检查中位数拟合及每个周期的台对数。拟合差时检查测量频带、材料属性假设和起始模型。 |
| `figures/residuals.png`、`data/residuals.csv` | 最终模型通常应降低同一批数据的残差 RMS。检查个别周期持续拟合差及覆盖弱的情况。 |
| `figures/paths.png` | 检查路径覆盖范围。线状测线的路径图和深度灵敏度图显示数据能约束的剖面范围。 |
| `figures/slices.png`、`figures/sections.png` | 查看覆盖范围内连贯的结构（线状测线画剖面）。检查 `data/vs_model.csv` 中的偏导数权重和 DWS；DWS 为零的节点无灵敏度。反演日志中的网格节点数（纬度 × 经度）包括固定的外圈边界；`vs_model.csv` 每层只输出内部水平节点，因此日志中的 38 × 38 节点对应 CSV 每层 36 × 36 行。最后一个深度为固定半空间。解释细节前先做下一步分辨率测试。 |

若模型过于粗糙或平滑，可扫描平滑权重：

```bash
lant lcurve -c my.yaml
```

检查 `output/5_lcurve/figures/lcurve.png`。折中曲线拐角处（红圈）的权重为 `inv.weight`（默认 0.15）的候选值；灰色点的残差和粗糙度都大于另一权重，没有收敛，不参与找拐角。检查对应残差，设置权重后重新反演。每个权重需运行一次反演。

## 5. 测试空间分辨率

选择至少为反演日志中水平网格间距两倍的格子尺寸。例如网格间距不大于 0.75 km 时：

```bash
lant checker -c my.yaml --size 1.5
lant checker -c my.yaml --size 3 --flip-depth 0.5
```

测试用起始模型叠加正负交替扰动（默认 ±10%），采用相同的路径和周期，以及真实反演残差估计的噪声。可选的深度反号用于测试垂向分辨率。根据目标结构测试多个尺度。

检查 `output` 下的 `5_checker_*` 文件夹。在 `figures/checker.png` 中逐深度比较输入和恢复图形；`data/recovery.csv` 给出有灵敏度（DWS > 0）节点上恢复图形的相关系数和振幅恢复斜率。测线的统计只计离任一台站不超过半个水平网格间距的节点。恢复差提示该尺度和深度的特征分辨率弱。棋盘恢复良好表明覆盖和正则化能分辨该图形；方向性噪声、高阶面波干扰及整周数错误仍可能使真实模型存在偏差。

### 怎样判断能分辨的深度和尺度

把下面几项放在一起看，任何一项单独都不够：

1. **覆盖**：`paths.png` 和 `vs_model.csv` 的 DWS。DWS 为零的节点没有数据。DWS 是相对量，lant 不设门限；DWS 小的区域在棋盘恢复图上通常也褪色，以棋盘为准。
2. **拟合**：`residuals.csv` 中各周期的方差降低和 `robust_sd_final_s`。个别周期方差降低明显低、剩余离差明显大，说明这些走时彼此不一致或与模型不符，先回到频散检查这一周期。
3. **速度上下限**：日志在有节点顶到 `inv.vs_min_kms` 或 `inv.vs_max_kms` 时给出节点数。这些节点的值是被截断的，不能按数值解释；先查对应深度的数据，再考虑放宽上下限。
4. **棋盘**：至少做两个尺度。逐深度看 `recovery.csv`：相关系数说明异常的位置和符号能否恢复，斜率说明幅度恢复了多少。相关高而斜率低时，异常的位置可信、幅度被低估。

例如面阵示例第二部分（[方法第 9 节](methods.zh.md#9-合成数据上的准确度)），2.5 km 棋盘的相关在 0–0.5 km 为 0.94–0.98，1.5 km 为 0.84，3 km 为 0.63；斜率由地表的 0.82 降到 1.5 km 的 0.33 和 3 km 的 0.11。所以 1.5 km 以浅 2.5 km 大小的异常位置可以解释，1.5 km 处的幅度只恢复约三分之一，3 km 处只能看出大致位置。棋盘只检验路径和正则化：测线示例的棋盘相关为 0.73–0.97，但 0.6–1.5 km 混有高阶的测量值使真实构造的相关只有 0.34–0.39。

## 重跑和故障排查

完成的步骤在 `params.yaml` 中记录输入和设置。前一步改变后依次重跑依赖它的步骤。清洗和互相关会复用符合条件的已完成日期。运行中断时检查 `log.txt` 后重跑。工作进程内存不足时减少 `cores` 后重试。通过[参数](parameters.zh.md)及[方法](methods.zh.md)了解质控阈值和结果所依据的假设。
