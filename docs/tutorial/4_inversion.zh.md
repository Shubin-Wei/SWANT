# 4. 反演走时

中文 | [English](4_inversion.md)

从相速度曲线可信的部分和台对数选择 `inv.band_hz`。默认反演相走时，由频散中位数拟合一维起始模型，并推导水平间距和深度节点。有独立场地资料时可指定有物理依据的 `inv.vp_vs_ratio` 或起始模型（[方法第 8 节](../methods/8_limits.zh.md)）。

```bash
swant inv -c my.yaml
```

日志给出每周期所需台对数（按总台对数取 5–50）和选中的周期（每种速度类型至少两个周期，共至少三个周期）。覆盖不足时返回频散检查。每轮迭代报告深度核与走时计算（`depth kernels and travel times`）、求解线性方程组（`solving the linear system (LSMR)`）及残差。阶段内可能一段时间无新输出。`end of the iterations` 一行写明是否收敛；若为 `NOT CONVERGED` 且次数已用满，加大 `inv.iterations` 再比较。

## 看结果

| 检查 `output/4_inv/` 中的文件 | 判断方法及处理 |
|---|---|
| `figures/start_model.png`、`data/start_fit.csv` | (a) 平均实测频散（圆点）与起始模型的频散曲线：拟合差时检查测量频带、材料属性和起始模型。(b) 起始模型与最终模型的中位数及 16–84 % 范围：反演相对起点改变了多少。各周期台对数见表。 |
| `figures/residuals.png`、`data/residuals.csv` | 比较同一批保留走时的起始及最终残差 RMS 和各周期数据量。持续拟合差的周期应返回频散检查。 |
| `figures/paths.png` | 检查路径覆盖范围。测线显示沿线的路径和深度灵敏度。 |
| `figures/slices.png`、`figures/section_A.png`、`figures/section_B.png` | 检查覆盖范围内的连贯结构（线状测线只有剖面 A；垂向放大倍数 V.E. 标在剖面图上）。对照 `data/vs_model.csv` 中的 DWS（走时偏导数绝对值之和，反映相对数据灵敏度）；反演节点 DWS 为零即无直接灵敏度，末深度为固定半空间。每张切片的色标按本层速度范围拉满：先看色标上的数值，1–2 % 的起伏同样会占满整个色标。 |

看日志的最短波长和约束深度（约该波长的三分之一至一半）。更浅的节点主要代表平均速度；深部构造结合分辨率检验解释。

解释异常的强弱之前，先[选择平滑权重](smoothing_weight.zh.md)。原理见[方法第 6 节](../methods/6_inversion.zh.md)。
