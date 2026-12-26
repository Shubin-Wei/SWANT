# 用棋盘检验分辨率

中文 | [English](checkerboard.md)

`swant checker` 在起始模型上叠加快慢相间的格子，按你的路径计算走时，加上与你的数据相当的噪声，再反演回来。图案能恢复的地方，就能分辨这种大小的构造。

**用在哪一步：** 最终的 `swant inv` 或 `swant joint` 之后；两种波都适用。

![输入的图案和八个深度上恢复的棋盘](../figures/tutorial/checker.png)

## 什么时候用

最终的 `swant inv` 之后。想解释多大的构造，就做多大的格子，结果只对这个尺寸有效。

## 怎么跑

格宽至少为水平网格间距的两倍，间距见 `4_inv/log.txt` 的 `grid:` 一行。先做两个尺寸：

```bash
swant checker -c my.yaml --size 1.5
swant checker -c my.yaml --size 3
```

| 选项 | 用途 |
|---|---|
| `--flip-depth 0.5` | 图案在这一深度反号，检验垂向分辨率 |
| `--waves` | 按波而不是按射线计算；格子小于约两个波长时使用 |
| `--joint` | 检验[联合反演](../tutorial/joint.zh.md)，用瑞雷波的配置 |

## 看结果

每次运行写出一个 `5_checker_…` 文件夹：

- `figures/checker.png` 是各深度输入和恢复的图案。
- `data/recovery.csv` 给出相关系数和斜率。相关系数反映位置和正负号，斜率反映幅度，小于 1 表示异常偏弱。
- 测线把图案移到四个位置各做一次，表中给出平均值和范围。
- 加 `--joint` 时，`recovery.png` 还给出 Vsv 的异常有多少被当成了 Vsh/Vsv，以及反过来有多少。

[平滑权重](smoothing_weight.zh.md#与真实模型对比)一页的图 (c) 里，3 km 的棋盘在 1 km 以浅，按射线和按波计算的结果相近（恢复振幅的 0.69 和 0.75）。到 1.5 km，波长已大于格子，按射线仍恢复 0.62，按波只恢复 0.37：按射线计算的结果偏好。

## 注意

- 棋盘反映的是路径和平滑能做到什么。它假定测量是对的，频散曲线要另外检查。
- 用射线计算时，约一个波长或更小的格子，看上去比实际同样大小的异常体恢复得好。这时应加 `--waves`。
- 图案不随深度变化时，深部可能只靠垂向平滑就能恢复。解释最深几个节点之前，用 `--flip-depth` 再做一次。

## 相关页面

- 基础知识：[分辨率](../basics/6_resolution.zh.md)
- [平滑权重](smoothing_weight.zh.md)
- 方法：[方法第 7 节](../methods/7_resolution.zh.md)
- 选项：[参数](../parameters.zh.md#swant-checker)
