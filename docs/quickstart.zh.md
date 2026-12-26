# 快速开始

中文 | [English](quickstart.md)

这个例子用 36 个台站一天的合成噪声，把整个程序走一遍，8 个核约两分钟。它用来确认安装无误、看看图是什么样子；各种方法的说明在[教程](tutorial.zh.md)里。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的垂直分量记录，10 Hz，36 个台站，范围 11 × 11 km | 2 分钟 | 0.6 GB | 0.3 GB |

## 运行

[安装](installation.zh.md)好以后，在仓库目录里运行：

```bash
conda activate swant
bash examples/quick/run.sh ../swant_quick 8
```

`../swant_quick` 是存放数据和结果的新目录，8 是核数。这个目录请保留，有几篇教程要接着用。脚本先生成记录，用 `swant init` 写出配置文件，再依次运行 `swant clean`、`swant cc`、`swant disp` 和 `swant inv`。[瑞雷波教程](tutorial/rayleigh.zh.md)把同样的命令逐条讲一遍。

## 看结果

每一步的图都写在 `../swant_quick/output/<步骤>/figures/` 里。

**互相关。** 在 `2_cc/figures/ccf_sections.png` 上，台间距越大，两支到时离零时延越远，这就是面波。

![四个频带的互相关随台间距的排列](figures/tutorial/ccf_sections.png)

**频散。** 在 `3_disp/figures/fj_reference.png` 上，黑色曲线沿着基阶的亮脊走，给出各个频率上波的速度。

![F-J 谱和参考曲线](figures/tutorial/fj_reference.png)

**模型。** `4_inv/figures/slices.png` 是各个深度的 Vs：西南的盆地、从南伸向东北的断裂带，以及 0.6 km 以下北部的高速岩体。

![八个深度的 Vs](figures/tutorial/slices.png)

## 与真实模型比较

脚本最后一条命令打印每个深度上恢复的与真实的 Vs 扰动的相关系数 r，以及斜率，也就是振幅恢复的比例。1 km 以内 r 为 0.71–0.83，斜率为 0.49–0.74；你算出的数字应当与此一致到小数点后第二位。`quick_maps.png` 把两个模型画在一起。

![快速开始：互相关和相速度](../examples/quick/figures/quick.png)

*(a) 互相关随台间距的排列。(b) 所有台对的相速度和参考曲线。*

![三个深度上真实与恢复的 Vs](../examples/quick/figures/quick_maps.png)

*(a–c) 真实的 Vs 扰动。(d–f) 恢复的 Vs 扰动，虚线是真实的轮廓。*

## 真实模型

本站多数例子用同一个地下模型（`examples/scripts/model3d.py`）：Vs 随深度分层增大，地表 0.95 km/s，2 km 处 3.15 km/s，再加上三个构造。

| 构造 | 与分层背景的 Vs 之差 | 深度 |
|---|---|---|
| 盆地 | −30 % | 地表至 0.6 km |
| 倾斜断裂带 | −20 % | 地表至 1.8 km |
| 隐伏岩体 | +15 % | 0.6–1.6 km |

图中红色为低速，蓝色为高速，数值是与同一深度构造以外的速度相差的百分比；三角形是台站。

记录是沿直线路径、按相速度和群速度分布图合成的，只有基阶模式，不含波的弯曲和散射，所以实际数据比这个例子难。

## 接下来

- 按想得到的结果选一篇[教程](tutorial.zh.md)。
- 处理自己的记录，从[准备输入](tutorial/0_prepare.zh.md)开始。
- 手里是别的程序或数据集给出的互相关，见[读入现成的互相关](tutorial/existing_correlations.zh.md)。
