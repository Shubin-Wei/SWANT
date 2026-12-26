# 结果对比

中文 | [English](comparison.md)

这几页把 SWANT 的结果与已知的真值、已发表的结果比较。每项比较都写明数据、做法、数字和结论，对方法有利和不利的都写。

- [合成数据与真值](comparison/synthetic.zh.md)：教程里的每种方法，两个完整的台阵，以及单个步骤与精确解和其他程序的比较。
- [实测数据与已发表的结果](comparison/published.zh.md)：美国西部的相速度，藏南的径向各向异性。

| 方法 | 与什么比较 | 结果 |
|---|---|---|
| [瑞雷波：Vs](comparison/synthetic.zh.md#vs-和-vsh-模型) | 真实模型，36 个台 | 地表到 1.5 km，与真实构造的相关系数 0.65–0.83，恢复振幅的 49–74 % |
| [Love 波：Vsh](comparison/synthetic.zh.md#vs-和-vsh-模型) | 真实模型，36 个台 | 0.2 km 以浅相关系数 0.82–0.83，往下 0.50–0.63；恢复振幅的 33–84 % |
| [两种波：Vsh/Vsv](comparison/synthetic.zh.md#两种波) | 真实模型，36 个台 | 0.3 km 以浅恢复了 ±10 %；再往下，+10 % 逐渐消失，−10 % 延伸得过深 |
| [两种波：Vsh/Vsv](comparison/published.zh.md#藏南径向各向异性) | 已发表的模型，藏南 | 15 到 50 km 的 Vs 平均相差 2.4 % 以内；40–50 km 的 Vsh/Vsv 正负号相反 |
| [相速度分布图](comparison/published.zh.md#美国西部相速度) | 已发表的分布图，美国西部 | 10–25 s 中位差 0.3–0.4 %，8 s 为 1.0 % |
| [相速度与群速度分布图](comparison/synthetic.zh.md#速度分布图) | 真实分布图，36 个台 | 0.67 到 2 s，相速度的相关系数 0.72–0.89，群速度 0.54–0.75；0.5 s 两者都不能用 |
| [群速度反演](comparison/synthetic.zh.md#vs-和-vsh-模型) | 真实模型，36 个台 | 单用时每个深度都不如相速度；与相速度一起用时效果相当 |
| [波动走时](comparison/synthetic.zh.md#波动走时) | 真实模型，直径 1.5 和 3 km 的异常体 | 小异常体在 0.4 km 处恢复 −14.9 %，用射线为 −10.9 %，真值 −15 % |

怎样看这些数字：

- **相关系数**比较的是图案：高低值的位置与真值完全一致时为 1。
- **振幅恢复的比例**是恢复的异常对真实异常的斜率。小于 1 表示异常偏弱，平滑就会这样。
- 深度和百分比只对各项比较所用的台阵和噪声成立。自己的数据用[棋盘检验](howto/checkerboard.zh.md)估计。

```{toctree}
:hidden:

comparison/synthetic.zh
comparison/published.zh
```
