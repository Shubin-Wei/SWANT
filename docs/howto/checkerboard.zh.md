# 用棋盘检验分辨率

中文 | [English](checkerboard.md)

## 做什么

`swant checker` 在起始模型上叠加快慢相间的格子，按你的路径计算走时，加上与你的数据相当的噪声，再反演回来，与放进去的图案比较。

## 什么时候用，什么时候不用

- 最终的 `swant inv` 之后。想解释多大的构造，就做多大的格子：棋盘的结果只对它自己的格宽有效。
- 不能用来检验测量。它的数据是算出来的，不含测量的系统误差，所以棋盘好看时模型仍可能是错的。

## 怎么跑

查看 `4_inv/log.txt` 中 `grid: ... every ... km` 的水平间距，选至少为其两倍的格宽。例如网格间距不大于 0.75 km 时，做两个尺寸：

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

检验垂向分辨率时，保持其中一个尺寸，在反演深度区间内设置反号深度，例如 `swant checker -c my.yaml --size 3 --flip-depth 0.5`。格子小于约两个波长时加 `--waves`：只用射线会使小格子看上去恢复得过好（[方法第 7 节](../methods/7_resolution.zh.md)）。测试在起始模型上叠加正负扰动（默认 ±10%），用反演的路径和设置及实际残差估计的噪声。日志显示尺寸、噪声及进度；测线日志逐一报告 `phase n/4`，首相位显示迭代细节。

瑞雷波与 Love 波的联合反演加 `--joint`，用瑞雷波的配置：

```bash
swant checker -c my.yaml --size 2 --joint
```

## 看哪张图，怎样判断

检查 `output` 下的 `5_checker_*` 文件夹（深度反号测试另加 `_flip<depth>km`）。对比 `figures/checker.png` 的输入与所画深度的恢复图，并检查 `data/recovery.csv` 各反演深度的统计量。相关系数越高，图案的位置、符号总体恢复越好；斜率表示整体振幅恢复（小于 1 为衰减，大于 1 为过冲）。测线统计为台站附近节点的四相位均值，图显示未平移图案，结合日志的统计范围判断。

加 `--joint` 时，`recovery.png` 还给出 Vsv 的异常有多少被当成了 Vsh/Vsv，以及反过来有多少。各个数字的定义见[方法第 7 节](../methods/7_resolution.zh.md#棋盘检验swant-checker)。

## 局限

棋盘检验使用与反演相同的正演和路径，量化覆盖和正则化对指定图案的恢复能力。实际模型还可能受整周数错误和高阶混合影响。

默认 `inv.travel_times: rays` 时，棋盘的数据和反演都用射线，约一个波长或更小的格子看上去比地下同样大小的异常体恢复得好，因为真实的波绕过小异常体，延迟比射线小（[反演与波长差不多大的异常体](wave_travel_times.zh.md#什么时候用什么时候不用)）。加 `--waves` 后，棋盘的相速度走时按波计算（[第 6 节](../methods/6_inversion.zh.md#波的走时invtravel_times-waves)），再照数据的反演方法反演；格子小于约两个波长时用它。快速示例上 3 km 的格子，1 km 以上两种做法相近（斜率 0.63–0.75）；2 km 处只有约 5 km 的长波能看到，相关系数用射线是 0.78，用波是 −0.21，说明那里分辨不出这样的格子。只适用于平坦地面（没有 `data.topography`），`--joint` 没有这个选项。

加 `--joint` 时：

正负号不随深度变化的棋盘，深部可能只靠垂向平滑就能恢复。加 `--flip-depth` 后（Hu, Yao & Huang 2020 在 15 km 处反号），深部节点必须靠自己的数据分辨；解释最深几个节点的 γ 之前，应比较两种结果。

可参考两套近地表合成台阵（格子 1 km，±10 %，默认权重；面阵反演到 0.2 km，测线到 0.5 km）：0.06 km 以上 γ 恢复 0.9–1.0，最深节点只恢复 0.3（面阵）和 0.13（测线），而 Vsv 在那里仍恢复 0.84 和 0.66；两个方向串过去的都不超过 0.11。深部反号时，Vsv 串到 γ 的最多 0.14，γ 串到 Vsv 的最多 0.28，都在地表：平滑后的 γ 跟不上反号，剩下的部分由瑞雷波几乎约束不到的地表 Vsv 承担（几乎不加 γ 的平滑和阻尼、也不加噪声时为 0.00）。因此深部的 γ 小，不能说明那里是各向同性的。

两个完整合成示例的恢复情况：[准确度](../accuracy.zh.md#反演swant-inv与棋盘swant-checker第二部分)。

## 相关页面

- 棋盘能说明什么、不能说明什么：[基础第 6 页](../basics/6_resolution.zh.md)
- 示例：[面阵](../examples/areal.zh.md)、[测线](../examples/line.zh.md)、[平滑权重与棋盘](../examples/smoothing.zh.md)
- 原理：[方法第 7 节](../methods/7_resolution.zh.md)
- 设置和选项：[checker](../parameters.zh.md#checkerswant-checker)、[swant checker](../parameters.zh.md#swant-checker)
