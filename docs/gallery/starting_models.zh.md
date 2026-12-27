# 起始模型

中文 | [English](starting_models.md)

反演从起始模型出发，逐步改进，直到拟合走时。数据约束弱的地方，结果会停在起始模型附近。`swant starts` 用另外三个起始模型反演同一份数据。

![起始模型和最终模型](../figures/gallery/starting_models.svg)

*左：四个起始模型。右：各个最终模型的平均速度随深度的变化，颜色与左图对应。几条线靠拢的深度，由数据决定。*

## 命令

```bash
swant starts -c my.yaml                  # 在 swant inv 之后
swant starts -c my.yaml --change 20      # 快慢各 20 %，默认 10 %
```

用时约为三次反演。另外三个起始模型是：快 10 %、慢 10 %，以及从地表速度到半空间速度的一条直线。数值，包括反演前后四个模型之间的标准差，在 `5_starts/data/starts.csv`，拟合差在 `fits.csv`。

## 怀疑有低速层时

默认的一维起始模型在深度方向上加了平滑，避免平均频散曲线的误差引起上下摆动。这会把薄低速层压弱，而三维反演基本保留起始模型的反差，走时拟合差几乎不变。如果钻孔、地质或主动源资料提示有低速层，可以按下面三步检验：

1. 先跑一次 `swant inv -c my.yaml`，起始模型在 `4_inv/data/start_model.csv`（两列：`depth_km,vs_kms`）。把 `4_inv` 文件夹复制到别处，下一次运行会覆盖它。
2. 把 `start_model.csv` 复制一份（例如 `lowv_start.csv`），在怀疑的深度段降低 Vs，在 `my.yaml` 里设 `inv.start_model_file: lowv_start.csv`，再跑 `swant inv -c my.yaml`。
3. 比较两次运行的拟合差（`4_inv/data/residuals.csv`）。再跑 `swant starts -c my.yaml`：其中直线形的起始模型没有低速层。在 `5_starts/data/starts.csv` 里看由它得到的最终模型在该深度是否向其他几个靠拢，在 `fits.csv` 里看它拟合得是否一样好。如果拟合差相近而模型仍然分开，说明只凭频散数据判断不了有没有这个低速层。

## 说明

- 半空间的速度不参加反演，所以几条线在模型底部附近会分开。
- 某个最终模型的拟合明显比其他的差，说明它还没有收敛，只比较其余几个。
- 给出的是整个深度的值，不能说明平面上哪里更可靠。
- Fang 等（2015）、Xie 等（2021）用过这种检验，Foti 等（2018）推荐使用（[参考文献](../references.zh.md)）。

[手册](../manual/6_inversion.zh.md) · [选项](../commands.zh.md#swant-starts)
