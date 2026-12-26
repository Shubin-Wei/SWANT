# 快速开始

中文 | [English](quickstart.md)

本页用一个小台阵，从原始记录做到三维 Vs 模型，8 个核约三分钟。数据是合成的：36 个台站一天的噪声，台间距约 2 km，地下有一个盆地、一条倾斜断裂带和一个隐伏岩体。

## 生成数据

[安装](installation.zh.md)好以后，在仓库目录里运行：

```bash
conda activate swant
python examples/scripts/make_quick.py ../swant_quick --cores 8
cd ../swant_quick
```

新目录里有记录（`raw/`）和台站表（`stations.txt`），约 0.3 GB。

## 写配置文件

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output --velocity 0.8 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py my.yaml plots.relief=null   # 地点是虚构的，地图上不画地形
```

`swant init` 读取记录和台站，写出 `my.yaml`，每项设置都带建议值和注释。

## 运行四个步骤

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

每一步的图都写在 `output/<步骤>/figures/` 里。

`swant cc` 从噪声里得到波：在 `ccf_sections.png` 上，台间距越大，两支到时离零时延越远。

![四个频带的互相关随台间距的排列](figures/tutorial/ccf_sections.png)

`swant disp` 测量这些波在各个频率上的传播速度。在 `fj_reference.png` 上，黑色曲线沿着基阶的亮脊走。

![F-J 谱和参考曲线](figures/tutorial/fj_reference.png)

`swant inv` 把这些速度变成不同深度的 Vs。`slices.png` 上可以看到西南的盆地、从南伸向东北的断裂带，以及 0.6 km 以下北部的高速岩体。

![八个深度的 Vs](figures/tutorial/slices.png)

## 与真实模型比较

```bash
python ../SWANT/examples/quick/plot.py my.yaml quick.png
```

这条命令把恢复的模型和生成数据所用的模型画在一起，图见[示例页](examples/quick.zh.md)。

## 用自己的记录

需要准备两样东西：

- 连续记录，ObsPy 能读的格式都行（miniSEED、SAC 等），目录结构不限；
- 台站表，要有 `station longitude latitude` 三列（`network` 和 `elevation` 可选），也可以用 StationXML。

```bash
swant init -o my.yaml --raw /path/to/records --stations stations.txt --out output
```

测线加 `--array line`；知道当地相速度范围时，加 `--velocity 慢 快`（km/s）。打开 `my.yaml`，核对日期和频带，然后照上面运行四个步骤。

## 接下来

- [教程](tutorial.zh.md)：每一步之后看什么、改哪些设置
- [示例图库](gallery.zh.md)：更多例子
- [从公开数据中心下载记录](howto/download.zh.md)
