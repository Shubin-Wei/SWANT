# 给定或更新参考曲线

中文 | [English](reference.md)

## 做什么

参考曲线告诉 `swant disp` 到哪里去找每个台对的到时、相位取哪一个整周。默认从台阵自己的 F-J 谱上拾取。这一页讲其他几种办法：引导点、模型，或自己的一条曲线。

## 什么时候用，什么时候不用

- 自动拾取走到了错的脊上：给引导点（[教程第 3 步](../tutorial/3_dispersion.zh.md#按这个顺序看结果)）。
- F-J 谱只在部分频段清晰，又想测到更宽的频段：用第一次反演的模型。
- F-J 谱上没有能用的脊：用可信的一维模型，或手工拾取的曲线。
- 一条曲线不适合所有台对。测线默认已逐段取参考（`disp.fj_window_wavelengths`）；面阵横向变化很强时，可以用三维模型作一次参考。
- 不要为了改善拟合去更新：反复用最新的模型作参考，会把测量值拉向这个模型。

## 怎么跑

**用第一次反演的模型。** 先把参考限制在清晰的频段（`disp.fj_band_hz`），做完第一次反演。把 `output/4_inv/data/start_model.csv` 复制到配置文件旁边，不要放在 `output_dir` 里：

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

也可使用可信的外部一维 Vs 模型，或通过 `reference: file` 提供人工拾取曲线，文件格式见[输入与输出文件](../files.zh.md#swant-disp-的参考文件)。当横向变化强、一维参考在部分台对上不适用时，可用三维 `vs_model.csv` 的副本作一次参考。参考模型与反演使用一致的 `inv.vp_vs_ratio` 设置（[方法第 4 节](../methods/4_reference.zh.md)）。重新测量、检查频散结果，再反演并检验分辨率。

**台阵各部分的地下差别很大时，分开取参考。** 面阵的一部分在基岩上、另一部分在沉积层上时，整个台阵的 F-J 谱上没有一条脊能同时适合两边。把台阵分开：

1. 按地下情况相近划分，各部分互相重叠，宽度不小于想从中得到的最长波长。每一部分用自己的台站表和配置文件，一直运行到 `swant inv`，并查看各自的 `fj_reference.png`。
2. 把各部分的一维模型（`4_inv/data/start_model.csv`）插值到相同的深度，放在该部分的中心，再在各中心之间插值成覆盖整个台阵的规则经纬度网格。文件的列为 `lon,lat,depth_km,vs_kms`，每个节点都要有全部深度。
3. 用这个文件作整个台阵的 `reference_file`。

在一套公开记录上（227 台，13 × 10 km，西北部为基岩，其余为沉积层），只用一条参考时，26106 个台对中有 1240 个测出瑞雷波相速度。用 99 个互相重叠的圆形小区（半径 1.5–5 km，频率越高越小）的曲线拼成三维模型作参考后有 5724 个，再用反演得到的模型测一遍，有 7198 个。

## 看哪张图，怎样判断

- `3_disp/figures/fj_reference.png`：凡是看得见基阶脊线的地方，黑线都在脊线上；参考来自模型或曲线时也一样。
- `3_disp/figures/reference_check.png`：参考曲线落在由群速度推出的曲线周围的灰色界限以内（[这项核对能发现什么、发现不了什么](../methods/4_reference.zh.md#与群速度核对)）。
- 日志中的 `against the previous dispersion.csv` 一行：移动超过半个周期的相位走时占多少。比例大，说明整周数随参考而变。

## 局限

- 定整周数时，参考允许有 `disp.reference_error` 的误差，默认 10 %。穿过强异常的台对可能差得更多（[局限](../limits.zh.md#穿过强异常的路径上的整周数)）。
- 用三维模型作参考，在合成面阵上有帮助；在测线上，参考偏得最远的那类台对，错误值的比例从约 5 % 升到 60 %。
- 参考在最低几个频率上就错了时，与群速度的核对可能发现不了。

## 相关页面

- 示例：[参考曲线：对的、错的、由模型算的](../examples/reference.zh.md)
- 原理：[方法第 4 节](../methods/4_reference.zh.md)
- 文件格式：[输入文件](../files.zh.md#swant-disp-的参考文件)
- 设置：[参数](../parameters.zh.md#disp第-3-步)
