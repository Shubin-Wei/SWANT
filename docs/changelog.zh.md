# 更新记录

中文 | [English](changelog.md)

新增了什么，哪些改动会改变数值，升级时要做什么。`swant --version` 显示你用的版本。

旧版本的结果仍可使用，读到时日志里会写明。写论文需要全部数值出自同一版本时，从 `swant clean` 重新开始。

## 未发布

**新增**

- `disp.fj_areal_window_wavelengths`（默认关）：面阵中每个台对由移动圆形子阵的 F-J 谱得到自己的参考；`fj_local_maps.png` 画出参考速度。基阶是最强的脊时有用，高阶同样强时没有用（[手册](manual/4_array_spectrum.zh.md#面阵的移动子阵)）。
- `swant disp` 可以读入现成的台对频散（CSV 或 DSurfTomo 数据），单独使用，或与自己测的合并，例如用地震双台法补上更长的周期（`dispersion.file`，[现成频散](gallery/existing_dispersion.zh.md)）。
- `disp.exclude_pairs` 剔除个别台对，只需重跑 `swant disp`。
- `swant clock` 由互相关检查各台的时钟：固定偏差、漂移和跳变（[台站时钟误差](gallery/clocks.zh.md)）。
- `swant clean` 写出 `station_noise.csv`，列出每个台的噪声水平及与全阵的差，日志指出最突出的台。
- 棋盘图标出每个深度恢复的比例；[教程](tutorial/checks.zh.md)给出深度、周期、波长和分辨长度的对照表。
- 怀疑有低速层时怎样检验（[起始模型](gallery/starting_models.zh.md#怀疑有低速层时)）。

**改变**

- 正负时延两侧在许多台对上不一致的频率，`swant inv` 和 `swant maps` 用到时会重复 `swant disp` 的警告，便于去掉（`inv.band_hz`）。
- `swant inv` 的汇总在走时个数旁给出待反演的 Vs 个数，以及数据能约束的最浅深度。
- 频带中点低于 1 Hz 时，提示和日志先写周期、括号里保留设置要用的频率，如 `2-5 s (0.2-0.5 Hz)`；`spectrogram.png` 的纵轴也改为周期。其他图原来就是这样。设置仍以 Hz 填写。
- `ccf_waveforms.png`、`ccf_image.png` 和 `ccf_time_*.png` 改为显示两侧都有清楚面波的台对最多的频带，不再固定取中间的频带。
- `swant joint` 的日志写出两种波都能约束的最浅深度，比它浅的 Vsh/Vsv 不要解释。
- 地图的比例尺和图名会盖住台站时，移到图框外。
- `swant joint` 中 Vsh/Vsv 的深度核改为并行计算，结果不变。
- 地形下载失败后，同一次运行的其他图不再重试。
- 测线反演没有收敛时，`swant inv` 逐深度列出最后一次更新使模型改变了多少，分台站附近和其他地方。

**改正**

- `dispersion.png` 不再截掉参考曲线；超出 `data.velocity_range_kms` 的参考值不会撑大纵轴。
- 相速度的空间一致性检查只用有合格值的台对，没有数据的台不再影响别处的取舍；**千分之几以内的值会变**。
- `swant sources` 没有找到源时，以及读其他空表时，不再出现 NumPy 的警告。

## 4.2.0（2026-12-26）

**新增**

- `swant starts`：换几个起始模型重新反演，看结果有多依赖起始模型（[起始模型](gallery/starting_models.zh.md)）。
- `swant resolution --errors` 把 Vs 的标准差画成平面图和剖面（[平均核和误差](gallery/averaging_kernels.zh.md)）。
- `plots.velocity_colours`：速度图有四种配色可选，也可以用自己的（[对比](gallery/velocity_colours.zh.md)）；`plots.contours`：在剖面上画等速度线。
- `swant clean` 给出每小时的功率谱密度，画出它随时间的变化，以及清洗前后的频谱。
- `swant checker --flip-depth` 可以给几个深度。测线没有给深度时，棋盘图案也随深度反号。

**改动**

- **所有的图都改用 GMT 绘制**，局部台阵和区域台网样式统一，每张写成 PNG 和矢量 PDF 两份。GMT、PyGMT 和 Python 3.12 或 3.13 成为必需：用 `conda env update -f environment.yml` 更新环境。
- 新网站：一篇用公开记录从下载做到检验的教程，一个附有完整命令的图库，以及与真实模型、已发表模型的对比。
- 一条相速度都没有测到时，`swant disp` 在结尾给出警告，写明主要原因和该看什么。
- **瑞雷波的一维起始模型更平滑。** 平均频散曲线有约 1 % 的误差时，原来的起始模型会随深度上下摆动，并留在最终模型里。薄低速层在新的起始模型里会偏弱，反差保留约 60%，原来是 80%。**模型会变**，原来摆动大的地方变得最多。
- `swant disp` 在测量台对之前就画出 `fj_reference.png`，参考曲线不对时可以马上停下。
- `swant sources` 不再接受沿一条线布设的台站，因为分不清噪声源在哪一侧。
- 周期太少、不能反演时，报错会列出可用的频率和各自的台对数。

**改正**

- 从文件读入的互相关写成了导数、实际不是时，噪声较大的数据现在也能认出来；以前日志只说数据不足以判断。
- `data.exclude_stations` 里的名字对不上任何台站时会报错，并列出相近的名字；以前不提示，那个台站仍在使用。
- 从文件读入互相关时，被排除台站的文件可能被当成附近另一个台站的，已改正。
- GMT 的数据服务器响应慢或连不上时，画平面图不再等它。
- 分辨率剖面的两端与模型剖面一致。
- 台阵跨 180° 经线时也能用。
- 参考曲线随频率上升的警告，对陡升、群速度为负的情况也说得对了。
- 给了引导点（`disp.fj_points`）时，F-J 脊只用 `disp.fj_band_hz` 以内的频率。**两项都设了时，结果可能会变。**
- `disp.group_min_wavelengths` 小于 `disp.min_wavelengths` 时也起作用。**这样设置时，群速度会多一些**；用默认值时结果不变。
- `dispersion.csv` 里的误差随 `disp.direction_correction` 和 `disp.higher_mode_model` 的改正一起变。
- 互相关来自单侧文件时，`disp.direction_correction` 会停下并说明：这种文件看不出噪声来自哪一侧。
- 没有意义的设置会报错，例如 `disp.fmin_hz` 大于 `disp.fmax_hz`。

## 4.1.0（2026-12-25）

**新增**

- `inv.travel_times: waves`：相位走时按有限波长的波计算，不用射线（[什么时候有用](gallery/wave_travel_times.zh.md)）。`swant checker --waves` 用这样的走时检验射线反演。
- `data.topography`：路径沿地面走，不再是海平面上的直线（[地形](gallery/topography.zh.md)）。
- `swant orient`：把各台水平通道的方位角相互核对（[方位角](gallery/azimuths.zh.md)）。
- `disp.higher_mode_model`：从速度里去掉第一高阶模式造成的偏差（[高阶模式](gallery/higher_mode.zh.md)）。
- `inv.qs`：从 Vs 里去掉衰减造成的频散（[衰减](gallery/attenuation.zh.md)）。
- `swant resolution --errors`：走时误差带来的 Vs 标准差。
- `swant joint` 写出 Vsh/Vsv 来自哪些深度。
- `swant disp` 会指出正负时延不一致的频率。

**改动**

- 更新不再降低目标函数时，反演随即结束，迭代次数通常比以前少。
- 原始记录和互相关文件在读入之后又被改动，后面的步骤会发现。
- 后面的步骤不再需要原始记录。
- Vs 不超过 6.8 km/s，再快就超出 Brocher（2005）公式的范围。更快的模型（例如误用 m/s）会报错；以前程序会一直算下去，停不下来。

**改正**

- 噪声来向改正：较长的路径不再丢失测量值，群到时与改正后的速度一致。**改正后的速度会变。**
- 给了引导点（`disp.fj_points`）时，F-J 脊会跳过谱上看不出它的频率。以前这些频率也硬选一个峰，最低几个频率可能把脊拉到弱峰上，测线上会连带所有台对的参考都错。**给了引导点时，结果可能会变；以前的结果请看一下 `fj_reference.png`。**
- 相距很近的台站不再干扰 Love 波的 F-J 谱。
- 网格很细（几十米）时，反演保留全部不可忽略的灵敏度。**小台阵的模型会有小的变化。**
- 平均核的深度范围按节点所代表的层计算。
- 判断垂直通道的极性时，倾角超过 45° 才算垂直。
- 仪器响应频带以外的频率不再使记录变成空值。
- 一步只有画图出错时，结果会保留，之后用 `swant figures` 补画。

升级后，单侧的互相关需要重跑一次 `swant cc`。

## 4.0.0（2026-12-24）

程序改名为 SWANT，原名 `lant`。

**从 `lant` 升级**

- 先卸载旧的程序包：`pip uninstall lant`。再用 `environment.yml` 新建环境，环境名现在是 `swant`。
- 用 `git pull` 更新的，要删掉编译文件 `swant/**/*.nbi` 和 `swant/**/*.nbc`。
- 命令是 `swant`，环境变量是 `SWANT_RELIEF`。这一版里 `lant` 还能运行，并会提示新的命令。
- 在旧版本的结果上再运行 `swant clean`，全部日期会重做。

**新增**

- [Love 波](gallery/love.zh.md)，以及与瑞雷波的[联合反演](gallery/radial_anisotropy.zh.md)，得到径向各向异性。
- [单个周期的速度分布图](gallery/velocity_maps.zh.md)、[找局部噪声源](gallery/noise_sources.zh.md)，可以读入[别的程序算的互相关](gallery/existing_correlations.zh.md)。
- [噪声不均匀的校正](gallery/noise_direction.zh.md)，用群速度核对参考曲线。
- `swant figures` 只重画图，不重新计算；[Python 函数](api.zh.md)。

**改动**

- 反演默认最多迭代 20 次（原来 6 次），日志写明是否收敛。
- `swant lcurve` 只在曲线有拐角时才推荐权重。

**改正**

- 改动 `data.array`、起始模型文件或互相关的来源之后，旧结果仍被使用。

## 更早的版本

- **3.11**（2026-12-22）：新增 `swant download`、`swant resolution`；测线的参考曲线可以沿线变化。
- **3.9**（2026-12-20）：剔除与该频率的平滑速度图不符的值，去掉了大部分整周数错误。
- **3.8**（2026-12-19）：找出窄的谱线并给出陷波建议。
- **3.7**（2026-12-19）：平滑不再随网格间距变化，`inv.weight` 默认 0.15。
- **3.5**（2026-12-17）：稳健叠加、改进的 F-J 谱（MFJ）、用相对残差反演。更早版本的 `inv.weight` 不能沿用。
- **3.0**（2026-11-27）：改为每步一条命令，不能读 2.x 的项目。

完整清单见[发布说明](https://github.com/Shubin-Wei/SWANT/releases)。
