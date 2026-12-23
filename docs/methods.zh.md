# 方法：原理、公式与依据

中文 | [English](methods.md)

本文逐步说明每一步计算什么、为什么这样算、依据是什么。配置里每个数的默认值和依据见 [parameters.zh.md](parameters.zh.md)；怎样运行见 [tutorial.zh.md](tutorial.zh.md)。

凡是约定取值而不是理论推出的，文中都标为“约定”。

## 1. 为什么噪声互相关能得到面波

噪声场为扩散场时（噪声源均匀分布在台站周围，或散射足够强），两台 A、B 记录的互相关对时间的导数正比于两台之间的格林函数及其时间反转（Snieder 2004；Wapenaar 2004；Wapenaar et al. 2010）：

  dC_AB(τ)/dτ ∝ −G(x_B, x_A, τ) + G(x_B, x_A, −τ)。

位于两台连线延长线上的源（稳相区）在叠加中同相相加，其他方向的源相互抵消。地表的源主要激发面波；面波沿地表扩散（振幅 ∝ 1/√r），在垂直分量的互相关中占主导，SWANT 旨在测量其中的基阶 Rayleigh 波，高阶模式也可能有贡献。

横向均匀介质中相速度为 c(ω) 时，相距 r 的两台的互相关谱为（Aki 1957；Tsai & Moschetti 2010）

  C(r, ω) ∝ J₀(ω r / c(ω))。

SWANT 两处用到这一关系：台阵 F-J 谱（第 4 节）和两台法相位（第 5 节，远场形式 J₀(x) ≈ √(2/πx) cos(x − π/4)）。

**适用条件**：噪声源分布不均匀会使走时有偏差（Tsai 2009），SWANT 默认不做改正，结果在噪声接近各向同性时成立（面状台阵的改正 `disp.direction_correction` 见第 5 节）。台阵噪声的方向性看 `2_cc/figures/noise_direction.png`（第 3 节）。软层覆盖硬岩时高阶模式可能强于基阶，必须检查参考曲线（第 4 节）。

## 2. 数据清洗（`swant clean`）

- **索引**：`data.raw_dir` 下用 ObsPy 索引记录头（未改变的文件可复用索引），`1_clean/data/record_index.csv` 列出全部记录。
- **台站对应**：记录头的台网、台站代码与台站表一致（台站表没有台网列时只比台站代码）才归到该台站。不猜名字，对不上的列在日志里。
- **分量**：`data.channel`（默认 `*Z`），即垂直分量。传感器朝下时逐个文件乘以 −1：`data.response` 给了倾角时以正倾角为准，否则看 SAC 头段 `cmpinc` 是否距 ±180° 不到 1°。
- **按天**：每台每个 UTC 日放到精确的采样网格上（记录偏离网格超过 5 % 个采样点时才用 Lanczos 重采样，在合并文件之前逐个文件做）；缺数保持为缺数，不插值、不补零；每个无缺数段各去自己的中位数（长段以抽样估计）（记录器的偏置可能在缺数前后变化）。
- **去仪器响应**（只在给了 `data.response` 时）：用 ObsPy 去响应到速度，预滤波在互相关频带 `cc.fmin_hz`–`cc.fmax_hz` 内平坦（Bensen et al. 2007 第 2.1 节），逐段进行：连续记录在响应文件中该通道 epoch 的起止处切开，每段用自己的响应和倾角；每段两端余弦渐变（保护长度为 `cc.fmin_hz` 一半的两个周期；实际去响应渐变窗最多为段长的 5 %）内的样点不算有效。不给响应文件时按原样使用，相同仪器的相位响应在互谱中相消，白化减弱振幅差异。不同仪器混用时需提供响应文件。
- **降采样**到 `clean.fs_hz`：零相位 8 阶 Butterworth 低通（截止于新奈奎斯特频率的 0.8 倍），再整数倍抽取。降采样后的样点只有在其前后 max(1 s, 50 个输出样点)（去响应时至少为上述渐变长度）内原始数据都完整时才算有效。
- **合并文件**：NaN 或无穷大的样点在合并同一台站的记录之前就当作缺数，同一时段另有文件时由它补上；重叠文件的有限值不一致时为缺数。
- **输出**：每天一个 HDF5 文件 `1_clean/data/days/YYYY-MM-DD.h5`，数组为台站 × 样点，没有有效样点处为 NaN；每台每天的有效小时数写在 `availability.csv`。这一步不按振幅去掉数据：一段记录用不用与段长有关，所以在 `swant cc` 里决定（第 3 节）。

## 3. 互相关与叠加（`swant cc`）

1. **分段**：段长 `cc.segment_s`，重叠 `cc.overlap`（Welch 平均，Seats et al. 2012）。每个无缺数的段先去最小二乘线性趋势。按台站日取去趋势后非零残差段的均方根（RMS）中位数，估计背景噪声标准差。这样可抵抗慢漂移、段间偏置变化以及只占少数段的突发干扰。含缺数的段、去趋势后残差全零的段、残差最大绝对振幅超过背景尺度 `cc.max_over_std` 倍的段不用（峰值筛选参照 NoisePy，Jiang & Denolle 2020）。默认阈值为该尺度的 20 倍（约定）。突发干扰会抬高整段记录的标准差，而当大多数段未受干扰时 RMS 中位数较稳健。取 0 可关闭峰值筛选。保留段的残差两端各加 5 % 余弦窗。日志按台站给出无缺数的段中没用上的比例（中位数、最大值、超过 50 % 的台站）。
2. **谱白化**：两台频谱先白化（Bensen et al. 2007），再算 C_ij(f) = W_i*(f) W_j(f)：

   W(f) = F(f) / [max(|F(f)|, A(f)) + 10⁻³⁰]，

   A 为 |F| 在居中窗口内的滑动平均，宽度为 11 个 FFT 频点（频带较窄时取不超过保留频点数的最大奇数），两端用边缘值延拓。频率分辨率随段长 T（秒）变化，平滑宽度约 11/T Hz。NoisePy 以频点数指定频域滑动平均（Jiang & Denolle 2020），Seats et al.（2012）也检验了以频点计的平滑宽度。|F| 高于滑动平均的频点就是互相干 F / |F|（Xu et al. 2021 比较高频密集台阵的各种归一化后推荐）。比邻近频点弱的频点改除以滑动平均，即 Bensen et al.（2007）的平滑谱白化，降低这些频点随机相位的权重。窄谱线高于滑动平均，权重至多为 1。宽谱洞内滑动平均本身也可能很小，使谱泄漏或舍入噪声获得较高的相对权重。保留 `cc.fmin_hz`–`cc.fmax_hz`，两端各四分之一倍频程余弦过渡。
3. **子叠加**：按 UTC 日内每 `cc.substack_hours` 小时分组，各段按其中点归组在频域平均，变回时延 −`maxlag`…+`maxlag`。正时延表示能量从台对的第 1 台传到第 2 台（台名排序）。FFT 算的互相关是循环相关，所以换算成采样点并取整后，段长 N 必须满足 N ≥ 2L + 1，L 为最大时延的采样点数。否则正负时延会共用采样点。
4. **叠加**（`cc.stack_method`）：每个台对只统计两台同时通过筛选的段。`linear`：各子叠加按共同有效段数加权，等价于对这些段直接求平均（线性叠加，Bensen et al. 2007）。`robust`（默认）：同样的加权平均，但每个子叠加的段数再乘一个 Huber 权重（Huber 1981），从逐时延中位数出发迭代 5 次；对子叠加做稳健叠加参照 Pavlis & Vernon（2010），Yang et al.（2023）对噪声互相关比较过这类叠加。子叠加的偏离量为 √段数 × 它与叠加结果的 L2 距离；偏离量超过该台对全部偏离量的中位数 + 2 × max(1.4826 MAD, 0.25 × 中位数) 时，权重为 (阈值 / 偏离量)²。每个子叠加只乘一个数，波形不变；没有子叠加降权时与线性叠加相同；有效子叠加不足三组时采用线性叠加，被路过的强源主导的那一天或那一小时则权重降低。权重（段数 × Huber 权重）存在 `stack.h5`，`swant disp` 的刀切按这个权重去掉每个子叠加。共同有效段数为零的台对保留零值，`count` 为 0。

### 窄带谱线检测

**检测**（`cc.notch_hz`，`2_cc/figures/ccf_spectrum.png`）：取有数据台对（多于 4000 对时等间隔取约 4000 对）叠加互相关 FFT 振幅的中位数 M(f)，其滑动中位数 B(f) 为局部背景（窗宽取 0.5 Hz 与 fmin 中较小者，换算为频点数并取整，至少 9 点，偶数再加一）。在 1.15 × fmin 至 0.92 × fmax 内初检 M/B ≥ 4 的频点。对包含初检频点的背景窗口，用相邻未包含初检频点的窗口背景作线性插值，插值较低时降低 B，以免强谱线及其两肩抬高测量谱线时的背景。

重新计算 M/B，将 M/B ≥ 4 且间隔不超过该宽度 0.12 倍（宽 0.5 Hz 时为 0.06 Hz；换算为频点数并取整，至少一个频点）的频点归为一组，若其间 M/B 降到 2 以下则分组，取组内 M/B 最大的峰。由每个峰向两侧量至 M/B < 2 的频点（或谱端），取较大的距离作为建议阻带半宽 h，至少为一个频点 Δf = fs/(2 round(maxlag × fs) + 1) ≈ 1/(2 maxlag)。半宽规则是 SWANT 自定的经验判据，其理由是谱峰两肩以内超出背景的量大于宽带水平。

中位谱检出的是全阵列普遍存在的谱线。宽带面波不会在全阵列中位谱上形成仅一两个频点宽的尖峰。该诊断自身无法区分仪器谱线和工业干扰，也不定位贡献谱线的台对或日期。

### 可选陷波

陷波由用户选择。ObsPy 的 [bandstop](https://docs.obspy.org/packages/autogen/obspy.signal.filter.bandstop.html) 和 SeisNoise.jl 的[滤波器](https://juliaseismo.github.io/SeisNoise.jl/stable/preprocessing/) 同样由用户指定频率边界。Bensen et al.（2007，图 8）展示了用陷波去除窄谱峰。SWANT 在 ±h 内使振幅为零，两侧分别由 h 到 1.5h 以余弦渐变恢复至 1。相位保持不变，但被去掉的信号也含频散信息。

中心频率 f 处的 FTAN 高斯滤波器振幅半增益半宽为 f√(ln 2/α)（第 5 节）。α = 5–75（按台距表，按波长模式为 5–50）时为 0.372f–0.096f。零增益阻带宽度与高斯半增益全带宽的比值为 (h/f)√(α/ln 2)，计入过渡带后影响宽度为该比值的 1.5 倍。例如 1 Hz 处 h = 0.02 Hz 的陷波去掉上述带宽的 5.4–20.8 %，计入过渡带后影响 8.1–31.2 %。因此宜采用窄陷波带。日志给出频点间隔、建议陷波带及未覆盖或半宽不足的谱线；谱图与到时的检查见[教程第 2 节](tutorial.zh.md#2-互相关和叠加)。

### 噪声方向及时间诊断

**噪声方向**（`2_cc/figures/noise_direction.png`，面状台阵；`swant/beam.py`）：互相关波束形成（Ruigrok et al. 2017）。C_ij(f) 为位于 x_i、x_j 的台站 i、j 叠加互相关的频谱，慢度矢量 **p** 的波束能量为

B(**p**, f) = Re Σ_ij C_ij(f) exp(i2πf **p**·(x_j − x_i))，

对每个子频段的 16 个频率和全部有数据的台对求和。极坐标图以相对该频段最大值的分贝数显示，方位角为波的**来向**，半径为慢度（s/km）。面波在 1/相速度处成环，噪声各向同性时环上均匀；零慢度附近的能量是近垂直入射的体波或各台共有的信号。日志给出最大能量的方位角和慢度。主瓣宽约 1/(f × 台阵孔径)，小台阵的低频因此较模糊，旁瓣取决于台站布局。线状台阵只能分辨沿线慢度，不画此图。

**分支**：日志按子频段给出信噪比在双支均达到 `disp.snr_min`、以及只有单支达到的台对比例（第 5 节的分支 SNR 窗）。只统计长度至少为频带几何平均频率处最快速度下 `disp.min_wavelengths` 个波长（信号窗避开零时延）、且信号窗在时延窗以内的台对。

**时间诊断**（`2_cc/figures/ccf_time_*.png`）：取三个台对的中间频带，上方为总叠加，下方为按日期排列的各子叠加（无数据处留白）。灰色信号窗位于预期快端与慢端到时之间（子叠加上为虚线），蓝色噪声窗由慢端到时之后两个最低频率周期起算。图中总叠加为按有效段数加权的线性叠加；`stack.h5` 中的稳健叠加权重见上文。

时频相位加权叠加（tf-PWS，Schimmel et al. 2011）会随数据改变波形。稳健叠加采用标量权重，保持每个子叠加的波形，再由加权结果测量相位。

## 4. 参考曲线（`swant disp` 前半）

参考曲线限定可测量的频率、群到时搜索范围和相位整周数的起点。参考群速度不准时，搜索窗和所选到时可能偏移，影响测量结果。F-J 参考随频率上升时 SWANT 会警告，提示可能的拾取错误。参考来源有三种（`disp.reference`），均为文献常用方法：

| 来源 | 内容 | 文献用法 |
|---|---|---|
| `fj` | 本台阵的 F-J 谱 | 密集台阵研究（Wang et al. 2019；Li et al. 2021） |
| `model` | 一维 Vs 模型（`depth_km Vs_km/s`）的理论相速度；或 swant inv 的三维模型（`vs_model.csv`）沿每个台对直线路径按慢度平均，每个台对一条参考 | Bensen et al.（2007）、Lin et al.（2008）用模型预测值；Levshin & Ritzwoller（2001）用三维模型沿路径的预测 |
| `file` | 一条曲线 `frequency_Hz c_km/s`，例如在 F-J 图上人工拾取 | EGFAnalysisTimeFreq 自动模式（Yao et al. 2006）要求的参考文件 |

### F-J 谱

频率—贝塞尔变换定义如下（`disp.fj_method`：默认 `mfj`，传统 `fj`；Wang, Wu & Chen 2019；Xi et al. 2021）：

  I(ω, c) = ∫ C(r, ω) J₀(ωr/c) r dr  （`fj`），  或  Re[∫ conj(C₊(r, ω)) H₀⁽¹⁾(ωr/c) r dr]  （`mfj`），

c 等于某个模式的相速度时最大。默认采用改进 F-J 法（`mfj`，Xi et al. 2021；`CC-FJpy`），对因果对称互相关计算余弦 + i 正弦谱并用第一类零阶汉克尔函数 H₀⁽¹⁾ = J₀ + i Y₀ 积分，抑制反向波交错产生的假脊。两种模式均取 max(I, 0)，即正的主瓣，与 Wang et al.（2019）和 CC-FJpy 显示谱的方式相同：J₀ 有负旁瓣，取 |I| 会把负旁瓣翻成真脊旁边的假脊。

积分用按台距排序的梯形公式（双精度），台距取整到 1 mm，相同台距的台对先取平均；mfj 排除零台距（梯形公式要求台距互不相同，规则台阵有许多相同的台距）。

### 台距加权与空间假频

所用台对为 `disp.fj_max_distance_km` 以内的台对（默认 `null`：全部）。该限制只作用于 F-J 参考谱，随后的两台法测量仍对全部有数据的台对进行（日志中两者台对数分别列出）。与 CC-FJpy 及 F-J 文献（Wang et al. 2019；Xi et al. 2021）一致，各频率共用同一个台距上限，不按频率或波长改变。由于 F-J 积分中每个台对乘以台距 r，远台对权重大，波已不可见的台距主要给积分增加噪声。台距上限和参考频带可通过互相关剖面及 F-J 谱判断（见[教程第 3 节](tutorial.zh.md#3-测量频散)）。

空间采样条件为 k ≤ π/Δr，Δr 为台对距离的采样间隔（Wang et al. 2019 式 14）。不规则面阵的台对距离密集地布满整个范围；台站间距为 Δx 的测线，台对距离都是 Δx 的整数倍，频谱在 f = c/(2Δx) 以上有空间假频，`swant disp` 会提示空间假频的起始频率。

### 自动拾取

在 `disp.fj_band_hz` 内，逐频率找出 `data.velocity_range_kms` 内部的正局部峰。每个候选峰的振幅 A 除以该频率最高候选峰的振幅。借鉴 [pysismo 的曲线评分](https://github.com/bgoutorbe/seismic-noise-tomography/blob/master/pysismo/pscrosscorr.py#L2824)，用动态规划选择使 ΣA − w Σ(Δc)² 最大的路径。Δc 是前后两个拾取的速度差（km/s），w 为 `disp.fj_smoothness`，默认 10。速度跳变 0.1 km/s 会扣 0.1 分。某频率的候选峰扣分都多于得分时不拾取：低频端波长接近台阵长度，基阶在速度范围内可能没有峰，硬选一个会把上面各频率的脊拖到弱旁瓣上。给了引导点时每个频率都拾取，因为允许不拾取会使脊在基阶较弱处换到别的模式。某频率无候选峰时，拾取值留空，下一段重新选脊。设为 0 可恢复逐频率取最大值的方式，此时速度范围边界上的最大值会被丢弃。

### 引导点与参考曲线平滑

设置 `disp.fj_points` 后，每个点先在对数频率轴上找到最近的有峰频率，再固定速度最接近的正内峰。动态规划同时使用引导点（多个引导点对应同一频率行时最后一个优先），沿峰选取使归一化峰高的平方根之和减去对数频率与对数速度间斜率平方积分的 10 倍后得分最高的路径。这让路径可以沿引导点之间较弱的脊前进。无峰的频率行没有拾取值。引导脊先在全部测量频率上追踪，再截取 `disp.fj_band_hz`。

拾取值均经抛物线亚网格精化，再按周期做稳健局部线性回归（rlowess，窗宽 0.3，至少 7 个邻点（若有），Cleveland 1979；与其参考实现即 R 的 lowess 相同：稳健重拟合中邻点权重全为零的拾取保留自身值，残差降到舍入误差时停止重拟合）。参考曲线在有效拾取点之间按 ln f 对速度做线性插值，可跨过没有拾取值的频率行，首尾不外推。连续的强高阶模式或空间假频仍会误导自动拾取。基阶脊判读、引导点及限频操作见[教程第 3 节](tutorial.zh.md#3-测量频散)。

F-J 参考至少需三个拾取点。文件参考在端点之间按 ln f 对 ln c 插值。

参考群速度：U = c / (1 − d ln c / d ln f)，在每段连续频率上按对数频率差分（Bensen et al. 2007 式 7）。

### 测线的局部参考

速度沿测线变化很大时，全台阵共用的一条曲线会偏离许多台对的真实值，使整周数定错。因此 `data.array: line` 且用 F-J 参考时，每个台对有自己的参考曲线（`disp.fj_window_wavelengths`，默认 4；`null` 为全台阵一条）：

1. 窗口沿测线移动，只用窗口内的台对计算 F-J 谱。滑动窗是面波研究横向变化的常用做法（Hayashi & Suzuki 2004；SWIP，Pasquet & Bodet 2017；密集台阵噪声的滑动子台阵，Wang et al. 2020）；
2. 每个频率的窗长为 `fj_window_wavelengths` 个波长，频率越高窗越短（随频率变化的窗，Vignoli et al. 2016）；窗内不足 30 个台对时取最近的 30 个；
3. 每个窗口从全台阵曲线的最低频率起追踪一条连续的脊线，拾取和平滑方法同上；
4. 台对的参考为沿直线路径平均的相慢度（Woodhouse & Dziewonski 1984）。

全程只用互相关，不用速度模型。面阵仍用一条曲线：台间距大于短波长时，几个波长长的窗口内台对太少。

### 更新模型参考

参考决定群到时的搜索窗及整周数。重复使用三维模型作参考可能使测量值偏向模型，在残差降低的同时强化整周数的系统误差，尤其是穿过强横向异常的测线（第 8 节）。因此首轮反演的三维模型至多再作一次频散参考，读入时 SWANT 在日志中报告。测量顺序见[教程](tutorial.zh.md#更新参考曲线选做)。

## 5. 两台法相速度和群速度（`swant disp` 后半）

默认测量频带从 cc.fmin_hz / (1 − √(ln 2/5)) 至 cc.fmax_hz / (1 + √(ln 2/5))，向内取到测量网格频率。对每个台对、每个测量频率 f（1-2-5 网格：在 1–2、2–5、5–10 × 10^k Hz 各段内以该段下端的十分之一为步长，即 1.0、1.1、… 1.9、2.0、2.2、… 4.8、5.0、5.5、… 9.5、10 Hz；相邻频率相差 4–10 %，接近 AFTAN 和 EGFAnalysisTimeFreq 对数等间隔网格的相对间距，取整齐的数）：

1. **单侧信号**（`disp.branch`）：默认对称分量，即正时延与反转后负时延的平均（Bensen et al. 2007）。`stronger` 在全叠加上为每个台对选择 SNR 较高的一支，留一组的波形沿用此支。分支 SNR 为预期速度到时窗内峰值绝对振幅除以窗后 RMS（见 `branch_snr`）。`measurements.h5` 记录分支 0、1 或 −1。与路径成 θ 角入射的噪声可能使视速度偏快 1/cos θ（Tsai 2009）。
2. **窄带滤波**：高斯滤波器 G(f′) = exp[−α ((f′ − f)/f)²]（相对带宽不变，FTAN；Levshin & Ritzwoller 2001）。取 `disp.alpha_mode: distance` 时，α 按台距取值，与 EGFAnalysisTimeFreq 相同（Yao et al. 2006）：0 km 为 5，100 km 为 8，250 km 为 12，500 km 为 20，1000 km 为 25，2000 km 为 35，4000 km 为 50，20000 km 为 75，其间线性插值，超出端点取端点值。默认取 `disp.alpha_mode: wavelength`，令 α = clip(max(α_dist, 5 √(max(N_λ, 3)/3)), 5, 50)，其中 N_λ = r f / c_ref，短路径保持足够宽的滤波器以免零时延能量渗漏，波长数多的路径用较窄的滤波器。宽度随波长数变化的依据是时间分辨率最好的滤波宽度（Inston et al. 1971；Cara 1973）：到时随频率近似线性变化时，滤波后波包最短的 α = π N_λ (c/U) |d ln U / d ln f|，与 N_λ 成正比。在四套合成数据的参考曲线上，α/N_λ 的中位数为 1.8–2.0；第二遍用 5/3，第一遍还没有压制其他波，取介于常数与正比之间的平方根。
3. **群到时** t_g：每个频率在 r/((1+w)U_ref) 到 r/(max(0.5, 1−2w)U_ref) 之间取包络的内部极大值（最多 6 个，取最大的），w = `disp.group_window`（默认 0.3，慢速一侧放宽，盆地里的到时在这一侧）；再用动态规划在各频率间追踪一条连续的到时脊，像 AFTAN 和 pysismo 那样跟脊而不是逐个频率取最大值：最大化归一化包络高度之和减 10 Σ(Δln U)²、向快速跳变再减 4 Σ(Δln U)²、超出参考 ±w 的部分减 2 max(|U/U_ref − 1| − w, 0)²。偏离 ±w 的候选峰至少达到最强候选峰的 25 %。在有效时延范围内搜索内部峰；默认速度搜索范围为 U_ref 的 0.5–1.3 倍。**信噪比**：峰值采样点的包络除以 max(r/((1−w)U_ref), t_g) 后两个周期起到未渐变时延窗末尾（至少是未渐变部分最后 15 %）的滤波信号实部均方根，不含末端渐变窗（1 s 与半个分支长度中较小值）（滤波前在这里做了尖灭）。
   **群速度** U = r / t_g。到时归属于滤波信号在 t_g 处的瞬时频率（t_g 两侧两个单样点相位差的亚采样线性插值，与 AFTAN 的 `fmax` 算法相同，直到奈奎斯特频率都不会卷绕，并要求 |f_inst/f − 1| ≤ min(0.5, √(2/α))），而不是滤波器的中心频率（Levshin et al. 1972；Bensen et al. 2007）；在每一段连续有到时的频率内，把群到时从瞬时频率按 ln f 插值回这一段的测量频率，不跨越缺口；某频率自己的到时不合格（信噪比不够或没有到时）时拒掉。
   当 `disp.phase_match_isolate: true`（默认；两遍法 AFTAN，Levshin & Ritzwoller 2001）时，对每段可用频率用第一遍群到时曲线做相位匹配均衡（平顶频域窗在频段两端分别延伸 f_edge √(0.5/α_edge)），在压扁的脉冲主峰附近用尺度无关的 `tgauss` 时域窗（AFTAN；窗长系数 `fmatch` 取其默认值 1）隔离基阶面波、压制高阶与尾波干扰，再在隔离后的波形上重测 U 与 c。 在 `wavelength` 模式下，隔离后改用 α = clip(max(α_dist, 5 max(N_λ, 3)/3), 5, 50)，用于第二遍群到时、相位匹配及留一法误差估计。第二遍未找到有效峰时沿用第一遍到时和瞬时频率。信噪比仍按第一遍计算。
4. **相位匹配滤波**（Herrin & Goforth 1977；FTAN）：频谱（启用 `phase_match_isolate` 时为隔离后的波形）乘以 exp(iΨ)，Ψ(ω) = ∫ t_g dω，消去到时的频散，相位 Φ(f) 为 F(f′) exp(i[Ψ(2πf′) − Ψ(2πf)]) 在 f 附近按高斯权求和所得复数的辐角。直接在 t_g 读窄带信号的相位，在滤波带内群延迟随频率变化时会有偏差。这里和第 6 步的 t_g 是第 3 步的群到时曲线（瞬时频率处的），与 AFTAN 用实测群速度曲线构造滤波器相同：频散陡变处，滤波器中心频率上的包络极大最多偏一个周期，用它构造的 Ψ 会使相位偏转最多半周，足以让整周数滑到相邻一周。在所测频段两端以外，群到时按参考群速度的形状延续并与端点相接：两端附近的高斯滤波会用到这些频率，若在那里取常数，脉冲中残留的频散会使 2–3 个波长处的 c 偏慢（只有基阶、没有噪声的示例层状模型上 1.4–1.9 %，按参考延续后 0.1–0.6 %）。
5. **相位走时**：

   t_p = −(Φ − π/4) / (2πf) + N / f，  c = r / t_p，

   π/4 是 J₀ 的远场相位（Lin et al. 2008），N 为整周数，随后用精确汉克尔函数 H₀⁽²⁾(kr) 做有限距离相位改正（消除 2 个波长处约 0.08 % 的远场近似偏差，随 (kr)⁻² 衰减）。r 为 WGS84 椭球上的距离（Vincenty 1975）。
6. **整周数**：将一段可用频率截到插值回测量网格的群到时所在的范围（两端各多留一个）：再往外，相位匹配滤波的群延迟只能取常数。这样的群到时不足两个的段不测（`no_arrival`）：未插值的滤波中心到时在频散陡的地方可偏差到一个周期（第 4 步），足以让整周数滑动。在该段最低频率处，取使 t_p 最接近 r/c_ref 的 N。相邻 N 的走时差为一个周期，一阶近似下对应相对速度差 λ/r。参考误差 e 须满足半周期条件，其一阶近似为**路径不超过 1/(2e) 个波长**（`disp.reference_error`，默认 0.1，即 5 个波长）。这是对 e 的一阶近似：路径上有 n 个参考波长、真实速度比参考慢 e 时，周数偏 n e / (1 − e)，在 (1 − e)/(2e) 个波长（4.5 个）处已到半周。SWANT 采用一阶近似的界限 1/(2e)。起点处路径更长的段不测（原因 `cycle_ambiguous`）；该频率的群速度超出参考 ±`disp.group_window` 的段也不测：参考偏得太远，定不了周数（群速度按自身质控判定）。然后用实测群延迟预测更高频率的相走时（AFTAN），并取最接近预测值的整周数：

   ω_k t_pred,k = ω_(k−1) t_(k−1) + ½ (t_g,k + t_g,k−1)(ω_k − ω_(k−1))，

   在比测量网格密 4 倍的频率上递推；与预测值相差超过 `disp.slip_cycles` 周（默认 0.3）时该段结束。漏掉的跳周会让曲线弯折：在至少三个连续通过质控的相速度频点段内计算 U_implied = c / (1 − d ln c / d ln f)（Bensen et al. 2007，式 7）。从第一个 |U_implied/U − 1| > 0.3 的频率起拒掉该段余下的相速度；U 自身即使未通过质控也参与比较，U 缺失时跳过检查（原因 `phase_slip`；与 ftan-ambient-noise-picking 的一致性检查相同）。
   **整周数的前提**：在确定 N 的频率处参考应接近该台对真实速度。SWANT 无法直接检验这一点。若 `phase_curves.png` 中 16–84 % 相速度带远离参考，这是警讯；错误的整周数可能把真实差异折回到参考附近，局部强异常也可能只影响少数台对。提高参考频带下限可能使定整周数的频率升高，路径包含的波长数增加，导致超过 1/(2e) 条件的测量被剔除。已有上次 dispersion.csv 时，跨次诊断统计共同接受的相走时满足 |r / c_new − r / c_old| f > 1/2 的值，反映测量对整周选择的敏感性。判读见[教程第 3 节](tutorial.zh.md#3-测量频散)。
7. **误差**：对 `swant cc` 的子叠加做逐个删除的刀切法（每次去掉一个子叠加；Efron & Stein 1981），子叠加权重相等时 σ² = (g−1)/g Σ (c_i − c̄)²，U 同样。权重不等时（各天时长不同、稳健叠加权重）用 Busing 等（1999）的不等组形式：p_i 为被删子叠加在叠加中的权重占比，h_i = 1/p_i，伪值 q_i = h_i c − (h_i − 1) c_i，其均值 c_J = Σ p_i q_i，σ² = (1/g) Σ (q_i − c_J)² / (h_i − 1)；报告的速度仍是全叠加的测量值。只统计非零权重且删去后仍有剩余数据的组，至少需三组。相速度刀切值对齐到全叠加的整周数；群速度刀切在以全叠加到时速度（无到时时用参考 U）为中心的 ±w 对称窗内搜索。它只反映随时间的可重复性，不包括参考曲线、整周数和噪声方向性的误差。
8. **质量控制**（门限都在 `disp` 里），c 和 U 分别做（整周数和相位递推只涉及 c）：

| 判据 | 默认 | 依据 |
|---|---|---|
| 信噪比 ≥ `snr_min` | 10 | Bensen et al.（2007）和 Lin et al.（2008）用 10，EGFAnalysisTimeFreq 用 5。合成测线上每个台对有自己的局部参考（第 4 节），取 5 时接受值约为 1.7 倍，整周数错误不增；面阵上取 5 会使整周数错误增多（1.2 % 对 0.3 %） |
| 路径 ≥ `min_wavelengths`（c）/ `group_min_wavelengths`（U）个波长（c：测量前按 λ = c_ref/f 筛一次，测出后再按实测 c 筛一次；U：λ = c_ref/f） | 2 / 3 | 远场近似：Bensen et al.（2007）对群速度要求 3；Luo et al.（2015）表明相速度 1–2 个波长即可 |
| σ ≤ `max_jackknife_rel` × c（或 × U） | 2 % | 约定取值；设为 `null` 即不用。对 c，该段在第一个不满足的频率处截止：追踪的整周数不跨过随时间不可重复的值 |
| 只留一段连续、至少 `min_points` 个频点 | 6 | 每个台对和速度类型保留最长合格段，等长时选平均 SNR 较高者；长度为约定取值 |

**空间一致性检查（仅相速度）**：默认 `disp.tomographic_qc: true`。按 Bensen 等（2008）和 Moschetti 等（2007）的做法，用初次通过质控的相走时在每个频率拟合过度平滑的速度图，剔除走时残差偏离该频率残差中位数超过 3 倍标准差的测量（`tomographic_residual`）。标准差取稳健估计 1.4826 × 绝对中位差，与 surfpy 的层析质控（`raytomo/tomorun.py`）相同：Bensen 等（2008）用均方根，而均方根会被离群值本身抬高（第 9 节的合成数据上，用均方根留下的差半周以上的值约多一倍）。SWANT 在局部平面坐标的粗网格上拟合慢度，网格间距取两个中位最近邻台距与该频率中位相速度对应波长中的较大值，沿直线路径对双线性插值慢度积分；台对不足 10 个或参与拟合的网格节点不少于台对时跳过检查。剔除后重新保留每个台对最长的合格连续段。真实的局部异常也可能产生较大的残差，系统性的整周数错误仍可能漏过。

**噪声源不均匀的改正（仅相速度）**：设 `disp.direction_correction: true` 时启用（默认 `false`；面状台阵；`swant/noise_direction.py`）。SWANT 按 Yao & van der Hilst（2009）和 Wang 等（2016）的做法，由互相关估计噪声能量随方位的分布，在空间一致性检查之前从 c 中扣除它造成的偏差。远处噪声源的波以平面波穿过台阵；E(θ) 为来自方位 θ 的能量，则相距 r、第二台位于第一台方位 φ 的两台，其互相关谱为

$$C(f)=\frac{1}{2\pi}\int_0^{2\pi}E(\theta)\,e^{\,i k r\cos(\theta-\varphi)}\,d\theta ,\qquad k=2\pi f/c .$$

能量均匀时为 J₀(kr)。E 随方位变化平缓时，c 的相对变化为路径方位上的 E″/(2E(kr)²)（Weaver et al. 2009；Froment et al. 2010；对称分量以 E(φ) + E(φ + 180°) 代替 E）：沿噪声最强方向的路径测得偏慢，其两侧的路径偏快，路径越长偏差越小。强而窄的噪声源两侧该展开式不成立，SWANT 直接计算上述积分。

1. **能量**：每个频率用被接受且通过空间一致性检查的台对，取其互相关谱的实部和虚部，以带一阶差分平滑的线性最小二乘（Yao & van der Hilst 2009 式 17）求每 4° 一点的 E（其间线性），并要求 E ≥ 0；平滑权重由广义交叉验证确定（Golub et al. 1979）。k 取自该频率全部接受值拟合的平滑速度图（直射线，网格间距取中位台距与一个波长中的较大值）；若用每个台对自己的 c，偏差会被解释成沿路径的能量。每个频率至少需要 90 个被接受的台对（与方位点数相同），不足的频率在 ln f 上插值。
2. **偏差**：对 E 在每条路径上的合成互相关做与实测相同的测量（上述第 1–6 步），除以均匀能量的测量值再减 1。
3. **改正**：c 除以 1 + 偏差；第 1–3 步共做两遍。

合成互相关测不出速度，或 E 与均匀能量两者的相位相差四分之一周以上时，两台之间的直达波不再主导该到时，该值剔除（`source_direction`）。白化后的记录在每个台站的功率相同，与仪器增益、到噪声源的距离和途中的衰减无关，因此所有互相关共用一个比例常数，它在偏差中消去。台站本地噪声和两台之间的衰减仍会减弱个别互相关，但不随路径方位变化，在最小二乘中表现为残差。`measurements.h5` 保存扣除的偏差（`direction_bias`）和 E（`noise_energy`，方位见 `noise_azimuth_deg`）。群速度不做改正。

合成检验（100 个台、平面波互相关、介质带横向构造和两个模式）：能量随方位平缓变化约 4.5 倍时，按路径方位每 15° 统计的中位偏差不超过 0.04 %（2–3 个波长的路径为 0.4 %）；80 % 能量来自一个 90° 扇区时达 6.0 %。改正后分别为 0.03 %（0.12 %）和 1.4 %，后一种情形差半周以上的值由 4.3 % 降为 2.3 %。能量均匀时改正不改变结果（误差中位数均为 0.19 %）。另用模拟波形经 `swant cc` 得到的互相关检验（80 % 的噪声源在一个 45° 扇区，其余遍布台阵周围，层状介质）：估计的能量峰在该扇区内，但台阵上能量的峰值只有平均值的 2–4 倍，偏差本来就小，改正前后 c 误差中位数均约 0.33 %。因此只有能量几乎全部来自一两个扇区时改正才有明显作用；`swant disp` 的用时约为原来的二到五倍。

每个被拒的值都记下原因（`measurements.h5` 中的位掩码 `reason` 和 `reason_u`，名称见 `swant.dispersion.REASONS`）。`median_vs_reference.csv` 逐频率比较接受值中位数与参考。偏离很大或突然跳变时应检查参考和整周递推；偏差小也不能单独证明测量准确。

**在精确互相关上的精度**（频散介质的 J₀ 谱，`tests/test_measurement.py`，SNR 门限 5，关闭刀切质控，采用默认自适应滤波）：c 在 5 个波长以上 95 % 误差在 0.4 % 以内，3–5 个波长在 1.5 % 以内；U 的 95 % 误差在 1 % 以内，测试中中位偏差绝对值小于 0.7 %（滤波器带宽会影响包络峰的位置）。

### Love 波（`data.wave: love`）

Love 波的质点沿水平方向、垂直于传播方向振动，因此用两个水平通道合成的横向分量测量。这里没有提到的步骤与第 2–5 节相同。一次运行只测一种波，两种波各用一个配置和一个 `output_dir`。

1. **北、东分量**（`swant clean`；`swant/horizontals.py`）。同一台站的两个通道（`data.horizontal_channels`）的位置码、采样率须相同，通道代码只差最后一个字母。每个通道的方位角取自第一个给出它的来源：响应文件（`data.response`，StationXML，逐时段）、SAC 头段 `cmpaz`、以 `N`（0°）或 `E`（90°）结尾的代码。以 1、2 结尾的代码不说明方向，三处都没有时 clean 停止并列出台站。由两道记录解出北、东分量（方位角为 a 的通道 r = N cos a + E sin a），两个通道不必垂直（夹角至少 30°）。只有两个通道都有数据的采样才有效。某一台的方位角差 δ 时，TT 中的 Love 波约乘以 cos δ，并混入 Rayleigh 波能量。
2. **白化与互相关**（`swant cc`）。两个分量除以同一个谱：第 3 节的谱，其中 |F| 换成 √(|N|² + |E|²)。N 与 E 的比值记录了振动方向，分别白化会破坏它。Lin et al. (2008) 用东分量的平滑谱去除两个分量；√(|N|² + |E|²) 不随坐标轴转动而变，结果也就与坐标轴方向无关。两个分量的时段剔除相同。每个子叠加的 NN、NE、EN、EE 再按大圆路径在两台各自的方位角旋转为横向–横向（TT）和径向–径向（RR）（Lin et al. 2008，式 1）。稳健叠加的权重由 TT 和 RR 一起求出，两者共用。`stack.h5` 中 `ccf` 是 TT，`ccf_rr` 是 RR；`2_cc` 的图画 TT。
3. **互相关中有什么。** 各向同性噪声中 Love 波和 Rayleigh 波的功率为 P_L、P_R 时（Aki 1957；Haney et al. 2012；Takagi & Nishida 2022）

   TT ∝ P_L [J₀ − J₂](k_L r) + P_R [J₀ + J₂](k_R r)，  RR ∝ P_R [J₀ − J₂](k_R r) + P_L [J₀ + J₂](k_L r)。

   J₀ + J₂ = 2 J₁(x)/x 比 J₀ − J₂ = 2 J₁′(x) 多衰减 1/x 倍，因此两种波功率相同时，TT 中的 Rayleigh 波在 2 个波长处约为 Love 波的 8 %，4 个波长处约 4 %，并不为零。
4. **F-J 谱。** 由各阶贝塞尔函数的正交性，组合

   I(ω, c) = ∫ [TT J₁′(kr) + RR J₁(kr)/(kr)] r dr ∝ P_L δ(k − k_L)/k，  k = ω/c，

   只含 Love 波，TT 和 RR 中的 Rayleigh 波相互抵消（多分量 F-J：Hu et al. 2020）。只用 TT 时，在高于 Rayleigh 波频散曲线的速度上留有一片宽的 Rayleigh 波能量。在 50 台的合成互相关上，用 TT 和 RR 时没有一个频率的最高峰偏离 Love 波真值 5 % 以上；只用 TT 时，Rayleigh 波功率为 Love 波的 1、4、16 倍，偏离的频率分别占 0、12、60 %。用 `mfj` 时，因果谱的虚部乘以 Y₀、Y₂ 的同样组合后加入（Luo et al. 2022）。测线的局部参考用同一个积分。`disp.reference: model` 由模型预测 Love 波。
5. **两台法测量**用 TT。J₀ − J₂ 的远场相位与 J₀ 相同，上面第 5 步的 π/4 不变，但下一项是 +7/(8kr)，不是 −1/(8kr)，因此有限距离改正用 H₀⁽²⁾ − H₂⁽²⁾ = 2 H₁⁽²⁾′ 代替 H₀⁽²⁾。不改正时，c 在 2 个波长处偏低 0.55 %，3 个波长处偏低 0.25 %；Xie et al. (2023) 讨论了水平分量的这种偏差。这一步没有去除 TT 中的 Rayleigh 波：两种波功率相同时，2 个波长处最多使 c 改变约 0.6 %，Rayleigh 波更强时更大（功率为 Love 波 4 倍的合成互相关：c 的误差中位数在 2–2.5 个波长处为 0.8 %，3–4 个波长 0.6 %，4–6 个波长 0.24 %）。需要时把 `disp.min_wavelengths` 提高到 4。

**Love 波不能用的功能。** `disp.direction_correction` 会报错：噪声不均匀时，与路径斜交的 Rayleigh 波也进入 TT，只用 TT 分不开两者。不画 `noise_direction.png`：各台对的横向不同，整个台阵的 TT 互相关合不成一个波束。

## 6. 三维反演（`swant inv`）

### 数据与周期选择

相速度、群速度或两者（`inv.data`：默认 `phase`、`group`、`both`）在 1-2-5 测量网格中每隔五个取一个频率，即 1、1.5、2、3、4、5、7.5 × 10^k Hz（每十倍频程 7 个，相邻相差 25–50 %）。可用频带端点与最近选中频率之比（大数除小数）至少为 1.15 时也保留；没有可用网格频率时保留两端。这减少高斯滤波器重叠带来的冗余（α = 5 时相对半增益半宽 √(ln 2/5) ≈ 37 %）。相同两位置间的台对取速度平均。数据项采用相对走时残差，离群值稳健加权；相、群走时同样处理，测量刀切误差用于频散质控。

### 深度网格

所用的每类速度，每个周期取各台对的中位数（该周期至少要有 max(5, min(50, floor(台对数/4))) 个台对；不够的周期也不进三维反演）。波长（速度 × 周期）用相速度算，只用群速度时用群速度算。深度节点从 0 开始，步长 max(最短波长/4, 深度/4)，到超过最长波长一半的第一个节点为止（常用的探测深度估计，Foti et al. 2018 第 4.2.3 节），最后一个节点是固定的半空间。深度取整齐的数：第一步为最短波长的 1/4 取到 1、2 或 5 × 10^k km，从四步深度起先令下一节点比上一节点深四分之一，取到 1、1.5、2、3、4、5、7.5 × 10^k km（与反演频率相同的整齐数，相邻相差 25–50 %），例如 0、0.02、0.04、0.06、0.08、0.1、0.15、0.2、0.3、0.4、0.5、0.75 km。

### 起始模型

一维模型用对 ln Vs 的阻尼、平滑高斯—牛顿反演拟合所用的平均曲线。数据项为各观测的相对速度残差平方的均值。起始值取每个平均速度 v 在深度 v T / 3 处 Vs = 1.1 v（构建初始模型常用的波长—深度近似，Foti et al. 2018；只拟合群速度时，从均匀模型出发可能落到高速盖层压在慢半空间上的解）。平滑作用于模型本身 ln Vs 的深度梯度（Shaw & Orcutt 1985；Constable et al. 1987），使各轮优化同一模型罚项；罚项为伪 Huber 形式（Charbonnier et al. 1997）：梯度小时按平方、陡时按线性，速度台阶留在两个节点之间，不被摊成斜坡。在模型深度归一化坐标中，罚项过渡梯度为平均曲线 ln v 的跨度。一维求解器平滑系数 0.003，更新量阻尼 0.015，采用 Vs 的 1 % 前向差分，最多 14 轮，每步 ln Vs 限于 ±0.15（小于 10⁻⁵ 时提前停止）。也可以给模型文件（`inv.start_model_file`）。

### 正演

Vp 和密度由 Vs 按 Brocher（2005）换算，或 Vp = `inv.vp_vs_ratio` × Vs（密度仍按 Brocher，见局限）；相速度和群速度来自 DSurfTomo 的 surfdisp96（Herrmann 2013；Fang et al. 2015），求根步长相同时，已用原版 Fortran 进行数值对照测试（`swant/inversion/dsurf_disp96.py`），深度核采用解析 Rayleigh 特征函数核（`sregn96` / Rodi 1975，位于 `swant/inversion/dsurf_sregn.py`，求根失败、核非有限或存在强低速通道时回退有限差分）。

求根按 0.0005 km/s 的步长扫描（DSurfTomo 为 0.005）。低速层下方或 Vs 随深度急剧增大时，两个模式可能靠得比步长更近，扫描会跳到高阶模式，而且只是有时在后面的周期找不到根；仍有周期找不到根的列改用 0.00005 km/s 重算。模型参考曲线采用同样的相速度正演。

解析核判据：在低于相速度 c 的最深层之上，对各高速层（展平后）求衰减 D = Σ k h √(1 − (c/Vs)²)，k = 2π/(T c)。任一周期（群速度取两相速度根中较大衰减）的 D > 7.5，或解析偏导失效时，整列深度核用 Vs 的 ±0.5 % 中心差分重算，包含 Vp 和密度对 Vs 的依赖。

### Love 波

`data.wave: love` 时，同一套反演改用 Love 波走时，未知量是 Vsh，即水平偏振横波的速度（文件里的列名仍是 `vs_kms`）。瑞雷波和 Love 波分开反演，各用一个 `output_dir`；不含联合反演和各向异性反演。与瑞雷波不同的地方：

- 频散方程用 surfdisp96 的 Love 分支（`dltar1`，Haskell–Thomson），地球展平后的密度为 ρ (a/r)⁻⁵（瑞雷波为 ρ (a/r)^−2.275；均同 surfdisp96）；已与 Fortran 逐位对照测试；
- 偏导数用 `slegn96`（Herrmann 2013；`swant/inversion/dsurf_slegn.py`）：每层 ∂c/∂Vs = c ρ Vs ∫(u² + u′²/k²) dz / I₁，∂c/∂ρ = (c/2) ∫(Vs²(u² + u′²/k²) − c² u²) dz / I₁，u 为位移，k 为波数，I₁ = ∫ρ Vs² u² dz。与 Vp 无关（`inv.vp_vs_ratio` 不起作用）；密度随 Vs 按 Brocher（2005）变化。群速度、映射到节点的方式，以及 D > 7.5 时改用有限差分，都与上文相同；
- Love 波模式只有在比下方半空间慢时才存在。超过半空间速度的周期没有速度值：走到这种模型的更新量按“没有降低拟合差”处理，步长减半；起始模型就没有该模式时，程序报错停止；
- 一维反演的起始值取深度 v T / 4 处 Vs = v：Love 波敏感得更浅，速度随深度按幂函数增大时约为四分之一波长（Haney & Tsai 2020，转引自 Muir et al. 2022）。在从渐变到分层的六个模型里，c 对 ln Vs 的敏感度有一半落在 0.14–0.23 个波长以上（瑞雷波 0.33–0.37），90 % 落在 0.33–0.58 个波长以上（瑞雷波 0.60–0.66）。半空间的起始值按平均频散曲线最长两个波长（有相速度时用相速度）确定的幂函数外推到该深度，一维反演中不低于这个值：半空间在三维反演里固定不变，若它接近平均速度，速度较快的各列就没有 Love 波模式了。走到没有该模式的模型时，一维反演的步长减半；都不行就保留当前模型。

深度节点（到最长波长的一半）和水平间距（中位波长的三分之一）沿用原来的规则。因此最长波长的三分之一到二分之一以下的节点，Love 波几乎约束不到，主要由平滑决定；保留较深的半空间，是因为模式存在需要它。能分辨到多深，看 `swant resolution` 和 `swant checker`。各路径速度相差很大时，平均 Love 频散曲线不对应任何一个一维模型（两套合成台阵上约差 1 %），拟合得太紧，模型就会随深度忽高忽低。因此一维反演的平滑取瑞雷波的 10 倍：三维模型的误差中位数在测线上由 16.4 % 降到 6.4 %，在有大片慢盆地的面阵上由 12.5 % 降到 11.2 %（瑞雷波为 5.7 %、4.5 %）。起始模型剩下的误差，三维反演会保留大部分，所以先看 `start_model.png`。同一台阵已经反演过瑞雷波的，把它的 `start_model.csv` 填到 `inv.start_model_file`。

### 三维直接反演

（Fang et al. 2015，DSurfTomo 的方法；`swant/inversion/dsurf_*.py`）：未知量是三维网格上的 Vs（水平间距 `inv.grid_km`，默认为`inv.band_hz` 内全部实测相速度波长的中位数（仅群速度反演时用群速度波长）的三分之一，向下取到 1、1.5、2、3、4、5、7.5 × 10^k：面波的横向分辨率约为一个波长）。每轮迭代在当前相速度图或群速度图里用快速行进法（Rawlinson & Sambridge 2005；DSurfTomo 的 CalSurfG，来自 FMST）追踪每个周期的射线，计算深度核，求 Vs 的更新量：

  min (1/S_W) ‖W((G Δm − r) / t_obs)‖² + (w²/n) (‖D_h(u + Δu)‖² + 0.5² ‖D_z(u + Δu)‖²) + (d²/n) ‖B(u + Δu)‖²

r = t_obs − t_pred 为走时残差，t_obs 为观测走时，G 为走时导数，W = diag(w_i) 为 Huber IRLS 权重，S_W = Σ w_i²，n 为参数个数。相对起始模型 m₀ 的速度扰动为 u = (m − m₀) / m₀，更新为 Δu = Δm / m₀。正则化权重为 w = `inv.weight` 和 d = `inv.damping`。水平一阶差分 D_h 乘以 (λ/3)/h，λ 为走时数据的中位波长、h 为网格间距：度量 u 在三分之一波长上的变化，即其梯度的离散形式，因此同一权重在任意网格上的平滑程度相同（相邻节点的普通差分随 h 变小，网格越细平滑越弱）。D_h 和阻尼对角矩阵 B 使用同一权重，即各节点深度支撑宽度与反演区间间距中位数之比的平方根，最大为 1。垂向算子 D_z 惩罚内点相对于两邻点连线的偏离的两倍，乘以间距中位数与两侧较短间距之比的平方根。反演深度区间两端使用镜像邻点计算垂向差分，平方权重为整格的一半。与 DSurfTomo 的主要差异如下。

- 平滑和阻尼作用于模型本身（Occam 的 "jumping" 形式；Constable et al. 1987），约束的是最终模型，不随迭代累加；但结果仍随迭代次数变化，因为每轮都重新追踪射线、重新更新 Huber 权重、更新量限制在 0.5 km/s 以内、Vs 限制在上下限之间；
- 更新量先检查再接受（带 Armijo 条件的回退线搜索；Nocedal & Wright 2006 第 3.1 节；同 SimPEG，Cockett et al. 2015）：拟合差与模型项之和没有下降时步长减半，最多四次；仍不下降，或预计的下降（梯度与更新量之积的一半，即牛顿减量；Boyd & Vandenberghe 2004 第 9.5.1 节）不到目标函数的 0.1 %，就结束迭代。DSurfTomo 总是走满步，在有强异常的测线上会越过极小点，使拟合重新变差；
- 数据项和模型项均为无量纲均值，默认 w = 0.15、d = 0.03（即相对走时残差均方根与按三分之一中位波长尺度归一的相对速度变化均方根之比）；仍可用 `swant lcurve`（L 曲线，Hansen 1992；拐角取对数坐标下曲率最大处，Hansen & O'Leary 1993）检查残差与粗糙度的折中；残差和粗糙度都大于另一权重的点不参与找拐角（正则化解此消彼长，这样的反演多在小权重时出现，没有收敛到正则化解）；
- 台站几何、快速行进和射线采用双精度，减小密集网格上的舍入误差；
- 每轮最小二乘采用双精度 LSMR 及列归一化（Fong & Saunders 2011；Paige & Saunders 1982），容差 10⁻⁶，条件数上限 10⁸，迭代上限 min(m,n)，提前停止时写入日志；
- 群速度走时的射线和导数 −ds/U² 与走时本身一样在群速度图里计算，使 G 正是所算走时的导数；DSurfTomo 在相速度图里取射线和导数。
- 导数沿整条射线积分：DSurfTomo 的射线走到离震源两步（一个粗网格间距）以内就停，最后这一段不计；接收点离震源这么近时整行为零；一步跨过 B 样条单元边界时，把起点在旧单元里算的权重加到新单元的顶点上。射线点越出网格北边或西边不到一格时，这里拉回到边上；DSurfTomo 任它留在外面，那里插值得到的速度会经过零，这条射线的权重可放大上万倍。台对很短的测线上，缺的这一段占路径的很大一部分。

前两项差异定义了 SWANT 的 `inv.weight` 和 `inv.damping` 的尺度；DSurfTomo 原版采用不同的权重归一化方式。

### 稳健加权

相对残差偏离本周期中位数超过 `inv.outlier_mad` × 1.4826 MAD 的走时按 Huber IRLS 赋权 √(k × scale / |r − med|) 而非置 0（Rousseeuw & Croux 1993；k = 3 为"非常保守"，Leys et al. 2013），在压制离群值的同时允许真实局部异常随迭代收敛。按周期和速度类型分别计算；不足 20 条残差的周期与同类相邻周期合并，直到有足够残差，MAD 为零时权重保持 1。

`4_inv/data/dsurftomo/` 里的工程是 DSurfTomo 的文件格式，原版程序可以直接运行（需重新设置原版自己的正则化权重；常 Vp/Vs 设置也需在原版正演中另行实现）。

## 7. 分辨率检验（`swant checker`）

棋盘检验（Lévêque et al. 1993）：反演更新的节点上起始模型乘以 1 + a sin(πx/s) sin(πy/s)（外边界和半空间保持不变），a 为 `checker.amplitude`（默认 0.1），s 至少为网格间距的 2 倍；给 `--flip-depth` 时该深度以下符号反转。

### 合成观测

用同样的台对和周期正演走时，加高斯噪声（`checker.noise` 为 auto 时按周期和速度类型取实际反演剩余走时残差的 1.4826 MAD，使检验与数据的噪声水平相当；Rawlinson & Spakman 2016），用与实际数据相同的设置反演。

### 恢复统计

`recovery.csv` 按深度给出有数据（DWS > 0）的节点上恢复扰动对真实扰动的相关系数和过原点的回归斜率（Σ 真实 × 恢复 / Σ 真实²）；测线只计离任一台站不超过半个水平网格间距的节点，因为测线旁的值由平滑带出。斜率量化该尺寸图案的整体振幅恢复比例。DWS（走时偏导数绝对值之和）表示节点的数据灵敏度。随着深度增加，敏感面波波长变长、长周期路径数减少，横向分辨率相应变宽，因此分辨率随尺度和深度变化，按浅部到深部的波长测试多个尺寸（Lévêque et al. 1993；Rawlinson & Spakman 2016）。

棋盘检验使用与反演相同的正演和路径，量化覆盖和正则化对指定图案的恢复能力。实际模型还可能受整周数错误、高阶混合和射线近似误差影响。

### 测线图案

线状台阵（`data.array: line`）：图案为 1 + a sin(π(u/s − shift))，u 是沿线距离、shift 以格宽计，测线无论落在网格何处都看到完整幅度；由于只统计台站附近的节点，单个图案的结果取决于异常波峰与过零点相对台站及合成噪声的位置，因此 `swant checker` 计算沿线 4 个相位（平移 0 和 1/2 格，各取正负号；Zelt 1998；Rawlinson & Spakman 2016）。`recovery.csv` 写 4 相位均值，日志按深度报均值与最小–最大范围，`model.csv` 和沿线剖面图 `checker.png` 对应未平移的图案。

### 平均核（`swant resolution`）

最后一轮迭代求极小的二次函数，矩阵为 GᵀG + P：G 是最终模型处加权的走时偏导数，P 是第 6 节的平滑和阻尼。其分辨率矩阵（Backus & Gilbert 1968；Aster et al. 2013）

    R = (GᵀG + P)⁻¹ GᵀG = P⁻¹Gᵀ (I + G P⁻¹ Gᵀ)⁻¹ G

说明每个节点的含义：m = m₀ + R (m_真 − m₀)，再加上数据误差的影响，因此 R 的第 i 行就是节点 i 的平均核。它不同于敏感核（深度核）∂c/∂Vs：敏感核是某一周期在某一模型中的性质，是 G 的组成部分；平均核则由全部周期和路径的敏感核与平滑、阻尼共同决定。第二种写法（Tarantola 2005）只需与数据个数同阶的矩阵，直接求解，不用迭代或随机抽样。R 的迹是数据能分辨的参数个数。对相对扰动 δVs / Vs₀，`resolution.csv` 给出每个核的

- 水平分辨率：对深度求和后的核拟合高斯函数，取两倍标准差（Levshin et al. 2005），不小于网格间距。高斯函数以节点为中心，核偏离节点时这个数偏小，要与下一项一起看；
- 核中心偏移量：节点到同一个核的中心的水平距离，中心 x_c = ∫x A² dS / ∫A² dS，Backus & Gilbert（1970）的展布以它为中心时最小。Fichtner & Trampert（2011）把这种偏移称为 distortion。偏移与水平分辨率相比不小时，该值反映的是节点旁边的构造；
- 所平均深度范围的中心和厚度：各深度求和后的核按 Backus & Gilbert（1970）求中心和展布，12 ∫(z − z_c)² A² dz / (∫A dz)²，长度为 L 的箱形核结果就是 L；
- 总和：均匀扰动全部恢复时为 1，停留在起始模型时为 0。

图中给出三个深度的核，各画平面图和剖面（同 Zaroli 2019），以及各深度层对各深度模型值的贡献。

测线示例（第二部分）的最终 Vs 与真模型在节点上相差的中位数为 6.0 %，与按平均核平均后的真模型相差 2.2 %，差别主要来自平均。面阵示例的这两个数为 4.9 % 和 1.1 %。余下部分包含测量误差（第 8 节）和线性化误差。这里不给由 (GᵀG + P)⁻¹ 和残差算出的标准差：它假定各走时误差相互独立且无偏，而在这个示例中，两倍标准差只在 50 % 的节点上包含平均后的真值，应为 95 %。按台站重抽样、重复反演（pigeonhole 自助法，Owen 2007）得到的标准差也不提供：面阵示例取 0.4 km 网格时，两倍标准差包含 74 %。把测得的速度换成真值后，那里的差别大部分仍在，属于反演本身的偏差，重抽样反映不出来。

## 8. 局限

- 假定噪声各向同性；方向性噪声可使相速度存在系统偏差（Tsai 2009），两种分支设置均未包含对此偏差的校正。面状台阵可用 `disp.direction_correction` 从相速度中扣除该偏差（第 5 节），其前提是平面波，不能描述台阵内部或近旁的噪声源；高阶模式较强或横向变化剧烈时扣除不完全。测线无法给出噪声来向，没有此项改正。
- 方法旨在测量基阶 Rayleigh 波；振幅相当的高阶会混入其相位（合成结果见第 9 节）。两者要在约 2π / (k₀ − k₁) 的孔径或路径上才能分开（k₀、k₁ 为两者的波数），示例模型在 0.8–1.1 Hz 为 5–8 km。靠这类频率约束、又小于这一尺度的构造，在单条测线上恢复很弱或恢复不出，其信号还可能落得过深（测线示例的岩体在 0.6–1.6 km，下方 2–3 km 却出现约 +13 % 的假高速，换成真实频散为 +7 至 +9 %）；低速盆地下方会留下弱的假低速（面阵示例 −30 % 的盆地下方为 −3 至 −4 %）。
- 不考虑地形，距离按椭球面计算。地形陡峭时沿地表的路径比这个距离长，测得的速度按同一比例低于地下的真实速度，路径穿过陡坡时可达百分之几。
- 默认 Vp 和密度按 Brocher（2005）计算。当 Vs 很低（0.25–0.4 km/s）时，Brocher 的 Vp/Vs 约为 4.2–5.7。真实 Vp/Vs 更低时正演相速度和反演 Vs 可能有偏差。已知浅部干燥时，可按物理依据设置常比值（如 1.8）`inv.vp_vs_ratio`，在所有深度上用于起始模型、三维反演、棋盘和模型参考。密度仍由原 Brocher Vp(Vs) 计算。
- 群速度走时沿群速度图中的射线计算。理论上群走时是群慢度沿相位射线（相速度图中的射线）的积分；两张图使射线弯曲不同的地方两者有差别，只影响 `inv.data: group` 和 `both`。在两种合成构造上，95 % 的台对和周期的群走时与精确积分相差不到 0.15 %（最大 0.44 %，出现在速度低 30 % 的盆地一带），远小于群速度的测量误差。
- 整周数要求在起点频率处参考与该台对速度之差不超过 `disp.reference_error`。穿过强异常的台对（L4，第 9 节）可能不满足，这时整周数错一周，速度就差约一个波长与路径长度之比，与真实的横向变化同量级，相速度曲线诊断与空间一致性检查（第 5 节）也可能难以区分此误差与实际构造。另外三种办法在合成数据上试过，均未采用：收紧滑周门限或缩短定整周数的路径，去掉少量错误值的同时丢掉数千个正确值；用固定台数的滑动子阵作参考，测线反而变差（低频展不开、高频混叠；现行做法的窗长随波长变化，见第 4 节）；用三维模型作参考（第 4 节）在面阵上有效，但在测线上使 L4 中错值的比例从约 5 % 升到 60 %。
- 刀切标准差量化不同时间子叠加的重复性；参考曲线、整周选择及噪声方向导致的系统误差需结合频散质控评估（第 5 节）。
- 群速度仍受滤波带宽影响。在频散变化陡峭的位置，宽频带会混合相邻频率的到时。收窄频带会降低时间分辨率，可能使多个波包更难分开。
- 横向分辨率随深度变粗：对较深层敏感的周期波长更长（基阶 Rayleigh 波的深度灵敏度通常在约三分之一波长处较高；Fang et al. 2015），路径更少，相邻深度的敏感核相互重叠。因此小于约一个这样波长的棋盘，在深部即使图案还能辨认，斜率也小；在深部合成示例的对比中，原版 DSurfTomo 在走时拟合与 SWANT 相近时，深部恢复的振幅相当或更低，与深度灵敏度受限的现象一致。测线统计节点较少、走时噪声较高时，四相位均值和范围有助于判断恢复稳定性。路径覆盖、多格宽棋盘和测线统计的解释见[教程第 5 节](tutorial.zh.md#5-检验空间分辨率及解释模型)。
- 近地表分辨率主要体现为一定深度区间的平均值。在约 λ_min/3 至 λ_min/2 以上（λ_min 为反演用的最短波长，`swant inv` 日志会报出；Foti et al. 2018；Cox & Teague 2016；Garofalo et al. 2016），频散主要约束这一段的平均 Vs，其梯度难以由数据确定；一维起始模型的平滑（ln Vs 的一阶差分）和三维垂向平滑在顶端的反射边界，都使这一段速度近于均匀。真实速度从地表起急剧增大时，地表节点可能偏快；在有这种梯度的合成模型上偏快 19–30 %，而最短周期的相速度变化小于噪声。二阶差分平滑（Constable et al. 1987）会把梯度向上外推，但在速度台阶上过冲：在层状合成模型上地表误差从 4–10 % 增至 17–24 %，故不采用。λ_min/3 以上的节点应读作这一层的平均值；有主动源勘探、钻孔等独立浅部资料时，可用 `inv.start_model_file` 给出。

## 9. 合成数据上的准确度

使用现行代码运行两个[示例](../examples/README.zh.md)（面阵与测线，各自包含两部分），并由 `examples/scripts/score.py` 逐值对比已知真值：

- **互相关（`swant cc`，第一部分）**：按台距分箱的经验互相关与层状模型精确漫射场格林函数对比，0.4–1.2 Hz 的波形相关系数中位数为 `r = 0.66`（四分位距 `0.61–0.72`，116 箱，面阵）与 `0.64`（`0.60–0.72`，80 箱，测线；受圆盘内部近场噪声源影响），在 1.5–4.5 Hz（`r <= 8 km`）升至 `0.995`（`0.99–1.00`，49 箱）与 `0.99`（`0.97–1.00`，40 箱）。
- **频散提取（`swant disp`）**：只统计被接受的值。误差：`|实测 / 真值 − 1|`；错半周以上：`|r / c − r / c_真| f >= 1/2`。按合成真值将接受的测量划分为三类（误差用中位数、95 百分位 P95 及相走时偏差达到半周期的比例表示，单位 %）：
  - **前提内**：L1 和 L4 以外的值；
  - **L1**：互相关中第一高阶不弱于基阶的频率（第 8 节）；
  - **L4**：排除 L1 后，定整周数的频率上真实相速度与参考相差超过 `disp.reference_error` 的台对的相速度测量，或真实群速度与参考相差超过 `disp.group_window` 的频率上的相速度和群速度值（第 5 节第 6 步）。

| 数据 | 前提内 c：个数，中位 / P95，≥ 半周 | 前提内 U：个数，中位 / P95 | L1 c：个数，中位，≥ 半周 | L4 c：个数，中位，≥ 半周 |
|---|---|---|---|---|
| 面阵，层状（示例第一部分） | 42 122，0.16 % / 1.16 %，0.00 % | 41 824，1.02 % / 3.64 % | 1 201，2.13 %，0.00 % | 0 |
| 测线，层状（示例第一部分） | 49 889，0.18 % / 1.01 %，0.00 % | 48 631，1.08 % / 3.81 % | 3 148，1.23 %，0.00 % | 0 |
| 面阵，带构造（示例第二部分） | 88 873，0.10 % / 1.39 %，0.38 % | 104 763，0.57 % / 2.59 % | 13 954，1.37 %，0.07 % | 2 755，0.17 %，11.65 % |
| 测线，带构造（示例第二部分） | 50 053，0.19 % / 1.62 %，0.00 % | 52 602，0.80 % / 4.10 % | 3 329，1.83 %，0.00 % | 586，0.24 %，0.00 % |

- **Love 波（`data.wave: love`）**：按第 5 节的理论计算层状模型的互相关（Love 波和 Rayleigh 波功率相同，噪声为振幅的 10 %，速度真值来自独立程序 disba），再运行 `swant disp`。c 的误差（中位 / P95）：面阵 50 台 0.11 / 0.80 %（同样设置和噪声下由 ZZ 测 Rayleigh 波为 0.13 / 0.62 %），测线 0.14 / 0.55 %（0.18 / 0.73 %）；U：0.80 / 1.76 % 和 0.89 / 1.86 %（0.91 / 2.51 % 和 1.10 / 2.87 %）。没有错半周以上的值。24 台的模拟记录（三分之一的台站水平通道转过方向）走完全部步骤：c 为 0.28 / 0.72 %，TT 叠加与理论波形的相关系数中位数为 0.995。

- **第二部分的反演（`swant inv`）与棋盘（`swant checker`）**（面阵 `inv.weight: 1.0`、测线 `inv.weight: 0.5`，均取各自 `swant lcurve` 的拐角；在有数据的节点上）：面阵恢复的 Vs 扰动与真值的相关在 0–0.2 km 为 0.87–0.91，0.3–0.5 km 为 0.65–0.82，0.75–1.0 km 为 0.71–0.74，1.5 km 为 0.63。测线只计距台站半个水平网格间距以内的节点（测线旁的节点只有平滑带出的值），0–0.4 km 为 0.85–0.97，0.5–1.5 km 为 0.60–0.68：盆地和断裂带得到恢复，隐伏岩体没有恢复（第 8 节）。在相同台对和频率上把测量值换成真实相速度，0.5–1.5 km 为 0.67–0.82（1.0–1.5 km 为 0.77–0.81，用测量值为 0.60–0.61），因此深部的损失约一半来自测量（第一高阶混入），一半来自单条测线的覆盖和平滑。2.5 km 棋盘的恢复相关为 0.60–0.98（面阵）和 0.87–0.99（测线，4 个相位的均值），振幅恢复 11–83 % 和 37–108 %。

## 参考文献

- Aki, K. (1957). Space and time spectra of stationary stochastic waves, with special reference to microtremors. *Bull. Earthq. Res. Inst.*, 35, 415–456.
- Aster, R. C., Borchers, B., & Thurber, C. H. (2013). *Parameter Estimation and Inverse Problems* (2nd ed.). Academic Press.
- Backus, G., & Gilbert, F. (1968). The resolving power of gross Earth data. *Geophysical Journal International*, 16, 169–205. [doi:10.1111/j.1365-246X.1968.tb00216.x](https://doi.org/10.1111/j.1365-246X.1968.tb00216.x)
- Backus, G., & Gilbert, F. (1970). Uniqueness in the inversion of inaccurate gross Earth data. *Philosophical Transactions of the Royal Society A*, 266, 123–192. [doi:10.1098/rsta.1970.0005](https://doi.org/10.1098/rsta.1970.0005)
- Bensen, G. D., et al. (2007). Processing seismic ambient noise data to obtain reliable broad-band surface wave dispersion measurements. *GJI*, 169, 1239–1260. [doi:10.1111/j.1365-246X.2007.03374.x](https://doi.org/10.1111/j.1365-246X.2007.03374.x)
- Bensen, G. D., Ritzwoller, M. H., & Shapiro, N. M. (2008). Broadband ambient noise surface wave tomography across the United States. *JGR*, 113, B05306. [doi:10.1029/2007JB005248](https://doi.org/10.1029/2007JB005248)
- Boyd, S., & Vandenberghe, L. (2004). *Convex Optimization*. Cambridge University Press.
- Brocher, T. M. (2005). Empirical relations between elastic wavespeeds and density in the Earth's crust. *BSSA*, 95, 2081–2092. [doi:10.1785/0120050077](https://doi.org/10.1785/0120050077)
- Busing, F. M. T. A., Meijer, E., & van der Leeden, R. (1999). Delete-m jackknife for unequal m. *Stat. Comput.*, 9, 3–8. [doi:10.1023/A:1008800423698](https://doi.org/10.1023/A:1008800423698)
- Cara, M. (1973). Filtering of dispersed wavetrains. *Geophys. J. R. Astron. Soc.*, 33, 65–80. [doi:10.1111/j.1365-246X.1973.tb03415.x](https://doi.org/10.1111/j.1365-246X.1973.tb03415.x)
- Charbonnier, P., Blanc-Féraud, L., Aubert, G., & Barlaud, M. (1997). Deterministic edge-preserving regularization in computed imaging. *IEEE Transactions on Image Processing*, 6, 298–311. [doi:10.1109/83.551699](https://doi.org/10.1109/83.551699)
- Cleveland, W. S. (1979). Robust locally weighted regression and smoothing scatterplots. *J. Am. Stat. Assoc.*, 74, 829–836. [doi:10.1080/01621459.1979.10481038](https://doi.org/10.1080/01621459.1979.10481038)
- Cockett, R., Kang, S., Heagy, L. J., Pidlisecky, A., & Oldenburg, D. W. (2015). SimPEG: an open source framework for simulation and gradient based parameter estimation in geophysical applications. *Computers & Geosciences*, 85, 142–154. [doi:10.1016/j.cageo.2015.09.015](https://doi.org/10.1016/j.cageo.2015.09.015)
- Constable, S. C., Parker, R. L., & Constable, C. G. (1987). Occam's inversion. *Geophysics*, 52, 289–300. [doi:10.1190/1.1442303](https://doi.org/10.1190/1.1442303)
- Cox, B. R., & Teague, D. P. (2016). Layering ratios: a systematic approach to the inversion of surface wave data in the absence of a priori information. *GJI*, 207, 422–438. [doi:10.1093/gji/ggw282](https://doi.org/10.1093/gji/ggw282)
- Efron, B., & Stein, C. (1981). The jackknife estimate of variance. *Ann. Stat.*, 9, 586–596. [doi:10.1214/aos/1176345462](https://doi.org/10.1214/aos/1176345462)
- Fang, H., Yao, H., Zhang, H., Huang, Y.-C., & van der Hilst, R. D. (2015). Direct inversion of surface wave dispersion for three-dimensional shallow crustal structure based on ray tracing. *GJI*, 201, 1251–1263. [doi:10.1093/gji/ggv080](https://doi.org/10.1093/gji/ggv080)
- Fong, D. C.-L., & Saunders, M. (2011). LSMR: an iterative algorithm for sparse least-squares problems. *SIAM J. Sci. Comput.*, 33, 2950–2971. [doi:10.1137/10079687X](https://doi.org/10.1137/10079687X)
- Fichtner, A., & Trampert, J. (2011). Resolution analysis in full waveform inversion. *Geophysical Journal International*, 187, 1604–1624. [doi:10.1111/j.1365-246X.2011.05218.x](https://doi.org/10.1111/j.1365-246X.2011.05218.x)
- Foti, S., et al. (2018). Guidelines for the good practice of surface wave analysis. *Bull. Earthq. Eng.*, 16, 2367–2420. [doi:10.1007/s10518-017-0206-7](https://doi.org/10.1007/s10518-017-0206-7)
- Froment, B., Campillo, M., Roux, P., Gouédard, P., Verdel, A., & Weaver, R. L. (2010). Estimation of the effect of nonisotropically distributed energy on the apparent arrival time in correlations. *Geophysics*, 75, SA85–SA93. [doi:10.1190/1.3483102](https://doi.org/10.1190/1.3483102)
- Garofalo, F., et al. (2016). InterPACIFIC project: Comparison of invasive and non-invasive methods for seismic site characterization. Part I: Intra-comparison of surface wave methods. *Soil Dyn. Earthq. Eng.*, 82, 222–240. [doi:10.1016/j.soildyn.2015.12.010](https://doi.org/10.1016/j.soildyn.2015.12.010)
- Golub, G. H., Heath, M., & Wahba, G. (1979). Generalized cross-validation as a method for choosing a good ridge parameter. *Technometrics*, 21, 215–223. [doi:10.1080/00401706.1979.10489751](https://doi.org/10.1080/00401706.1979.10489751)
- Haney, M. M., Mikesell, T. D., van Wijk, K., & Nakahara, H. (2012). Extension of the spatial autocorrelation (SPAC) method to mixed-component correlations of surface waves. *GJI*, 191, 189–206. [doi:10.1111/j.1365-246X.2012.05597.x](https://doi.org/10.1111/j.1365-246X.2012.05597.x)
- Haney, M. M., & Tsai, V. C. (2020). Perturbational and nonperturbational inversion of Love-wave velocities. *Geophysics*, 85(1), F19–F26. [doi:10.1190/geo2018-0882.1](https://doi.org/10.1190/geo2018-0882.1)
- Hansen, P. C. (1992). Analysis of discrete ill-posed problems by means of the L-curve. *SIAM Review*, 34, 561–580. [doi:10.1137/1034115](https://doi.org/10.1137/1034115)
- Hansen, P. C., & O'Leary, D. P. (1993). The use of the L-curve in the regularization of discrete ill-posed problems. *SIAM J. Sci. Comput.*, 14, 1487–1503. [doi:10.1137/0914086](https://doi.org/10.1137/0914086)
- Hayashi, K., & Suzuki, H. (2004). CMP cross-correlation analysis of multi-channel surface-wave data. *Exploration Geophysics*, 35, 7–13. [doi:10.1071/EG04007](https://doi.org/10.1071/EG04007)
- Herrin, E., & Goforth, T. (1977). Phase-matched filters: application to the study of Rayleigh waves. *BSSA*, 67, 1259–1275.
- Herrmann, R. B. (2013). Computer programs in seismology: an evolving tool for instruction and research. *SRL*, 84, 1081–1088. [doi:10.1785/0220110096](https://doi.org/10.1785/0220110096)
- Hu, S., Luo, S., & Yao, H. (2020). The frequency-Bessel spectrograms of multicomponent cross-correlation functions from seismic ambient noise. *JGR Solid Earth*, 125, e2020JB019630. [doi:10.1029/2020JB019630](https://doi.org/10.1029/2020JB019630)
- Huber, P. J. (1981). *Robust Statistics*. Wiley, New York.
- Inston, H. H., Marshall, P. D., & Blamey, C. (1971). Optimization of filter bandwidth in spectral analysis of wavetrains. *Geophys. J. R. Astron. Soc.*, 23, 243–250. [doi:10.1111/j.1365-246X.1971.tb01815.x](https://doi.org/10.1111/j.1365-246X.1971.tb01815.x)
- Jiang, C., & Denolle, M. A. (2020). NoisePy: a new high-performance Python tool for ambient-noise seismology. *SRL*, 91, 1853–1866. [doi:10.1785/0220190364](https://doi.org/10.1785/0220190364)
- Levshin, A. L., & Ritzwoller, M. H. (2001). Automated detection, extraction, and measurement of regional surface waves. *PAGEOPH*, 158, 1531–1545.
- Levshin, A. L., Barmin, M. P., Ritzwoller, M. H., & Trampert, J. (2005). Minor-arc and major-arc global surface wave diffraction tomography. *Physics of the Earth and Planetary Interiors*, 149, 205–223. [doi:10.1016/j.pepi.2004.10.006](https://doi.org/10.1016/j.pepi.2004.10.006)
- Levshin, A. L., Pisarenko, V. F., & Pogrebinsky, G. A. (1972). On a frequency-time analysis of oscillations. *Annales de Géophysique*, 28, 211–218.
- Leys, C., et al. (2013). Detecting outliers: do not use standard deviation around the mean, use absolute deviation around the median. *J. Exp. Soc. Psychol.*, 49, 764–766. [doi:10.1016/j.jesp.2013.03.013](https://doi.org/10.1016/j.jesp.2013.03.013)
- Li, Z., Zhou, J., Wu, G., Wang, J., et al. (2021). CC-FJpy: a Python package for extracting overtone surface-wave dispersion from seismic ambient-noise cross correlation. *SRL*, 92, 3179–3186. [doi:10.1785/0220210042](https://doi.org/10.1785/0220210042)
- Lin, F.-C., Moschetti, M. P., & Ritzwoller, M. H. (2008). Surface wave tomography of the western United States from ambient seismic noise: Rayleigh and Love wave phase velocity maps. *GJI*, 173, 281–298. [doi:10.1111/j.1365-246X.2008.03720.x](https://doi.org/10.1111/j.1365-246X.2008.03720.x)
- Luo, S., Hu, S., Zhou, G., & Yao, H. (2022). Improvement of frequency–Bessel phase-velocity spectra of multicomponent cross-correlation functions from seismic ambient noise. *BSSA*, 112, 2257–2279. [doi:10.1785/0120220027](https://doi.org/10.1785/0120220027)
- Luo, Y., Yang, Y., Xu, Y., Xu, H., Zhao, K., & Wang, K. (2015). On the limitations of interstation distances in ambient noise tomography. *GJI*, 201, 652–661. [doi:10.1093/gji/ggv043](https://doi.org/10.1093/gji/ggv043)
- Moschetti, M. P., Ritzwoller, M. H., & Shapiro, N. M. (2007). Surface wave tomography of the western United States from ambient seismic noise: Rayleigh wave group velocity maps. *G3*, 8, Q08010. [doi:10.1029/2007GC001655](https://doi.org/10.1029/2007GC001655)
- Lévêque, J.-J., Rivera, L., & Wittlinger, G. (1993). On the use of the checker-board test to assess the resolution of tomographic inversions. *GJI*, 115, 313–318.
- Muir, J. B., Clayton, R. W., Tsai, V. C., & Brissaud, Q. (2022). Parsimonious velocity inversion applied to the Los Angeles Basin, CA. *JGR Solid Earth*, 127, e2021JB023103. [doi:10.1029/2021JB023103](https://doi.org/10.1029/2021JB023103)
- Nocedal, J., & Wright, S. J. (2006). *Numerical Optimization* (2nd ed.). Springer.
- Owen, A. B. (2007). The pigeonhole bootstrap. *The Annals of Applied Statistics*, 1, 386–411. [doi:10.1214/07-AOAS122](https://doi.org/10.1214/07-AOAS122)
- Paige, C. C., & Saunders, M. A. (1982). LSQR: an algorithm for sparse linear equations and sparse least squares. *ACM TOMS*, 8, 43–71. [doi:10.1145/355984.355989](https://doi.org/10.1145/355984.355989)
- Pasquet, S., & Bodet, L. (2017). SWIP: an integrated workflow for surface-wave dispersion inversion and profiling. *Geophysics*, 82(6), WB47–WB61. [doi:10.1190/geo2016-0625.1](https://doi.org/10.1190/geo2016-0625.1)
- Pavlis, G. L., & Vernon, F. L. (2010). Array processing of teleseismic body waves with the USArray. *Computers & Geosciences*, 36, 910–920. [doi:10.1016/j.cageo.2009.10.008](https://doi.org/10.1016/j.cageo.2009.10.008)
- Rawlinson, N., & Sambridge, M. (2005). The fast marching method: an effective tool for tomographic imaging and tracking multiple phases in complex layered media. *Exploration Geophysics*, 36, 341–350. [doi:10.1071/EG05341](https://doi.org/10.1071/EG05341)
- Rawlinson, N., & Spakman, W. (2016). On the use of sensitivity tests in seismic tomography. *GJI*, 205, 1221–1243. [doi:10.1093/gji/ggw084](https://doi.org/10.1093/gji/ggw084)
- Rodi, W. L., Glover, P., Li, T. M. C., & Alexander, S. S. (1975). A fast, accurate method for computing group-velocity partial derivatives for Rayleigh and Love modes. *BSSA*, 65, 1105–1114.
- Rousseeuw, P. J., & Croux, C. (1993). Alternatives to the median absolute deviation. *JASA*, 88, 1273–1283. [doi:10.1080/01621459.1993.10476408](https://doi.org/10.1080/01621459.1993.10476408)
- Ruigrok, E., Gibbons, S., & Wapenaar, K. (2017). Cross-correlation beamforming. *Journal of Seismology*, 21, 495–508. [doi:10.1007/s10950-016-9612-6](https://doi.org/10.1007/s10950-016-9612-6)
- Sadeghisorkhani, H., Gudmundsson, Ó., & Tryggvason, A. (2018). GSpecDisp: a Matlab GUI package for phase-velocity dispersion measurements from ambient-noise correlations. *Computers & Geosciences*, 110, 41–53. [doi:10.1016/j.cageo.2017.09.006](https://doi.org/10.1016/j.cageo.2017.09.006)
- Schimmel, M., Stutzmann, E., & Gallart, J. (2011). Using instantaneous phase coherence for signal extraction from ambient noise data at a local to a global scale. *GJI*, 184, 494–506. [doi:10.1111/j.1365-246X.2010.04861.x](https://doi.org/10.1111/j.1365-246X.2010.04861.x)
- Seats, K. J., Lawrence, J. F., & Prieto, G. A. (2012). Improved ambient noise correlation functions using Welch's method. *GJI*, 188, 513–523. [doi:10.1111/j.1365-246X.2011.05263.x](https://doi.org/10.1111/j.1365-246X.2011.05263.x)
- Shaw, P. R., & Orcutt, J. A. (1985). Waveform inversion of seismic refraction data and applications to young Pacific crust. *Geophys. J. R. astr. Soc.*, 82, 375–414.
- Snieder, R. (2004). Extracting the Green's function from the correlation of coda waves: a derivation based on stationary phase. *Phys. Rev. E*, 69, 046610. [doi:10.1103/PhysRevE.69.046610](https://doi.org/10.1103/PhysRevE.69.046610)
- Takagi, R., & Nishida, K. (2022). Multimode dispersion measurement of surface waves extracted by multicomponent ambient noise cross-correlation functions. *GJI*, 231, 1196–1220. [doi:10.1093/gji/ggac225](https://doi.org/10.1093/gji/ggac225)
- Tarantola, A. (2005). *Inverse Problem Theory and Methods for Model Parameter Estimation*. SIAM. [doi:10.1137/1.9780898717921](https://doi.org/10.1137/1.9780898717921)
- Tsai, V. C. (2009). On establishing the accuracy of noise tomography travel-time measurements in a realistic medium. *GJI*, 178, 1555–1564. [doi:10.1111/j.1365-246X.2009.04239.x](https://doi.org/10.1111/j.1365-246X.2009.04239.x)
- Tsai, V. C., & Moschetti, M. P. (2010). An explicit relationship between time-domain noise correlation and spatial autocorrelation (SPAC) results. *GJI*, 182, 454–460. [doi:10.1111/j.1365-246X.2010.04633.x](https://doi.org/10.1111/j.1365-246X.2010.04633.x)
- Vantassel, J. P., & Cox, B. R. (2022). SWprocess: a workflow for developing robust estimates of surface wave dispersion uncertainty. *J. Seismol.*, 26, 731–756. [doi:10.1007/s10950-021-10035-y](https://doi.org/10.1007/s10950-021-10035-y)
- Vignoli, G., Gervasio, I., Brancatelli, G., Boaga, J., Della Vedova, B., & Cassiani, G. (2016). Frequency-dependent multi-offset phase analysis of surface waves: an example of high-resolution characterization of a riparian aquifer. *Geophysical Prospecting*, 64, 102–111. [doi:10.1111/1365-2478.12256](https://doi.org/10.1111/1365-2478.12256)
- Vincenty, T. (1975). Direct and inverse solutions of geodesics on the ellipsoid with application of nested equations. *Survey Review*, 23, 88–93. [doi:10.1179/sre.1975.23.176.88](https://doi.org/10.1179/sre.1975.23.176.88)
- Wang, J., Wu, G., & Chen, X. (2019). Frequency-Bessel transform method for effective imaging of higher-mode Rayleigh dispersion curves from ambient seismic noise data. *JGR Solid Earth*, 124, 3708–3723. [doi:10.1029/2018JB016595](https://doi.org/10.1029/2018JB016595)
- Wang, K., Lu, L., Maupin, V., Ding, Z., et al. (2020). Surface wave tomography of northeastern Tibetan Plateau using beamforming of seismic noise at a dense array. *JGR: Solid Earth*, 125, e2019JB018416. [doi:10.1029/2019JB018416](https://doi.org/10.1029/2019JB018416)
- Wang, K., Luo, Y., & Yang, Y. (2016). Correction of phase velocity bias caused by strong directional noise sources in high-frequency ambient noise tomography: a case study in Karamay, China. *GJI*, 205, 715–727. [doi:10.1093/gji/ggw039](https://doi.org/10.1093/gji/ggw039)
- Wapenaar, K. (2004). Retrieving the elastodynamic Green's function of an arbitrary inhomogeneous medium by cross correlation. *Phys. Rev. Lett.*, 93, 254301. [doi:10.1103/PhysRevLett.93.254301](https://doi.org/10.1103/PhysRevLett.93.254301)
- Wapenaar, K., Draganov, D., Snieder, R., Campman, X., & Verdel, A. (2010). Tutorial on seismic interferometry: Part 1 — Basic principles and applications. *Geophysics*, 75, 75A195–75A209. [doi:10.1190/1.3457445](https://doi.org/10.1190/1.3457445)
- Weaver, R., Froment, B., & Campillo, M. (2009). On the correlation of non-isotropically distributed ballistic scalar diffuse waves. *JASA*, 126, 1817–1826. [doi:10.1121/1.3203359](https://doi.org/10.1121/1.3203359)
- Woodhouse, J. H., & Dziewonski, A. M. (1984). Mapping the upper mantle: three-dimensional modeling of earth structure by inversion of seismic waveforms. *JGR*, 89, 5953–5986. [doi:10.1029/JB089iB07p05953](https://doi.org/10.1029/JB089iB07p05953)
- Xi, C., Xia, J., Mi, B., Dai, T., Liu, Y., & Ning, L. (2021). Modified frequency–Bessel transform method for dispersion imaging of Rayleigh waves from ambient seismic noise. *GJI*, 225, 1271–1280. [doi:10.1093/gji/ggab008](https://doi.org/10.1093/gji/ggab008)
- Xie, J., Luo, Y., Yang, Y., Xie, Y., & Yang, X. (2023). On the accuracy of surface-wave dispersion measurements from horizontal-component ambient noise cross correlations. *SRL*, 94, 2787–2800. [doi:10.1785/0220230073](https://doi.org/10.1785/0220230073)
- Xu, Y., Lebedev, S., Meier, T., Bonadio, R., & Bean, C. J. (2021). Optimized workflows for high-frequency seismic interferometry using dense arrays. *GJI*, 227, 875–897. [doi:10.1093/gji/ggab260](https://doi.org/10.1093/gji/ggab260)
- Yang, X., Bryan, J., Okubo, K., Jiang, C., Clements, T., & Denolle, M. A. (2023). Optimal stacking of noise cross-correlation functions. *GJI*, 232, 1600–1618. [doi:10.1093/gji/ggac410](https://doi.org/10.1093/gji/ggac410)
- Yang, Y., & Ritzwoller, M. H. (2008). Characteristics of ambient seismic noise as a source for surface wave tomography. *Geochem. Geophys. Geosyst.*, 9, Q02008. [doi:10.1029/2007GC001814](https://doi.org/10.1029/2007GC001814)
- Yao, H., & van der Hilst, R. D. (2009). Analysis of ambient noise energy distribution and phase velocity bias in ambient noise tomography, with application to SE Tibet. *GJI*, 179, 1113–1132. [doi:10.1111/j.1365-246X.2009.04329.x](https://doi.org/10.1111/j.1365-246X.2009.04329.x)
- Yao, H., van der Hilst, R. D., & de Hoop, M. V. (2006). Surface-wave array tomography in SE Tibet from ambient seismic noise and two-station analysis — I. Phase velocity maps. *GJI*, 166, 732–744. [doi:10.1111/j.1365-246X.2006.03028.x](https://doi.org/10.1111/j.1365-246X.2006.03028.x)
- Zaroli, C. (2019). Seismic tomography using parameter-free Backus–Gilbert inversion. *Geophysical Journal International*, 218, 619–630. [doi:10.1093/gji/ggz175](https://doi.org/10.1093/gji/ggz175)
- Zelt, C. A. (1998). Lateral velocity resolution from three-dimensional seismic refraction data. *GJI*, 135, 1101–1112. [doi:10.1046/j.1365-246X.1998.00695.x](https://doi.org/10.1046/j.1365-246X.1998.00695.x)
