# 看模型的每个值是哪个范围的平均

中文 | [English](averaging_kernels.md)

## 做什么

成像得到的每个值都是一定宽度和深度范围内的平均。`swant resolution` 对最终模型的节点算出这个范围，即平均核。加 `--errors` 还给出 Vs 的标准差。

## 什么时候用，什么时候不用

- 最终的 `swant inv` 之后，在说明一个构造多宽、多深、多强之前，以及与钻孔比较之前。
- 它与[棋盘检验](checkerboard.zh.md)互相补充：棋盘给出一种图案的恢复情况，平均核给出每个节点平均了哪个范围。
- `swant joint` 没有这一项；`inv.damping: 0` 时不能计算。

## 怎么跑

```bash
swant resolution -c my.yaml
```

```bash
swant resolution -c my.yaml --errors
```

## 看哪张图，怎样判断

`output/5_resolution` 中的 `data/resolution.csv` 给出台阵下方节点的水平分辨率（km）、节点到平均核中心的水平距离（km）、所平均深度范围的中心和厚度（km）以及平均核的总和，日志按深度汇总。`figures/resolution.png` 的 (a–f) 是离台阵中心最近的节点（十字；平面图中的圆点为核的中心）在三个深度上的平均核，上排为对深度求和的平面图，下排为沿台阵方向的剖面：核偏在十字旁边或上方，说明该处的值来自旁边或上方。(g) 逐行看：该深度的模型值有多少来自各个真实深度层（数值在 `data/depth_kernels.csv`，黑框为该深度自身，负值表示该层以相反的符号混入）。(h) 为水平分辨率和核中心到节点的距离：距离与分辨率相比不小时，该值反映的是节点旁边的构造。比水平分辨率窄、或比该深度范围薄的构造会被抹开；中心比节点浅时，该处的值主要重复较浅的构造。耗时几分钟，随走时个数和节点数增加。`swant resolution -c my.yaml --errors` 另外给出 Vs 的标准差（[方法第 7 节](../methods/7_resolution.zh.md#vs-的误差swant-resolution---errors)）。

### 与钻孔或分层模型比较

长波把薄层看成一个均匀介质，其剪切刚度是各层刚度的倒数平均（Backus 1962），低于 Vs 的直接平均。因此 Vs 呈台阶变化时，正确的反演结果与直接平均相比也会显得偏低。对比时，应在平均核的深度范围内（中心和厚度见 `resolution.csv`）对测井的**慢度** 1/Vs 求平均，再取倒数。在面阵示例的 40 根柱子上，用精确的相速度反演，Vs 差别的中位数由 0.92 % 降到 0.43 %，平均由 −0.6 % 降到 −0.2 %；无噪声的面阵由 1.2 % 降到 0.7 %（平均由 −1.5 % 到 −1.1 %）。构造较平缓的合成台阵上没有差别。剩下的来自节点间的直线、固定的半空间和线性化，已计入上面的 `steps`、`half_space` 和 `linear`。

## 局限

- 平均核包含路径、数据权重、平滑和阻尼的作用，不包含测量的错误，例如整周数取错、高阶混入和噪声的方向性。
- 默认的 `inv.travel_times: rays` 下，平均核不包含波在射线两侧约一个波长内的平均。小于半个波长的细节要谨慎看待。
- 两个示例中，92–94 % 的节点上平均后的真值落在 `--errors` 的两倍标准差以内（应为 95 %）；边界分明的块体模型只有 85 %。最深的节点大多估计得过大；各台对共有的误差不在其内（[表格和各组成部分](../methods/7_resolution.zh.md#vs-的误差swant-resolution---errors)）。
- 内存随走时个数的平方增加（[swant resolution](../parameters.zh.md#swant-resolution)）。

## 相关页面

- 分辨率由什么决定：[基础第 6 页](../basics/6_resolution.zh.md)
- 示例：[平均核](../examples/resolution.zh.md)
- 原理：[方法第 7 节](../methods/7_resolution.zh.md#平均核swant-resolution)
- 文件：[输出文件](../files.zh.md#输出文件)
