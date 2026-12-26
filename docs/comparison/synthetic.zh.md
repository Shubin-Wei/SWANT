# 合成数据与真值

中文 | [English](synthetic.md)

数据由已知模型算出，再像实测数据一样处理。所有比较都可以用 `examples/` 里的脚本重做。

除非另有说明，数据都是 36 个台站在 11 × 11 km 范围内、以 10 Hz 采样的一天记录，地下是水平层加一个盆地、一条断裂带和一个隐伏岩体（[真实模型](../quickstart.zh.md#真实模型)），按 `swant init` 建议的设置处理。**相关系数**比较图案与真值是否一致，**振幅恢复的比例**比较异常的强弱，两者都是 1 时完全恢复。

## 速度分布图

`swant disp` 之后运行 `swant maps`，与由真实模型算出的图比较。

![真实的与恢复的相速度分布图，以及分辨率](../../examples/methods/maps/figures/maps.png)

*(a–c) 真实相速度。(d–f) 恢复的相速度。(g–i) 分辨率。*

![各周期分布图的恢复程度](figures/period_maps.png)

*相速度图和群速度图与真实图的相关系数 (a)，以及振幅恢复的比例 (b)。SWANT 4.1.0，`examples/methods/maps`。*

**结论。** 0.67 到 2 s 的相速度图可以解释，群速度图弱一些。0.5 s 处大部分测量值被剔除，路径又绕开了低速盆地，两种图上都看不出真实构造。做法见[相速度与群速度分布图](../tutorial/velocity_maps.zh.md)。

## Vs 和 Vsh

瑞雷波给出 Vs，Love 波给出 Vsh。这个模型里两者相同，所以两种结果与同一个真值比较。

![真实的 Vs 与瑞雷波得到的 Vs](../../examples/quick/figures/quick_maps.png)

*瑞雷波：(a–c) 真实的 Vs 扰动，(d–f) 恢复的 Vs 扰动，虚线是真实的轮廓。*

![真实的 Vsh 与 Love 波得到的 Vsh](../../examples/methods/love/figures/love_maps.png)

*Love 波：Vsh，画法相同。*

![四种台阵和波在各深度的恢复程度](figures/recovery.png)

*各深度的相关系数 (a) 和振幅恢复的比例 (b)：上面两种结果，以及下文[更大的台阵](#更大的台阵)。36 个台的用 SWANT 4.1.0，其余用 4.0.0；`examples/quick`、`examples/methods/love`、`examples/workflows`。*

**结论。** 构造的位置正确，边界变模糊，强度减小。Love 波在近地表更好，0.4 km 以下较差。做法见[瑞雷波](../tutorial/rayleigh.zh.md)和 [Love 波](../tutorial/love.zh.md)。

## 径向各向异性

**数据。** 同样 36 个台的互相关，由理论算出，加 2 % 的噪声。从地表到 1 km，一个区域的 Vsh 比 Vsv 高 10 %，另一个区域低 10 %。两种波各跑 `cc`、`disp`、`inv`，再跑 `swant joint`。

![真实的与恢复的 Vsh/Vsv](../../examples/methods/joint/figures/joint_maps.png)

*(a–c) 真实的 Vsh/Vsv。(d–f) 恢复的 Vsh/Vsv，虚线是真实的轮廓。*

![拟合残差，以及 Vsh/Vsv 随深度的变化](../../examples/methods/joint/figures/joint.png)

*(a) 走时的拟合残差。(b) Vsh/Vsv 随深度的变化，两个区域和其余部分的中位数。SWANT 4.0.0，`examples/methods/joint`。*

**结论。** 0.3 km 以浅，两个区域都能找到，强度接近真值。+10 % 在 0.5 km 以下消失，−10 % 延伸到真实底面以下。没有各向异性的地方，比值与 1 仍相差最多 0.03。做法见[联合反演](../tutorial/joint.zh.md)。

## 反演的选项

### 用群速度

用前两节的记录，`inv.data` 分别取 `phase`、`group` 和 `both`。

![用相速度、群速度、两者一起时各深度的恢复](../../examples/methods/group_velocity/figures/group_velocity.png)

*各深度的相关系数 (a) 和振幅恢复的比例 (b)。SWANT 4.0.0，`examples/methods/group_velocity`。*

**结论。** 单用群速度在每个深度都不如相速度，两者一起用与单用相速度相当。三个模型的平面图见[用群速度](../tutorial/group_velocity.zh.md#与真实模型对比)。

### 用波动走时

**数据。** 同样台站的互相关，走时由波动方程算出；地下有两个圆形异常体，从地表到 0.8 km，Vs 低 15 %。同样的测量值分别用射线走时和波动走时反演。

![真实模型、射线与波动走时的模型](../../examples/methods/waves/figures/waves_maps.png)

*0.4 km 深的 Vs 扰动：真值 (a)、用射线 (b)、用波动走时 (c)。*

![延迟，以及异常体内的速度变化](../../examples/methods/waves/figures/waves.png)

*(a) 异常体后面波的延迟与射线延迟之比。(b, c) 两个异常体内 Vs 的平均变化随深度的分布。SWANT 4.0.0，`examples/methods/waves`。*

**结论。** 异常体与波长差不多大时，波动走时在 0.4–0.6 km 恢复得更多；在异常体底面以下，它的低速也拖得更长。大的异常体两者一致。什么时候用见[波动走时](../tutorial/wave_travel_times.zh.md)。

## 更大的台阵

两个示例都分两部分。第一部分是水平层上 48 小时的记录，用来看互相关和速度；第二部分是由理论算出的穿过构造的互相关，含第一高阶模式，用来看速度和模型。

### 面状台阵

![面状台阵：实测与真实频散](../../examples/workflows/areal/figures/4_dispersion.png)

*100 个台。(a, b) 第一部分：每个台对的速度和真实的基阶曲线。(c, d) 第二部分：实测值对真值。*

![面状台阵：真实与恢复的模型](../../examples/workflows/areal/figures/5_inversion.png)

*第二部分：三个深度上真实与恢复的 Vs 扰动，以及恢复的棋盘。SWANT 4.0.0，`examples/workflows/areal`。*

**结论。** 相速度误差的中位数，第一部分 0.17 %，第二部分 0.12 %；群速度分别为 1.0 % 和 0.6 %。构造都能找到，地表的强度为真值的 0.8 倍，0.5–1.5 km 不到一半。互相关在 1.5–4.5 Hz 与理论一致（r 0.995），0.4–1.2 Hz 差一些（r 0.66），因为相对这样长的波长，噪声源不够远。更多的图见[面状台阵](../tutorial/areal.zh.md#与真实模型对比)。

### 测线

![测线：真实与恢复的剖面](../../examples/workflows/line/figures/5_inversion.png)

*一条线上 81 个台，第二部分：(a) 真实剖面，(b) 恢复的剖面，(c) 恢复的棋盘。SWANT 4.0.0，`examples/workflows/line`。*

**结论。** 相速度误差的中位数，第一部分 0.19 %，第二部分 0.21 %；群速度分别为 1.1 % 和 0.8 %。盆地和断裂带得到恢复，0.6–1.6 km 深的岩体没有恢复。更多的图见[测线](../tutorial/line.zh.md#与真实模型对比)。

## 检查、改正与检验

每一页都把方法与真值作了比较，点图可以看到。SWANT 4.0.0。

::::{grid} 2 2 3 3
:gutter: 3
:class-container: gallery

:::{grid-item-card} 参考曲线
:img-top: ../figures/gallery/reference.png
:img-alt: 参考曲线
:link: ../howto/reference.zh
:link-type: doc

误差中位数：F-J 曲线 0.59 %，一维模型 0.53 %；用错的曲线会少三分之一的值
:::

:::{grid-item-card} 台阵内的噪声源
:img-top: ../figures/gallery/noise_sources.png
:img-alt: 台阵内的噪声源
:link: ../howto/noise_sources.zh
:link-type: doc

与真实位置相差 0.27 km，波长 3.5 km
:::

:::{grid-item-card} 噪声来自一侧
:img-top: ../figures/gallery/noise_direction.png
:img-alt: 噪声来自一侧
:link: ../howto/noise_direction.zh
:link-type: doc

改正后，短路径上随方位变化的误差减半
:::

:::{grid-item-card} 从文件读入互相关
:img-top: ../figures/gallery/existing_correlations.png
:img-alt: 从文件读入互相关
:link: ../tutorial/existing_correlations.zh
:link-type: doc

约定正确时误差 0.6 %，错误时 13 %
:::

:::{grid-item-card} 平滑权重
:img-top: ../figures/gallery/smoothing.png
:img-alt: 平滑权重
:link: ../howto/smoothing_weight.zh
:link-type: doc

默认的 0.15 比 0.02 和 1 更接近真值
:::

:::{grid-item-card} 平均核
:img-top: ../figures/gallery/resolution.png
:img-alt: 平均核
:link: ../howto/averaging_kernels.zh
:link-type: doc

0.4 和 1 km 处，模型与平均后的真值相差 3 % 以内；2 km 处偏快 5 %
:::
::::

## 单个步骤与精确解和其他程序

下面每项只比较一种计算，由仓库的测试程序运行，或写在方法页里。

| 计算 | 与什么比较 | 差别 |
|---|---|---|
| 层状介质的瑞雷波相速度和群速度 | DSurfTomo 的 `surfdisp96`，40 个随机模型 | 逐位相同 |
| 瑞雷波速度对各深度的灵敏度 | DSurfTomo | 不超过 0.1 % |
| Vsh ≠ Vsv 时的 Love 波速度 | 独立的有限元计算 | 不超过 0.008 % |
| 均匀速度图上的波动走时 | 精确解 | 不超过 0.0014 个周期 |
| 衰减：用 `inv.qs` 改正后的速度 | 没有衰减时的速度 | 不超过 0.2 %，衰减的影响最大为 9 % |

方法：[反演](../methods/6_inversion.zh.md)、[联合反演](../methods/6b_joint_inversion.zh.md)。
