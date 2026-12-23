# 快速开始

中文 | [English](quickstart.md)

要得到第一个结果有两条路：用一条合成测线，不需要自己的数据，8 核约七分钟；或者直接用自己的记录。

## 一条小的合成测线

仓库里带有生成[示例](gallery.zh.md)合成数据的程序。这里用它计算 81 个台站 6 小时的噪声记录，台间距 0.20 km，地下速度只随深度变化。[安装](installation.zh.md)并激活环境后，在仓库目录里运行下面的命令；结果写到仓库旁边的新目录，约占 1 GB。

```bash
python examples/scripts/make_waveforms.py line ../swant_demo --hours 6 --cores 8
cd ../swant_demo
swant init -o my.yaml --raw raw --stations stations.txt --out output --array line --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml ../SWANT/examples/line/settings.yaml

swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

`swant init` 根据记录和台站表给出各项设置的建议值，连同注释写进 `my.yaml`；下一行把示例中少数几项不同的设置填进去。之后每条命令做一步。在空出 8 个核的机器上，用时如下：

| 命令 | 用时 |
|---|---|
| `make_waveforms.py` | 2 分 15 秒 |
| `swant init`、`clean`、`cc` | 半分钟 |
| `swant disp`（第一次运行还要编译） | 1.5 分钟 |
| `swant inv` | 2.5 分钟 |

按下面的顺序看图：

| `output/` 中的图 | 应该看到什么 |
|---|---|
| `1_clean/figures/stations.png` | 一条 16 km 长的测线；其中 `SY.L073` 是特意不给记录的台站，画成空心圆 |
| `2_cc/figures/ccf_sections.png` | 到时随台距增大而远离零时延 |
| `3_disp/figures/fj_reference.png` | 一条随频率下降的亮脊，黑色参考曲线沿着它走。约 3 Hz 以上测线有空间假频，日志会给出警告 |
| `3_disp/figures/phase_curves.png` | 曲线聚成一束，围绕中位数：1 Hz 为 1.90 km/s，2 Hz 为 1.38 km/s，5 Hz 为 0.99 km/s（真值为 1.94、1.38 和 0.98）。0.8 Hz 以下测线不够长，接受的台对很少 |
| `4_inv/figures/start_model.png` | 速度随深度增大。真实模型地表为 0.95 km/s，0.3–0.6 km 深处为 1.85 km/s（`examples/scripts/models.txt`） |
| `4_inv/figures/section_A.png` | 接近水平的分层：地下没有横向变化，沿测线的起伏就是误差 |

只有 6 小时噪声，测量值比[示例](gallery.zh.md)分散，示例用的是 48 小时。示例还有一个带盆地、断裂带和岩体的模型，要跑 20 到 40 分钟。

## 用自己的记录

激活环境后，在自己的项目目录运行。准备：

- ObsPy 能读取的垂直分量连续记录（如 miniSEED、SAC），目录结构不限。
- 带表头的台站表（必填 `station longitude latitude`，可选 `network elevation`），或 StationXML。代码须与记录头一致。

没有自己的数据时，可用 `swant download` 从 FDSN 数据中心下载这两项和仪器响应（教程[从公开数据中心下载](tutorial/download.zh.md)）。

先阅读[教程第 0 节](tutorial/0_prepare.zh.md)，按自己的路径初始化：

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

测线加 `--array line`；相速度范围默认 0.15–3.2 km/s（最远台对超过 100 km 时为 2.5–4.5 km/s），已有工区速度资料时可加 `--velocity SLOW FAST`（km/s）。核对生成的 my.yaml 后，按[教程](tutorial.zh.md)逐步运行并检查结果。

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

每条命令跑完后先看它写出的图。看什么、不对劲时怎么办，见[教程](tutorial.zh.md)。

检查平滑权重时可运行 `swant lcurve -c my.yaml`，选择 `inv.weight` 后重新反演。由反演日志的水平间距选择棋盘格宽（至少两倍间距）。例如间距不大于 1 km 时：

```bash
swant checker -c my.yaml --size 2
```

`swant resolution -c my.yaml` 按深度给出最终模型是多宽、多厚范围内的平均。
