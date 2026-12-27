# 平均核和误差

中文 | [English](averaging_kernels.md)

模型的每个值都是一定宽度和深度范围内的平均。`swant resolution` 计算模型节点的平均核；加 `--errors`，还给出 Vs 的标准差。

![三个深度的平均核](../figures/gallery/averaging_kernels.svg)

*一个位置的平均核，每行一个深度：左为平面，右为剖面。十字处的值是有颜色的这部分体积的平均；蓝线表示 `resolution.csv` 中的水平分辨率和厚度，厚度也计入离中心较远的微弱部分。*

## 命令

```bash
swant resolution -c my.yaml                 # 在 swant inv 之后
swant resolution -c my.yaml --errors        # 还给出 Vs 的标准差
```

`5_resolution/data/resolution.csv` 给出每个节点的水平分辨率、平均核的中心和厚度；加 `--errors` 时还有标准差。分辨长度和标准差的平面图、剖面见[教程](../tutorial/checks.zh.md#分辨长度和误差)。

示例把模型与按平均核平均后的真实模型比较（8 核 20 秒）：

```bash
bash examples/methods/resolution/run.sh ../swant_quick 8
```

## 说明

- 与钻孔比较之前，先把测井曲线在平均核的深度范围内平均。平均的是 1/(ρVs²)，不是 Vs：波长远大于层厚时，一组薄层相当于一层更软的介质（Backus 1962）。
- 本例 0.4 km 处的值是约 0.5 km 厚度内的平均，1 km 处的值是 2.2 km 厚度内的平均。
- 误差包括走时的离散，以及对 Vp、节点之间和模型底部以下 Vs 的假定带来的误差。全部台对共有的误差不包括在内，例如参考曲线错误、噪声不均匀。
- 节点到平均核中心的水平距离（`centre_offset_km`）与分辨长度相当时，这个值其实来自节点旁边。台阵边缘和测线两端会出现这种情况。
- 按射线计算时，平均核里没有波的宽度，窄于约一个波长的细节不能分辨。
- 内存随走时个数的平方增加：21 800 个走时需要 3.8 GB。不能用于 `swant joint`，也不能用于 `inv.damping: 0`。

[手册](../manual/7_resolution.zh.md) · [选项](../commands.zh.md#swant-resolution)
