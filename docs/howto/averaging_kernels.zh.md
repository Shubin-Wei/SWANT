# 看模型的每个值平均了哪个范围

中文 | [English](averaging_kernels.md)

成像得到的每个值，都是一定宽度和深度范围内的平均。`swant resolution` 对模型的节点算出这个范围，即平均核。加 `--errors` 还给出 Vs 的标准差。

**用在哪一步：** 最终的 `swant inv` 之后；两种波都适用。

![三个深度的平均核及汇总](../figures/tutorial/resolution.png)

## 什么时候用

- 说明一个构造多宽、多深、多强之前。
- 与钻孔比较之前。

[棋盘检验](checkerboard.zh.md)给出一种图案的恢复情况，平均核给出每个节点平均了哪个范围。

## 怎么跑

在最终的 `swant inv` 之后：

```bash
swant resolution -c my.yaml
swant resolution -c my.yaml --errors      # 另外给出 Vs 的标准差
```

## 看结果

`5_resolution/figures/resolution.png` 中：

- **上面两行：** 离台阵中心最近的节点（十字）在至多三个深度上的平均核，分别画成平面图和剖面。核偏在十字旁边或上方，说明这个值来自旁边或上方。
- **左下：** 每一行是模型的一个深度，表示它的值有多少来自各个真实深度。黑框为该深度自身；±5 % 以内的不标数字。
- **右下：** 各深度的水平分辨率，以及节点到核中心的距离。

比水平分辨率窄、或比所平均的深度范围薄的构造会被抹开。各节点的数值在 `data/resolution.csv` 里。

### Vs 的误差

加 `--errors` 会多画一张图 `5_resolution/figures/errors.png`：上面是 Vs，下面是同一位置 Vs 的标准差（%）。面阵画至多四个深度的平面图，测线画沿线剖面。

![四个深度的 Vs 及其误差](../figures/tutorial/errors.png)

*快速示例。上：Vs。下：误差，各深度用同一色标。*

- 异常明显大于所在位置的误差（例如两倍）时才显著。
- 黑点是算了误差的节点，所有深度合计至多 `--nodes` 个（默认 500）。点之间是插值；点以外留白，表示那里的误差未知。增大 `--nodes`，图更细。
- 误差是相对于“按平均核平均后的真实 Vs”而言的。误差小不表示小构造能分辨，要与 `resolution.png` 一起看。
- 不包含各台对共有的误差：噪声偏于一侧、参考曲线取错、衰减。近地表速度突变处，误差可能估小。

误差的各个组成部分也在 `resolution.csv` 里（[方法第 7 节](../methods/7_resolution.zh.md#vs-的误差swant-resolution---errors)）。

### 与钻孔比较

先把测井在平均核的深度范围内取平均（中心和厚度见 `resolution.csv`），而且平均的是慢度 1/Vs，不是 Vs：长波把薄互层看成一个偏软的均匀介质（Backus 1962）。

## 与真实模型对比

用[快速开始](../quickstart.zh.md)的结果（8 核 20 秒）：

```bash
bash examples/methods/resolution/run.sh ../swant_quick 8
```

![平均核，以及用平均核平均后的真实模型](../../examples/methods/resolution/figures/resolution.png)

*(a, b) 十字处 0.4 km 深节点的平均核：平面图（沿深度求和）和剖面。(d, e) 同一位置 1 km 深的节点。虚线是构造的轮廓。(c) 十字处的 Vs。(f) 平均核的厚度和宽度，取全部节点的中位数。*

| 十字处的 Vs（km/s） | 真值 | 按平均核平均的真值 | SWANT |
|---|---|---|---|
| 0.4 km | 1.85 | 1.81 | 1.79 |
| 1.0 km | 2.80 | 2.46 | 2.39 |
| 2.0 km | 3.15 | 3.13 | 3.29 |

*SWANT 4.0.0。*

0.4 km 的值平均了约 0.5 km 厚的范围，1 km 的值平均了 2.2 km，所以从模型看不出 1 km 深处的构造从哪里开始、到哪里结束。0.4 km 和 1 km 处，模型与平均后的真值相差 3 % 以内；直接与真值比，会以为 1 km 处偏慢了 0.4 km/s。2 km 处接近模型底部，偏快 5 %。

## 注意

- 平均核包含路径、数据权重、平滑和阻尼的作用，并假定测量是对的。
- 默认的 `inv.travel_times: rays` 下，它不包含波本身的宽度，小于半个波长的细节不要解释。
- 内存随走时个数的平方增加。
- 不能用于 `swant joint`，也不能用于 `inv.damping: 0`。

## 相关页面

- 基础知识：[分辨率](../basics/6_resolution.zh.md)
- [棋盘检验](checkerboard.zh.md)
- 方法：[方法第 7 节](../methods/7_resolution.zh.md#平均核swant-resolution)
