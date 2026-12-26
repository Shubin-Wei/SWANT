# 4. 反演 Vs

中文 | [English](4_inversion.md)

把 `inv.band_hz` 设为上一步里曲线平滑、台对较多的频率范围，然后运行：

```bash
swant inv -c my.yaml
```

所有台对、所有周期的走时一起反演，得到一个三维模型。起始模型、网格和深度都由数据推出。日志里 `end of the iterations` 那一行说明反演是否收敛；如果迭代次数用完了，就加大 `inv.iterations`。

## 核对起始模型

在 `figures/start_model.png` 上，起始模型的曲线（红）应当穿过实测的平均值（点）。图 (b) 显示最终模型相对它改动了多少。

![平均频散和起始模型](../figures/tutorial/start_model.png)

如果有当地的模型，可以用 `inv.start_model_file` 给出。

## 核对拟合

`figures/residuals.png` 比较反演前后的走时残差。最终的残差应当集中在零附近。

![走时残差](../figures/tutorial/residuals.png)

`data/residuals.csv` 列出每个周期的残差。如果某个周期明显比相邻的差，就回头检查它的测量。

## 看模型

`figures/slices.png` 是各个深度的 Vs。每张图有自己的色标，比较两个深度时要看数字。

![八个深度的 Vs](../figures/tutorial/slices.png)

`figures/section_A.png` 和 `section_B.png` 是沿平面图上虚线的垂直剖面。

![Vs 垂直剖面](../figures/tutorial/section.png)

`figures/paths.png` 显示几个周期的路径，有路径交叉的地方模型才可靠。数值在 `data/vs_model.csv` 里。

## 选择平滑程度

`inv.weight` 控制模型的平滑程度，默认值适合第一次运行。解释异常的强弱之前，先用 [`swant lcurve`](../howto/smoothing_weight.zh.md) 比较几个取值。

反演的原理见[方法 6](../methods/6_inversion.zh.md)。下一步：[检验分辨率](5_resolution.zh.md)。
