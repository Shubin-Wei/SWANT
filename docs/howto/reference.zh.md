# 给定或更新参考曲线

中文 | [English](reference.md)

参考曲线告诉 `swant disp` 到哪里去找每个台对的到时、相位取哪一个整周。默认从台阵自己的 F-J 谱上拾取，这一页讲其他几种办法。

**用在哪一步：** `swant disp`，`fj_reference.png` 上的黑线没有沿基阶走时；两种波都适用。

## 什么时候用

| 情况 | 怎么做 |
|---|---|
| 曲线走在错的脊上 | 给引导点（[测频散](../tutorial/3_dispersion.zh.md#核对参考曲线)） |
| 脊只在部分频段清楚 | 用第一次反演的模型 |
| 没有能用的脊 | 用可信的一维模型，或手工拾取的曲线 |
| 面状台阵内各处地下差别很大 | 分区取参考 |

测线的参考默认就沿线变化（`disp.fj_window_wavelengths`）。

## 怎么跑

### 用第一次反演的模型

先用 `disp.fj_band_hz` 把参考限制在清楚的频段，一直运行到 `swant inv`。把起始模型复制到输出目录以外，写进配置：

```bash
cp output/4_inv/data/start_model.csv reference_model.csv
```

```yaml
disp:
  reference: model
  reference_file: reference_model.csv
```

```bash
swant disp -c my.yaml
```

别的一维 Vs 模型也这样用。给相速度曲线时用 `reference: file`。格式见[文件](../files.zh.md#swant-disp-的参考文件)。

### 台阵分区

台阵一部分在基岩上、另一部分在沉积层上时，一条曲线不能同时适合两边。

1. 按地下情况相近，把台阵分成互相重叠的几部分，每部分的宽度不小于想从中得到的最长波长。每部分用自己的台站表和配置，运行到 `swant inv`。
2. 把各部分的一维模型（`4_inv/data/start_model.csv`）插值到相同的深度，再在各部分的中心之间插值成规则网格。文件的列为 `lon,lat,depth_km,vs_kms`，每个节点都要有全部深度。
3. 用这个文件作整个台阵的 `reference_file`。

## 看结果

- `3_disp/figures/fj_reference.png`：凡是看得见基阶脊线的地方，黑线都沿着脊线走。
- `3_disp/figures/reference_check.png`：参考曲线落在由群速度推出的曲线周围的灰色界限以内。
- `3_disp/log.txt` 中 `against the previous dispersion.csv` 一行：移动超过半个周期的相位走时占多少。比例大，说明整周数随参考而变。

## 与真实速度对比

示例把[快速开始](../quickstart.zh.md)的数据测三遍：用 F-J 谱上取的曲线；用一条在 1.2 Hz 附近最多偏快 20 % 的曲线，相当于选错了脊；用第一次反演的一维模型（8 核 40 秒）：

```bash
bash examples/methods/reference/run.sh ../swant_quick ../swant_reference 8
```

![三条参考曲线与群速度的核对，以及用它们测量的误差](../../examples/methods/reference/figures/reference.png)

*(a–c) 参考曲线（红）、由实测群速度推出的相速度（黑）和允许的差别（灰）。(d–f) 用它测出的每个相速度的误差。*

| 参考曲线 | 相速度个数 | 误差中位数 |
|---|---|---|
| 取自 F-J 谱 | 4275 | 0.59 % |
| 1.2 Hz 附近偏快 | 2683 | 0.71 % |
| 第一次反演的一维模型 | 4299 | 0.53 % |

*SWANT 4.0.0。*

错的曲线越出灰带，`swant disp` 会给出警告。它的主要后果是整周数有疑问的值被剔除：许多台对因 `cycle_ambiguous` 被剔除时，先检查参考曲线。

## 注意

- 参考只更新一次。反复用最新的模型作参考，会把测量值拉向这个模型。
- 定整周数时，允许参考有 10 % 的误差（`disp.reference_error`）。穿过强异常的台对可能差得更多。
- 三维模型作参考只用于面状台阵。
- 参考模型和反演的 `inv.vp_vs_ratio` 应相同。

## 相关页面

- [基础知识：相速度与群速度](../basics/3_phase_and_group.zh.md)
- 方法：[方法第 4 节](../methods/4_reference.zh.md)
- 设置：[参数](../parameters.zh.md#disp第-3-步)
