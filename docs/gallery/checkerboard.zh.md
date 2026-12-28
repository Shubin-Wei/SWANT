# 棋盘

中文 | [English](checkerboard.md)

`swant checker` 在模型里放入快慢相间的格子，沿数据的路径计算走时，加上噪声，再反演。图案能恢复的地方，路径足以分辨这种大小的构造；按射线计算时，不要解释窄于约一个波长的构造。

![输入图案和几个深度上恢复的棋盘](../figures/gallery/checkerboard.svg)

*第一张：输入的图案，格子宽 3 km。其余：几个深度上恢复的图案，百分数是恢复的幅度比例；36 个台站，范围 11 × 11 km。*

## 命令

```bash
swant checker -c my.yaml --size 1.5                    # 格子宽 1.5 km，在 swant inv 之后
swant checker -c my.yaml --size 3
swant checker -c my.yaml --size 3 --flip-depth 0.5     # 图案在 0.5 km 处反号
swant checker -c my.yaml --size 1.5 --waves            # 按波动方程计算走时
swant checker -c rayleigh.yaml --size 3 --joint        # 检验联合反演
```

格子宽度至少为水平网格间距的两倍，间距见 `4_inv/log.txt` 的 `grid:` 一行。每次运行写到自己的文件夹 `5_checker_…`；`data/recovery.csv` 给出各深度与输入图案的相关系数和恢复的幅度比例。

## 说明

- 结果只对一种格子大小有效，要按想解释的构造大小来检验。
- 深处的图案可能只是垂向平滑带下去的。`--flip-depth` 可以看出不同深度能否分开。测线的图案默认就随深度反号。
- 格子窄于约两个波长时用 `--waves`。本例 1.5 km 深处的 3 km 格子，按射线计算恢复 0.62 的幅度，按波动方程计算恢复 0.36。
- 这项检验假定测量是对的，不能代替对频散曲线的检查。

[教程](../tutorial/checks.zh.md) · [手册](../manual/7_resolution.zh.md) · [选项](../commands.zh.md#swant-checker)
