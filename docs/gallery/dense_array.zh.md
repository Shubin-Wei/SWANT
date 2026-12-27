# 小范围密集台阵

中文 | [English](dense_array.md)

一百个台站，间距 1.5 km，能给地下两公里以内成像。步骤与教程相同，只是频率更高（0.2–8 Hz），记录一两天就够。

![100 个台站下方六个深度的 Vs](../figures/gallery/dense_array.svg)

*100 个台站下方六个深度的 Vs。盆地、断裂带和 0.5 km 起出现的高速体，与[真实模型](../validation/synthetic.zh.md#真实模型)对应。3 km 已在它们下方，仍留有微弱的痕迹：深度方向的分辨不如水平方向。*

## 命令

```bash
swant init  -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
swant lcurve -c my.yaml                # 选定 inv.weight，再运行一次 swant inv
swant checker -c my.yaml --size 2.5
```

`--velocity` 是预计最慢和最快的面波速度，单位 km/s。地表松软时，第一个值要取得低。示例改了建议值中的一项：

```yaml
inv:
  weight: 1.0        # L 曲线弯得最急的地方
```

它计算 100 个台站两天的记录，14 核 35 分钟（3.5 GB）：

```bash
bash examples/workflows/areal/run.sh ../swant_areal 8
```

## 说明

- 能测到的最大波长约为最远台站距离的一半，它反映的深度为波长的三分之一到二分之一。
- 台阵一部分在基岩上、一部分在沉积层上时，一条参考曲线不能两边都合适，要[分区给出](reference_curve.zh.md#台阵分区)。
- 道路、厂矿这类噪声源离这种台阵很近，用 [`swant sources`](noise_sources.zh.md) 查找。

[与真实模型的对比](../validation/synthetic.zh.md#面状台阵) · [手册](../manual/index.zh.md)
