# 改正噪声来向不均匀

中文 | [English](noise_direction.md)

噪声主要来自一侧时，有些路径测得偏快，有些偏慢。对面状台阵，SWANT 可以估计能量的来向，并从相速度中扣除由此产生的偏差。

**用在哪一步：** `swant disp`，先看 `swant cc` 画的噪声方向；用于瑞雷波和面状台阵。

## 什么时候用

- 面状台阵，瑞雷波。
- `2_cc/figures/noise_direction.png` 上能量几乎全部来自一两个扇区。

环上强弱不均但变化平缓时，偏差本来就小，不需要改正。台阵内部或近旁有强源时，改用 [`swant sources`](noise_sources.zh.md)。

## 怎么跑

先保存一份第一次的 `3_disp`，再打开改正，重新测量：

```yaml
disp:
  direction_correction: true
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

`swant disp` 的用时变为原来的二到五倍。

## 看结果

- `3_disp/figures/phase_curves.png`：与第一次比较曲线的中位数和离散范围。
- `measurements.h5`：`direction_bias` 是每个值扣除的偏差，`noise_energy` 是估计出的各方位能量，它的峰应与 `noise_direction.png` 一致。
- `rejections.png`：归入 `source_direction` 的值，所在路径上的直达波不是最主要的到时。

## 与真实速度对比

示例的地下只有水平层，这样路径朝哪个方向只影响它遇到的噪声。噪声来自远处，主要来自 240° 方向，峰宽 25°（一倍标准差），其余方向是峰值的五分之一（8 核 1.5 分钟）：

```bash
bash examples/methods/noise_direction/run.sh ../swant_direction 8
```

![噪声能量随方位的分布；改正前后相速度误差随路径方位的变化](../../examples/methods/noise_direction/figures/noise_direction.png)

*(a) 各方位来的能量，1 是平均值；蓝色是 `swant disp` 的估计。(b, c) 相速度误差随路径方位的变化，中位数和 16–84 %，分别是短路径和长路径。点线是噪声来的方位。*

| 路径 | 各方位误差的中位数，改正前 | 改正后 |
|---|---|---|
| 2–3 个波长 | −1.05 至 +0.57 % | −0.67 至 +0.16 % |
| 4.5–7 个波长 | 约 0.2 % | 约 0.2 % |

*SWANT 4.0.0。*

误差的正负随路径方位变化，在平面图上会像构造或各向异性。改正去掉了短路径上约一半的误差，长路径几乎不需要改正。

## 注意

- 改正的前提是噪声从远处以平面波的形式到来，不能描述台阵内部或近旁的源。
- 一个频率至少要有 90 个被接受的台对。
- 高阶模式较强或地下横向变化剧烈时，会留下一部分偏差。
- 群速度不做改正。
- 不能用于测线、Love 波和[单边互相关文件](../files.zh.md#现成的互相关)，也不能与 `disp.higher_mode_model` 同时使用。

## 相关页面

- [基础知识：噪声不均匀](../basics/4_uneven_noise.zh.md)
- 方法：[方法第 5 节](../methods/5_dispersion.zh.md#噪声源不均匀的改正仅相速度)
- 设置：[参数](../parameters.zh.md#disp第-3-步)
