# 改正噪声来向不均匀

中文 | [English](noise_direction.md)

## 做什么

噪声主要来自一侧时，有些路径测得偏快，有些偏慢。对面状台阵，SWANT 可以估计能量的来向，并从瑞雷波相速度中扣除由此产生的偏差。

## 什么时候用，什么时候不用

- 面状台阵、瑞雷波，并且 `2_cc/figures/noise_direction.png` 上能量几乎全部来自一两个扇区。环上强弱不均但变化平缓时，偏差本来就小。
- 台阵内部或近旁有强源时不要用，应该用 [swant sources](noise_sources.zh.md) 去找。
- 测线看不出噪声来向，不能用；Love 波不能用；也不能与 `disp.higher_mode_model` 一起用。

## 怎么跑

先保存一份第一次的 `3_disp`，再在配置里打开改正，重新测量：

```yaml
disp:
  direction_correction: true
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

这时 `swant disp` 的用时变为原来的二到五倍。

## 看哪张图，怎样判断

- `3_disp/figures/phase_curves.png`，与第一次的比较：曲线的中位数和离散范围移动了多少。
- `measurements.h5` 中的 `direction_bias` 是每个值扣除的偏差，`noise_energy` 是估计出的各方位能量。把它的峰与 `noise_direction.png` 上的方位对照。
- `rejections.png`：归入 `source_direction` 的值，所在路径上的直达波已不是到时里最主要的波。

## 局限

假定噪声各向同性；方向性噪声可使相速度存在系统偏差（Tsai 2009），两种分支设置均未包含对此偏差的校正。面状台阵可用 `disp.direction_correction` 从相速度中扣除该偏差（[第 5 节](../methods/5_dispersion.zh.md)），其前提是平面波，不能描述台阵内部或近旁的噪声源；高阶模式较强或横向变化剧烈时扣除不完全。测线无法给出噪声来向，没有此项改正。

- 一个频率至少要有 90 个被接受的台对。群速度不做改正。
- 80 % 的能量来自一个 45° 扇区时，合成数据上每 15° 路径方位内的中位偏差最大 6.0 %，改正后为 1.4 %；能量随方位平缓变化、强弱相差约 4.5 倍时，改正之前最多也只有 0.04 %（[方法第 5 节](../methods/5_dispersion.zh.md#噪声源不均匀的改正仅相速度)）。
- 噪声偏在一侧时，联合反演得到的 Vsh/Vsv 改正以后仍不可靠（[哪些不要解释](joint_inversion.zh.md#哪些不要解释)）。

## 相关页面

- 原理：[方法第 5 节](../methods/5_dispersion.zh.md#噪声源不均匀的改正仅相速度)
- `noise_direction.png` 怎样得到：[方法第 3 节](../methods/3_correlation.zh.md#噪声方向)
- 设置：[参数](../parameters.zh.md#disp第-3-步)中的 `disp.direction_correction`、`disp.branch`
- 在哪些数据上试过：[检验到什么程度](../tests.zh.md)
