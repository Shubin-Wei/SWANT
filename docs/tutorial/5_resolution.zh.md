# 5. 检验分辨率，解释模型

中文 | [English](5_resolution.md)

两项检验说明模型能看清什么，在最终的 `swant inv` 之后各做一次。

## 棋盘检验

查看 `4_inv/log.txt` 中 `grid: ... every ... km` 的水平间距，选至少为其两倍的格宽。例如网格间距不大于 0.75 km 时，做两个尺寸：

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

对比 `5_checker_<size>km/figures/checker.png` 中输入和恢复的图案，再看 `data/recovery.csv` 各深度的相关系数和斜率：接近 1 时，这么大的构造在该深度能恢复。垂向分辨率、小于两个波长的格子等见[棋盘检验](../howto/checkerboard.zh.md)。

## 平均核

棋盘检验给出的是某一种图案的恢复情况。要看最终模型上一个节点的值是哪个范围的平均，运行：

```bash
swant resolution -c my.yaml
```

看 `5_resolution/figures/resolution.png` 和日志中各深度的汇总：水平分辨率，以及每个值平均了哪个深度范围。平均核中心比节点浅的地方，那里的值主要重复较浅的构造。每幅图怎样看、Vs 的标准差怎样求，见[平均核](../howto/averaging_kernels.zh.md)。

## 解释模型

解释实际模型时结合以下几项：

- **覆盖**：路径图及 DWS 显示具有直接灵敏度的区域。
- **拟合**：查看残差、各周期的 `var_reduction_pct` 和 `robust_sd_final_s`；拟合较差的周期返回频散检查。
- **速度上下限**：若节点达到速度限值，解释幅度前核对对应数据和所设限值。
- **平均范围**：每个深度的模型值按 `swant resolution` 给出的宽度和深度范围理解为平均值。
- **分辨率**：逐深度比较多个格宽。图案恢复良好表示该尺度在所用路径与正则化下可恢复；同时检查实际频散中的方向性噪声、高阶干扰和整周数错误。

另见[局限](../limits.zh.md)，以及[与合成真值的对比](../accuracy.zh.md)。
