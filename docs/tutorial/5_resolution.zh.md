# 5. 检验分辨率

中文 | [English](5_resolution.md)

有两种检验说明台阵能分辨什么构造：棋盘针对给定的尺寸，平均核针对模型的每一个点。

## 棋盘

```bash
swant checker -c my.yaml --size 3
```

把模型换成 3 km 宽、快慢相间的格子，计算它沿实际路径的走时，再用同样的方法反演。`5_checker_3km/figures/checker.png` 显示恢复的结果。

![输入的图案和八个深度上恢复的棋盘](../figures/tutorial/checker.png)

图案能恢复的深度上，这个尺寸的构造可以分辨。这里到约 1.5 km 都能恢复，2 km 处变弱。建议试两三个尺寸，每个都不小于网格间距的两倍（见 `4_inv/log.txt` 里 `grid:` 那一行）。`data/recovery.csv` 给出每个深度的相关系数和幅度恢复的比例。详见[棋盘检验](../howto/checkerboard.zh.md)。

## 平均核

```bash
swant resolution -c my.yaml
```

模型的每个值都是某个体积内的平均。`5_resolution/figures/resolution.png` 画出三个深度上的这个体积，(a–c) 是平面图，(d–f) 是剖面。

![三个深度的平均核及汇总](../figures/tutorial/resolution.png)

图 (g) 显示模型的每个值来自哪些深度，图 (h) 是各深度的水平分辨率。在这个模型里，0.4 km 处的值约是 0.5 km 深度范围内的平均，1 km 处的值则是 2 km 以上范围的平均。详见[平均核](../howto/averaging_kernels.zh.md)。

## 解释模型

- 解释大于该深度分辨率、并且有路径交叉的构造。
- 平滑会把异常摊开，所以模型里的幅度通常比实际小。
- 用不同的 `inv.weight` 比较，始终存在的构造才有数据支持。
- 这两种检验都假定测量值是对的，所以要先检查[频散曲线](3_dispersion.zh.md)。

检验的原理见[方法 7](../methods/7_resolution.zh.md)。
