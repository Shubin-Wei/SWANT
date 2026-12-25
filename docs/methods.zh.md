# 方法：原理、公式和出处

中文 | [English](methods.md)

这几页逐步说明每一步计算什么、为什么这样算、依据是什么，每步一页。每页开头先讲这一步做什么、怎样看结果好坏。配置里每个数的依据见[参数](parameters.zh.md)，怎样运行见[教程](tutorial.zh.md)。

凡是约定取值而不是理论推出的，文中都标为“约定”。

## 1. 为什么噪声互相关能得到面波

噪声互相关与格林函数的关系，以及它成立的条件：[第 1 页](methods/1_principle.zh.md)。

## 2. 数据清洗（`swant clean`）

台站对应、缺数、仪器响应、降采样：[第 2 页](methods/2_cleaning.zh.md)。

## 3. 互相关与叠加（`swant cc`）

分段、白化、子叠加、稳健叠加、谱线、噪声方向、从文件读入互相关：[第 3 页](methods/3_correlation.zh.md)。台阵内外的噪声源：[第 3b 页](methods/3b_noise_sources.zh.md)。

## 4. 参考曲线（`swant disp` 前半）

F-J 谱、基阶的拾取、测线的局部参考、用模型作参考：[第 4 页](methods/4_reference.zh.md)。

## 5. 两台法相速度和群速度（`swant disp` 后半）

滤波、群到时、相位、整周数、误差、质量控制、噪声不均匀的改正：[第 5 页](methods/5_dispersion.zh.md)。Love 波：[第 5b 页](methods/5b_love_waves.zh.md)。

## 6. 三维反演（`swant inv`）

周期、深度、起始模型、正演、反演及其正则化：[第 6 页](methods/6_inversion.zh.md)。瑞雷波与 Love 波联合反演、径向各向异性：[第 6b 页](methods/6b_joint_inversion.zh.md)。各周期的相速度、群速度分布图：[第 6c 页](methods/6c_period_maps.zh.md)。

## 7. 分辨率（`swant checker`、`swant resolution`）

棋盘检验和平均核：[第 7 页](methods/7_resolution.zh.md)。

## 结果能信到什么程度

- [局限](limits.zh.md)：这套方法做不到什么，影响有多大。
- [合成数据上的准确度](accuracy.zh.md)：两个示例上每一步的误差。
- [检验到什么程度](tests.zh.md)：每项功能用合成数据、实测数据检验过没有。

## 参考文献

文中引用的文献：[参考文献](references.zh.md)。

```{toctree}
:hidden:

methods/1_principle.zh
methods/2_cleaning.zh
methods/3_correlation.zh
methods/3b_noise_sources.zh
methods/4_reference.zh
methods/5_dispersion.zh
methods/5b_love_waves.zh
methods/6_inversion.zh
methods/6b_joint_inversion.zh
methods/6c_period_maps.zh
methods/7_resolution.zh
references.zh
```
