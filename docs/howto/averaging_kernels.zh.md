# 看模型的每个值平均了哪个范围

中文 | [English](averaging_kernels.md)

成像得到的每个值，都是一定宽度和深度范围内的平均。`swant resolution` 对模型的节点算出这个范围，即平均核。加 `--errors` 还给出 Vs 的标准差。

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

- **(a–f)** 离台阵中心最近的节点（十字）在三个深度上的平均核，分别画成平面图和剖面。核偏在十字旁边或上方，说明这个值来自旁边或上方。
- **(g)** 每一行是模型的一个深度，表示它的值有多少来自各个真实深度。黑框为该深度自身。
- **(h)** 各深度的水平分辨率，以及节点到核中心的距离。

比水平分辨率窄、或比所平均的深度范围薄的构造会被抹开。各节点的数值在 `data/resolution.csv` 里。

### 与钻孔比较

先把测井在平均核的深度范围内取平均（中心和厚度见 `resolution.csv`），而且平均的是慢度 1/Vs，不是 Vs：长波把薄互层看成一个偏软的均匀介质（Backus 1962）。

## 注意

- 平均核包含路径、数据权重、平滑和阻尼的作用，并假定测量是对的。
- 默认的 `inv.travel_times: rays` 下，它不包含波本身的宽度，小于半个波长的细节不要解释。
- `--errors` 不包含各台对共有的误差，例如参考曲线取错。
- 内存随走时个数的平方增加。
- 不能用于 `swant joint`，也不能用于 `inv.damping: 0`。

## 相关页面

- 基础知识：[分辨率](../basics/6_resolution.zh.md)
- 示例：[平均核](../examples/resolution.zh.md)
- 方法：[方法第 7 节](../methods/7_resolution.zh.md#平均核swant-resolution)
