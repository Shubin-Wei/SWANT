# 快速开始

中文 | [English](quickstart.md)

要得到第一个结果有两条路：用一个小的合成台阵，不需要自己的数据，8 核约三分钟；或者直接用自己的记录。

## 一个小的合成台阵

仓库里带有生成[示例](../examples/README.zh.md)合成数据的程序。这里用它计算 36 个台站一天的噪声记录，台间距约 2 km，地下有一个慢的盆地、一条慢的倾斜断裂带和一个快的隐伏岩体。[安装](installation.zh.md)并激活环境后，在仓库目录里运行下面的命令；结果写到仓库旁边的新目录，约占 0.3 GB。

```bash
python examples/scripts/make_quick.py ../swant_quick --cores 8
cd ../swant_quick
swant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null   # 地点是虚构的，不画地形

swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml

python ../SWANT/examples/quick/plot.py my.yaml quick.png
```

`swant init` 根据记录和台站表给出各项设置的建议值，连同注释写进 `my.yaml`；下一行关掉地图上的地形。之后每条命令做一步，最后一行把结果和真实模型画在一起。用 8 个核时，用时如下：

| 命令 | 用时 |
|---|---|
| `make_quick.py` | 40 秒 |
| `swant init`、`clean`、`cc` | 20 秒 |
| `swant disp`（第一次运行还要编译） | 20 秒 |
| `swant inv` | 1 分 40 秒 |

按下面的顺序看图：

| 图 | 应该看到什么 |
|---|---|
| `output/1_clean/figures/stations.png` | 36 个台站，都有数据 |
| `output/2_cc/figures/ccf_sections.png` | 0.5–1 Hz 有两支到时，随台间距增大而远离零时延 |
| `output/3_disp/figures/fj_reference.png` | 一条随频率下降的亮脊，黑色参考曲线沿着它走。约 2 Hz 以上亮脊断开 |
| `output/3_disp/figures/phase_curves.png` | 408 个台对的曲线围绕中位数，1 Hz 为 1.89 km/s，2 Hz 为 1.37 km/s。曲线散开是因为各处地下不同 |
| `output/4_inv/figures/slices.png` | 西南有一片慢，深至 0.6 km（盆地）；一条慢的带从南伸向东北（断裂带）；0.6 km 起北部有一片快（岩体） |
| `quick.png` | 同样的三个构造，与真实的放在一起 |

![快速示例的真实 Vs 与恢复的 Vs](../examples/quick/figures/quick.png)

*(a) 互相关随台间距的排列。(b) 所有台对的相速度和参考曲线。(c–e) 真实的 Vs 扰动。(f–h) 恢复的 Vs 扰动。*

恢复的构造边界模糊，1 km 以浅的幅度是真实值的 50–74 %。这样的模型能信到什么程度，以及在它基础上做的平均核、Love 波和联合反演示例，见[示例说明](../examples/README.zh.md)。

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
