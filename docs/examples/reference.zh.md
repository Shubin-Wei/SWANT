# 参考曲线：对的、错的、由模型算的

中文 | [English](reference.md)

`swant disp` 靠参考曲线来数相位的圈数。这个示例把快速示例测三遍：用 F-J 谱上取的曲线（默认做法）；用一条在 1.2 Hz 附近最多偏快 20 % 的曲线；用一维模型作参考。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的互相关 | 40 秒 | 0.5 GB | 0.3 GB |

## 怎样运行

做完快速示例后运行：

```bash
bash examples/methods/reference/run.sh /path/to/quick /path/to/reference 8
```

错的曲线由 `make_wrong.py` 造出，相当于在谱上选错了能量脊。一维模型是第一次反演的 `4_inv/data/start_model.csv`，做法见[给定或更新参考曲线](../howto/reference.zh.md)。

## 应该看到什么

![三条参考曲线与群速度的核对，以及用它们测量的误差](../../examples/methods/reference/figures/reference.png)

*(a–c) 参考曲线（红）、由实测群速度推出的相速度（黑）和允许的差别（灰）。(d–f) 用它测出的每个相速度的误差。*

用错的曲线时，`swant disp` 会给出 WARNING，说参考曲线与实测群速度不符。(a–c) 这样的图 SWANT 自己会画，在 `3_disp/figures/reference_check.png`。

- 红线必须在灰带里。错的那条在 1.2 Hz 偏出 20.8 %，而允许的是 6.9 %。
- 错的曲线主要是丢数据，而不是让结果变差：4275 个相速度只剩 2683 个，因为圈数拿不准的值大多被质量控制剔除了。剩下的值误差中位数是 0.71 %，原来是 0.59 %；偏差超过 5 % 的占 0.6 %（e），原来是 0.1 %。
- 一维模型作参考与 F-J 曲线一样好：4299 个值，0.53 %。

## 哪些不能信

- 测量值变少时，不要不看原因就接受。如果许多台对因 `cycle ambiguous` 被剔除，先检查参考曲线。
- 没有黑线的频率，核对不起作用：那里没有可比的东西，在最低频处错了的参考曲线可能查不出来。

**相关页面**：[给定或更新参考曲线](../howto/reference.zh.md) · [方法第 4 节](../methods/4_reference.zh.md) · [基础第 3 页](../basics/3_phase_and_group.zh.md)
