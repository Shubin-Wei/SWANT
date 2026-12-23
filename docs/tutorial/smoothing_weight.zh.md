# 选择平滑权重（选做）

中文 | [English](smoothing_weight.md)

平滑权重 `inv.weight` 决定异常有多强、边界有多清楚。L 曲线给出每个权重在拟合上的代价。

若需评价平滑权重，可运行：

```bash
swant lcurve -c my.yaml
```

默认扫描七个权重，分别反演，日志逐个报告 `weight`。检查 `output/5_lcurve/figures/lcurve.png`、`data/lcurve.csv`；增加权重使模型更平滑，但拟合会变差。红圈（若有）为折中的候选权重，曲线没有明显弯折时不标、也不推荐权重；灰点的残差和粗糙度均大于另一权重。无拐角时检查扫描范围（见[参数](../parameters.zh.md#swant-lcurve)）。设置 `inv.weight` 后重跑 `swant inv -c my.yaml`，再检验分辨率。
