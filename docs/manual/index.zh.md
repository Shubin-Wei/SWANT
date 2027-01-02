# 方法原理

中文 | [English](index.md)

SWANT 所用的原理和公式，并注明出处，程序的每一步一页。怎样运行各步、怎样看图，见[教程](../tutorials/regional.zh.md)。

| 页 | 步骤 | 回答的问题 |
|---|---|---|
| [1. 噪声与面波](1_noise_and_surface_waves.zh.md) | | 噪声里有什么？面波怎样反映深度？ |
| [2. 预处理](2_cleaning.zh.md) | `swant clean` | 怎样让各台站的记录可以相互比较？ |
| [3. 互相关与噪声源](3_correlation.zh.md) | `swant cc`、`swant sources` | 噪声怎样变成两个台站之间的波？ |
| [4. 台阵频散谱与参考曲线](4_array_spectrum.zh.md) | `swant disp` | 面波平均有多快？ |
| [5. 台对的相速度和群速度](5_dispersion.zh.md) | `swant disp` | 某两个台站之间的面波有多快？ |
| [6. 反演 Vs](6_inversion.zh.md) | `swant inv`、`swant maps`、`swant twostep`、`swant joint`、`swant azimuthal` | 什么样的地下结构能解释所有这些速度？ |
| [7. 分辨率与误差](7_resolution.zh.md) | `swant checker`、`swant resolution` | 图像的哪些部分可以解释？ |
| [8. 台阵设计](8_array_design.zh.md) | | 台阵要多大、多密，记录多久？ |

第 1、3、5 页可作为入门，第 8 页用于规划野外布设。结果以哪些假定为前提、怎样看出假定不成立，见[适用条件](../limits.zh.md)。

```{toctree}
:hidden:

1_noise_and_surface_waves.zh
2_cleaning.zh
3_correlation.zh
4_array_spectrum.zh
5_dispersion.zh
6_inversion.zh
7_resolution.zh
8_array_design.zh
../limits.zh
../references.zh
```

## 符号

| 符号 | 含义 | 单位 |
|---|---|---|
| f，T = 1/f，ω = 2πf | 频率，周期，角频率 | Hz，s，rad/s |
| c，U | 相速度，群速度 | km/s |
| λ = c/f，k = 2π/λ = ω/c | 波长，波数 | km，rad/km |
| r | 两个台站之间的距离（台间距） | km |
| τ | 互相关的时延 | s |
| Vs，Vp，ρ | 横波速度，纵波速度，密度 | km/s，km/s，g/cm³ |
| J₀，H₀ | 零阶贝塞尔函数和汉克尔函数 | |

形如 `cc.segment_s` 的名字是配置参数，说明见[参数](../parameters.zh.md)。标有“约定取值”的数是实践中的选择，不能由理论推出。文中引用的论文都列在[参考文献](../references.zh.md)中。
