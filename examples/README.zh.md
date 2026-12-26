# 示例

中文 | [English](README.md)

每个文件夹是一个示例，都用一条命令 `run.sh` 运行；网站上各有一页，说明命令和结果。请先做 `quick`。

| 文件夹 | 讲什么 | 用时（8 核） |
|---|---|---|
| [`quick`](https://shubin-wei.github.io/SWANT/zh/installation.zh.html) | 四个主要步骤：从记录到三维 Vs 模型 | 2 分钟 |
| [`methods/resolution`](https://shubin-wei.github.io/SWANT/zh/gallery/averaging_kernels.zh.html) | 平均核：模型里的一个值代表什么 | 20 秒 |
| [`methods/smoothing`](https://shubin-wei.github.io/SWANT/zh/gallery/smoothing_weight.zh.html) | 平滑权重、起始模型和棋盘 | 9 分钟 |
| [`methods/noise_direction`](https://shubin-wei.github.io/SWANT/zh/gallery/noise_direction.zh.html) | 噪声主要来自一侧，以及怎样改正 | 1.5 分钟 |
| [`methods/noise_sources`](https://shubin-wei.github.io/SWANT/zh/gallery/noise_sources.zh.html) | 台阵内有噪声源 | 3 分钟 |
| [`methods/reference`](https://shubin-wei.github.io/SWANT/zh/gallery/reference_curve.zh.html) | 参考曲线：对的、错的、由模型算的 | 40 秒 |
| [`methods/existing_correlations`](https://shubin-wei.github.io/SWANT/zh/gallery/existing_correlations.zh.html) | 读入现成的互相关（SAC 文件） | 1 分钟 |
| [`methods/maps`](https://shubin-wei.github.io/SWANT/zh/gallery/velocity_maps.zh.html) | 相速度分布图 | 40 秒 |
| [`methods/group_velocity`](https://shubin-wei.github.io/SWANT/zh/gallery/group_velocity.zh.html) | 群速度参加反演 | 1.5 分钟 |
| [`methods/waves`](https://shubin-wei.github.io/SWANT/zh/gallery/wave_travel_times.zh.html) | 与波长差不多大的异常体：射线与波动走时 | 5.5 分钟 |
| [`methods/love`](https://shubin-wei.github.io/SWANT/zh/gallery/love.zh.html) | Love 波与 Vsh | 2 分钟 |
| [`methods/joint`](https://shubin-wei.github.io/SWANT/zh/gallery/radial_anisotropy.zh.html) | 两种波一起反演：Vsv 与 Vsh/Vsv | 9 分钟 |
| [`methods/python`](https://shubin-wei.github.io/SWANT/zh/gallery/python.zh.html) | 用结果画自己的图 | 4 秒 |
| [`workflows/regional`](https://shubin-wei.github.io/SWANT/zh/validation/published.zh.html) | 区域台网的公开记录，与已发表的速度比较 | 3.5 分钟，另加下载 |
| [`workflows/areal`](https://shubin-wei.github.io/SWANT/zh/gallery/dense_array.zh.html) | 完整的面状台阵：100 个台，48 小时记录 | 35 分钟（14 核） |
| [`workflows/line`](https://shubin-wei.github.io/SWANT/zh/gallery/line.zh.html) | 完整的测线：16 km 上 81 个台 | 30 分钟（14 核） |

```bash
bash examples/quick/run.sh /path/to/quick 8      # 存放数据和结果的新文件夹；核数
```

其余示例大多接着用 `quick` 的结果，需要什么写在各自 `run.sh` 的开头。除 `regional` 外都是合成数据，答案已知。`scripts/` 里是共用的部分。
