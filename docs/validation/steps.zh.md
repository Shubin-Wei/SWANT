# 单个步骤

中文 | [English](steps.md)

把每项计算与精确解、独立的程序或合成例子的真值比较。

## 计算

| 计算 | 比较对象 | 最大差别 |
|---|---|---|
| 层状介质的瑞雷波相速度和群速度 | DSurfTomo 的 `surfdisp96`，40 个随机模型 | 0 |
| 瑞雷波速度对深度的灵敏度 | DSurfTomo | 0.1 % |
| Vsh ≠ Vsv 时的 Love 波速度 | 有限元 | 0.008 % |
| 均匀速度图上按波动方程计算的走时 | 精确解 | 0.0014 个周期 |
| 衰减改正后的速度 | 没有衰减时的速度 | 0.2 %（衰减的影响为 9 %） |

这些比较随测试一起运行：

```bash
python -m pytest tests
```

## 测量

| 步骤 | 比较对象 | 结果 | 示例 |
|---|---|---|---|
| 100 个台站的互相关，1.5–4.5 Hz | 理论 | 相关系数 0.995 | `workflows/areal` |
| 100 个台站的互相关，0.4–1.2 Hz | 理论 | 相关系数 0.66 | `workflows/areal` |
| 36 个台站的相速度 | 真实速度 | 误差中位数 0.59 % | `methods/reference` |
| 读入的互相关，约定正确 | 真实速度 | 误差中位数 0.6 % | `methods/existing_correlations` |
| 读入的互相关，正负号填反（−dC/dt 填成 dC/dt） | 真实速度 | 误差中位数 13 % | `methods/existing_correlations` |
| 台阵内的噪声源 | 真实位置 | 相距 0.27 km（波长 3.5 km） | `methods/noise_sources` |
| 36 个台站的方位角 | 真实方位角 | 一半在 0.5° 以内，最大 2.6° | `methods/love` |

噪声来自一侧，2–3 个波长的路径（`methods/noise_direction`）：

| 各方位的误差中位数 | 最低 | 最高 |
|---|---|---|
| 不用 `disp.direction_correction` | −1.05 % | +0.57 % |
| 用 | −0.67 % | +0.16 % |

模型的值与按 [`swant resolution`](../gallery/averaging_kernels.zh.md) 的平均核平均后的真值比较（`methods/resolution`）：

| 深度（km） | 0.4 | 1.0 | 2.0 |
|---|---|---|---|
| 差 | 3 % 以内 | 3 % 以内 | +5 % |

例子都在 `examples/` 里，各有一个 `run.sh`：

```bash
bash examples/methods/reference/run.sh ../swant_quick ../swant_reference 8
```
