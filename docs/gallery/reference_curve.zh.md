# 参考曲线

中文 | [English](reference_curve.md)

`swant disp` 从台阵的 F-J 谱上拾取参考曲线（[测频散](../tutorial/dispersion.zh.md#参考曲线)）。这一页说明曲线没有沿基阶走时怎么办。

![F-J 谱和参考曲线](../figures/gallery/reference_curve.svg)

*36 个台站的 F-J 谱和参考曲线（黑线）。曲线应沿最下面那条连续的脊，即基阶；1.5 Hz 以上的零散斑块是台距较大造成的。蓝线：台阵能测的最大波长。*

## 命令

| 情况 | 办法 |
|---|---|
| 曲线在频带一端离开了脊，或在没有脊的地方上升 | 频带到此为止：`disp.fj_band_hz` |
| 曲线落在错误的脊上 | 在正确的脊上给几个点：`disp.fj_points` |
| 没有可用的脊 | 给一个一维 Vs 模型或一条曲线：`disp.reference` |

```yaml
disp:
  fj_band_hz: [0.4, 2.0]                     # Hz
  fj_points: [[0.5, 2.4], [1.0, 1.6]]        # [Hz, km/s]，靠近那条脊
```

```yaml
disp:
  reference: model                           # 一维 Vs 模型；file：相速度曲线
  reference_file: reference_model.csv
```

```bash
swant disp -c my.yaml
```

第一次反演的模型可以作第二次测量的参考：把 `4_inv/data/start_model.csv` 复制到输出目录之外。这个模型只在它拟合过的频率上有效，这些频率列在 `4_inv/data/start_fit.csv`。测量频带（`disp.fmin_hz`、`disp.fmax_hz`）不要超出它们：超出的部分只是外推，整周数会跟着它出错。文件格式见[文件](../files.zh.md#swant-disp-的参考文件)。

示例用三条参考曲线测量同一份数据（8 核 40 秒）：

```bash
bash examples/methods/reference/run.sh ../swant_quick ../swant_reference 8
```

| 参考曲线 | 接受的相速度个数 | 误差中位数 |
|---|---|---|
| 来自 F-J 谱 | 4275 | 0.59 % |
| 来自第一次反演的一维模型 | 4299 | 0.53 % |
| 在 1.2 Hz 附近最多偏快 20 % | 2683 | 0.71 % |

## 台阵分区

台阵一部分在基岩上、一部分在沉积层上时，用三维模型作参考：

1. 把台阵分成互相重叠的几块，每块内地质条件相近，宽度不小于最大波长。每块用自己的台站表和配置做到 `swant inv`。
2. 把各块的一维模型（`4_inv/data/start_model.csv`）插值到相同的深度，再在各块中心之间插值到规则网格上。
3. 写成有 `lon,lat,depth_km,vs_kms` 四列的表，填在 `reference_file`。

测线的参考曲线本来就沿线变化，不需要分区。

## 说明

- 参考曲线只用来确定两台之间有多少整周，允许有 10 % 的误差（`disp.reference_error`）。
- 接受的速度总在参考曲线附近，参考曲线错了也一样。能检验它的只有 F-J 谱上的脊和群速度（`reference_check.csv`）。
- `log.txt` 里 `cycle_ambiguous` 的剔除个数很多，说明参考曲线有问题。
- 参考曲线只更新一次。反复更新会使测量向模型靠拢。

[手册](../manual/4_array_spectrum.zh.md) · [参数](../parameters.zh.md#disp第-3-步)
