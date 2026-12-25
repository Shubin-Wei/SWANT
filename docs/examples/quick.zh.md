# 快速示例：从原始记录到三维模型

中文 | [English](quick.md)

在一个小台阵上走完四个主要步骤：36 个台一天的记录，变成一个三维 Vs 模型。地下的真实情况是已知的，可以直接比较。请从这里开始；多数方法示例接着用它的结果。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的 10 Hz 垂向记录，36 个台，范围 11 × 11 km | 2 分钟 | 0.6 GB | 0.3 GB |

## 怎样运行

[装好](../installation.zh.md) SWANT 后，在仓库根目录运行；`/path/to/quick` 换成自己新建的文件夹，程序不会往别处写东西：

```bash
bash examples/quick/run.sh /path/to/quick 8
```

想看清每一步做了什么，就把同样的命令一条一条输入（`examples/quick/run.sh` 就是这个清单）：

```bash
W=/path/to/quick2
python examples/scripts/make_quick.py $W --cores 8
swant init -o $W/config.yaml --raw $W/raw --stations $W/stations.txt --out $W/output --velocity 0.8 3.4
python examples/scripts/set_config.py $W/config.yaml cores=8 plots.relief=null
swant clean -c $W/config.yaml
swant cc -c $W/config.yaml
swant disp -c $W/config.yaml
swant inv -c $W/config.yaml
python examples/quick/plot.py $W/config.yaml $W/quick.png
```

`set_config.py` 只是替换配置文件里的值，手工编辑效果一样。这里改了两个值：核数；地图上不画地形（地点是虚构的）。其余都用 `swant init` 的建议值；它写出的文件就是 [`examples/example.yaml`](../../examples/example.yaml)，可以打开来读。示例的脚本还设了 `OPENBLAS_NUM_THREADS=1`，反演会快一些，结果只差舍入。

## 真实模型

`examples/scripts/model3d.py`：水平层状模型（地表 Vs 0.95 km/s，2 km 深 3.15 km/s）加三个构造：慢 30 % 的盆地，深至 0.6 km；慢 20 % 的倾斜断裂带，深至 1.8 km；快 15 % 的隐伏岩体，深 0.6–1.6 km。所有图里红色慢、蓝色快，数值是相对同一深度上构造以外速度的百分比；三角形是台站。

恢复的模型与真值用两个数比较，每个深度各算一次：相关系数 r；斜率，即真实幅度恢复了几成（1 为全部恢复）。

波是沿直线路径穿过相速度和群速度图合成的，只有基阶。波的弯曲和散射不在检验之内，所以实际数据比这个示例更难。

## 应该看到什么

每一步做完，到 `output/` 里看它的图：

| 步骤 | 图 | 应该看到 |
|---|---|---|
| `swant clean` | `1_clean/figures/stations.png` | 36 个台站 |
| `swant cc` | `2_cc/figures/ccf_sections.png` | 正、负时延各有一支到时，台间距越大到得越晚 |
| | `2_cc/figures/noise_direction.png` | 各个方向都有噪声 |
| `swant disp` | `3_disp/figures/fj_reference.png` | 黑色参考曲线落在最低的那条连续能量脊上 |
| | `3_disp/figures/phase_curves.png` | 参考曲线附近的光滑曲线，0.5–2.6 Hz |
| | `3_disp/figures/pair_*.png` | 三个台对的拾取点落在能量脊上 |
| `swant inv` | `4_inv/figures/` | Vs 的平面图和剖面，以及走时的拟合情况 |

`quick.png` 把结果和真值放在一起：

![快速示例：互相关、相速度、真实与恢复的 Vs](../../examples/quick/figures/quick.png)

*(a) 互相关随台间距的排列。(b) 所有台对的相速度和参考曲线。(c–e) 真实的 Vs 扰动。(f–h) 恢复的 Vs 扰动。*

盆地、断裂带和岩体的位置都对，1 km 以浅 r 为 0.71–0.83，恢复了真实幅度的 49–76 %。最后一条命令会打印这些数，你算出来的应该到小数点后第二位都相同。

## 哪些不能信

- 边界是模糊的，幅度只能当下限。
- 1 km 深还留着盆地的淡影，而盆地在 0.6 km 就到底了。大约 0.8 km 以下，模型里的一个值是 1 km 以上厚度内的平均，见[平均核示例](resolution.zh.md)。

**相关页面**：[教程](../tutorial.zh.md) · [Python 示例](python.zh.md) · [基础第 6 页](../basics/6_resolution.zh.md)
