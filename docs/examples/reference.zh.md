# 参考曲线

中文 | [English](reference.md)

`swant disp` 靠参考曲线来数相位的圈数。这个示例把快速示例测三遍：用 F-J 谱上取的曲线（默认做法）；用一条在 1.2 Hz 附近最多偏快 20 % 的曲线；用一维模型作参考。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的互相关 | 40 秒 | 0.5 GB | 0.3 GB |

## 怎么跑

做完快速示例后运行：

```bash
bash examples/methods/reference/run.sh /path/to/quick /path/to/reference 8
```

错的曲线由 `make_wrong.py` 造出，相当于在谱上选错了能量脊。一维模型是第一次反演的 `4_inv/data/start_model.csv`，做法见[给定或更新参考曲线](../howto/reference.zh.md)。

## 结果

![三条参考曲线与群速度的核对，以及用它们测量的误差](../../examples/methods/reference/figures/reference.png)

*(a–c) 参考曲线（红）、由实测群速度推出的相速度（黑）和允许的差别（灰）。(d–f) 用它测出的每个相速度的误差。*

(a–c) 是 SWANT 自己会画的图：`3_disp/figures/reference_check.png`。红线应当留在灰带里。错的曲线在 1.2 Hz 附近越出灰带，`swant disp` 会给出警告。

- 用错的曲线时，4275 个相速度只剩 2683 个，因为整周数有疑问的值被剔除了。许多台对因 `cycle_ambiguous` 被剔除时，先检查参考曲线。
- 一维模型与 F-J 曲线效果相当：4299 个值，误差中位数 0.53 %。

## 相关页面

- [给定或更新参考曲线](../howto/reference.zh.md)
- [方法第 4 节](../methods/4_reference.zh.md)
- [基础知识第 3 章](../basics/3_phase_and_group.zh.md)
