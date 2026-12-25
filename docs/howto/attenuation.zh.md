# 考虑衰减的影响

中文 | [English](attenuation.md)

## 做什么

岩土会吸收能量，频率高的波因此传播得稍快。在 `inv.qs` 中给出 S 波的品质因子，SWANT 就在反演之前从速度中去掉这一部分，不让它变成假的构造。

## 什么时候用，什么时候不用

- 频率范围宽、地下松散（Q 低），并且从别的工作知道 Q 值。
- 把 Vs 与测井或室内试验比较之前，它们用的频率高得多。
- 没有 Q 值时不要用：SWANT 不测量 Q。

## 怎么跑

```yaml
inv:
  qs: [[0, 20], [0.5, 50], [2, 100]]   # [depth_km, Q of S waves], or one number
  qs_reference_hz: 1                   # the frequency at which the resulting Vs holds
```

```bash
swant inv -c my.yaml
```

这些数字只是示例，请换成当地的值。

## 看哪张图，怎样判断

- `4_inv/log.txt` 列出每个周期所用的 1/Q 平均值。
- `4_inv/figures/start_model.png` 和 `residuals.png`，与一般反演相同。其中的周期是改正以后的，与测量的周期相差百分之几。
- 比较设与不设 `inv.qs` 的模型，差别就是衰减造成的部分。

## 局限

影响有多大：对体波，品质因子 Q 不随频率变化时（[Liu et al. 1976](https://doi.org/10.1111/j.1365-246X.1976.tb01261.x)；Aki & Richards 2002，第 5 章）

```math
\frac{v(f_2)}{v(f_1)} \approx 1 + \frac{1}{\pi Q}\ln\frac{f_2}{f_1}
```

面波则把这一关系用于每一层的 Vp 和 Vs。均匀半空间上相速度的变化与体波几乎相同；分层模型上约为体波的 c/U 倍，因为波感受的深度也随之改变。从 0.5 到 5 Hz：

| S 波的 Q | 体波 | 瑞雷波，软层覆盖基岩（Vs 0.4–2.8 km/s） |
|---|---|---|
| 20 | 3.7 % | 4.2–4.6 % |
| 50 | 1.5 % | 1.7–1.8 % |
| 80 | 0.9 % | 1.0–1.1 % |

（范围的两端：P 波的 Q 是 S 波的两倍，或与之相等。）不设 `inv.qs` 时，SWANT 按纯弹性地层计算频散，由高频约束的 Vs 会比由低频约束的略偏高；松散沉积层的 Q 低，这一影响不能忽略。Q 给错多少，就留下相应的一部分。

设了 `inv.qs`，得到的是 `inv.qs_reference_hz` 处的 Vs；不设时是所测频率上的 Vs。两者都低于钻孔测井和室内样品的速度，那里用的频率高得多。

改正后还剩多少见[方法第 6 节](../methods/6_inversion.zh.md#衰减)：Q = 20 的合成测线，反演所得 Vs 的偏差中位数由 3.1 % 降到 0.7 %。`inv.qs` 不用于 `swant disp` 的模型参考，也不用于 `swant maps`。

## 相关页面

- 原理：[方法第 6 节](../methods/6_inversion.zh.md#衰减)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
