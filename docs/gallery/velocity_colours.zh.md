# 速度图的配色

中文 | [English](velocity_colours.md)

速度图内置四种配色，都是从红（慢）到蓝（快），默认是 `lu2025`。其他量的配色固定，看颜色就知道画的是什么。

![同一张 Vs 图的四种配色](../figures/gallery/velocity_colours.svg)

*[两分钟的例子](../installation.zh.md#两分钟的例子) 0.4 km 深度的 Vs，四种配色。*

## 命令

```yaml
plots:
  velocity_colours: rdylbu      # lu2025、rdylbu、birkey2025、soft_rainbow，或 .cpt 文件
```

```bash
swant figures -c my.yaml        # 只重新画图，不重算
```

| 名称 | 来源 |
|---|---|
| `lu2025` | 据 [Lü 等（2025）](https://doi.org/10.5194/se-16-807-2025) |
| `rdylbu` | ColorBrewer |
| `birkey2025` | 据 [Birkey 等（2025）](https://doi.org/10.1029/2024JB030667) |
| `soft_rainbow` | 颜色柔和的彩虹色 |

## 说明

- 可以用任何 GMT 色标：填 `.cpt` 文件的路径，它的范围会按图上的数值拉伸。
- `plots.contours` 在剖面上加等速度线：填 `true`，或者填间隔（km/s）。

[参数](../parameters.zh.md#coresplots)
