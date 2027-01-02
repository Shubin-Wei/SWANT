# Python 函数

中文 | [English](api.md)

SWANT 的主要用法是命令行加配置文件（见[使用指南](guide/data.zh.md)）。`swant.api` 里的十二个函数供脚本和 notebook 使用：运行一步、把结果读成 NumPy 数组，或者单独测量、计算一条曲线。它们调用的就是命令所用的代码，数值相同。

| 函数 | 作用 |
|---|---|
| `load_config(path)` | 读配置文件并检查 |
| `run(step, config, ...)` | 运行一步，与同名命令相同 |
| `redraw(config, steps=None)` | 重画已完成步骤的图，与 `swant figures` 相同 |
| `read_correlations(source)` | `swant cc` 叠加后的互相关 |
| `read_dispersion(source)` | `swant disp` 接受的相速度和群速度 |
| `read_reference(source)` | `swant disp` 的参考曲线 |
| `read_model(source, joint=False, azimuthal=False)` | `swant inv`、`swant twostep`、`swant joint` 或 `swant azimuthal` 的三维模型 |
| `read_maps(source, velocity="phase", azimuthal=False)` | `swant maps` 或 `swant azimuthal` 的速度图 |
| `measure_dispersion(ccf, fs, distance, freqs, c_ref, ...)` | 一个台对的相速度和群速度 |
| `fj_spectrum(ccf, fs, distance, freqs, velocities, ...)` | 一组互相关的 F-J 谱 |
| `phase_velocity(depth, vs, periods, ...)`、`group_velocity(...)` | 一维模型的瑞雷波或 Love 波速度 |

`help(api.read_model)` 会显示一个函数的完整说明（英文）：每个参数、单位和返回的每一列。单位为 km、s、Hz 和 km/s，经纬度为度。

这些函数的名称、参数和返回结果在各版本之间保持不变，如有改动会写在发布说明里。程序包里的其他函数和模块都是内部使用，随时可能改动。

下面的例子在配置文件 `config.yaml` 所在的文件夹里依次运行，打印的数值来自算例[盆地和断裂带的三维 Vs](examples/basin_fault.zh.md)。

## 配置和步骤

```python
import numpy as np
from swant import api

cfg = api.load_config("config.yaml")
print(cfg["data"]["velocity_range_kms"], cfg["disp"]["snr_min"])
```

```text
[0.4, 3.4] 10.0
```

`load_config` 返回一个字典，没有写的设置已填上默认值，路径已换成绝对路径。凡是需要配置的函数，既可以给文件名，也可以给这个字典；字典里的值可以先改再用。改过的字典与配置文件走同样的检查：名字拼错、值的种类不对都会报错；相对路径从配置文件所在的文件夹算起。

```python
cfg["cores"] = 8  # as --cores 8
api.run("disp", cfg)
api.run("inv", cfg)
```

步骤有 `clean`、`orient`、`cc`、`clock`、`disp`、`sources`、`maps`、`twostep`、`inv`、`lcurve`、`starts`、`resolution`、`checker`、`azimuthal` 和 `joint`。写出的文件、图和日志与命令相同，并覆盖上一次运行的结果；它后面的步骤随后也要重跑。命令的选项写成参数：

```python
api.run("checker", cfg, size=4)  # also flip_depth=0.5 or [0.5, 2], joint=True
```

`checker` 还可给 `waves`、`recover`、`only` 和 `without`，`resolution` 可给 `nodes` 和 `errors`，`maps` 可给 `weight`，`lcurve` 可给 `weights`，`starts` 可给 `change`。命令打印提示并停止的地方，`run` 抛出带同样提示的错误（`swant.config.ConfigError`、`swant.step.StepError`、`RuntimeError`）。

## 读取结果

`read_*` 函数的第一个参数是配置，或者一个结果文件（`stack.h5`、`dispersion.csv`、`reference.csv`、`vs_model.csv`、`maps.csv`）。给配置时，与各步骤一样，会先检查结果是否由现在的设置算出；给文件时直接读取。

```python
lag, ccf, pairs, fs, ccf_rr = api.read_correlations(cfg)
print(ccf.shape, lag[0], lag[-1], fs)
print(pairs["sta1"][0], pairs["sta2"][0], pairs["dist_km"][0].round(3))
```

```text
(4950, 2001) -100.0 100.0 10.0
SY.D001 SY.D002 1.17
```

- `ccf[i]` 是台对 `pairs[i]` 在各时延 `lag`（s）上的互相关。**正时延是从台站 1（`sta1`）传向台站 2（`sta2`）的波**，负时延是从台站 2 传向台站 1 的波。
- 这里的互相关是 C 本身，不是它的导数（格林函数为 −dC/dt），分量为垂直分量。Love 波的 `ccf` 是切向分量，`ccf_rr` 是径向分量；其他情况下 `ccf_rr` 为 `None`。
- `pairs["count"]` 是叠加的段数；0 表示该台对没有数据，互相关为零。
- 全部互相关会读进内存。

```python
table = api.read_dispersion(cfg)
at = np.isclose(table["frequency_hz"], 1.0) & np.isfinite(table["c_kms"])
print(len(table), at.sum(), np.median(table["c_kms"][at]).round(3))
```

```text
56698 2596 2.004
```

每个台对、每个频率一行，相速度（`c_kms`）和群速度（`u_kms`）至少有一个被接受；没有接受的那个为 NaN。被剔除的数值和原因在 `measurements.h5` 里（见[输入与输出文件](files.zh.md)）。

```python
ref = api.read_reference(cfg)
print(ref.dtype.names)
```

```text
('frequency_hz', 'period_s', 'c_ref_kms', 'u_ref_kms', 'fj_pick_kms')
```

```python
lon, lat, depth, values = api.read_model(cfg)
vs = values["vs_kms"]
print(vs.shape, list(values))
k = np.argmin(abs(depth - 1.0))
seen = values["dws"][:, :, k] > 0
print(depth[k], vs[:, :, k][seen].min(), vs[:, :, k][seen].max())
```

```text
(36, 36, 13) ['vs_kms', 'dvs_percent', 'dws']
1.0 1.63032 2.85642
```

- 数组的下标次序是 `[经度, 纬度, 深度]`，三个轴都递增；画某一深度的平面图用 `plt.pcolormesh(lon, lat, vs[:, :, k].T)`。
- 没有数据的节点 `dws` 为 0，那里的模型只来自起始模型和平滑。最后一个深度是固定的半空间。
- 用 Love 波反演时，`vs_kms` 是 Vsh。
- 用瑞雷波的配置调用 `api.read_model(cfg, joint=True)`，读的是 `swant joint` 的模型：`vsv_kms`、`vsh_kms`、两者之比 `vsh_vsv`、`vs_voigt_kms`、`anisotropy_percent`、`dws_rayleigh`、`dws_love`，以及 `ratio_share`、`ratio_depth_centre_km` 和 `ratio_depth_thickness_km`（[γ 能看到多深](manual/6_inversion.zh.md)）。如果 `swant joint` 之后又重新反演过其中一种波，会给出警告。
- `api.read_model(cfg, azimuthal=True)` 读 `swant azimuthal` 的 Vsv、强度和快波方向，`api.read_maps(cfg, azimuthal=True)` 读各周期的同类结果。
- 读 `swant twostep` 的模型时给出文件：`api.read_model("output/5_twostep/data/vs_model.csv")`。

## 一个台对，一个台阵

```python
i = np.flatnonzero(pairs["dist_km"] > 8)[0]
m = api.measure_dispersion(
    ccf[i], fs, pairs["dist_km"][i], ref["frequency_hz"], ref["c_ref_kms"], ref["u_ref_kms"], config=cfg
)
ok = m.reason == 0
print(ok.sum(), m.frequency[ok][:3], m.c[ok][:3].round(3))
```

```text
22 [0.55 0.6  0.65] [2.286 2.225 2.174]
```

- `ccf` 是双边互相关，零时延在正中，约定同上。其他程序算的互相关如果是导数，或者正负号相反，要先换成 C；约定弄错会使相速度整体偏移。
- 参考相速度用来确定整周数，误差要在 `disp.reference_error` 左右以内。不给 `u_ref` 时，用由 `c_ref` 算出的群速度。
- `c` 和 `u` 保留了被剔除的数值，只使用 `reason` 和 `reason_u` 为 0 的部分。`swant.dispersion.reason_names` 给出原因的名称。
- `config` 提供 `disp` 一节的设置和波的类型；不给时用默认设置，按瑞雷波测量。
- `swant disp` 还会比较各子叠加（刀切）和不同台对，因此接受的频率会有出入，一般更少；参考曲线相同时数值本身相同，只有打开 `disp.direction_correction` 时例外，它会除去偏差。测线，或者用三维模型作参考时，每个台对有自己的参考曲线（`measurements.h5` 里的 `c_ref`、`u_ref`）。

```python
c = np.arange(0.5, 4, 0.01)
have = pairs["count"] > 0
image = api.fj_spectrum(ccf[have], fs, pairs["dist_km"][have], [0.5, 1.0, 2.0], c)
print(image.shape, c[image.argmax(axis=1)].round(2))
```

```text
(3, 350) [2.38 2.13 1.7 ]
```

每个频率一行，每个速度一列，沿频散曲线数值大；高阶模式更强的频率，最大值落在高阶的曲线上。数值没有归一化。Love 波要给切向互相关，并用 `ccf_rr=` 给径向互相关。这个变换需要许多距离不同的台对。

## 一维模型

```python
depth = [0, 0.5, 1.0, 2.0]  # km
vs = [0.8, 1.2, 1.8, 2.5]  # km/s
periods = [0.5, 1.0, 2.0]  # s
print(api.phase_velocity(depth, vs, periods).round(3))
print(api.group_velocity(depth, vs, periods, wave="love").round(3))
```

```text
[0.893 1.084 1.728]
[0.845 0.854 0.867]
```

Vs 在各深度节点上给出，节点之间线性变化，最后一个节点以下不变，与反演相同；Vp 和密度由 Vs 换算（Brocher 2005），也可用 `vp_vs=1.8` 指定 Vp/Vs。速度为常数的分层模型，在每个界面放两个相距 0.0001 km 的节点：

```python
print(api.phase_velocity([0, 0.4999, 0.5], [0.8, 0.8, 1.6], periods).round(3))
```

```text
[0.759 0.822 1.346]
```

只计算基阶，按球形地球计算。NaN 表示该周期没有这种波。

## 全部函数

以下是每个函数 `help()` 的原文，只有英文。

### 配置和步骤

```{eval-rst}
.. autofunction:: swant.api.load_config
.. autofunction:: swant.api.run
.. autofunction:: swant.api.redraw
```

### 读取结果的函数

```{eval-rst}
.. autofunction:: swant.api.read_correlations
.. autofunction:: swant.api.read_dispersion
.. autofunction:: swant.api.read_reference
.. autofunction:: swant.api.read_model
.. autofunction:: swant.api.read_maps
```

### 测量的函数

```{eval-rst}
.. autofunction:: swant.api.measure_dispersion
.. autofunction:: swant.api.fj_spectrum
```

### 计算一维模型速度的函数

```{eval-rst}
.. autofunction:: swant.api.phase_velocity
.. autofunction:: swant.api.group_velocity
```
