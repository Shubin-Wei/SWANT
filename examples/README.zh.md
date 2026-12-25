# 示例

中文 | [English](README.md)

六个合成数据的示例。每个示例的真实模型都是已知的，图上可以直接把 SWANT 的结果和真值放在一起看。先做快速示例。

| 示例 | 讲什么 | 用时（8 核） | 磁盘 |
|---|---|---|---|
| [`quick/`](#quick从原始记录到三维模型) | 四个主要步骤：从 36 个台一天的记录到三维 Vs 模型；用 Python 读结果 | 3 分钟 | 0.3 GB |
| [`methods/resolution/`](#resolution模型里的一个值是哪一片的平均) | 平均核（`swant resolution`）：模型里的一个值是哪一片的平均 | 20 秒 | 用 `quick/` 的 |
| [`methods/love/`](#lovelove-波与-vsh) | 用水平通道测 Love 波，得到 Vsh 模型 | 3 分钟 | 0.5 GB |
| [`methods/joint/`](#jointvsv-与-vshvsv) | 输入自己算好的互相关（SAC 文件）；Rayleigh 波和 Love 波联合反演 Vsv 与 Vsh/Vsv（`swant joint`） | 9 分钟 | 0.1 GB |
| [`workflows/areal/`](#areal-与-line两个完整示例) | 完整的面阵：100 个台、48 小时记录；测量、模型和棋盘都与真值比较 | 35 分钟（14 核） | 3.5 GB |
| [`workflows/line/`](#areal-与-line两个完整示例) | 同样的内容，用于测线：16 km 上 81 个台 | 30 分钟（14 核） | 2.5 GB |

装好 SWANT（见[主 README](../README.zh.md)）后，在仓库根目录运行；`/path/to/...` 换成自己新建的文件夹。用时是在服务器上占用 8 核（`workflows/areal/` 和 `workflows/line/` 为 14 核）实测的，包括合成数据的时间。每次运行只写它自己的工作文件夹。

## 真实模型

`scripts/model3d.py`：水平层状模型（地表 Vs 0.95 km/s，2 km 深 3.15 km/s）加三个构造：慢 30 % 的盆地，深至 0.6 km；慢 20 % 的倾斜断裂带，深至 1.8 km；快 15 % 的隐伏岩体，深 0.6–1.6 km。所有图里红色慢、蓝色快，数值是相对同一深度上构造以外速度的百分比；三角形是台站。恢复的模型与真值用两个数比较，每个深度各算一次：相关系数 r；斜率，即真实幅度恢复了几成（1 为全部恢复）。

波是沿直线路径穿过相速度和群速度图合成的（基阶；`workflows/areal/` 和 `workflows/line/` 还有第一高阶）。波的弯曲和散射不在检验之内，所以实际数据比这些示例更难。

## `quick/`：从原始记录到三维模型

```bash
bash examples/quick/run.sh /path/to/quick 8
```

这条命令合成一天、10 Hz 的垂向记录，然后走完全部步骤。想看清每一步做了什么，就把同样的命令一条一条输入（`examples/quick/run.sh` 就是这个清单）：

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

`set_config.py` 只是替换配置文件里的值，手工编辑效果一样。这里改了两个值：核数；地图上不画地形（地点是虚构的）。其余都用 `swant init` 的建议值。小示例的脚本还设了 `OPENBLAS_NUM_THREADS=1`，反演会快一些，结果只差舍入。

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

![快速示例：互相关、相速度、真实与恢复的 Vs](quick/figures/quick.png)

*(a) 互相关随台间距的排列。(b) 所有台对的相速度和参考曲线。(c–e) 真实的 Vs 扰动。(f–h) 恢复的 Vs 扰动。*

盆地、断裂带和岩体都出来了，1 km 以浅 r 为 0.71–0.83，恢复了真实幅度的 50–74 %。有两点要注意：边界变模糊了；1 km 深还留着盆地的淡影，而盆地在 0.6 km 就到底了。大约 0.8 km 以下，模型里的一个值是 1 km 以上厚度内的平均，见下一个示例。

### 用 Python 读结果

`swant.api` 把结果读成 NumPy 数组（见 [Python 函数](../docs/api.zh.md)）。下面这段画 1 km 深的模型：

```python
import matplotlib.pyplot as plt
import numpy as np
from swant import api

cfg = api.load_config("/path/to/quick/config.yaml")
lon, lat, depth, model = api.read_model(cfg)       # model["vs_kms"][经度, 纬度, 深度]
k = np.argmin(abs(depth - 1.0))
plt.pcolormesh(lon, lat, model["vs_kms"][:, :, k].T, cmap="RdBu", shading="gouraud")
plt.colorbar(label="Vs (km/s) at %g km" % depth[k])
plt.savefig("vs_1km.png")

curves = api.read_dispersion(cfg)                  # 一张表：sta1, sta2, frequency_hz, c_kms, u_kms, ...
print(len(curves), "velocities, columns:", curves.dtype.names)
```

`quick/plot.py` 是同类的、长一些的例子。

## `methods/resolution/`：模型里的一个值是哪一片的平均

做完 `quick/` 后，对它的工作文件夹运行：

```bash
bash examples/methods/resolution/run.sh /path/to/quick 8
```

![平均核，以及用平均核平均后的真实模型](methods/resolution/figures/resolution.png)

*(a, b) 十字处 0.4 km 深节点的平均核：平面图（沿深度求和）和剖面，颜色是权重，最大处为 1。(d, e) 同一位置 1 km 深的节点。灰线是构造的轮廓。(c) 十字处的 Vs。(f) 平均核的厚度和宽度，取全部节点的中位数。*

层析模型里没有哪个值只属于一个点。0.4 km 深的值是约 0.5 km 厚度内的平均；1 km 深的值是 2 km 以上厚度内的平均，因此模型说不清这个深度上的构造从哪里开始、到哪里结束。(c) 是核对：把真实模型用平均核平均后，除最后一个节点外，与 SWANT 的结果相差在 0.07 km/s 以内，尽管两者都与真实的分层不同。**这里 0.8 km 以下不要解释单独的一层；最后一个节点（2 km）也不要解释，它还包含了更深处的影响。**

SWANT 自己的图和全部节点的表在 `output/5_resolution/`。

## `methods/love/`：Love 波与 Vsh

做完 `quick/` 后运行；按[教程](../docs/tutorial/love_waves.zh.md)的建议，深度节点和起始模型用它的：

```bash
bash examples/methods/love/run.sh /path/to/quick /path/to/love 8
```

台阵和模型相同，记录换成两个水平通道。步骤中只有 `swant init --wave love` 不同：`swant cc` 把两个通道转到每个台对的横向，`swant disp` 测 Love 波，`swant inv` 得到 Vsh。`swant clean` 会提醒没有给方位角；这里的通道确实指向正北和正东。

![Love 波：实测与真实速度，各深度的恢复程度，真实与恢复的 Vsh](methods/love/figures/love.png)

*(a) 每个台对、每个频率的实测相速度对真值。(b) 各深度的 r 和斜率。(c–h) 真实与恢复的 Vsh 扰动。*

相速度误差中位数 0.68 %，最长的周期偏慢约 2 %。模型在 0.2 km 以浅是好的（r 0.8），0.4 km 处差一些（r 0.62）。**0.6 km 以下不要相信**：恢复的幅度不到一半，岩体只剩一点痕迹。在这个频段，Love 波看不到 Rayleigh 波那么深；同一台阵的 Rayleigh 波模型在 1 km 还能看到岩体。

## `methods/joint/`：Vsv 与 Vsh/Vsv

```bash
bash examples/methods/joint/run.sh /path/to/joint 8
```

真实模型里有两个圆形区域的 Vsh 和 Vsv 不相等：盆地上方那个高 10 %，断裂带上那个低 10 %，都从地表到 1 km。这个示例从别处算好的互相关开始：`methods/joint/make_correlations.py` 按理论写出的 SAC 文件，含 2 % 的噪声。用自己的互相关时设置相同：`swant init --correlations`，以及说明符号约定的 `correlations.convention`。

与 `swant init` 建议值不同的设置都在 `methods/joint/run.sh` 里：`disp.fmax_hz: 4`，再高 F-J 谱的能量脊就断了（`3_disp/figures/fj_reference.png`）；`inv.grid_km: 0.7`，台间距的三分之一，代替更密的自动网格；`plots.dpi: 150`，节省时间。

![联合反演：拟合、随深度的 Vsh/Vsv、真实与恢复的 Vsh/Vsv](methods/joint/figures/joint.png)

*(a) 走时的拟合残差：每种波单独反演、两种波共用一个 Vs、两种波用 Vsv 和 Vsh/Vsv。(b) Vsh/Vsv 随深度的变化，两个区域和其余部分的中位数。(c–h) 真实与恢复的 Vsh/Vsv。*

怎样看这张图：

- 一个 Vs 拟合不了两种波（a）；放开 Vsh/Vsv 后，残差接近每种波单独反演时的大小。这才是各向异性的证据，先看它，再看平面图。
- 两个区域的位置都对，0.3 km 以浅的大小与真值相差在 0.03 以内（b、f）。
- **再往下不要相信 Vsh/Vsv。** +10 % 的那个从 0.4 km 起变弱（g），到 0.75 km 已经没有了；−10 % 的那个到 0.75 km 都像是对的，但一直延伸到 1 km 以下，而真实模型在那里没有各向异性（h）。
- 两个区域以外应该是 1，实际最多差 0.03。波分辨不了的薄层看起来就像各向异性。用快速示例那样较窄的频段（到 2 Hz）时，地表处的这种误差约 0.1，和各向异性本身一样大。所以这里百分之几的差别没有意义。

`swant joint` 的第一段（两种波共用一个 Vs）可能以 `NOT CONVERGED: ... the bounds of Vs leave no update that lowers the objective` 结束：一个 Vs 拟合不了两种波，有的节点已到 `inv.vs_min_kms` 或 `inv.vs_max_kms`。

## `workflows/areal/` 与 `workflows/line/`：两个完整示例

```bash
bash examples/workflows/areal/run.sh /path/to/work_areal 8
bash examples/workflows/line/run.sh  /path/to/work_line  8
```

`workflows/areal/`：100 个台，间距 1.5 km 的 10 × 10 网格，每个节点随机移动。`workflows/line/`：81 个台，间距 0.20 km。[方法第 9 节](../docs/methods/9_accuracy.zh.md)的精度表就来自这两次运行。每个示例分两部分：

- **第一部分，只有水平层**（`scripts/models.txt`）：48 小时垂向记录，点源分布在台阵半径 3 倍的圆盘里，另加局部噪声、毛刺、缺数和一个没有记录的台（`scripts/make_waveforms.py`）。然后 `swant init`、`clean`、`cc`、`disp`，与真实曲线比较。
- **第二部分，层加构造**：穿过这个模型的记录需要三维波场模拟，所以同样台对的互相关直接按理论算出（`scripts/make_ccfs.py`）。然后 `swant disp`、`inv`、`checker --size 2.5`，与真实模型比较。

与 `swant init` 建议值不同的设置和理由在各自的 `settings.yaml` 里。测线的平滑权重是它的 L 曲线的拐角。面阵的 L 曲线没有明显拐角，SWANT 这时不推荐权重；1.0 是弯得最多的地方。重做一次（10 核 71 分钟）：

```bash
swant lcurve -c /path/to/work_areal/part2/config.yaml --weights 0.2 0.5 1 2 5
```

`run.sh` 跑完后，工作文件夹里有 `figures/`（五张图，`workflows/chain_figures.py` 画）、`score.txt`（精度，`workflows/score.py` 算），以及 `part1/output/`、`part2/output/` 里 SWANT 自己的结果。

| 图 | 内容 |
|---|---|
| `1_setup.png` | 第一部分第一小时的噪声源；第二部分的台站与构造 |
| `2_raw_records.png` | 第一部分的原始记录和振幅谱 |
| `3_correlations.png` | 两个频段的互相关随台间距的排列，以及与理论波形的对比 |
| `4_dispersion.png` | 两部分的相速度 c、群速度 U，实测对真值 |
| `5_inversion.png` | 真实与恢复的 Vs，以及恢复的棋盘 |

### 面阵

![面阵示例：互相关](workflows/areal/figures/3_correlations.png)

*第一部分：(a, b) 互相关随台间距的排列，叠加真实模型的群速度到时；(c, d) 与理论波形对比。1.5–4.5 Hz 两者一致（r 0.995）；0.4–1.2 Hz 差一些（r 0.66），因为相对这样长的波长，有些噪声源离台站太近。*

![面阵示例：频散](workflows/areal/figures/4_dispersion.png)

*第一部分（a、b）：每个台对的速度和真实的基阶曲线。第二部分（c、d）：每个台对、每个频率的实测值对真值；离开直线的点，许多出现在第一高阶与基阶一样强的频率上。*

![面阵示例：真实与恢复的模型](workflows/areal/figures/5_inversion.png)

*第二部分：三个深度上真实与恢复的 Vs 扰动，以及恢复的 2.5 km 棋盘。虚线是真实构造的轮廓，细线是输入棋盘的格子。*

构造的位置都对。幅度偏小：地表恢复了约 0.8，0.5–1 km 约 0.4，1.5 km 约 0.3，因为平滑把异常摊开了；棋盘的损失与此相同。这样的模型可以读位置，幅度只当下限。

### 测线

![测线示例：真实与恢复的剖面](workflows/line/figures/5_inversion.png)

*第二部分：(a) 真实剖面，(b) 恢复的剖面，(c) 恢复的棋盘。*

盆地和断裂带恢复了。**岩体没有恢复**：快的异常出现在它的真实深度以下，两侧还多出真实模型里没有的慢异常。同一深度的棋盘却很好（1 km 处 r 0.98），所以棋盘好并不能证明深部构造可信：棋盘的格子从上到下一样，比在某个深度就结束的异常体容易恢复。

## 共用的文件

`scripts/` 里是真实模型、合成数据和对比的程序。`example.yaml` 是 `swant init` 为快速示例写出的配置文件，供阅读。文档里的图由 `docs/scripts/` 里的脚本画，需要什么写在各自开头。
