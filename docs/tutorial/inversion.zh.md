# 5. 反演 Vs

中文 | [English](inversion.md)

`swant inv` 把所有台对、所有周期的走时放在一起，反演三维网格上的 Vs。

平滑权重决定相邻节点的速度可以相差多少。用默认值 0.15 时，这个模型出现比台站间距还窄的斑块，所以先在 `yellowstone.yaml` 里设置：

```yaml
inv:
  weight: 0.5
```

```bash
swant inv -c yellowstone.yaml
```

12 个核约 3 分钟。结果在 `output/4_inv/`，模型在 `data/vs_model.csv`。网格、深度和起始模型由测得的速度推出。`log.txt` 末尾应写明迭代已经收敛。

## 起始模型

![起始模型、最终模型和它们的中位数](../figures/tutorial/vs_model_1d.svg)

*灰虚线：起始模型。彩色线：每个位置下方的最终模型，颜色表示离中位模型多远。黑线：最终模型的中位数。*

起始模型是拟合平均频散曲线的层状模型。彩色线越分散的深度，区域内的变化越大。

## 拟合

![反演前后的走时残差](../figures/tutorial/residuals.svg)

*预测走时与实测走时之差，反演前（灰）和反演后（红）。*

反演后，残差应当集中在零附近，分布变窄。

## 平面图

![六个深度的 Vs](../figures/tutorial/slices.svg)

*六个深度的 Vs。红色低速，蓝色高速，每张图各有色标。*

每个周期反映一段深度，所以相邻深度的图相似。近地表的低速区通常是沉积盆地，这里是东南部怀俄明州的几个盆地。44.4° N、110.5° W 附近的低速区位于黄石破火山口下方，40 km 以下向西南延伸到蛇河平原之下。已发表的模型也有这些特征（[对比](../validation/published.zh.md)）。

## 剖面

![两条 Vs 垂直剖面和上方的地形](../figures/tutorial/sections.svg)

*沿平面图上两条线的 Vs，上方是地形和邻近的台站。*

## 路径

![几个周期的测量路径](../figures/tutorial/paths.svg)

*几个周期的台间路径。*

![两条剖面的数据覆盖](../figures/tutorial/coverage.svg)

*数据对两条剖面的覆盖：实测走时对各处 Vs 的依赖程度。*

许多路径交叉的地方，模型有数据依据；其余地方的值来自平滑。

其他数据怎样选权重，见[平滑权重](../gallery/smoothing_weight.zh.md)。原理见[手册](../manual/6_inversion.zh.md)。下一步：[检验模型](checks.zh.md)。
