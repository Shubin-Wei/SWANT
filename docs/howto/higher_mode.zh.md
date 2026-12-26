# 改正第一高阶模式的影响

中文 | [English](higher_mode.md)

瑞雷波的第一高阶模式与基阶同时到达时，测到的是两者之和的相位。设了 `disp.higher_mode_model`，SWANT 就用第一次反演的三维模型算出这个偏差，从相速度中扣除。

**用在哪一步：** 第一次全部跑完之后，再跑一次 `swant disp`；用于瑞雷波。

## 什么时候用

- 在要反演的频带里，F-J 谱上有一条靠近基阶、强弱相当的第二条脊。
- 已经运行到 `swant inv`，因为改正需要它的三维模型。

## 怎么跑

把第一次的模型复制到输出目录以外，写进配置，再重新测量和反演：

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

## 看结果

- `3_disp/log.txt` 列出找到高阶模式的频率，只改正这些频率。模型与许多路径的速度对不上时，这里有警告。
- `measurements.h5` 中的 `mode_delay` 是每个值扣除的时间（NaN 表示没有改；`sigma` 已按这个扣除量换算到改正后的 c），`mode_strength` 是高阶与基阶的强弱比。
- 比较改正前后的模型，只解释[棋盘检验](checkerboard.zh.md)能分辨的地方。

## 注意

- 改正的好坏取决于所用的模型。第一次反演分辨不出的构造，对应的偏差仍会留下。
- 群速度不做改正。
- 不能用于 Love 波，也不能与 `disp.direction_correction` 或 `data.topography` 同时使用。

## 相关页面

- 方法：[方法第 5 节](../methods/5_dispersion.zh.md#第一高阶模式的改正仅相速度)
- 两个模式什么时候分不开：[适用条件](../limits.zh.md#高阶模式)
- 设置：[参数](../parameters.zh.md#disp第-3-步)
