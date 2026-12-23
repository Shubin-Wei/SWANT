# 教程：从原始记录到三维模型

中文 | [English](tutorial.md)

主线从连续记录一直做到三维 Vs 模型，每一步都说明该看哪些图、不对劲时怎么办。选做专题从主线上分出去，需要时再看。想先在小的合成数据上看程序怎样工作，用[快速开始](quickstart.zh.md)。

按顺序运行每一步，检查结果后再继续。以下命令中，`raw` 是波形目录，`stations.txt` 是台站表，`output` 是结果目录。新项目使用新的结果目录。

处理步骤写出 `figures/`（质控图）、`data/`（结果）、`log.txt`（进度和警告）和 `params.yaml`（设置、推导值及完成状态）。地图和剖面需要 GMT/PyGMT；缺图时查看日志及对应的 CSV 表。

## 主线

| 步骤 | 命令 | 继续之前要回答的问题 |
|---|---|---|
| [0. 准备输入和配置](tutorial/0_prepare.zh.md) | `swant init` | 日期、台站、频带和磁盘用量符合这次布设吗？ |
| [1. 清洗记录](tutorial/1_clean.zh.md) | `swant clean` | 台站是否齐全，位置和时间对不对？ |
| [2. 互相关和叠加](tutorial/2_correlate.zh.md) | `swant cc` | 在哪个频带、多远的台距以内能看到面波？ |
| [3. 测量频散](tutorial/3_dispersion.zh.md) | `swant disp` | 参考曲线是否沿着基阶，各台对的曲线是否连贯？ |
| [4. 反演走时](tutorial/4_inversion.zh.md) | `swant inv` | 模型能否拟合数据，反演是否收敛？ |
| [5. 检验分辨率，解释模型](tutorial/5_resolution.zh.md) | `swant checker`、`swant resolution` | 哪些深度上的哪些构造可信？ |
| [6. 重跑、导出与故障排查](tutorial/6_reruns.zh.md) | | 改了设置以后要从哪一步重跑？ |

## 选做专题

| 专题 | 什么时候需要 |
|---|---|
| [从公开数据中心下载](tutorial/download.zh.md) | 没有自己的记录，或想加入固定台网 |
| [用现成的互相关](tutorial/existing_correlations.zh.md) | 数据集只给互相关，不给记录 |
| [噪声源不均匀](tutorial/noise_direction.zh.md) | 面状台阵，噪声主要来自一侧 |
| [更新参考曲线](tutorial/reference_update.zh.md) | F-J 谱只在部分频段清晰 |
| [选择平滑权重](tutorial/smoothing_weight.zh.md) | 解释异常强弱之前 |
| [Love 波](tutorial/love_waves.zh.md) | 台站有水平分量 |
| [瑞雷波与 Love 波联合反演](tutorial/joint_inversion.zh.md) | 想得到 Vsv、Vsh 和径向各向异性 |
