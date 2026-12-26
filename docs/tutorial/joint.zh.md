# 两种波联合反演：径向各向异性

中文 | [English](joint.md)

瑞雷波主要反映 Vsv，Love 波反映 Vsh。`swant joint` 把两种波的走时放在一起反演，在每个节点求 Vsv 和比值 γ = Vsh/Vsv。比值不等于 1，就是径向各向异性。

## 什么时候用

- 想得到 Vsv、Vsh 或径向各向异性。
- 同一个台阵上两种波都能测，并且[核对过](../howto/azimuths.zh.md)水平通道的方位角。

拿两次单独反演的模型相除得不到 γ：两种波反映的深度不同，地下即使各向同性，相除的结果也会偏离 1。

## 需要什么

| 示例数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的互相关（SAC 文件，ZZ、TT 和 RR），36 个台站，含 2 % 的噪声 | 9 分钟 | 0.7 GB | 0.1 GB |

用自己的数据时，先完成[瑞雷波](rayleigh.zh.md)和 [Love 波](love.zh.md)各一次运行，从三分量记录或者互相关开始都可以。

## 原理

瑞雷波与 Vsv 有关。Love 波与两个速度都有关，厚度为 h 的层里，位移 u 满足

```math
\omega^2\int\rho\,u^2\,\mathrm{d}z = k^2\int\rho\,V_{sh}^2\,u^2\,\mathrm{d}z + \int\rho\,V_{sv}^2\,u'^2\,\mathrm{d}z
```

`swant joint` 先给两种波求一个共用的各向同性 Vs，再从它出发，放开每个节点的 Vsv 和 γ（Moschetti 等 2010）。平滑直接加在 γ 上，并把它拉向 1，所以只有数据需要时 γ 才偏离 1。每种波按单独反演时能拟合到的程度定权重。见[方法第 6b 节](../methods/6b_joint_inversion.zh.md)。

## 步骤

`bash examples/methods/joint/run.sh ../swant_joint 8` 可以一次跑完同样的流程。从仓库目录开始，这里假定它叫 `SWANT`。

### 1. 生成数据

```bash
conda activate swant
python examples/methods/joint/make_correlations.py ../swant_joint
cd ../swant_joint
```

层和构造与[快速开始](../quickstart.zh.md#真实模型)相同。两个圆形区域的 Vsh 和 Vsv 不相等：盆地上方那个高 10 %，断裂带上那个低 10 %，都从地表到 1 km。互相关由理论算出；如果从连续记录开始，第 2、3 步换成两种波各自的教程。

### 2. 瑞雷波

```bash
swant init -o rayleigh.yaml --correlations ZZ --stations stations.txt \
    --out rayleigh --velocity 0.6 3.4 --cores 8
python ../SWANT/examples/scripts/set_config.py rayleigh.yaml plots.relief=null \
    correlations.convention=C disp.fmax_hz=4 inv.grid_km=0.7 \
    joint.love_config=love.yaml
swant cc   -c rayleigh.yaml
swant disp -c rayleigh.yaml
swant inv  -c rayleigh.yaml
```

- `correlations.convention: C` 说明[互相关文件的相位约定](existing_correlations.zh.md)。
- `disp.fmax_hz: 4`：再高，F-J 谱的脊就断开了。
- `inv.grid_km: 0.7` 是台间距的三分之一；自动网格更密，用时更长。
- `joint.love_config` 写 Love 波的配置文件，联合反演从这里读取。

### 3. Love 波

```bash
swant init -o love.yaml --correlations TT --stations stations.txt --out love \
    --wave love --velocity 0.6 3.4 --cores 8
START=rayleigh/4_inv/data/start_model.csv
DEPTHS=$(awk -F, 'NR > 1 {printf "%s%s", s, $1; s = ", "}' $START)
python ../SWANT/examples/scripts/set_config.py love.yaml plots.relief=null \
    correlations.convention=C disp.fmax_hz=4 inv.grid_km=0.7 \
    correlations.folder_rr=RR \
    inv.start_model_file=$START inv.depths_km="[$DEPTHS]"
swant cc   -c love.yaml
swant disp -c love.yaml
swant inv  -c love.yaml
```

`correlations.folder_rr` 给出径向互相关，用来从参考曲线里去掉瑞雷波。Love 波从瑞雷波的起始模型开始反演。

这个例子里会出现两条警告：

- `swant cc`：Love 波的数据分辨不出是哪种相位约定。这时速度全靠 `correlations.convention` 填得对，这里是已知的。
- `swant disp`：参考曲线在 1.3–3.8 Hz 与群速度不符，最多相差 14.5 %，说明它在那里离开了脊。用自己的数据时，应用 `disp.fj_band_hz` 让参考曲线在脊断开的地方结束，再测一遍。

两份配置的 `inv.data` 都须为 `phase`，`data.array`、`data.topography`、`inv.vp_vs_ratio`、`inv.qs` 和 `inv.qs_reference_hz` 须相同。

### 4. 两种波一起反演

```bash
swant joint -c rayleigh.yaml
```

网格、深度、起始模型和平滑都用瑞雷波的。任何一种波重新运行过 `swant inv`，都要再运行一次。只用一个 Vs 的那一步，日志可能写 `NOT CONVERGED`。这里不是出错：一个 Vs 拟合不了两种波。

### 5. 检验分辨率

```bash
swant checker -c rayleigh.yaml --size 2 --joint
```

日志里写明的目录中，`recovery.png` 给出各深度上 γ 的异常能恢复多少，Vsv 的异常又有多少被当成了 γ。

## 看结果

先看数据需不需要各向异性，再看平面图。

1. **`5_joint/figures/fit.png`** 按周期比较三种拟合：两种波各自反演、共用一个 Vs、Vsv 加 γ。一个 Vs 的拟合与各自反演相近时，数据不需要各向异性。
2. 一个 Vs 明显拟合得差时，看平均残差的符号。瑞雷波为负、Love 波为正，是 Vsh > Vsv；反过来是 Vsh < Vsv。
3. 放开 γ 后，拟合应回到与各自反演相近。
4. **`5_joint/figures/anisotropy.png`** 是 γ 的分布。只看两种波都有数据、棋盘又能恢复的地方。日志和 `anisotropic_model.csv` 给出[每个值来自哪些深度](../methods/6b_joint_inversion.zh.md#γ-能看到多深)。

γ 稍微偏离 1，不一定是各向异性造成的。下面这些不要解释：

- 与 1 相差 3 % 以内的值；Vp/Vs 和密度没有独立资料时，相差 6 % 以内；
- 噪声大多来自一个窄扇区时，相差约 9 % 以内；
- 浅部低速盆地的顶部，以及最深的几个节点；
- 只有一种波经过的地方（图中的虚线边界）；
- 随 `joint.gamma_weight` 或 `inv.weight` 时有时无的高低值。

速度不同的薄互层也会使 Vsh > Vsv，所以单凭 γ 不能断定是矿物或裂隙的定向排列。

## 结果不好时

| 看到什么 | 改什么 |
|---|---|
| 放开 γ 后某一种波仍拟合不好 | 检查它的测量：高阶模式、整周数、方位角 |
| 整个区域的 γ 都偏向同一侧 | 检查两种波的参考曲线和起始模型 |
| 高低值小到与台间距相近 | 加大 `joint.gamma_weight`，并比较几个取值 |
| 深部的 γ 一直是 1 | 需要两种波更长的周期，减小权重没有用 |

## 与真实模型对比

```bash
python ../SWANT/examples/methods/joint/plot.py rayleigh.yaml joint.png
```

![联合反演：拟合、随深度的 Vsh/Vsv](../../examples/methods/joint/figures/joint.png)

*(a) 走时的拟合残差：每种波单独反演、共用一个 Vs、Vsv 加 Vsh/Vsv。(b) Vsh/Vsv 随深度的变化，两个区域和其余部分的中位数。*

![三个深度上真实与恢复的 Vsh/Vsv](../../examples/methods/joint/figures/joint_maps.png)

*(a–c) 真实的 Vsh/Vsv。(d–f) 恢复的 Vsh/Vsv，虚线是真实的轮廓。*

| 相对残差（%） | 各自反演 | 一个 Vs | Vsv 和 Vsh/Vsv |
|---|---|---|---|
| 瑞雷波 | 1.34 | 1.51 | 1.36 |
| Love 波 | 2.00 | 2.91 | 2.20 |

| Vsh/Vsv 的中位数，深度（km） | 0 | 0.2 | 0.3 | 0.5 | 0.75 |
|---|---|---|---|---|---|
| 真值 1.10 的区域 | 1.113 | 1.113 | 1.085 | 1.030 | 0.999 |
| 真值 0.90 的区域 | 0.877 | 0.917 | 0.915 | 0.904 | 0.908 |
| 其余部分，真值 1.00 | 0.969 | 1.021 | 1.022 | 1.007 | 0.991 |

*SWANT 4.0.0。*

一个 Vs 不能同时拟合两种波，放开 γ 后残差接近各自反演的水平。0.3 km 以浅，两个区域的位置正确，强弱也接近真值。再往下，+10 % 逐渐减弱，到 0.75 km 已看不到；−10 % 则延伸到真实底面 1 km 以下。两个区域以外，中位数与 1 最多相差 0.03。

在[与已发表模型的对比](../comparison/published.zh.md#藏南径向各向异性)中，最深几个节点的正负号甚至相反。

## 用自己的数据

两种波各用一个输出目录跑完，在瑞雷波的配置里写上 Love 波的配置，再联合反演：

```yaml
joint:
  love_config: my_love.yaml
```

```bash
swant joint   -c my.yaml
swant checker -c my.yaml --size 2 --joint
```

## 相关页面

- 方法：[联合反演](../methods/6b_joint_inversion.zh.md)、[Love 波](../methods/5b_love_waves.zh.md)
- 设置：[参数](../parameters.zh.md#jointswant-joint)；文件：[输出文件](../files.zh.md#5_joint)
