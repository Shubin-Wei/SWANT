# 已发表的模型

中文 | [English](published.md)

实测数据没有已知的真值。已发表的结果是另一种估计，有它自己的数据、方法和平滑。每张图从左到右是已发表的结果、SWANT 的结果和两者之差（SWANT 减已发表）。

## 美国西部：相速度

**数据：**USArray 流动台阵在尤因塔山一带的 20 个台站，1 Hz 垂直分量记录，2007 年 12 月和 2008 年 1 月（[doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)）。**已发表的结果：**Ekström（2017，[doi:10.1016/j.pepi.2017.07.010](https://doi.org/10.1016/j.pepi.2017.07.010)）的相速度图 [USANT15](https://www.ldeo.columbia.edu/~ekstrom/Projects/ANT/USANT15/)，用整个台网记录的噪声得到。

![三个周期的相速度：已发表、SWANT、差](../figures/validation/usant15.svg)

*三个周期的相速度。*

| 周期（s） | 8 | 10 | 12 | 15 | 20 | 25 |
|---|---|---|---|---|---|---|
| 台对数 | 142 | 165 | 160 | 142 | 120 | 73 |
| 沿路径，差的中位数（%） | −1.03 | −0.37 | −0.34 | −0.35 | −0.36 | −0.44 |
| 沿路径，离散程度（%） | 1.71 | 1.17 | 1.06 | 1.07 | 1.48 | 1.30 |
| 平面图，差的中位数（%） | −0.61 | −0.16 | −0.13 | −0.14 | −0.16 | −0.35 |
| 平面图，离散程度（%） | 2.46 | 1.43 | 1.19 | 0.88 | 0.91 | 0.96 |
| 平面图，相关系数 | 0.91 | 0.89 | 0.85 | 0.79 | 0.69 | 0.70 |

平面图在台网内的 108 个点上比较。离散程度是绝对中位差的 1.48 倍。

```bash
bash examples/workflows/regional/run.sh ../swant_regional 8     # 下载 0.15 GB
```

## 黄石：Vs

**数据：**[教程](../tutorial/download.zh.md)的记录，92 个台，2008 年 10 月至 12 月。**已发表的结果：**Shen 和 Ritzwoller（2016，[doi:10.1002/2016JB012887](https://doi.org/10.1002/2016JB012887)；数据：[doi:10.17611/DP/EMCUS2016](https://doi.org/10.17611/DP/EMCUS2016)，CC BY 4.0）的模型 US.2016，用噪声和地震面波、接收函数得到。

![三个深度的 Vs：已发表、SWANT、差](../figures/validation/yellowstone.svg)

*三个深度的 Vs。*

| 深度（km） | 5 | 10 | 15 | 20 | 30 | 40 | 50 | 75 |
|---|---|---|---|---|---|---|---|---|
| Vs，已发表（km/s） | 3.35 | 3.49 | 3.59 | 3.66 | 3.79 | 4.06 | 4.29 | 4.29 |
| Vs，SWANT（km/s） | 3.18 | 3.33 | 3.62 | 3.67 | 3.76 | 4.07 | 4.29 | 4.45 |
| 差的中位数（%） | −3.93 | −3.89 | 1.13 | 0.29 | −0.84 | 1.78 | 0.33 | 3.58 |
| 离散程度（%） | 2.99 | 2.13 | 1.48 | 1.37 | 1.20 | 2.29 | 1.77 | 1.56 |
| 相关系数 | 0.58 | 0.47 | 0.61 | 0.74 | 0.82 | 0.59 | 0.74 | 0.93 |

数值按台站范围内的节点统计。5 和 10 km 处 SWANT 比 US.2016 慢约 4 %，因为最短周期（6.7 s，波长约 20 km）分辨不了近地表几公里内的陡峭低速梯度（US.2016 还用了接收函数约束），平滑把这段浅部低速平均到了 0–10 km（使 0 km 偏快、5–10 km 偏慢）。按 0–15 km 深度平均时两者只差 −0.4 %（逐节点中位 −0.1 %），用 US.2016 的精确正演频散在同样的 5 km 节点上反演也会在 5–10 km 产生同样的 −4 % 到 −5 % 偏差；8–25 s 的实测相速度与 USANT15 之差中位数在 0.25 % 以内。命令与[教程](../tutorial/download.zh.md)相同。

## 藏南：径向各向异性

**数据：**Wang 等（2026）公开的瑞雷波互相关（59 个台站）和 Love 波互相关（61 个台站）（数据：[doi:10.5281/zenodo.18767697](https://doi.org/10.5281/zenodo.18767697)，CC BY 4.0）。**已发表的结果：**作者用同一批互相关做伴随成像得到的 Vs 和径向各向异性模型（[doi:10.1029/2026GL123600](https://doi.org/10.1029/2026GL123600)）。

![Vs 和径向各向异性：已发表、SWANT、差](../figures/validation/tibet.svg)

*20 km 的 Vs，以及 20 km 和 50 km 的径向各向异性。红：Vsh > Vsv；蓝：Vsh < Vsv。*

| 深度（km） | 6 | 10 | 15 | 20 | 30 | 40 | 50 |
|---|---|---|---|---|---|---|---|
| Vs，已发表（km/s） | 3.28 | 3.42 | 3.47 | 3.43 | 3.33 | 3.44 | 3.63 |
| Vs，SWANT（km/s） | 3.53 | 3.57 | 3.45 | 3.36 | 3.36 | 3.36 | 3.63 |
| 各向异性，已发表（%） | 0.2 | 0.2 | 0.5 | 1.4 | 3.1 | 3.4 | 2.7 |
| 各向异性，SWANT（%） | 1.7 | 3.6 | 3.0 | 2.5 | 1.2 | −1.6 | −4.7 |

表中是两种波的射线都经过的 559 个节点的平均值。30 km 以下，两者各向异性的符号相反。8–18 s 的 Love 波速度改变 1 %，50 km 处的各向异性就改变 6.9 个百分点，所以这批数据定不了那里的符号。

径向各向异性在论文里是 100 (Vsh − Vsv)/Vs，Vs 为 Voigt 平均；在 SWANT 里是 200 (Vsh − Vsv)/(Vsh + Vsv)。10 % 以内两者相差不到 0.2 个百分点。深度从地面算起。论文没有写明深度从哪里起算，这里视为从海平面算起，加了 5 km：加上之后，模型预测的走时与实测平均相差 0.7 % 以内，不加则偏短 1.0–1.9 %。

```bash
swant init -o rayleigh.yaml --correlations CCFs_ZZ --stations stations_zz.txt --out rayleigh --velocity 2.5 4.5
swant init -o love.yaml --correlations CCFs_TT --stations stations_tt.txt --out love --wave love --velocity 2.5 4.8
```

```yaml
# 两个文件都改
correlations:
  convention: C
  positive_lag: evla_to_stla
cc:
  fmin_hz: 0.01
  fmax_hz: 0.4
  maxlag_s: 1000
# love.yaml：用瑞雷波的起始模型
disp:
  reference: model
  reference_file: start_rayleigh.csv
inv:
  start_model_file: start_rayleigh.csv
# rayleigh.yaml
joint:
  love_config: love.yaml
```

```bash
for wave in rayleigh love; do
    swant cc -c $wave.yaml
    swant disp -c $wave.yaml
    swant inv -c $wave.yaml
    [ $wave = love ] || cp rayleigh/4_inv/data/start_model.csv start_rayleigh.csv
done
swant joint -c rayleigh.yaml
```
