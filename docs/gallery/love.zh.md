# Love 波

中文 | [English](love.md)

Love 波使地面沿水平方向、垂直于传播方向运动。SWANT 用两个水平分量测量它，反演 Vsh，即水平偏振横波的速度。步骤与教程相同，只是在写配置时加 `--wave love`，清洗之后多一步方位角检查。

![六个深度的 Vsh](../figures/gallery/love.svg)

*Love 波得到的六个深度的 Vsh，36 个台站，范围 11 × 11 km。波长相同时，Love 波反映的深度比瑞雷波浅，所以深处的图上只有大范围的变化。2 km 已在所有构造下方，图上只是它们的痕迹。*

## 命令

```bash
swant init   -o love.yaml --raw raw --stations stations.txt --out output_love --wave love
swant clean  -c love.yaml
swant orient -c love.yaml              # 检查水平通道的方位角
swant cc     -c love.yaml
swant disp   -c love.yaml
swant inv    -c love.yaml
swant checker -c love.yaml --size 3
```

以 N、E 结尾的通道视为北向和东向。以 1、2 结尾的通道需要方位角，来自 [StationXML 文件](../files.zh.md#只有方位角没有响应)（`--response`）或 SAC 头段 `cmpaz`。

如果这个台阵的瑞雷波已经反演过，Love 波用它的起始模型更好：

```yaml
inv:
  start_model_file: output/4_inv/data/start_model.csv   # 瑞雷波的
  depths_km: [0, 0.2, 0.4, 0.6, 0.8, 1, 1.5, 2, 3]      # 这个文件里的深度
```

示例用[两分钟的例子](../installation.zh.md#两分钟的例子)的起始模型，8 核 4 分钟：

```bash
bash examples/methods/love/run.sh ../swant_quick ../swant_love 8
```

## 说明

- 方位角错了，瑞雷波会混进测量，而后面的图都看不出来，所以要先运行 [`swant orient`](azimuths.zh.md)。
- 距离近时，横向互相关里还留有一小部分瑞雷波，两个波长处对速度的影响最大约 0.6 %。设 `disp.min_wavelengths: 4` 可以避开。
- 参考曲线的频带要看 Love 波自己的 F-J 谱来定，不能照搬瑞雷波的。
- Vsh 与 Vsv 不同的地方，单用 Love 波得到的值接近 Vsh。[联合反演](radial_anisotropy.zh.md)能把两者分开。

[与真实模型的对比](../validation/synthetic.zh.md#love-波的-vsh) · [手册](../manual/5_dispersion.zh.md) · [参数](../parameters.zh.md#data)
