# 操作指南

中文 | [English](howto.md)

[教程](tutorial.zh.md)主要步骤以外的内容，每页一件事：什么时候用，怎么跑，怎样看结果。

## 输入数据

| 页面 | 什么时候需要 |
|---|---|
| [从公开数据中心下载记录](howto/download.zh.md) | 没有自己的记录，或想加入固定台网 |
| [读入现成的互相关](howto/existing_correlations.zh.md) | 数据集只给互相关，不给记录 |

## 测量

| 页面 | 什么时候需要 |
|---|---|
| [测量 Love 波](howto/love_waves.zh.md) | 台站有水平分量 |
| [检查水平通道的方位](howto/azimuths.zh.md) | 每次用水平分量之前 |
| [改正噪声来向不均匀](howto/noise_direction.zh.md) | 面状台阵，噪声主要来自一侧 |
| [找出台阵附近的噪声源](howto/noise_sources.zh.md) | 一部分台对在面波之前有到时 |
| [给定或更新参考曲线](howto/reference.zh.md) | F-J 谱只在部分频段清晰，或者完全看不清 |
| [改正第一高阶模式的影响](howto/higher_mode.zh.md) | 第二条脊与基阶一样强 |
| [在陡峭地形上使用](howto/topography.zh.md) | 坡度超过约 0.1 |

## 反演

| 页面 | 什么时候需要 |
|---|---|
| [画相速度和群速度分布图](howto/velocity_maps.zh.md) | 想在求深度之前先把测量画成图看 |
| [选择平滑权重](howto/smoothing_weight.zh.md) | 解释异常强弱之前 |
| [瑞雷波与 Love 波联合反演](howto/joint_inversion.zh.md) | 想得到 Vsv、Vsh 和径向各向异性 |
| [反演与波长差不多大的异常体](howto/wave_travel_times.zh.md) | 关心直径在两个波长左右及以下的构造 |
| [考虑衰减的影响](howto/attenuation.zh.md) | 地下松散、频带宽，并且知道 Q |

## 分辨率

| 页面 | 什么时候需要 |
|---|---|
| [用棋盘检验分辨率](howto/checkerboard.zh.md) | 想知道多大的构造、在多深处能恢复 |
| [看模型的每个值平均了哪个范围](howto/averaging_kernels.zh.md) | 说明构造的宽度、深度或误差之前 |
| [检验起始模型的影响](howto/starting_models.zh.md) | 解释速度本身的大小之前，尤其是模型底部 |

```{toctree}
:hidden:

howto/download.zh
howto/existing_correlations.zh
howto/love_waves.zh
howto/azimuths.zh
howto/noise_direction.zh
howto/noise_sources.zh
howto/reference.zh
howto/higher_mode.zh
howto/topography.zh
howto/velocity_maps.zh
howto/smoothing_weight.zh
howto/joint_inversion.zh
howto/wave_travel_times.zh
howto/attenuation.zh
howto/checkerboard.zh
howto/averaging_kernels.zh
howto/starting_models.zh
```
