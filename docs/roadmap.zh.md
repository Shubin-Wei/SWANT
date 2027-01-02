# 开发计划

中文 | [English](roadmap.md)

本页列出 SWANT 可能增加的功能。欢迎在 [GitHub](https://github.com/Shubin-Wei/SWANT/issues) 上提出建议和问题。

## 计划中

**贝叶斯反演。** 给出每个位置 Vs 的概率分布和不确定度，而不只是一个模型（[Bodin 等，2012](https://doi.org/10.1029/2011JB008560)；[Zhang 等，2018](https://doi.org/10.1093/gji/ggy362)）。

**程函和亥姆霍兹成像。** 由走时场的梯度得到相速度图，适用于几百个台站的密集台阵（[Lin 等，2009](https://doi.org/10.1111/j.1365-246X.2009.04105.x)；[Lin 和 Ritzwoller，2011](https://doi.org/10.1111/j.1365-246X.2011.05070.x)）。

**水平与垂直振幅比。** 测量瑞雷波的椭圆率，约束区域台网下方几公里以浅的结构（[Lin 等，2014](https://doi.org/10.1093/gji/ggu160)；[Berg 等，2018](https://doi.org/10.1029/2018JB016269)）。

**速度随时间的变化。** 用逐日的互相关函数监测速度变化。SWANT 现在已经可以把它们导出为 SAC 文件，供其他程序使用，见[互相关](features/correlation.zh.md#导出-sac-文件)。

**高阶模式反演。** 密集台阵的基阶和第一高阶联合反演（[Wu 等，2020](https://doi.org/10.1029/2019JB018213)）。

**衰减成像。** 由振幅在密集台阵内的衰减得到 Q 的分布。

## 考虑中

- 与接收函数、体波走时或重力联合反演。
- 瑞雷波和 Love 波联合反演时使用群速度。
- Love 波的噪声来向改正。
- 导出互相关函数和模型，用于波形成像。

## 参与开发

报告问题和修改代码的方法见[参与开发](contributing.zh.md)。

```{toctree}
:hidden:

contributing.zh
architecture.zh
```
