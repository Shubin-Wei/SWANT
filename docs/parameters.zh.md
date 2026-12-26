# 参数

中文 | [English](parameters.md)

配置文件里的每个设置、默认值和依据。带同样注释的模板是 `swant/config_template.yaml`（`swant init` 会写出一份填好的）。“约定”表示取值是一种选择，不是理论或文献给出的值，有理由时就改。

各表按配置文件的次序排列，命令行上给出的选项放在最后。文件格式见[输入与输出文件](files.zh.md)，建议值是按什么规则算出来的见[初始化怎样给出建议值](init_rules.zh.md)。

## 配置阅读顺序

模板按处理步骤分组，每组先看与自己的数据有关的设置。下表的默认值与模板一致；“init”表示模板为 `null`，由初始化给建议值。

| 模板标记 | 使用时机 | 重点 |
|---|---|---|
| REQUIRED（必填） | 初始化时提供 | 输出目录、原始记录目录、台站表 |
| REVIEW（需核对） | 首次运行前及每步检查结果时 | 相速度范围（init 默认 0.15–3.2 km/s，首轮频散后按结果调整）、台阵、通道、响应、日期、采样率、频带、时延、段长、子叠加；F-J 参考和距离；反演频带、Vp/Vs、网格及平滑；计算资源 |
| ADVANCED（高级） | 有具体质控或模型依据时 | 互相关叠加、频散处理和质控阈值、反演阻尼及速度限制、绘图 |

## 必填输入

运行 `swant init` 时需给出新配置文件名、以下三个路径。直接手写配置时，须填入各处理步骤所需的参数（如 `clean.fs_hz` 和互相关的处理频带、时延及段长）。模板中由 init 填写的 `null` 见下表；相对路径以配置文件所在目录为基准。

| 键 | 含义 |
|---|---|
| `output_dir` | 全部结果的文件夹，每步一个子文件夹 |
| `data.raw_dir` | 连续记录的文件夹（ObsPy 能读的任何格式、任何目录结构） |
| `data.station_file` | 带表头的台站表（CSV、制表符或空白分隔），或 StationXML；见[台站表](files.zh.md#台站表) |

## data

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `velocity_range_kms` | init | 所测面波的预期相速度范围 [慢端, 快端]（km/s）；init 的 `--velocity` 可省略，默认写入 [0.15, 3.2]（Love 波为 [0.15, 3.5]）。手写配置须为 cc 和 disp 提供正的递增范围。依据见[速度范围](init_rules.zh.md#速度范围) |
| `array` | `"areal"` | 台阵布设形式：`areal`（面状台阵：深度切片、两条剖面、二维棋盘）或 `line`（线状测线：沿测线一条剖面、不画深度切片、沿测线的一维棋盘） |
| `wave` | `rayleigh` | `rayleigh`：用垂直通道测瑞雷波；`love`：用两个水平通道合成的横向分量测 Love 波（[方法第 5b 节](methods/5b_love_waves.zh.md)）。一次运行测一种波，各用一个 `output_dir`；init 的 `--wave` |
| `channel` | `"*Z"` | （`wave: rayleigh`）垂直分量通道代码（通配符）；同一台站有多组位置码、通道或采样率时，选总记录时长最多的一组，日志列出其余组 |
| `horizontal_channels` | `["*[N1]", "*[E2]"]` | （`wave: love`）第一、第二个水平通道的通配符；两者的位置码、采样率和通道代码（最后一个字母除外）须相同。方位角依次取自 `response`（StationXML）、SAC 头段 `cmpaz`、以 N 或 E 结尾的代码；以 1、2 结尾的代码必须有前两者之一（SEED 没有规定它们的方向）。init 的 `--horizontal FIRST SECOND` |
| `response` | `null` | 响应文件（StationXML、RESP、dataless SEED；文件或文件夹）：去响应到速度，预滤波在 `cc.fmin_hz`–`cc.fmax_hz` 内平坦（因此这时 `swant clean` 也要用到频带）。仪器不全相同时需要；即使台站表已经是 StationXML，也须显式指定含响应的文件；相同仪器相位响应在互谱中相消，谱白化减弱振幅差异（[方法第 2 节](methods/2_cleaning.zh.md)）。StationXML 里没有响应时只取方位角（见[只有方位角、没有响应](files.zh.md#只有方位角没有响应)） |
| `topography` | `null` | 高程的 NetCDF 网格（高程为米，经纬度为度），须包含所有台站：`swant disp`、`inv`、`maps` 改用沿地面的路径。坡度超过约 0.1 时使用（[方法第 5 节](methods/5_dispersion.zh.md#陡峭地形datatopography)） |
| `start_date`、`end_date` | `null` | 第一及最后一个 UTC 日，均包含在内；用来选择连续时间区间。清洗后缩小选择范围可直接重跑 CC |
| `exclude_stations` | `[]` | 不用的台站，清洗和 CC 均使用。填台站结果表的完整名称，如 `["SY.S001", "SY.S012@2"]`，无台网的数字名加引号（`["001"]`） |

- [台站表](files.zh.md#台站表)和[只有方位角、没有响应](files.zh.md#只有方位角没有响应)
- [速度范围的依据](init_rules.zh.md#速度范围)和[日期的选取](init_rules.zh.md#日期)

## correlations（代替第 1 步）

只在读入现成的互相关时用，原理见[方法第 3 节](methods/3_correlation.zh.md#读入现成的互相关correlationsfolder)。`swant init` 用 `--correlations 目录` 代替 `--raw 目录`；填好 `convention` 后从 `swant cc` 开始。`cc` 一节只有 `fmin_hz`、`fmax_hz`、`maxlag_s`、`max_distance_km`、`notch_hz` 起作用。

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `folder` | `null` | SAC 文件所在目录，可有多层子目录：ZZ；`wave: love` 时为 TT。`null`：由 `data.raw_dir` 的记录计算互相关 |
| `folder_rr` | `null` | `wave: love` 时 RR 互相关的目录，F-J 参考曲线要用；TT、RR 缺一个的台对不用。`null`：`disp.reference` 须设为 `model` 或 `file` |
| `convention` | 必填 | 文件里存的是什么：`C`（互相关）、`minus_C`、`dC/dt` 或 `minus_dC/dt`（经验格林函数，Yao et al. 2006）。程序用数据核对，不符时给出 WARNING，但不自动改 |
| `positive_lag` | `evla_to_stla` | 正时延的波往哪边走；相反时写 `stla_to_evla`。只决定 `noise_direction.png` 的方向和哪一支叫正支，速度不变 |

对文件的要求见[输入文件](files.zh.md#现成的互相关)。

## clean（第 1 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `fs_hz` | init | 清洗后的采样率（Hz），所有原始采样率须能整数倍抽取到该值；降低采样率可节省磁盘和时间，同时保证 `cc.fmax_hz` ≤ 0.4 fs |

建议采样率怎样得出，见[采样率](init_rules.zh.md#采样率)。

## cc（第 2 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `fmin_hz` | init | 互相关频带下限（Hz），按最长台距、快端速度及滤波器宽度建议（见[初始化怎样给出建议值](init_rules.zh.md#频带时延段长和子叠加)） |
| `fmax_hz` | init | 互相关频带上限（Hz），不超过 0.4 × `clean.fs_hz`，建议值向下取到 3 位有效数字。实际可测频率见频散结果 |
| `maxlag_s` | init | 最大相关时延（s），到时窗须包括慢群到时及其后的噪声 |
| `segment_s` | init | 段长（s），须大于时延的两倍（换算采样点后也须满足），至少覆盖频带下限的两个周期，且频带内至少有三个 FFT 频点 |
| `substack_hours` | 24 | 子叠加长度（h），为 24 的整数因子。默认刀切质控每台对需至少三有效组，init 可建议更短组长 |
| `max_distance_km` | `null` | 只计算这一距离以内的台对。每天只读取入选台对涉及的台站，没有入选台对的日期跳过 |
| `notch_hz` | `null` | 从叠加互相关中零相位陷波去掉的窄带干扰，`[[f_Hz, 半宽_Hz], ...]`；`null`：不陷波。按 `swant cc` 日志中的建议中心频率和半宽填写，核对 `figures/ccf_spectrum.png`；每条谱线由用户决定是否去掉。 |
| `overlap` | 0.5 | 段的重叠（Welch 平均；Seats et al. 2012） |
| `max_over_std` | 20 | 去趋势后的最大绝对振幅超过该台站日去趋势后非零残差段 RMS 中位数这么多倍的段不用（NoisePy，Jiang & Denolle 2020）。0 关闭峰值筛选。始终剔除缺数段和去趋势后残差全零的段。日志按台站给出无缺数段中没用上的比例 |
| `stack_method` | `robust` | 子叠加的叠加方式：`robust`（每个子叠加一个权重，为 Huber 权重的平方，Huber 1981；Pavlis & Vernon 2010：受干扰的一天或一小时权重降低，波形不变；无降权时与 `linear` 相同）或 `linear`（全部段的平均，Bensen et al. 2007）。见[方法第 3 节](methods/3_correlation.zh.md) |

白化及谱线检测公式见[方法第 3 节](methods/3_correlation.zh.md)。

频带、时延、段长和子叠加的建议值怎样得出，以及一个算例，见[初始化怎样给出建议值](init_rules.zh.md#频带时延段长和子叠加)。

## disp（第 3 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `fmin_hz`、`fmax_hz` | `null` | 测量频带（Hz）；默认由互相关频带向内收至滤波器半增益点在带内。按 1-2-5 网格测量；频率网格及反演抽频规则见[方法第 5–6 节](methods/5_dispersion.zh.md) |
| `reference` | `fj` | `fj`（本台阵 F-J 谱）、`model`（一维或三维 Vs 模型）、`file`（相速度曲线）；所有模式均绘制 F-J 谱，见[方法第 4 节](methods/4_reference.zh.md) |
| `reference_file` | `null` | model/file 的输入文件，格式见[参考文件](files.zh.md#swant-disp-的参考文件)。须在 `output_dir` 之外；修改文件或模型参考使用的 `inv.vp_vs_ratio` 后需重跑 disp |
| `fj_band_hz` | `null` | F-J 拾取的频段（`null`：全部测量频率；频段外的引导点不用）；用 F-J 作参考时也限制可测频率。收窄低频端会影响整周数锚定条件（[方法第 5 节](methods/5_dispersion.zh.md)） |
| `fj_max_distance_km` | `null` | 用于 F-J 谱的台距上限（km，`null`：所有有数据的台对）；需至少两个不同台距。两台法仍对全部有数据的台对测量。积分和混叠见[方法第 4 节](methods/4_reference.zh.md) |
| `fj_points` | `null` | 基阶脊引导点，格式为 `[[频率_Hz, 相速度_km/s], ...]`，单点也用双层列表。所有点共同约束一条脊，脊连续时可只用一点；吸附日志的说明见[参考文件](files.zh.md#swant-disp-的参考文件) |
| `fj_window_wavelengths` | 4 | 仅测线：窗口长为这么多个波长、沿测线移动，由窗内 F-J 谱得到每个台对自己的参考；不小于 1，`null` 为全台阵一条曲线。见 [方法第 4 节](methods/4_reference.zh.md#测线的局部参考) |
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
| `tomographic_qc` | `true` | 相速度空间一致性质控：每个频率拟合平滑慢度图，剔除偏离残差中位数超过 3 倍稳健标准差（1.4826 × 绝对中位差）的测量，再取最长连续段；路径少于 10 条或参与拟合节点数不少于路径数时跳过（Bensen et al. 2008，见[方法第 5 节](methods/5_dispersion.zh.md)）；`false` 关闭 |
| `direction_correction` | `false` | 面状台阵，仅 `wave: rayleigh`：`true` 由互相关估计噪声能量随方位的分布，并从 c 中扣除其偏差（Yao & van der Hilst 2009，见[方法第 5 节](methods/5_dispersion.zh.md)）；一个频率至少需要 90 个被接受的台对；群速度不做改正 |
| `higher_mode_model` | `null` | 仅 `wave: rayleigh`：第一次 `swant inv` 的 `4_inv/data/vs_model.csv` 的副本，放在 `output_dir` 之外；用它计算第一高阶模式造成的偏差，并从 c 中扣除（见[方法第 5 节](methods/5_dispersion.zh.md#第一高阶模式的改正仅相速度)）。不能与 `direction_correction` 或 `data.topography` 同时使用 |
| `min_points` | 6 | 接受曲线的最少连续频点数（约定） |

参考文件的格式见[输入文件](files.zh.md#swant-disp-的参考文件)，剔除原因的含义见[输出文件](files.zh.md#值被剔除的原因)。

## inv（第 4 步）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `data` | `phase` | 反演的走时：`phase`、`group` 或 `both`（`3_disp/data/dispersion.csv` 里的相速度和/或群速度，波型由 `data.wave` 定；Love 波得到 Vsh，见[方法第 6 节](methods/6_inversion.zh.md)） |
| `band_hz` | `null` | `[lo, hi]` Hz：只反演 `3_disp/data/dispersion.csv` 中这个频段的测量值，例如去掉台对很少、会把深度节点拉到数据分辨不了的深度的频率（看 `4_inv/data/start_fit.csv` 中每个周期的台对数和棋盘测试）；`null`：全部 |
| `vp_vs_ratio` | `null` | 正演用的 Vp / Vs（起始模型、反演、棋盘测试、`swant disp` 用到的模型：`reference: model`、`higher_mode_model`，改后需重跑它）；`null`：Brocher（2005），Vs 为 0.25–0.4 km/s 时 Vp/Vs 约为 4.2–5.7，相当于含水沉积；浅部是干的时设定（例如 1.8）；该比值至少为 √2（泊松比非负），用于整个模型；密度仍按 Brocher（[局限](limits.zh.md)） |
| `qs` | `null` | S 波的品质因子 Q：一个数，或 `[[深度_km, Q], ...]`，其间线性插值；反演前从速度里去掉它造成的频散（[方法第 6 节](methods/6_inversion.zh.md#衰减)）；`null`：按弹性计算。`swant disp` 的模型参考和 `swant maps` 不用它 |
| `qs_reference_hz` | `null` | 与 `qs` 一起用：得到的 Vs 是这个频率上的；`null`：1 Hz |
| `grid_km` | `null` | 水平节点间距；`null`：反演频带内全部实测相速度波长（仅群速度反演时用群速度）中位数 / 3，向下取到 1、1.5、2、3、4、5、7.5 × 10^k（横向分辨率约一个波长，至少用三个节点采样） |
| `depths_km` | `null` | 深度节点；`null`：用反演所选周期的中位速度算波长（相速度优先，仅群速度反演时用群速度）；从 0 起步长 max(最短波长/4, 深度/4)，到超过最长波长一半为止（Foti et al. 2018 第 4.2.3 节），取整齐的深度（[方法第 6 节](methods/6_inversion.zh.md)）；最后一个节点是固定半空间 |
| `start_model_file` | `null` | `depth_km Vs_km/s`，从 0 起深度严格递增、Vs 为正，覆盖最深反演节点；`null`：对所用数据的中位数曲线做一维反演。指定文件时 `start_fit.csv` 的起始预测速度列为空。Love 波宜用同一台阵瑞雷波的起始模型，并把其中的深度填到 `depths_km`（[方法第 6 节](methods/6_inversion.zh.md)） |
| `travel_times` | `rays` | 相速度走时及其导数：`rays` 沿射线计算；`waves` 由波动方程计算，直径在一个波长左右及以下的异常体不再因此偏弱，耗时更长（[方法第 6 节](methods/6_inversion.zh.md#波的走时invtravel_times-waves)）。群速度走时始终沿射线计算。不能与 `data.topography` 同时使用 |
| `weight` | 0.15 | 无量纲平滑权重，按三分之一中位波长归一化、与网格间距无关；越大越平滑。通过 `swant lcurve` 和分辨率检验选择；与 DSurfTomo 原版权重的关系及公式见[方法第 6 节](methods/6_inversion.zh.md) |
| `iterations` | 20 | 三维反演最多迭代次数；收敛后提前结束（日志写明怎样结束，见[方法第 6 节](methods/6_inversion.zh.md)） |
| `damping` | 0.03 | 相对速度扰动向起始模型的阻尼（与 `weight` 同为无量纲），使没有射线的节点留在起始模型附近。约定 |
| `outlier_mad` | 3 | 各周期相对残差的 Huber IRLS 阈值 k × 1.4826 MAD，相速度和群速度分开（Leys et al. 2013：3 为“非常保守”；不足 20 条时合并同类相邻周期，MAD 为零时权重为 1） |
| `vs_min_kms`、`vs_max_kms` | `null` | Vs 上下限；`null`：起始模型最慢 Vs 的 0.6 倍（向下取整）和最快的 1.4 倍（向上取整，不超过 6.8 km/s：再快时 Brocher（2005）公式给不出真实的 Vp）（约定）。每次更新都截断到上下限内；日志报出最终停在上下限上的反演节点数 |

## joint（`swant joint`）

写在瑞雷波的配置里；两种波都要先跑完 `swant inv`，`inv.data` 为 `phase`，`data.array`、`data.topography`、`inv.vp_vs_ratio`、`inv.qs` 和 `inv.qs_reference_hz` 相同。网格、深度节点、起始模型、Vs 的平滑、阻尼、上下限和迭代次数都用瑞雷波的 `inv`。见[方法第 6b 节](methods/6b_joint_inversion.zh.md)。

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `love_config` | `null` | 同一台阵 Love 波的配置文件（`data.wave: love`，另用一个 `output_dir`）；相对路径从本文件所在的文件夹算起。只有 `swant joint` 需要 |
| `gamma_weight` | 0.15 | Vsh/Vsv 的无量纲平滑权重，含义同 Vs 的 `inv.weight`。两种波互相矛盾时，它与 `inv.weight` 之比决定异常的强弱，两个权重都要换几个值看（[方法第 6b 节](methods/6b_joint_inversion.zh.md)） |
| `gamma_damping` | 0.03 | 把 Vsh/Vsv 拉向 1 的阻尼。一维算例中真实各向异性为 10 %，最深节点在阻尼 0.03 时保留 9 %，0.1 时 4 %，0.3 时 1.5 % |

结果文件的说明见[输出文件](files.zh.md#5_joint)。

## checker（`swant checker`）

| 键 | 默认 | 含义与依据 |
|---|---|---|
| `amplitude` | 0.1 | 起始模型的 ±10 %；加 `--joint` 时 Vsh/Vsv 也在 1 上下变化 10 %（Hu, Yao & Huang 2020 的各向异性为 8 %），两者相同，串扰可直接读成份额 |
| `noise` | `auto` | 按周期和速度类型取三维模型剩余残差的稳健标准差（1.4826 MAD，s）（Rawlinson & Spakman 2016：噪声与数据相当）；加 `--joint` 时取每种波单独反演的残差；或给秒数 |

格子尺寸在命令行上给出（[见下](#swant-checker)）。

## cores、plots

图中显示的最高频率不超过 1 Hz（周期都在 1 s 以上）时，坐标轴、标题和标注改用周期，与区域面波研究的习惯一致；频散曲线图的上轴给出对应的频率。配置文件和日志仍用 Hz。

| 键 | 默认 | 含义 |
|---|---|---|
| `plots.relief` | `auto` | 地图底下的地形：`auto` 优先使用环境变量 `SWANT_RELIEF`，未设置时用 GMT 的 `@earth_relief`，精度随图的范围选取，局部台阵为 3 角秒（需要联网；取不到时画不带地形的图）、地形网格文件，或 `null` |
| `plots.sections` | `true` | 面状台阵：是否画两条主方向自动剖面（`section_A.png`、`section_B.png`）并在 `slices.png` 上叠画剖面线（`false` 跳过；线状台阵始终沿测线画剖面） |
| `plots.vs_range_kms` | `null` | 剖面的 Vs 色标范围（`null`：台站下方模型的 2–98 % 分位）；每张切片有各自的色标 |
| `plots.slice_depths_km` | `null` | 平面切片的深度（`null`：反演的每个深度节点，最多 12 个） |
| `plots.dpi` | 300 | PNG 图的分辨率 |
| `cores` | `auto` | `auto`：空闲 CPU 的 80 %（共享机器上给别人留余量）；或正整数。`swant init --cores N` 用 N 建索引，并写入配置供后续步骤使用；省略 `--cores` 时保持 `auto` |

## 命令行选项

全部选项用 `swant 命令 --help` 查看。下面几个需要说明。

| 命令 | 作用 | 结果目录 |
|---|---|---|
| `swant download` | 从公开数据中心下载记录、响应和台站表（[做法](howto/download.zh.md)） | 由 `-o` 指定 |
| `swant init` | 写配置文件，并按记录给出推荐值（[做法](tutorial/0_prepare.zh.md)） | – |
| `swant clean` | 匹配台站，清理每日记录并降采样（[第 1 步](tutorial/1_clean.zh.md)） | `1_clean` |
| `swant orient` | 核对水平通道的方位角（[做法](howto/azimuths.zh.md)） | `5_orientation` |
| `swant cc` | 计算并叠加台对的互相关（[第 2 步](tutorial/2_correlate.zh.md)） | `2_cc` |
| `swant disp` | 测量相速度和群速度（[第 3 步](tutorial/3_dispersion.zh.md)） | `3_disp` |
| `swant sources` | 找台阵附近的噪声源（[做法](howto/noise_sources.zh.md)） | `5_sources` |
| `swant maps` | 单个周期的速度分布图（[做法](howto/velocity_maps.zh.md)） | `5_maps` |
| `swant inv` | 由走时反演三维 Vs 模型（[第 4 步](tutorial/4_inversion.zh.md)） | `4_inv` |
| `swant lcurve` | 比较不同的平滑权重（[做法](howto/smoothing_weight.zh.md)） | `5_lcurve` |
| `swant starts` | 换起始模型再反演（[做法](howto/starting_models.zh.md)） | `5_starts` |
| `swant checker` | 棋盘测试（[做法](howto/checkerboard.zh.md)） | `5_checker_<尺寸>km` |
| `swant resolution` | 平均核（[做法](howto/averaging_kernels.zh.md)） | `5_resolution` |
| `swant joint` | 瑞雷波和 Love 波联合反演（[做法](howto/joint_inversion.zh.md)） | `5_joint` |
| `swant figures` | 重画已完成步骤的图（[做法](tutorial/6_reruns.zh.md)） | – |
| `swant export-sac` | 把叠加后的互相关写成 SAC 文件 | 由 `-o` 指定 |
| `swant check` | 检查安装（[做法](installation.zh.md)） | – |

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

`swant lcurve` 默认扫描 0.02、0.05、0.1、0.2、0.5、1、2 七个平滑权重，自定义 `--weights` 须给出至少三个不同正值。总耗时约为权重数乘一次反演耗时；仅在有已完成且配置匹配的反演后运行。比较 `5_lcurve/figures/lcurve.png` 与 `5_lcurve/data/lcurve.csv`；无拐角时调整扫描范围。原理见[方法第 6 节](methods/6_inversion.zh.md)。

### `swant starts`

`swant starts` 换三个起始模型，重复 `4_inv` 的反演：整体快、整体慢 `--change`（%，默认 10），以及从地表到半空间的一条直线。其余与 `4_inv` 相同，用时约为三次反演。文献中没有找到统一的取值，10 是 SWANT 取的。见[做法](howto/starting_models.zh.md)。

### `swant resolution`

`swant resolution` 读取已完成的 `4_inv`。选项：`--nodes N`（默认 500，最多计算的节点数）、`--errors`（另外给出 Vs 的标准差及其各部分，见[方法第 7 节](methods/7_resolution.zh.md#vs-的误差swant-resolution---errors)）。各深度都保留，台阵下方的节点在水平方向均匀抽稀；增加节点对各深度的中位数和耗时影响很小。要求 `inv.damping` > 0，内存中存放一个（走时个数）² × 8 字节的矩阵，21 800 个走时为 3.8 GB。两个示例用 10 核分别耗时 40 秒（11 000 个走时）和 7 分钟（21 800 个走时、81 000 个节点）。原理见[方法第 7 节](methods/7_resolution.zh.md#平均核swant-resolution)。

### `swant checker`

命令的选项：`--size KM`（必填；棋盘只说明所选格子能否分辨，应多试几个尺寸；至少为 `swant inv` 网格间距的 2 倍）、`--flip-depth KM`（该深度以下图案反号）、`--waves`（不论 `inv.travel_times` 怎样设，棋盘的相速度走时都按波计算；格子小于约两个波长时用；结果在 `5_checker_<size>km_waves`）、`--joint`（检验 `swant joint`，图案分别放在 Vsv 和 Vsh/Vsv 两者、只放前者、只放后者；两种波都跑完 `swant inv` 后用瑞雷波的配置运行；结果在 `5_checker_joint_<格子>km`）。见[方法第 7 节](methods/7_resolution.zh.md)。

```{toctree}
:hidden:

init_rules.zh
```
