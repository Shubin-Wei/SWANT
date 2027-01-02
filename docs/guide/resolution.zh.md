# 8. 分辨率与误差

中文 | [English](resolution.md)

能拟合走时的模型不止一个。本页的命令用来判断模型的哪些部分由数据决定，都在 `swant inv` 之后运行。

## 棋盘检验

`swant checker` 检验数据能分辨多大的结构：在模型中加入快慢相间的格子，沿实际的路径计算走时，加上噪声后反演。

```bash
swant checker -c yellowstone.yaml --size 150
```

![格子为 150 km 的棋盘检验](../figures/regional/checker.svg)

*输入的棋盘和六个深度恢复的结果，百分数为恢复的幅度比例。*

150 km 的格子在地表恢复了 91 % 的幅度，在 75 km 深处恢复了 40 %。同样大小的真实结构，在深部也会这样减弱。

格子的宽度取为要解释的结构的宽度，并且不小于网格间距的两倍（`4_inv/log.txt` 中的 `grid:`）。其他形式的检验：

```bash
swant checker -c my.yaml --size 3 --flip-depth 0.5     # 格子在 0.5 km 深处变号
swant checker -c my.yaml --size 3 --waves              # 用波动方程计算走时
swant checker -c rayleigh.yaml --size 3 --joint        # 检验联合反演
```

:::{note}
- 深度方向的平滑本身就能使格子在数据达不到的深度出现。`--flip-depth` 可以检验不同深度能否分开。测线的格子默认随深度变号。
- 用射线计算时，窄于约两个波长的格子恢复得比实际情况好，应当使用 `--waves`。
- 棋盘检验假定测量值正确，不能代替对频散曲线的检查。
:::

## 分辨长度与标准差

`swant resolution` 计算模型在多大范围内取平均，加 `--errors` 还给出 Vs 的标准差。

```bash
swant resolution -c yellowstone.yaml --errors
```

![六个深度的分辨长度](../figures/regional/resolution_length.svg)

*水平分辨长度。*

![六个深度的 Vs 标准差](../figures/regional/errors.svg)

*Vs 的标准差。*

分辨长度由地表的 43 km 增大到 75 km 深处的 71 km。此外，面波也分辨不了比一个波长更窄的结构，50 s 的波长为 190 km。大部分地方的标准差约为 1 %，其中不包括所有台对共有的误差，例如参考曲线的错误。

## 平均核

模型中的每个值都是一定宽度和深度范围内的平均，平均核表示这个范围，由 `swant resolution` 对各节点算出。

![三个深度的平均核](../figures/features/averaging_kernels.svg)

*同一位置三个深度的平均核：平面图（上）和剖面图（下）。十字处的值是彩色范围内的平均。蓝线：水平分辨长度和厚度。*

本例中，0.4 km 处的值来自该深度附近的薄层，3 km 处的值主要来自 1.5–4 km。

`output/5_resolution/data/resolution.csv` 给出每个节点的分辨长度、平均核的深度和厚度，以及标准差。

:::{note}
- 与钻孔对比时，先把测井值在平均核的深度范围内平均。应当平均 1/(ρVs²)，而不是 Vs。
- 内存随走时数的平方增加：21 800 个走时约需 4 GB。
:::

## 单个异常

模型中出现一个异常体，想知道数据是否真的能看到它时，使用这项检验。`--only` 只保留这个异常体，去掉其余部分，沿实际的路径计算走时，再做反演。如果它在原来的位置、以原来的大小和强度重新出现，说明这些路径能够对它成像。

异常体的范围用一个长方体给出：西、东、南、北边界（度），顶面和底面深度（km）。

```bash
swant checker -c my.yaml --only    104.945 105.0 34.975 35.045 0.3 4
swant checker -c my.yaml --without 104.945 105.0 34.975 35.045 0.3 4
```

![只含一个异常的真实模型和恢复结果](../figures/features/recovery.svg)

*[算例](../examples/basin_fault.zh.md)中的花岗岩体（0.3–4 km），东西向剖面：检验用的模型（上）和反演得到的结果（下）。*

岩体的位置正确，约 2 km 以浅强度基本保持，边缘变得模糊。几个深度的平面图在 `maps.png` 中。

`--without` 正好相反，只去掉这个异常体，保留其余部分。如果反演后那里仍然出现异常，说明它是由周围的结构造成的，不能解释。

`box.csv` 给出检验前后长方体内 Vs 的平均变化。`--recover` 使用整个最终模型，它几乎总能很好地恢复，所以说明不了多少问题。

## 平滑权重

`inv.weight` 决定模型的平滑程度。`swant lcurve` 用几个不同的权重反演，画出模型粗糙度与残差的关系，即 L 曲线。

```bash
swant lcurve -c my.yaml                                 # 0.02 到 2 之间的七个权重
swant lcurve -c my.yaml --weights 0.05 0.1 0.2 0.4      # 自己给出，至少三个
```

![不同权重下模型粗糙度与残差的关系](../figures/features/smoothing_weight.svg)

*一个[密集台阵](../examples/basin_fault.zh.md)的 L 曲线，数字为权重，红圈为拐角。*

选取拐角附近的权重。权重更小时，模型变得粗糙而拟合几乎没有改善；权重更大时，拟合变差。本例的拐角在 0.2，默认值 0.15 与它接近。设置权重后重新反演：

```yaml
inv:
  weight: 0.2
```

:::{tip}
在拐角附近的各个权重下都出现的结构才可以解释。其他检验都要用到权重，所以先确定权重。每个权重所需的时间相当于一次反演。
:::

## 起始模型

反演从起始模型出发，逐步修改到能够拟合走时。数据约束较弱的地方，结果会停留在起始模型附近。`swant starts` 用另外三个起始模型反演同样的数据：快 10 %、慢 10 %，以及速度随深度线性增加的模型。

```bash
swant starts -c my.yaml
swant starts -c my.yaml --change 20      # 20 %，而不是 10 %
```

![起始模型和最终模型](../figures/features/starting_models.svg)

*左：各个起始模型。右：各个最终模型的平均速度。*

各个最终模型一致的深度，速度由数据决定。本例中，各个起始模型相差 7–17 %（标准差），最终模型相差不到 4 %；约 3 km 以下，最终模型又逐渐分开。数值在 `output/5_starts/data/starts.csv`，拟合情况在 `fits.csv`。

:::{note}
半空间的速度不参加反演，所以各个模型在底部总会分开。如果某个最终模型的拟合明显较差，说明它没有收敛，只比较其余的模型。
:::

## 低速层

`swant inv` 的 `log.txt` 说明平均频散曲线是否需要速度随深度减小。曲线不需要低速层，并不表示低速层不存在：起始模型在深度方向上经过平滑，较薄的低速层在曲线上也几乎没有反映。

如果钻孔或地质资料表明可能有低速层，可以用含有低速层的起始模型检验：

1. 保留第一次的结果：`cp -r output/4_inv first_inv`。
2. 把 `first_inv/data/start_model.csv` 复制为 `layer.csv`，降低该层深度范围内的 Vs。
3. 设置 `inv.start_model_file: layer.csv`，重新运行 `swant inv`。
4. 比较两次的 `data/residuals.csv`。

如果含低速层的结果拟合更好，说明数据支持低速层。如果两次拟合相同而模型仍然不同，说明频散曲线无法判断。

## 解释结构之前

1. 它的宽度大于分辨长度，也大于约一个波长。
2. 它的 Vs 变化大于两倍标准差。
3. 改变平滑权重或起始模型后，它仍然存在。
4. 它出现在几个相邻周期的[速度图](inversion.zh.md#速度图)上。

方法的说明见[分辨率与误差](../manual/7_resolution.zh.md)。
