# 参数

中文 | [English](parameters.md)

`swant init` 按数据给出建议值，写出这个文件；第一次运行前要核对的几项见[数据准备](guide/data.zh.md#要核对的设置)。本页按文件中的顺序列出全部设置和默认值。

`swant init` 写出的文件、屏幕提示和日志都是英文，其中的标记对应如下：

- **必填**（`REQUIRED`）：文件中必须给出。
- **核对**（`REVIEW`）：与数据有关，`swant init` 会给出建议值。
- 其余各项（`ADVANCED`）第一次运行时可以不改。`null` 表示自动选取或不使用。

相对路径从配置文件所在的文件夹算起。修改设置后，重新运行这一节对应的步骤和它后面的各步。

## 输入和输出

```yaml
# 必填。结果文件夹，每一步一个子文件夹
output_dir: null
```

## 数据

```yaml
data:
  # 必填。连续记录所在的文件夹，里面怎样分层都可以
  raw_dir: null
  # 必填。台站表，或 StationXML
  station_file: null
  # 核对。预期的最慢和最快相速度，km/s，例如 [0.4, 3.4]
  velocity_range_kms: null
  # areal：面阵；line：测线
  array: areal
  # rayleigh：垂直分量；love：两个水平分量
  wave: rayleigh
  # 垂直分量的通道代码，* 代表任意字母
  channel: "*Z"
  # Love 波：两个水平分量的通道代码
  horizontal_channels: ["*[N1]", "*[E2]"]
  # 仪器响应（文件或文件夹），仪器型号不同时需要
  response: null
  # 地形起伏大时：高程网格（NetCDF，米），路径沿地面计算
  topography: null
  # 核对。第一天，UTC，例如 2024-01-01；null：从最早的记录开始
  start_date: null
  # 核对。最后一天，包含在内；null：到最后的记录
  end_date: null
  # 不使用的台站，写全名，例如 ["XX.S001"]
  exclude_stations: []
```

- `channel`：一个台站有多个通道符合时，使用记录最长的一个。
- `horizontal_channels`：以 1 和 2 结尾的代码需要方位角，由 StationXML 文件或 SAC 头段 `cmpaz` 给出，见[只有方位角、没有响应](files.zh.md#只有方位角没有响应)。
- `topography`：坡度超过约 0.1 时使用，见[地形](guide/dispersion.zh.md#地形)。

## 其他程序的互相关函数

```yaml
correlations:
  # SAC 文件所在的文件夹，每个台对一个；null：由记录计算
  folder: null
  # Love 波：RR 互相关函数所在的文件夹
  folder_rr: null
  # 给出 folder 时必填。C、minus_C、dC/dt 或 minus_dC/dt
  convention: null
  # 正时延对应的传播方向，或 stla_to_evla
  positive_lag: evla_to_stla
```

见[现成的互相关](guide/data.zh.md#现成的互相关)。

## 预处理

```yaml
clean:
  # 核对。预处理后的采样率，Hz；记录的采样率必须是它的整数倍
  fs_hz: null
```

## 互相关

```yaml
cc:
  # 核对。频带下限，Hz
  fmin_hz: null
  # 核对。频带上限，Hz；不超过 clean.fs_hz 的 0.4 倍
  fmax_hz: null
  # 最大时延，s
  maxlag_s: null
  # 分段长度，s；大于 maxlag_s 的两倍
  segment_s: null
  # 子叠加的长度，小时（24 的约数）；每个台对至少需要三个
  substack_hours: 24
  # 最大台间距，km；null：全部台对
  max_distance_km: null
  # 要去掉的谱线，[[频率, 半宽], ...]，Hz
  notch_hz: null
  # 同时计算 ZR 和 RZ，给出同一台阵 Love 波的配置文件
  horizontal_config: null
  # 相邻分段的重叠比例
  overlap: 0.5
  # 去掉峰值超过平常均方根这么多倍的分段；0：不用
  max_over_std: 20.0
  # robust：受干扰的子叠加权重较小；linear：直接平均
  stack_method: robust
```

- `fmin_hz`、`fmax_hz`、`maxlag_s`、`segment_s`：由 `swant init` 给出建议，见[规则](init_rules.zh.md#频带)。提高 `fmin_hz` 时，建议的最大时延随之变短，可能丢掉最长的台对。
- `overlap`：Seats 等（2012）。`max_over_std`：NoisePy（Jiang 和 Denolle，2020）。`stack_method`：按 Huber（1981）加权，见[互相关](manual/3_correlation.zh.md)。

## 其他程序的频散曲线

```yaml
dispersion:
  # CSV 文件，或 DSurfTomo 的 surfdata.dat；null：由互相关函数测量
  file: null
  # true：把文件中的值与由互相关函数测得的值合并
  merge: false
  # 含有周期的 DSurfTomo.in；null：surfdata.dat 旁边的那个
  control_file: null
```

见[现成的频散](guide/data.zh.md#现成的频散)。

## 频散测量

```yaml
disp:
  # 不使用的台对，例如 [["XX.S001", "XX.S002"]]
  exclude_pairs: []
  # 测量的最低频率，Hz；null：由互相关的频带决定
  fmin_hz: null
  # 测量的最高频率，Hz；null：由互相关的频带决定
  fmax_hz: null
  # fj：由台阵谱得到；model：由 Vs 模型计算；file：读取曲线
  reference: fj
  # 模型或曲线的文件
  reference_file: null
  # 在台阵谱上追踪能量脊的频带，[低, 高]，Hz
  fj_band_hz: null
  # 计算台阵谱的最大台间距，km
  fj_max_distance_km: null
  # 正确的能量脊附近的点，[[Hz, km/s], ...]
  fj_points: null
  # 测线：滑动窗口的长度，以波长计；null：全部台对用一条曲线
  fj_window_wavelengths: 4.0
  # 面阵：滑动子台阵的直径，以波长计，例如 4；null：全部台对用一条曲线
  fj_areal_window_wavelengths: null
  # 能量脊的平滑程度；0：每个频率取最大值
  fj_smoothness: 10.0
  # ZR-RZ：用逆进的质点运动求参考曲线；null：用垂直分量
  fj_correlations: null
  # mfj：改进的 F-J 谱；fj：原来的 F-J 谱
  fj_method: mfj
  # 滤波器宽度的取法：wavelength（按波长数）或 distance（按距离）
  alpha_mode: wavelength
  # 测量前先分离出面波
  phase_match_isolate: true
  # symmetric：正负时延取平均；stronger：取信噪比较高的一侧
  branch: symmetric
  # 群速度与参考值的最大相对偏差
  group_window: 0.3
  # 最低信噪比
  snr_min: 10.0
  # 测量相速度的最短路径，以波长计
  min_wavelengths: 2.0
  # 测量群速度的最短路径，以波长计
  group_min_wavelengths: 3.0
  # 由子叠加得到的最大相对误差；null：不限
  max_jackknife_rel: 0.02
  # 假定的参考曲线最大相对误差
  reference_error: 0.1
  # 相位跳变超过这个周数时，曲线在此结束
  slip_cycles: 0.3
  # 去掉与平滑速度图不符的走时
  tomographic_qc: true
  # 面阵：改正单侧噪声的影响
  direction_correction: false
  # vs_model.csv 的副本：改正第一高阶模式的影响
  higher_mode_model: null
  # 一条曲线至少有几个连续的频率
  min_points: 6
```

- `reference` 和各项 `fj_…`：见[参考曲线](guide/dispersion.zh.md#参考曲线)。`fj_method: mfj` 为 Xi 等（2021）的方法，`fj` 为 Wang 等（2019）的方法。
- `fj_correlations: ZR-RZ`（Hu 等，2020）需要 `cc.horizontal_config` 和 `fj_areal_window_wavelengths`。基阶本身为顺进时不能使用，例如在很软很厚的覆盖层上（[说明](manual/4_array_spectrum.zh.md#由-zr-和-rz-互相关取参考)）。
- `snr_min`、`group_min_wavelengths`：Bensen 等（2007）。测线可以试用 `snr_min: 5`。
- `min_wavelengths`：介于 Luo 等（2015）的 1–2 和 Bensen 等（2007）的 3 之间。
- 值被剔除的各种原因见[输出文件](files.zh.md#值被剔除的原因)。

## 反演

```yaml
inv:
  # 反演的走时：phase（相速度）、group（群速度）或 both（两者）
  data: phase
  # 反演的频带，[低, 高]，Hz；null：全部测量值
  band_hz: null
  # 一个周期至少有多少台对；null：50，台站少时相应减少
  min_pairs: null
  # 固定的 Vp/Vs；null：按 Brocher（2005）由 Vs 计算 Vp
  vp_vs_ratio: null
  # 横波的 Q，一个数或 [[深度, Q], ...]，km；null：不考虑衰减
  qs: null
  # 给出 qs 时：Vs 对应的频率；null：1 Hz
  qs_reference_hz: null
  # 水平网格间距，km；null：波长中位数的三分之一
  grid_km: null
  # 节点的深度，km，从 0 开始；null：由波长决定
  depths_km: null
  # 起始模型，两列 depth_km 和 vs_kms；null：由平均曲线反演得到
  start_model_file: null
  # rays（射线）；结构与波长相当时用 waves（波动方程）
  travel_times: rays
  # 平滑权重：越大，模型越平滑
  weight: 0.15
  # 最多迭代次数，收敛后提前结束
  iterations: 20
  # 向起始模型的阻尼
  damping: 0.03
  # 偏离超过这么多倍标准差的走时，权重减小
  outlier_mad: 3.0
  # Vs 的下限，km/s；null：起始模型最小值的 0.6 倍
  vs_min_kms: null
  # Vs 的上限，km/s；null：起始模型最大值的 1.4 倍
  vs_max_kms: null
```

- `vp_vs_ratio`：对于松软地层，Brocher 的关系给出 4–6 的 Vp/Vs，相当于饱水沉积物。干燥地层应给出固定值，例如 1.8。
- `depths_km`：从地表到最长的波长。最后一个节点是不参加反演的半空间。图上画出的深度比模型的节点少，见[反演 Vs](manual/6_inversion.zh.md#网格与数据)。
- `weight`：用 [`swant lcurve`](guide/resolution.zh.md#平滑权重) 选取。
- `vs_min_kms`、`vs_max_kms`：上限不能超过 6.8 km/s，即 Brocher（2005）关系的适用范围。`log.txt` 会列出有多少节点达到上、下限。

## 径向各向异性联合反演

```yaml
joint:
  # 运行 swant joint 时必填。Love 波的配置文件
  love_config: null
  # Vsh/Vsv 的平滑权重
  gamma_weight: 0.15
  # Vsh/Vsv 向 1 的阻尼
  gamma_damping: 0.03
```

这些设置写在瑞雷波的配置文件中，联合反演使用瑞雷波的网格、深度和起始模型。见[径向各向异性](guide/radial_anisotropy.zh.md)。

## 方位各向异性

```yaml
azimuthal:
  # 各向异性的平滑权重
  weight: 0.4
  # 各向异性向零的阻尼
  damping: 0.03
```

见[方位各向异性](guide/azimuthal_anisotropy.zh.md)。

## 棋盘检验

```yaml
checker:
  # 格子中 Vs 的变化幅度，0.1 为 10 %
  amplitude: 0.1
  # 走时的噪声：auto，与残差相当；或给出秒数
  noise: auto
```

格子的大小在[命令](commands.zh.md#swant-checker)中给出。

## 计算资源

```yaml
# 使用的核数；auto：空闲核的 80 %
cores: auto
```

## 图件

```yaml
plots:
  # 地图下面的地形：auto，由 GMT 下载；网格文件；null：不画
  relief: auto
  # 画垂直剖面
  sections: true
  # 自己指定的剖面端点，[[经度, 纬度, 经度, 纬度], ...]
  section_lines: null
  # 在剖面上画等值线
  contours: false
  # 剖面色标的范围，[低, 高]，km/s
  vs_range_kms: null
  # 平面图的深度，km；null：最多六个
  slice_depths_km: null
  # PNG 的分辨率；每张图另存为 PDF
  dpi: 300
```

修改这些设置后，运行 `swant figures -c my.yaml` 就能重画，不需要重新计算。

```{toctree}
:hidden:

init_rules.zh
```
