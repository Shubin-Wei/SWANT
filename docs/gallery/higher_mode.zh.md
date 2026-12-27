# 第一高阶模式

中文 | [English](higher_mode.md)

第一高阶模式与基阶同时到达时，测得的是两者之和的相位。设 `disp.higher_mode_model` 后，SWANT 用第一次反演的模型算出这个偏差，并从相速度里扣除。

![第一高阶模式很强的 F-J 谱](../figures/gallery/higher_mode.svg)

*100 个台站的 F-J 谱。基阶的脊之上是第一高阶模式的脊。两条脊靠近且强度相当的频段，适合做这项改正。*

## 命令

完整做完一遍之后，把模型复制到输出目录之外，再测量一次：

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

`3_disp/log.txt` 列出发现高阶模式的频率，只有这些频率会改正。一个也没有发现时，速度不变，不必重新反演。`measurements.h5` 里有每个值的改正量（`mode_delay`）和高阶模式相对基阶的强度（`mode_strength`）。

## 说明

- 改正的好坏取决于第一次的模型；第一次没有分辨出的构造，偏差仍然留着。
- 只改正瑞雷波的相速度，不能与 `disp.direction_correction` 或 `data.topography` 同用。

[适用条件](../limits.zh.md#高阶模式) · [手册](../manual/5_dispersion.zh.md) · [参数](../parameters.zh.md#disp第-3-步)
