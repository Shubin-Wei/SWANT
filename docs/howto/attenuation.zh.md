# 考虑衰减的影响

中文 | [English](attenuation.md)

岩土会吸收能量，频率高的波因此传播得稍快。在 `inv.qs` 中给出 S 波的品质因子 Q，SWANT 就在反演之前从速度中去掉这一部分，不让它变成假的构造。

**用在哪一步：** `swant inv`；两种波都适用。

## 什么时候用

- 频率范围宽、地下松散（Q 低），并且从别的工作知道 Q 值。SWANT 不测量 Q。
- 要把 Vs 与测井或室内试验比较，它们用的频率高得多。

从 0.5 到 5 Hz，软层覆盖基岩时瑞雷波相速度的变化为：

| S 波的 Q | 速度变化 |
|---|---|
| 20 | 4.2–4.6 % |
| 50 | 1.7–1.8 % |
| 80 | 1.0–1.1 % |

## 怎么跑

下面的数字请换成当地的值：

```yaml
inv:
  qs: [[0, 20], [0.5, 50], [2, 100]]   # [深度 km, S 波的 Q]，也可以只给一个数
  qs_reference_hz: 1                   # 得到的 Vs 对应的频率
```

```bash
swant inv -c my.yaml
```

## 看结果

- `4_inv/log.txt` 列出每个周期所用的 1/Q 平均值。
- `4_inv/figures/start_model.png` 和 `residuals.png` 的看法与一般反演相同。
- 设与不设 `inv.qs` 的模型之差，就是衰减造成的部分。

## 注意

- 得到的 Vs 对应 `qs_reference_hz`；不设 `inv.qs` 时，对应所测的频率。
- Q 给错多少，就有相应比例的影响留在模型里。
- `swant maps` 和 `swant disp` 的参考曲线不使用 `inv.qs`。

## 相关页面

- 方法：[方法第 6 节](../methods/6_inversion.zh.md#衰减)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
