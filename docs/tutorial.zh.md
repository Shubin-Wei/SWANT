# 教程：从原始记录到三维模型

中文 | [English](tutorial.md)

按顺序运行每一步，检查结果后再继续。以下命令中，`raw` 是波形目录，`stations.txt` 是台站表，`output` 是结果目录。新项目使用新的结果目录。

处理步骤写出 `figures/`（质控图）、`data/`（结果）、`log.txt`（进度和警告）和 `params.yaml`（设置、推导值及完成状态）。地图和剖面需要 GMT/PyGMT；缺图时查看日志及对应的 CSV 表。

## 0. 准备输入和配置

准备连续地震记录（如 miniSEED 或 SAC），用垂直分量，测 [Love 波](#love-波选做)时用两个水平分量，以及带表头的台站表（CSV 或空白分隔），或 StationXML。台站表示例：

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

经纬度单位为度，高程为米（可省略）。台网和台站代码须与波形头一致。台网列可在台站代码唯一时省略。仪器搬迁时的台站表格式见[参数](parameters.zh.md)。

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

将三个输入输出路径换为自己的路径。面状台阵使用默认设置，线状测线加 `--array line`。没有先验 Rayleigh 波相速度资料时，init 使用 0.15–3.2 km/s（最远台对超过 100 km 时为 2.5–4.5 km/s）（从硬土到结晶上地壳）。已有工区速度资料时，可用 `--velocity SLOW FAST`（km/s）给出范围。若场地含特别软的沉积层或速度明显超出默认范围，按当地资料调整。宽速度范围会增加互相关时延窗、段长和存储量，首轮之后可根据第 2、3 节的到时和频散结果调整。

init 读取记录头，终端显示 `headers read` 进度、已用时间和预计剩余时间。结束时打印选中的 UTC 日期、每日有记录的台站数、建议参数及磁盘量估计，并写出 `my.yaml`。这些覆盖估计基于记录头。先核对未匹配台站的警告，再读每日台站数（分母为选中布设的匹配台站数）；清洗后核对实际有效时长。

打开 `my.yaml`，首次运行前检查以下设置。

- **REQUIRED（必填）** 核对 `output_dir`、`data.raw_dir`、`data.station_file`。配置中相对路径以 YAML 所在目录为基准。
- **REVIEW（需核对）** 核对 `data.channel`（默认 `*Z`）、`data.array`、速度范围和起止日期。不同仪器混用时在 `data.response` 提供响应文件或目录。起止日均包含在内，可根据 init 列出的台站数先选一段覆盖好的连续日期试算。
- **REVIEW（采样与频带）** 对照磁盘量估计和研究目标检查 `clean.fs_hz`、`cc.fmin_hz`、`cc.fmax_hz`。建议的高频端是采样允许的上限。降低采样率时，所有原始采样率须为其整数倍，`cc.fmax_hz` 须不超过其 0.4 倍。时延窗与分段长度先用 init 建议值。
- **REVIEW（时间覆盖）** 检查终端的子叠加估计 `sub-stack hours`。子叠加是按时间分组的互相关，用于估计测量的时间重复性（刀切误差）。默认质控要求每个台对至少有三个有效子叠加。若缩短了日期范围，选择较短的 `cc.substack_hours`（须为 24 的整数因子），使需要的台对有足够组数。清洗开始时再次检查估计值。
- **ADVANCED（高级）** 首次运行保留默认值。`cores: auto` 使用空闲核的 80 %；要限制时改为具体核数。无需在线地形时可设 `plots.relief: null`。

init 要求新配置文件名；修改已有配置直接编辑 YAML。完整配置范例见 [example.yaml](../examples/example.yaml)，速度范围的依据、采样和频带建议值的计算规则见[参数](parameters.zh.md)。确认设置后运行第 1 节的 `swant clean -c my.yaml`。

### 从公开数据中心下载（选做）

`swant download` 用 ObsPy 的批量下载功能，从 FDSN 数据中心取得固定台网或公开流动台网的垂直分量连续记录。先列出台站和估计的数据量：

```bash
swant download -o ci --start 2024-03-01 --end 2024-03-02 --network CI --station PASC,USC,DJJ,RIO,LGB,SRN --channel BHZ --provider EARTHSCOPE SCEDC --list
```

去掉 `--list` 再运行即开始下载。起止日为 UTC 日期，均包含在内。用 `--network`、`--station`（可用通配符）和 `--region 西 东 南 北`（度）选台，台网和区域至少给一个。目录 `ci` 中有 `waveforms/`（每台每日一个 miniSEED 文件）、`responses/`（StationXML）、`stations.csv` 和 `download.log`。结束时打印得到的台站数，以及接着使用的 `swant init` 命令：

```bash
swant init -o my.yaml --raw ci/waveforms --stations ci/stations.csv --response ci/responses --velocity 1 4 --out output
```

- 重复同一命令只请求缺少的部分；也可把另一时段下载到同一目录。`stations.csv` 给出每个台从首个到最后一个下载日的时间。换通道时使用新目录。
- 数据中心列出的台站，波形可能存在另一个中心。本例中三个台的记录在 EarthScope，另外三个在 SCEDC。各中心按给出的顺序尝试，见[参数](parameters.zh.md#下载记录swant-download)。
- 核对 `clean.fs_hz`：init 按台站间距给出建议；只用长周期时可以低得多，台站稀又要测高频时应调高。

### Love 波（选做）

台站有两个水平通道时，还可以测 Love 波。Rayleigh 波和 Love 波分两次运行，各用一个配置和一个输出目录，原始记录和台站表相同。

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
```

然后用 `-c my_love.yaml` 运行第 1 至 3 节。不同之处：

- **通道**：`data.horizontal_channels` 给出两个通道的代码（默认 `*[N1]` 和 `*[E2]`；其他代码用 `--horizontal FIRST SECOND`，如 `--horizontal "DPN" "DPE"`）。以 N、E 结尾的通道视为北、东向。以 1、2 结尾的通道需要方位角，来自 `--response` 给出的 StationXML 或 SAC 头段 `cmpaz`；没有时 `swant clean` 停止并列出台站。方位角填错时程序查不出来，请核对仪器的布设方向。
- **`2_cc`**：图中为横向分量的互相关。`stack.h5` 中 `ccf` 为横向，`ccf_rr` 为径向。短台距处仍留有一些 Rayleigh 波能量。没有 `noise_direction.png`。
- **`3_disp`**：F-J 谱同时使用两个分量，去除了 Rayleigh 波，谱上的脊是 Love 波各阶模式。不能用 `disp.direction_correction`。引导点、频带和质控设置按下文的办法，根据 Love 波的图选择：Love 波的速度和适用频带与 Rayleigh 波不同。

从数据中心下载时，`swant download ... --wave love` 取得两个水平通道和含方位角的响应。依据见[方法第 5 节](methods.zh.md#love-波datawave-love)。

## 1. 清洗记录

```bash
swant clean -c my.yaml
```

按台站匹配记录，放在 UTC 日采样网格上，去偏置，按需去仪器响应，低通后降采样。缺数保持原状。

开始时日志给出所选日期的磁盘量估计及不足三组子叠加的重叠台对数，核对是否符合预期。读取期间约每分钟打印已读台站日数（`station-days read`）、已用时间及预计剩余时间；计数停滞时会列出正在读的台站日。

| 检查 `output/1_clean/` 中的文件 | 判断方法及处理 |
|---|---|
| `figures/stations.png` | 台站应位于预期位置。红色三角为有清洗数据的台站，空心圆为未使用的台站。坐标错位时修正坐标，未使用的台站核对日志。缺图时对照台站表和 `data/stations_used.csv`。 |
| `data/record_index.csv` | 查看 `start_utc` 和 `end_utc` 排查记录仪时钟错误。 |
| `data/availability.csv`、`log.txt` | 核对实际有效记录小时数及台站覆盖，与 init 估计对比。日志逐个报告未使用的台站、原因和日期。排查缺数、时钟错误、无法读取的文件或传感器冲突，按需调整日期或排除持续异常的台站。 |

台站位置、时间和覆盖符合预期后继续。清洗得到的每日 HDF5 数组及 `stations_used.csv` 为互相关的输入。

## 2. 互相关和叠加

```bash
swant cc -c my.yaml
```

将清洗后的记录分段、筛选及谱白化，再计算每个台对的互相关。叠加利用不同时间的互相关增强可重复的到时。子叠加保留时间信息，用于估计频散测量误差。

日志逐日报告完成情况（`day ... [n/N]`），随后叠加和出图。核对台站数、台对数、被剔除的分段比例（`segments not used ... per station`）和稳健叠加降权比例（`robust stack`）。

| 检查 `output/2_cc/figures/` 中的文件 | 判断方法及处理 |
|---|---|
| `ccf_sections.png` | 各频带相干到时应随台距增大而远离零时延，大体落在速度提示线之间。记录仍能看到面波的台距范围，并注意各频带所画的台距和时延轴范围不同。反复出现的竖条纹可能是窄带干扰；高频远台距的到时常较弱。 |
| `ccf_spectrum.png` | 核对相对局部背景突出的窄谱峰及日志的谱线警告。确认干扰后，将相应的建议 [中心频率, 半宽] 列表填入 `cc.notch_hz`，重跑互相关，比较前后的谱图和到时随台距的变化。 |
| `ccf_time_*.png` | 示例台对的中间频带：上方总叠加，下方按日期排列的子叠加。灰色区为预期到时窗，蓝色区为晚时延噪声窗。整个记录期内到时位置不变，表示结果具有重复性。实际稳健叠加的降权比例见日志。 |
| `noise_direction.png` | 面状台阵：噪声的波束能量，方位角为来向，半径为慢度。面波在 1/相速度处成环；环只有一侧较强，提示噪声方向性及可能的速度偏差（设 `disp.direction_correction: true` 可估计并扣除，见方法第 5 节）。中心处的能量是近垂直入射的体波或各台共有的信号。 |

若多个台对在同一批日期异常，检查 `1_clean/data/availability.csv` 的记录覆盖。可用 `data.start_date`、`data.end_date` 去掉两端的异常日；中间异常日先看稳健降权，必要时比较不同连续日期段。持续异常的台站用 `data.exclude_stations` 排除（用台站结果表内的完整名称）。

首次保留 `disp.branch: symmetric`（正时延与反转后的负时延取平均）。日志的 `branches` 行列出符合条件的台对中双支过 SNR 门限及单支过门限的比例。只有噪声集中于一侧、对称分量所得测量过少时才考虑 `stronger`。两种分支选择均可能受噪声方向性影响。

若到时被最大时延截断，增加时延窗及段长后重跑互相关。否则继续测量频散，结合首轮参考曲线及群波包调整较宽的初始速度范围（第 3 节）。时延、分段、谱线和叠加设置见[参数](parameters.zh.md#cc第-2-步)。

## 3. 测量频散

频散指波速随频率变化。相速度 c 为相位传播速度，群速度 U 为波包传播速度。参考曲线指导基阶 Rayleigh 波及相位整周数（相位所属周期分支）的选择。默认用频率—贝塞尔（F-J）谱在频率—相速度图上显示相干能量。

| 频带设置 | 作用 |
|---|---|
| `cc.fmin_hz`、`cc.fmax_hz` | 互相关处理频带。 |
| `disp.fmin_hz`、`disp.fmax_hz` | 测量频率，默认由互相关频带向内收。 |
| `disp.fj_band_hz` | F-J 参考频段；用 F-J 作参考时也限定可测频率。 |
| `inv.band_hz` | 选择反演使用的合格测量。 |

首次默认用全部台对计算 F-J 谱。若远台距主要贡献噪声，可由 `ccf_sections.png` 的可见到时范围设置 `disp.fj_max_distance_km`（只限制 F-J，需保留至少两种台距）。

```bash
swant disp -c my.yaml
```

日志报告 F-J 参考及已测量的台对数（`pairs measured: n / N`），随后进行相走时空间一致性质控并出图。若子叠加不足三组，默认刀切质控会使频散停止；检查记录覆盖，缩短 `cc.substack_hours` 后重跑互相关。见[参数](parameters.zh.md#cc第-2-步)。

按以下顺序检查 `output/3_disp/`。

1. **`figures/fj_reference.png`** —— 黑色曲线应沿物理上合理的基阶脊。

   ![F-J 参考谱判读示例](figures/fj_guide.png)

   - 基阶脊通常位于高阶模式下方（见图中标注）。结合跨频率的连续性、互相关到时及已有资料，辨别低速噪声瓣和空间假频。
   - 自动拾取沿着错误的脊时，在基阶脊上选择引导点。在原有的 `disp` 节中修改该键并保留其他设置，例如：

     ```yaml
     disp:
       fj_points: [[0.45, 2.6], [2.0, 1.4]]
     ```

     用自己图上的 [频率 Hz, 相速度 km/s] 替换上述坐标。红色加号为引导点，实心圆为吸附峰。若吸附到其他脊，将引导点移到基阶的清晰峰附近。
   - 若基阶脊中断或出现空间假频（如图 b 的 2 Hz 以上），将 `disp.fj_band_hz` 限于清晰频段。测线的空间假频提示也可用于选频；无可靠基阶脊时，按下文提供可信模型或曲线。
   - 修改参考设置后重跑频散并核对图。参考构建原理见[方法第 4 节](methods.zh.md#4-参考曲线swant-disp-前半)。

2. **`figures/phase_curves.png`、`figures/group_curves.png`** —— 目标频带内应有连贯曲线、合理的中位数及足够台对（下方台对数图）。偏离参考很大或突然跳变可能是整周数错误；对比 16–84% 范围及 `data/median_vs_reference.csv`。接近参考的光滑曲线也可能存在整周数错误。

3. **`figures/rejections.png`** —— 检查主要剔除原因（深灰色为通过比例）。图把每个有互相关的台对在各频率、各速度类型下归为一项；日志统计所有适用原因。

   | 原因 | 先检查 |
   |---|---|
   | `path_short` | 可用的路径长度，低频常受短路径限制。 |
   | `snr`、`no_arrival` | 互相关到时、时间及参考到时窗。 |
   | `no_reference` | 参考曲线的覆盖频段。 |
   | `cycle_ambiguous`、`phase_slip`、`tomographic_residual` | 基阶脊、相速度拾取的连续性及空间一致性。 |
   | `jackknife` | 时间覆盖和子叠加的重复性。 |

   相速度与群速度分别质控。首轮保留质控门限；完整原因表及逐台对查询示例见[参数](parameters.zh.md#频散诊断)。

4. **`figures/pair_*.png`** —— 示例台对的群速度拾取应沿连贯能量脊，相速度沿连续相位峰。结合波形检查到时窗。这些图从有合格相速度的台对中抽取，其他台对可查保存的测量及导出的互相关。

首轮结束后，结合互相关到时、基阶脊和群波包，按需调整 `data.velocity_range_kms`，确保到时窗覆盖较慢的群波包。仅改速度范围时可直接重跑频散；重画或重跑互相关可更新其诊断图。若需缩短时延窗或段长，按[参数中的规则](parameters.zh.md#cc第-2-步)核对晚时延噪声窗，再重跑互相关和频散。仅收窄测量频带时修改 `disp.fmin_hz`、`disp.fmax_hz`。

比较重跑结果时，日志 `against the previous dispersion.csv` 给出新增、失去的测量，以及两次均接受的相走时中改变超过半周期的比例（提示整周选择可能变化）。核对参考及相应频段；参考不确定时，可避开相应反演频带，或提高 `disp.reference_error`，使定整周数的路径更短。

参考曲线、频散结果及覆盖满足反演要求后继续。`data/dispersion.csv` 包含至少一种速度通过质控的台对—频率行，未通过的速度留空；`measurements.h5` 保存测量及剔除标记，`reference.csv` 记录参考曲线。

### 更新参考曲线（选做）

若 F-J 谱只在部分频段清晰，可先限制参考频段并完成首轮反演。为扩展测量频带，将 `output/4_inv/data/start_model.csv` 保存一份副本到配置文件旁（`output_dir` 之外），并设置：

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

也可使用可信的外部一维 Vs 模型，或通过 `reference: file` 提供人工拾取曲线，文件格式见[参数](parameters.zh.md#disp第-3-步)。当横向变化强、一维参考在部分台对上不适用时，可用三维 `vs_model.csv` 的副本作一次参考。参考模型与反演使用一致的 `inv.vp_vs_ratio` 设置（[方法第 4 节](methods.zh.md#4-参考曲线swant-disp-前半)）。重新测量、检查频散结果，再反演并检验分辨率。

## 4. 反演走时

从相速度曲线可信的部分和台对数选择 `inv.band_hz`。默认反演相走时，由频散中位数拟合一维起始模型，并推导水平间距和深度节点。有独立场地资料时可指定有物理依据的 `inv.vp_vs_ratio` 或起始模型（[方法第 8 节](methods.zh.md#8-局限)）。

```bash
swant inv -c my.yaml
```

日志给出每周期所需台对数（按总台对数取 5–50）和选中的周期（每种速度类型至少两个周期，共至少三个周期）。覆盖不足时返回频散检查。每轮迭代报告深度核与射线追踪（`depth kernels and ray tracing`）、求解线性方程组（`solving the linear system (LSMR)`）及残差。阶段内可能一段时间无新输出。`end of the iterations` 一行写明是否收敛；若为 `NOT CONVERGED` 且次数已用满，加大 `inv.iterations` 再比较。

| 检查 `output/4_inv/` 中的文件 | 判断方法及处理 |
|---|---|
| `figures/start_model.png`、`data/start_fit.csv` | (a) 平均实测频散（圆点）与起始模型的频散曲线：拟合差时检查测量频带、材料属性和起始模型。(b) 起始模型与最终模型的中位数及 16–84 % 范围：反演相对起点改变了多少。各周期台对数见表。 |
| `figures/residuals.png`、`data/residuals.csv` | 比较同一批保留走时的起始及最终残差 RMS 和各周期数据量。持续拟合差的周期应返回频散检查。 |
| `figures/paths.png` | 检查路径覆盖范围。测线显示沿线的路径和深度灵敏度。 |
| `figures/slices.png`、`figures/section_A.png`、`figures/section_B.png` | 检查覆盖范围内的连贯结构（线状测线只有剖面 A；垂向放大倍数 V.E. 标在剖面图上）。对照 `data/vs_model.csv` 中的 DWS（走时偏导数绝对值之和，反映相对数据灵敏度）；反演节点 DWS 为零即无直接灵敏度，末深度为固定半空间。每张切片的色标按本层速度范围拉满：先看色标上的数值，1–2 % 的起伏同样会占满整个色标。 |

看日志的最短波长和约束深度（约该波长的三分之一至一半）。更浅的节点主要代表平均速度；深部构造结合分辨率检验解释。

### 选择平滑权重（选做）

若需评价平滑权重，可运行：

```bash
swant lcurve -c my.yaml
```

默认扫描七个权重，分别反演，日志逐个报告 `weight`。检查 `output/5_lcurve/figures/lcurve.png`、`data/lcurve.csv`；增加权重使模型更平滑，但拟合会变差。红圈（若有）为折中的候选权重，曲线没有明显弯折时不标、也不推荐权重；灰点的残差和粗糙度均大于另一权重。无拐角时检查扫描范围（见[参数](parameters.zh.md#inv第-4-步)）。设置 `inv.weight` 后重跑 `swant inv -c my.yaml`，再检验分辨率。

## 5. 检验空间分辨率及解释模型

查看 `4_inv/log.txt` 中 `grid: ... every ... km` 的水平间距，选至少为其两倍的格宽。例如网格间距不大于 0.75 km 时，做两个尺寸：

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

检验垂向分辨率时，保持其中一个尺寸，在反演深度区间内设置反号深度，例如 `swant checker -c my.yaml --size 3 --flip-depth 0.5`。测试在起始模型上叠加正负扰动（默认 ±10%），用反演的路径和设置及实际残差估计的噪声。日志显示尺寸、噪声及进度；测线日志逐一报告 `phase n/4`，首相位显示迭代细节。

检查 `output` 下的 `5_checker_*` 文件夹（深度反号测试另加 `_flip<depth>km`）。对比 `figures/checker.png` 的输入与所画深度的恢复图，并检查 `data/recovery.csv` 各反演深度的统计量。相关系数越高，图案的位置、符号总体恢复越好；斜率表示整体振幅恢复（小于 1 为衰减，大于 1 为过冲）。测线统计为台站附近节点的四相位均值，图显示未平移图案，结合日志的统计范围判断。

棋盘检验给出的是某一种图案的恢复情况。要看最终模型上一个节点的值是哪个范围的平均，运行：

```bash
swant resolution -c my.yaml
```

`output/5_resolution` 中的 `data/resolution.csv` 给出台阵下方节点的水平分辨率（km）、节点到平均核中心的水平距离（km）、所平均深度范围的中心和厚度（km）以及平均核的总和，日志按深度汇总。`figures/resolution.png` 的 (a–f) 是离台阵中心最近的节点（十字；平面图中的圆点为核的中心）在三个深度上的平均核，上排为对深度求和的平面图，下排为沿台阵方向的剖面：核偏在十字旁边或上方，说明该处的值来自旁边或上方。(g) 逐行看：该深度的模型值有多少来自各个真实深度层（数值在 `data/depth_kernels.csv`，黑框为该深度自身，负值表示该层以相反的符号混入）。(h) 为水平分辨率和核中心到节点的距离：距离与分辨率相比不小时，该值反映的是节点旁边的构造。比水平分辨率窄、或比该深度范围薄的构造会被抹开；中心比节点浅时，该处的值主要重复较浅的构造。耗时几分钟，随走时个数和节点数增加。

解释实际模型时结合以下几项：

- **覆盖**：路径图及 DWS 显示具有直接灵敏度的区域。
- **拟合**：查看残差、各周期的 `var_reduction_pct` 和 `robust_sd_final_s`；拟合较差的周期返回频散检查。
- **速度上下限**：若节点达到速度限值，解释幅度前核对对应数据和所设限值。
- **平均范围**：每个深度的模型值按 `swant resolution` 给出的宽度和深度范围理解为平均值。
- **分辨率**：逐深度比较多个格宽。图案恢复良好表示该尺度在所用路径与正则化下可恢复；同时检查实际频散中的方向性噪声、高阶干扰和整周数错误。

统计原理、方法局限及与合成真值的对比见[方法第 7–9 节](methods.zh.md#7-分辨率检验swant-checker)。

## 6. 重跑、输出与故障排查

根据改变的设置确定从哪一步重跑，再按顺序运行依赖该步的步骤直至获得所需结果。

| 改变的设置 | 从哪一步重跑 |
|---|---|
| 原始记录、台站表、通道、响应、采样率、增加未清洗的日期或台站 | `swant clean` |
| 互相关频带扩大到去响应预滤波平顶之外 | `swant clean` |
| 缩小已清洗的日期/台站范围、`cc.*` 处理设置（若去响应，频带仍在预滤波范围内） | `swant cc` |
| 仅改速度范围、`disp.*` 或其参考文件 | `swant disp`（重画 CC 图更新速度提示线） |
| 模型参考使用的 `inv.vp_vs_ratio` | `swant disp` |
| 其他 `inv.*` 设置或起始模型输入 | `swant inv` |
| 棋盘格宽、反号深度、振幅或噪声 | `swant checker` |
| 平均核的节点数（`--nodes`） | `swant resolution` |
| `plots.*` | 需更新图件时重绘 CC 或重跑相应步骤 |
| `cores` | 后续运行采用新值 |

清洗和互相关复用符合条件的已完成日期。重跑会更新该步的图件和结果，日志按运行追加、`params.yaml` 更新状态。比较设置前保存旧结果。正常完成时 `status: finished`，日志打印 `done in ...`。中断时先检查日志再重跑；工作进程异常退出会报告信号或退出码，清洗时还报告涉及的台站日。若 `dmesg` 确认内存不足导致进程被杀，减少 `cores` 后再运行。

若需导出叠加互相关为 SAC，或将互相关图重画到独立目录，运行：

```bash
swant export-sac -c my.yaml -o sac
python -m swant.plotting.cc_figures -c my.yaml -o cc_redrawn
```

各项设置和诊断见[参数](parameters.zh.md)，原理和局限见[方法](methods.zh.md)。
