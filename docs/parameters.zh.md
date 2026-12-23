# 参数

中文 | [English](parameters.md)

配置文件里的每个设置、默认值和依据。带同样注释的模板是 `swant/config_template.yaml`（`swant init` 会写出一份填好的）。"约定"表示取值是一种选择，不是理论或文献给出的值，有理由时就改。

## 配置阅读顺序

模板按处理步骤分组，每组先看与自己的数据有关的设置。下表的默认值与模板一致；“init”表示模板为 `null`，由初始化给建议值。

| 模板标记 | 使用时机 | 重点 |
|---|---|---|
| REQUIRED（必填） | 初始化时提供 | 输出目录、原始记录目录、台站表 |
| REVIEW（需核对） | 首次运行前及每步检查结果时 | 相速度范围（init 默认 0.15–3.2 km/s，首轮频散后按结果调整）、台阵、通道、响应、日期、采样率、频带、时延、段长、子叠加；F-J 参考和距离；反演频带、Vp/Vs、网格及平滑；计算资源 |
| ADVANCED（高级） | 有具体质控或模型依据时 | 互相关叠加、频散处理和质控阈值、反演阻尼及速度限制、绘图 |

## 下载记录（`swant download`）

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

## 必填输入

运行 `swant init` 时需给出新配置文件名、以下三个路径。直接手写配置时，须填入各处理步骤所需的参数（如 `clean.fs_hz` 和互相关的处理频带、时延及段长）。模板中由 init 填写的 `null` 见下表；相对路径以配置文件所在目录为基准。

| 键 | 含义 |
|---|---|
| `output_dir` | 全部结果的文件夹，每步一个子文件夹 |
| `data.raw_dir` | 连续记录的文件夹（ObsPy 能读的任何格式、任何目录结构） |
| `data.station_file` | 带表头的台站表（CSV、制表符或空白分隔），或 StationXML；见下方台站表格式 |

## data

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `velocity_range_kms` | init | 所测面波的预期相速度范围 [慢端, 快端]（km/s）；init 的 `--velocity` 可省略，默认写入 [0.15, 3.2]（Love 波为 [0.15, 3.5]）。手写配置须为 cc 和 disp 提供正的递增范围。依据见下方 |
| `array` | `"areal"` | 台阵布设形式：`areal`（面状台阵：深度切片、两条剖面、二维棋盘）或 `line`（线状测线：沿测线一条剖面、不画深度切片、沿测线的一维棋盘） |
| `wave` | `rayleigh` | `rayleigh`：用垂直通道测 Rayleigh 波；`love`：用两个水平通道合成的横向分量测 Love 波（方法第 5 节）。一次运行测一种波，各用一个 `output_dir`；init 的 `--wave` |
| `channel` | `"*Z"` | （`wave: rayleigh`）垂直分量通道代码（通配符）；同一台站有多组位置码、通道或采样率时，选总记录时长最多的一组，日志列出其余组 |
| `horizontal_channels` | `["*[N1]", "*[E2]"]` | （`wave: love`）第一、第二个水平通道的通配符；两者的位置码、采样率和通道代码（最后一个字母除外）须相同。方位角依次取自 `response`（StationXML）、SAC 头段 `cmpaz`、以 N 或 E 结尾的代码；以 1、2 结尾的代码必须有前两者之一（SEED 没有规定它们的方向）。init 的 `--horizontal FIRST SECOND` |
| `response` | `null` | 响应文件（StationXML、RESP、dataless SEED；文件或文件夹）：去响应到速度，预滤波在 `cc.fmin_hz`–`cc.fmax_hz` 内平坦（因此这时 `swant clean` 也要用到频带）。仪器不全相同时需要；即使台站表已经是 StationXML，也须显式指定含响应的文件；相同仪器相位响应在互谱中相消，谱白化减弱振幅差异（方法第 2 节）。StationXML 里没有响应时只取方位角（见下文） |
| `start_date`、`end_date` | `null` | 第一及最后一个 UTC 日，均包含在内；用来选择连续时间区间。清洗后缩小选择范围可直接重跑 CC |
| `exclude_stations` | `[]` | 不用的台站，清洗和 CC 均使用。填台站结果表的完整名称，如 `["SY.S001", "SY.S012@2"]`，无台网的数字名加引号（`["001"]`） |

### 台站表格式

必填列为 `station longitude latitude`（经纬度为度），`network`、`elevation`（米）可选。省略台网时，记录中同名台站只能来自一个台网。仪器搬迁时添加 `start`、`end` 两列（UTC 日期或 ISO 日期时间），每一位置一行，时间段不得重叠。开放端留空，使用 CSV 或制表符分隔可保留空字段。同一代码重复出现的台站按时间顺序命名为 `NET.STA@1`、`@2` 等。

init 选择台站日数最多的一段连续 UTC 日期，只计至少有两台记录的日子；首尾几天的台站可能很少，见逐日台数。逐日计数的分母为该布设中匹配记录的台站数。记录头估计包含部分日记录，清洗后再查实际有效小时数。读取记录头的剩余时间按已完成文件的总字节数估计；`record_index.csv` 的 `start`、`end` 为 Unix 秒，另有 UTC 字符串列。若需选 N 天，改上述两个日期，结束日为开始日之后 N−1 天（如 2026-01-10 至 2026-01-14 为五天）；仅能选择连续范围。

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

### 初始速度范围的依据

根据地质图估计台阵内速度较低的场地类型。经典 NEHRP 场地分类（[FEMA 450，2003，§3.5.1](https://www.wbdg.org/FFC/DHS/ARCHIVES/fema450_1.pdf#page=65)）中，A 类（硬岩）、B 类（岩石）、C 类（密实土/软岩）、D 类（硬土）的 Vs30（地表以下 30 m 走时平均剪切波速）下限分别是 1500、760、360、180 m/s。取对应下限乘约 0.9 作为 Rayleigh 波相速度下限的初估值（分别为 1.35、0.684、0.324、0.162 km/s）。E 类 Vs30 低于 180 m/s，没有正的下限，F 类需场地专项评价，这两类需结合当地浅层速度资料。0.9 是均匀弹性半空间中 Rayleigh 波速与剪切波速之比的近似值（泊松比为 0.25 时为 0.9194，见 [Rayleigh 方程](https://web.ics.purdue.edu/~nowack/geos557/lecture15b-dir/lecture15b.htm)）。Vs30 只是目标波长所对应速度的粗略估计。

速度上限可取上地壳几公里深处结晶岩的 Vs（约 3.3–3.6 km/s）乘 0.9，约为 3.0–3.2 km/s。例如 [Brocher（2005），表 1 和式 6](https://doi.org/10.1785/0120050077) 给出 Vp 为 6.00、6.25、6.50 km/s 时，Vs 分别为 3.27、3.40、3.53 km/s。其 [USGS OFR 2005-1317，式 22](https://pubs.usgs.gov/of/2005/1317/of2005-1317.pdf#page=22) 在 4 km 深的花岗岩中取 Vp = 6.20 km/s。若地质图提示更宽的速度范围，相应放宽初值。

最远台对超过 100 km 时，init 改取 2.5–4.5 km/s：这样的台阵测的是 50 km 以上的长波，反映整个地壳和上地幔；慢端若仍取 0.15 km/s，互相关时延会长达数小时。100 km 为约定值。

其他情况 init 默认取 0.15–3.2 km/s（参考 D 类 Vs30 下限与结晶上地壳约 3.5 km/s 的 Vs，各乘 0.9 后取近似界限）。默认范围的慢端可能使首轮相关时延窗、段长和磁盘量增大。首轮频散后结合 `ccf_sections.png`、`fj_reference.png` 和代表台对的群波包，有依据时再调整；同时保留慢群到时和晚时延噪声窗。

测 Love 波（`--wave love`）时，init 用同样的剪切波速，但不乘 0.9：0.15–3.5 km/s；最远台对超过 100 km 时为 2.5–4.8 km/s。Love 波的速度介于各层中最低的剪切波速与下伏介质的剪切波速之间。

## correlations（代替第 1 步）

只在读入现成的互相关时用，原理见[方法第 3 节](methods.zh.md#读入现成的互相关correlationsfolder)。`swant init` 用 `--correlations 目录` 代替 `--raw 目录`；填好 `convention` 后从 `swant cc` 开始。`cc` 一节只有 `fmin_hz`、`fmax_hz`、`maxlag_s`、`max_distance_km`、`notch_hz` 起作用。

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `folder` | `null` | SAC 文件所在目录，可有多层子目录：ZZ；`wave: love` 时为 TT。`null`：由 `data.raw_dir` 的记录计算互相关 |
| `folder_rr` | `null` | `wave: love` 时 RR 互相关的目录，F-J 参考曲线要用；TT、RR 缺一个的台对不用。`null`：`disp.reference` 须设为 `model` 或 `file` |
| `convention` | 必填 | 文件里存的是什么：`C`（互相关）、`minus_C`、`dC/dt` 或 `minus_dC/dt`（经验格林函数，Yao et al. 2006）。程序用数据核对，不符时给出 WARNING，但不自动改 |
| `positive_lag` | `evla_to_stla` | 正时延的波往哪边走；相反时写 `stla_to_evla`。只决定 `noise_direction.png` 的方向和哪一支叫正支，速度不变 |

对文件的要求：

- 每个台对一个文件，一个目录只放一种分量。同一台对的相同文件只用一份；同一台对有两个不同的互相关时停止。
- `evla evlo stla stlo`：程序按位置在 `data.station_file` 中找台站，允许偏差为该台到最近邻台距离的十分之一；不用文件头里的台名。台站不在表中的文件不用，个数写入日志。
- `b`：第一个采样点的时延（设了 `o` 时从 `o` 起算），且零时延处须有采样点。`b` < 0 为双边；`b` = 0 为单边或折叠后的互相关，两支都用它。
- 采样率一致。最短的文件限制 `cc.maxlag_s`。

NoisePy 和 ANCC 的文件符合这些要求。MSNoise 导出的文件头里没有位置和台名，须先补上四个坐标和 `b`，例如用 ObsPy 的 `SACTrace`。

## clean（第 1 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `fs_hz` | init | 清洗后的采样率（Hz），所有原始采样率须能整数倍抽取到该值；降低采样率可节省磁盘和时间，同时保证 `cc.fmax_hz` ≤ 0.4 fs |

建议采样率取每个原始采样率均能整数倍抽取到的整数采样率中，0.4 倍不低于 2 v_fast /（最近台距的中位数）×（1 + √(ln 2 / 5)）的最低一个：在这个频率上，速度取快端时相邻台站也相距两个波长（与由最长台距定 `cc.fmin_hz` 是同一个条件），频率再高不会有新的台对加入测量。都达不到时取其中最高的；目标更浅、且高频互相关仍相干时可以调高。没有共同的整数采样率时，若每个原始采样率均为最低采样率的整数倍则取后者，否则 init 停止（先整理或重采样输入）。清洗在读任何一天之前报告不满足整数抽取的台站。估计清洗数组大小为台站日数 × 86400 × fs × 4 字节。

## cc（第 2 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `fmin_hz` | init | 互相关频带下限（Hz），按最长台距、快端速度及滤波器宽度建议（见下文） |
| `fmax_hz` | init | 互相关频带上限（Hz），不超过 0.4 × `clean.fs_hz`，建议值向下取到 3 位有效数字。实际可测频率见频散结果 |
| `maxlag_s` | init | 最大相关时延（s），到时窗须包括慢群到时及其后的噪声 |
| `segment_s` | init | 段长（s），须大于时延的两倍（换算采样点后也须满足），至少覆盖频带下限的两个周期，且频带内至少有三个 FFT 频点 |
| `substack_hours` | 24 | 子叠加长度（h），为 24 的整数因子。默认刀切质控每台对需至少三有效组，init 可建议更短组长 |
| `max_distance_km` | `null` | 只计算这一距离以内的台对。每天只读取入选台对涉及的台站，没有入选台对的日期跳过 |
| `notch_hz` | `null` | 从叠加互相关中零相位陷波去掉的窄带干扰，`[[f_Hz, 半宽_Hz], ...]`；`null`：不陷波。按 `swant cc` 日志中的建议中心频率和半宽填写，核对 `figures/ccf_spectrum.png`；每条谱线由用户决定是否去掉。 |
| `overlap` | 0.5 | 段的重叠（Welch 平均；Seats et al. 2012） |
| `max_over_std` | 20 | 去趋势后的最大绝对振幅超过该台站日去趋势后非零残差段 RMS 中位数这么多倍的段不用（NoisePy，Jiang & Denolle 2020）。0 关闭峰值筛选。始终剔除缺数段和去趋势后残差全零的段。日志按台站给出无缺数段中没用上的比例 |
| `stack_method` | `robust` | 子叠加的叠加方式：`robust`（每个子叠加一个 Huber 权重，Huber 1981；Pavlis & Vernon 2010：受干扰的一天或一小时权重降低，波形不变；无降权时与 `linear` 相同）或 `linear`（全部段的平均，Bensen et al. 2007）。见方法第 3 节 |

白化及谱线检测公式见[方法第 3 节](methods.zh.md#3-互相关与叠加swant-cc)。

### 初始化计算规则

- 低频边界：最长台对 r_max 容纳快端速度 v_fast 的两个波长时，f = 2 v_fast / r_max（两台法远场，Bensen et al. 2007；Luo et al. 2015）。考虑高斯滤波器半增益宽度，乘 1 − √(ln 2/5)，向下取至 1、1.5、2、3、4、5、7.5 × 10^k Hz（反演频率用的整齐数）。
- 高频边界：建议 0.4 × 建议采样率，向下取三位有效数字（抗混叠低通截止于 0.8 倍奈奎斯特频率）。结合信噪比、剔除情况及目标带宽调整频带与采样率。
- 时延与段长：r_max / (0.6 v_slow) + 4 / fmin 给出建议时延（0.6 为群速度慢端的经验系数，四周期留作晚时延噪声窗）；段长按 max(2.5 maxlag, 10 / fmin) 建议，两者均向上取至上述整齐数序列。
- 子叠加：中位重叠台对同时记录满三天时建议 24 h，否则选中位重叠台对预计达到三组的最长子叠加（至少 1 h）。若所有台对的估计重叠时间都不足 3 h，init 停止。日志列出不同组长预计不足三组的台对数和子叠加体积。较短组长有利于保留时间覆盖较短的台对，较长组长节省存储。

### 计算建议值的算例

以合成台阵为例：50 台位于 B 类岩石场地，中位最近台距 0.15 km，最长台距 10 km，原始采样率 200 Hz，目标深度约 0.05–1 km。

- 首轮速度取 0.68–3.2 km/s。最长路径需至少容纳两个波长，故相速度测量的低频约为 2 × 3.2 / 10 = 0.64 Hz。考虑 FTAN 高斯滤波器带宽并按 init 规则向下取整：0.64 × (1 − √(ln 2 / 5)) ≈ 0.402 Hz，故取 `cc.fmin_hz: 0.4`。
- 用 z ≈ λ/3 = c/(3f) 估计深度尺度。目标深浅两端对应的频率量级为 0.68/(3 × 0.05) = 4.53 Hz 和 3.2/(3 × 1) = 1.07 Hz。考虑不确定性和滤波器边缘，首轮互相关频带留宽些，取 0.4–10 Hz。10 Hz 时慢端波长为 0.068 km，0.15 km 台距可容纳两个波长，低频则需较长路径。init 日志按 v_slow/(3 fmax) 至 v_fast/(3 fmin) 给出建议互相关频带对应的近似深度范围，修改后的频带对应 0.023–2.67 km。深度敏感核很宽，实际可用频散频带通常比互相关频带窄。
- 取 `clean.fs_hz: 25`（200/8）、`cc.fmax_hz: 10`（0.4 × 25）。按 init 公式，50 台完整记录 5 天，200 Hz 清洗样点需 50 × 5 × 86400 × 200 × 4 字节 ≈ 17.28 GB，25 Hz 需 2.16 GB，为原来的八分之一。首轮可先选覆盖较好的几天试算。
- 初始时延建议值 10/(0.6 × 0.68) + 4/0.4 ≈ 34.5 s，向上取整得 `cc.maxlag_s: 40`，由 max(2.5 × 40, 10/0.4) 得 `cc.segment_s: 100`。慢端速度放低会使时延和段长增加，向低频拓宽频带（降低 `cc.fmin_hz`）也会增加二者。按两个波长条件，快端速度放高则使 init 建议的低频边界升高。

实际可解释深度须由频散质控及反演检验确定。若 init 提示建议频带过窄，核对最大台距、原始采样率与工区速度范围。指定较宽范围的代价可用实测台阵的建议值看出：最大台距约 19 km、快端 3.2 km/s 时，慢端 0.15 与 0.8 km/s 分别给出 300/750 s 和 75/200 s 的时延/段长。

默认刀切质控下，所有子叠加总数不足三组，disp 停止；每台对覆盖不足时其误差无法估计。优先增加记录覆盖或缩短 `cc.substack_hours` 后重跑 cc。`disp.max_jackknife_rel: null` 可关闭该误差筛选，少于三有效组的台对仍无重复性误差估计。

## disp（第 3 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `fmin_hz`、`fmax_hz` | `null` | 测量频带（Hz）；默认由互相关频带向内收至滤波器半增益点在带内。按 1-2-5 网格测量；频率网格及反演抽频规则见[方法第 5–6 节](methods.zh.md#5-两台法相速度和群速度swant-disp-后半) |
| `reference` | `fj` | `fj`（本台阵 F-J 谱）、`model`（一维或三维 Vs 模型）、`file`（相速度曲线）；所有模式均绘制 F-J 谱，见[方法第 4 节](methods.zh.md#4-参考曲线swant-disp-前半) |
| `reference_file` | `null` | model/file 的输入文件，格式见下文。须在 `output_dir` 之外；修改文件或模型参考使用的 `inv.vp_vs_ratio` 后需重跑 disp |
| `fj_band_hz` | `null` | F-J 拾取的频段（`null`：全部测量频率；有引导点时先在全频带追踪再截取）；用 F-J 作参考时也限制可测频率。收窄低频端会影响整周数锚定条件（方法第 5 节） |
| `fj_max_distance_km` | `null` | 用于 F-J 谱的台距上限（km，`null`：所有有数据的台对）；需至少两个不同台距。两台法仍对全部有数据的台对测量。积分和混叠见[方法第 4 节](methods.zh.md#4-参考曲线swant-disp-前半) |
| `fj_points` | `null` | 基阶脊引导点，格式为 `[[频率_Hz, 相速度_km/s], ...]`，单点也用双层列表。所有点共同约束一条脊，脊连续时可只用一点；吸附日志说明见下文 |
| `fj_window_wavelengths` | 4 | 仅测线：窗口长为这么多个波长、沿测线移动，由窗内 F-J 谱得到每个台对自己的参考；不小于 1，`null` 为全台阵一条曲线。见 [方法第 4 节](methods.zh.md#测线的局部参考) |
| `fj_smoothness` | 10 | 自动拾取时每个相邻速度差平方的惩罚系数（速度用 km/s）。0 恢复逐频率最大值。`fj_points` 优先 |
| `fj_method` | `mfj` | F-J 变换核函数：`mfj`（改进 F-J，采用第一类零阶汉克尔函数 H₀⁽¹⁾，Xi et al. 2021，抑制交错假脊）或 `fj`（经典 J₀ 变换，Wang et al. 2019） |
| `alpha_mode` | `wavelength` | 高斯滤波器宽度 α：`wavelength`（先按路径波长数的平方根缩放，隔离后按波长数线性缩放，范围 5–50）或 `distance`（EGFAnalysisTimeFreq 台距插值表） |
| `phase_match_isolate` | `true` | 两遍法 AFTAN 相位匹配时域隔离：在测量 U 和 c 前先做一次相位均衡与时域加窗，隔离基阶面波（Levshin & Ritzwoller 2001） |
| `branch` | `symmetric` | 测哪一侧的时延：`symmetric`，正时延与反转后的负时延的平均（Bensen et al. 2007）；`stronger`，每个台对用信噪比较高的一支（Yang & Ritzwoller 2008），只作为噪声极端来自一侧、剩下台对很少时的备选（看 `2_cc/figures/noise_direction.png` 和日志的 `branches` 行）。它消除不了噪声与路径成 θ 角入射造成的 1/cos θ 偏快 |
| `group_window` | 0.3 | 设 w 为该值，主脊搜索范围为 max(0.5, 1−2w) 到 1+w 倍参考群速度（默认 0.5–1.3 倍）；超出 ±w 有罚项，定整周数处须在 ±w 内。刀切群到时用以全叠加到时为中心的对称窗。 |
| `snr_min` | 10 | 到时的最低信噪比（Bensen et al. 2007；Lin et al. 2008；EGFAnalysisTimeFreq（Yao et al. 2006）用 5）。用局部参考的测线可试 5 |
| `min_wavelengths` | 2 | 相速度 c 的最短路径（波长数，先按参考 c 检查，再按实测 c）（EGFAnalysisTimeFreq 的默认值，其手册按远场表达式给 2–3；Bensen et al. 2007：3；Luo et al. 2015：1–2） |
| `group_min_wavelengths` | 3 | 群速度 U 的最短路径（按参考相速度计算波长）（Bensen et al. 2007 第 5 节） |
| `max_jackknife_rel` | 0.02 | 刀切标准差与 c 之比的上限，群速度为与 U 之比，用于检验时间重复性（约定；`null` 为不用） |
| `reference_error` | 0.1 | 参考曲线最大误差的假定值；只在路径不超过 1/(2 × 此值) 个波长处确定整周数（理论：分支间距的一半） |
| `slip_cycles` | 0.3 | 相位跳动超过这么多周时曲线结束（AFTAN） |
| `tomographic_qc` | `true` | 相速度空间一致性质控：每个频率拟合平滑慢度图，剔除偏离残差中位数超过 3 倍稳健标准差（1.4826 × 绝对中位差）的测量，再取最长连续段；路径少于 10 条或参与拟合节点数不少于路径数时跳过（Bensen 等 2008，见方法第 5 节）；`false` 关闭 |
| `direction_correction` | `false` | 面状台阵：`true` 由互相关估计噪声能量随方位的分布，并从 c 中扣除其偏差（Yao & van der Hilst 2009，见方法第 5 节）；一个频率至少需要 90 个被接受的台对；群速度不做改正 |
| `min_points` | 6 | 接受曲线的最少连续频点数（约定） |

### 参考文件

- 一维模型（`disp.reference: model`）：深度 km、Vs km/s 两列，深度从 0 开始且严格递增，Vs 为正；逗号或空白分隔，可有表头。
- 三维模型：swant inv 的 `vs_model.csv` 副本，每个台对采用沿直线路径的慢度平均后取倒数作为参考相速度（Levshin & Ritzwoller 2001）。一维与三维模型的正演均采用 `inv.vp_vs_ratio`（方法第 4 节）。
- 曲线（`disp.reference: file`）：空白分隔的频率 Hz、相速度 km/s 两列，至少两行，频率唯一且为正、速度为正，注释以 `#` 开头。端点之间按 ln f 对 ln c 插值，端点外不外推。可将人工拾取点保存为此格式。

设置引导点后，`fj_reference.png` 红色加号表示输入、实心圆为吸附峰，连线标明偏移；日志逐点报告频率行、峰值速度、速度偏移及该行候选峰数。同一行多个点时后一个优先，日志还标明是否被覆盖或在拾取频带之外。例如原测线引导点 [0.45, 2.6] 对应 0.46 Hz 行、2.88 km/s（+0.28 km/s，5 个峰中最近）。

### 频散诊断

`rejections.png` 按固定显示顺序给每个有互相关的台对、频率和速度类型归入一个首个剔除原因或通过，比例之和为 100%；日志统计全部适用原因，同一值可出现多次。完整的原因名及含义如下。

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
| `tomographic_residual` | 相走时与粗网格平滑慢度图不一致（方法第 5 节） |
| `source_direction` | 噪声方向造成的偏差在这条路径上无法确定（`disp.direction_correction`；方法第 5 节） |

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

## inv（第 4 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `data` | `phase` | 反演的走时：`phase`、`group` 或 `both`（`3_disp/data/dispersion.csv` 里的相速度和/或群速度，波型由 `data.wave` 定；Love 波得到 Vsh，见 methods 第 6 节） |
| `band_hz` | `null` | `[lo, hi]` Hz：只反演 `3_disp/data/dispersion.csv` 中这个频段的测量值，例如去掉台对很少、会把深度节点拉到数据分辨不了的深度的频率（看 `4_inv/data/start_fit.csv` 中每个周期的台对数和棋盘测试）；`null`：全部 |
| `vp_vs_ratio` | `null` | 正演用的 Vp / Vs（起始模型、反演、棋盘测试、`swant disp` 的模型参考）；`null`：Brocher（2005），Vs 为 0.25–0.4 km/s 时 Vp/Vs 约为 4.2–5.7，相当于含水沉积；浅部是干的时设定（例如 1.8）；该比值至少为 √2（泊松比非负），用于整个模型；密度仍按 Brocher（方法，局限） |
| `grid_km` | `null` | 水平节点间距；`null`：反演频带内全部实测相速度波长（仅群速度反演时用群速度）中位数 / 3，向下取到 1、1.5、2、3、4、5、7.5 × 10^k（横向分辨率约一个波长，至少用三个节点采样） |
| `depths_km` | `null` | 深度节点；`null`：用反演所选周期的中位速度算波长（相速度优先，仅群速度反演时用群速度）；从 0 起步长 max(最短波长/4, 深度/4)，到超过最长波长一半为止（Foti et al. 2018 第 4.2.3 节），取整齐的深度（见方法说明）；最后一个节点是固定半空间 |
| `start_model_file` | `null` | `depth_km Vs_km/s`，从 0 起深度严格递增、Vs 为正，覆盖最深反演节点；`null`：对所用数据的中位数曲线做一维反演。指定文件时 `start_fit.csv` 的起始预测速度列为空。Love 波宜用同一台阵瑞雷波的起始模型，并把其中的深度填到 `depths_km`（方法第 6 节） |
| `weight` | 0.15 | 无量纲平滑权重，按三分之一中位波长归一化、与网格间距无关；越大越平滑。通过 `swant lcurve` 和分辨率检验选择；与 DSurfTomo 原版权重的关系及公式见方法第 6 节 |
| `iterations` | 20 | 三维反演最多迭代次数；收敛后提前结束（日志写明怎样结束，见方法第 6 节） |
| `damping` | 0.03 | 相对速度扰动向起始模型的阻尼（与 `weight` 同为无量纲），使没有射线的节点留在起始模型附近。约定 |
| `outlier_mad` | 3 | 各周期相对残差的 Huber IRLS 阈值 k × 1.4826 MAD，相速度和群速度分开（Leys et al. 2013：3 为"非常保守"；不足 20 条时合并同类相邻周期，MAD 为零时权重为 1） |
| `vs_min_kms`、`vs_max_kms` | `null` | Vs 上下限；`null`：起始模型最慢 Vs 的 0.6 倍（向下取整）和最快的 1.4 倍（向上取整）（约定）。每次更新都截断到上下限内；日志报出最终停在上下限上的反演节点数 |

### 网格及平滑权重扫描

日志中的纬度 × 经度节点数包括固定的外圈边界。每层 `vs_model.csv` 只输出内部水平节点（如 38 × 38 对应每层 36 × 36 行）；最后深度为固定半空间。

`swant lcurve` 默认扫描 0.02、0.05、0.1、0.2、0.5、1、2 七个平滑权重，自定义 `--weights` 须给出至少三个不同正值。总耗时约为权重数乘一次反演耗时；仅在有已完成且配置匹配的反演后运行。比较 `5_lcurve/figures/lcurve.png` 与 `5_lcurve/data/lcurve.csv`；无拐角时调整扫描范围。原理见[方法第 6 节](methods.zh.md#6-三维反演swant-inv)。

### 平均核

`swant resolution` 读取已完成的 `4_inv`，只有一个选项 `--nodes`（默认 500），即最多计算的节点数：各深度都保留，台阵下方的节点在水平方向均匀抽稀；增加节点对各深度的中位数和耗时影响很小。要求 `inv.damping` > 0，内存中存放一个（走时个数）² × 8 字节的矩阵，21 800 个走时为 3.8 GB。两个示例用 10 核分别耗时 40 秒（11 000 个走时）和 7 分钟（21 800 个走时、81 000 个节点）。原理见[方法第 7 节](methods.zh.md#平均核swant-resolution)。

## joint（`swant joint`）

写在瑞雷波的配置里；两种波都要先跑完 `swant inv`，`inv.data` 为 `phase`，`data.array` 和 `inv.vp_vs_ratio` 相同。网格、深度节点、起始模型、Vs 的平滑、阻尼、上下限和迭代次数都用瑞雷波的 `inv`。见[方法第 6 节](methods.zh.md#瑞雷波与-love-波联合反演swant-joint)。

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `love_config` | `null` | 同一台阵 Love 波的配置文件（`data.wave: love`，另用一个 `output_dir`）；相对路径从本文件所在的文件夹算起。只有 `swant joint` 需要 |
| `gamma_weight` | 0.15 | Vsh/Vsv 的无量纲平滑权重，含义同 Vs 的 `inv.weight`。在两套误差很小的合成台阵上，取 0.05–0.3 时 Vsh/Vsv 误差中位数相差不到 0.5 个百分点；两种波互相矛盾时，它与 `inv.weight` 之比决定异常的强弱，两个权重都要换几个值看（方法第 6 节） |
| `gamma_damping` | 0.03 | 把 Vsh/Vsv 拉向 1 的阻尼。一维算例中真实各向异性为 10 %，最深节点在阻尼 0.03 时保留 9 %，0.1 时 4 %，0.3 时 1.5 % |

结果在 `5_joint/data`：`vs_model.csv`（一个 Vs）；`anisotropic_model.csv`（Vsv、Vsh、Vsh/Vsv、Voigt 平均 √((2 Vsv² + Vsh²)/3)、以百分数表示的各向异性 2 (Vsh − Vsv)/(Vsh + Vsv)），两个文件都带每种波的 DWS（`dws_*`，0 表示该波在此节点没有数据）；`fit.csv`（按波、按周期：相对走时残差（预测 − 观测）的均方根 `rms_*` 和平均值 `mean_*`，单位 %；`ratio_*` 为加权均方与该波单独反演之比）。

## checker

命令的选项：`--size KM`（必填；棋盘只说明所选格子能否分辨，应多试几个尺寸；至少为 `swant inv` 网格间距的 2 倍）、`--flip-depth KM`（该深度以下图案反号）、`--joint`（检验 `swant joint`，图案分别放在 Vsv 和 Vsh/Vsv 两者、只放前者、只放后者；两种波都跑完 `swant inv` 后用瑞雷波的配置运行；结果在 `5_checker_joint_<格子>km`）。见[方法第 7 节](methods.zh.md#7-分辨率检验swant-checker)。

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `amplitude` | 0.1 | 起始模型的 ±10 %；加 `--joint` 时 Vsh/Vsv 也在 1 上下变化 10 %（Hu, Yao & Huang 2020 的各向异性为 8 %），两者相同，串扰可直接读成份额 |
| `noise` | `auto` | 按周期和速度类型取三维模型剩余残差的稳健标准差（1.4826 MAD，s）（Rawlinson & Spakman 2016：噪声与数据相当）；加 `--joint` 时取每种波单独反演的残差；或给秒数 |

## plots、cores

图中显示的最高频率不超过 1 Hz（周期都在 1 s 以上）时，坐标轴、标题和标注改用周期，与区域面波研究的习惯一致；频散曲线图的上轴给出对应的频率。配置文件和日志仍用 Hz。

| 键 | 默认 | 含义 |
|---|---|---|
| `plots.relief` | `auto` | 地图底下的地形：`auto` 优先使用环境变量 `SWANT_RELIEF`，未设置时用 GMT 的 `@earth_relief`，精度随图的范围选取，局部台阵为 3 角秒（需要联网；取不到时画不带地形的图）、地形网格文件，或 `null` |
| `plots.sections` | `true` | 面状台阵：是否画两条主方向自动剖面（`section_A.png`、`section_B.png`）并在 `slices.png` 上叠画剖面线（`false` 跳过；线状台阵始终沿测线画剖面） |
| `plots.vs_range_kms` | `null` | 剖面的 Vs 色标范围（`null`：台站下方模型的 2–98 % 分位）；每张切片有各自的色标 |
| `plots.slice_depths_km` | `null` | 平面切片的深度（`null`：反演的每个深度节点，最多 12 个） |
| `plots.dpi` | 300 | PNG 图的分辨率 |
| `cores` | `auto` | `auto`：空闲 CPU 的 80 %（共享机器上给别人留余量）；或正整数。`swant init --cores N` 用 N 建索引，并写入配置供后续步骤使用；省略 `--cores` 时保持 `auto` |
