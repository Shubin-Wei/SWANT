# 改正第一高阶模式的影响

中文 | [English](higher_mode.md)

## 做什么

瑞雷波的第一高阶模式与基阶同时到达时，测到的是两者之和的相位。设了 `disp.higher_mode_model`，SWANT 就用第一次反演的三维模型算出这个偏差，从相速度中扣除。

## 什么时候用，什么时候不用

- 在要反演的频带里，F-J 谱上有一段靠近基阶的第二条脊，强弱与基阶相当。
- 第一次完整跑完以后，因为它需要一个三维模型。
- Love 波不能用，也不能与 `disp.direction_correction` 或 `data.topography` 一起用，SWANT 会拒绝。

## 怎么跑

把第一次反演的模型复制到 `output_dir` 以外，写进配置，再重新测量和反演：

```bash
cp output/4_inv/data/vs_model.csv first_model.csv
```

```yaml
disp:
  higher_mode_model: first_model.csv
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

## 看哪张图，怎样判断

- `3_disp/log.txt`：在哪些频率上找到了高阶（只改这些频率）、多少个值保持原样；模型与太多路径的速度对不上时，这里有警告。
- `measurements.h5` 中的 `mode_delay` 是每个值扣除的时间（s；NaN 表示没有改），`mode_strength` 是高阶与基阶的强弱比。
- 改正前后的模型并排看，并结合棋盘检验判断其中的变化。

## 局限

`disp.higher_mode_model`（[第 5 节](../methods/5_dispersion.zh.md)）能扣除相速度的偏差，但不能恢复小于这一尺度的构造。在高阶强度沿线变化的合成测线上，反演异常与真实异常的相关系数在 0.75 km 深处由 0.55 升到 0.71，1 km 处由 0.46 升到 0.71，岩体下方 2 km 的假高速却由 13 % 增到 19 %。把同一批值全部换成真实相速度，那里仍有 10 %：单条测线在这个频段的深度分辨本来就只有这么好；其余大部分来自 0.8 Hz 及以下剩余的误差（只把这一段换成真值，为 12 %）。面阵上异常幅度有所恢复（0.4 km 处斜率 0.43 → 0.48），但 0.75–1.5 km 的相关系数下降 0.04–0.06。群速度没有改正。

相速度改正前后的误差见[方法第 5 节](../methods/5_dispersion.zh.md#第一高阶模式的改正仅相速度)：合成测线上 0.8–1.1 Hz 由 −1.3 至 −3.0 % 变为 −0.2 至 −0.7 %。

## 相关页面

- 原理：[方法第 5 节](../methods/5_dispersion.zh.md#第一高阶模式的改正仅相速度)
- 什么时候两个模式分不开：[局限](../limits.zh.md#高阶模式)
- 设置：[参数](../parameters.zh.md#disp第-3-步)
