# 教程

中文 | [English](tutorial.md)

教程用同一份数据走完全部步骤：每条命令做什么，看哪些图，图不对时改哪些设置。图都是 SWANT 对[快速开始](quickstart.zh.md)那份数据画的，你可以自己做出来；换成自己的记录，图的样子也差不多。

| 步骤 | 命令 | 得到什么 |
|---|---|---|
| [准备输入](tutorial/0_prepare.zh.md) | `swant init` | 配置文件 |
| [清洗记录](tutorial/1_clean.zh.md) | `swant clean` | 时间对齐的逐日记录 |
| [互相关与叠加](tutorial/2_correlate.zh.md) | `swant cc` | 每个台对一条互相关 |
| [测频散](tutorial/3_dispersion.zh.md) | `swant disp` | 每个台对的相速度和群速度 |
| [反演 Vs](tutorial/4_inversion.zh.md) | `swant inv` | 三维模型 |
| [检验分辨率](tutorial/5_resolution.zh.md) | `swant checker`、`swant resolution` | 模型能分辨多大的构造 |
| [重跑、重画与导出](tutorial/6_reruns.zh.md) | `swant figures`、`swant export-sac` | |

每一步写一个文件夹，里面有 `figures/`、`data/`、`log.txt` 和 `params.yaml`（用到的设置）。看过这一步的图，再开始下一步。

```{toctree}
:hidden:

tutorial/0_prepare.zh
tutorial/1_clean.zh
tutorial/2_correlate.zh
tutorial/3_dispersion.zh
tutorial/4_inversion.zh
tutorial/5_resolution.zh
tutorial/6_reruns.zh
```
