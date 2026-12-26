# 测量 Love 波

中文 | [English](love_waves.md)

加上 `--wave love` 后，SWANT 把两个水平通道转到与每条路径垂直的方向，也就是 Love 波使地面运动的方向，测量频散并反演 Vsh。瑞雷波和 Love 波用同一份记录分两次运行，各用一个配置和一个输出目录。

## 什么时候用

- 台站有两个水平通道，并且方位角已知。
- 想得到 Vsh，或与瑞雷波一起求 [Vsh/Vsv](joint_inversion.zh.md)。

## 怎么跑

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
swant clean  -c my_love.yaml
swant orient -c my_love.yaml      # 先检查方位角，再往下做
swant cc     -c my_love.yaml
swant disp   -c my_love.yaml
swant inv    -c my_love.yaml
```

**通道。** 默认代码是 `*[N1]` 和 `*[E2]`，其他代码用 `--horizontal` 给出，例如 `--horizontal "DPN" "DPE"`。以 N、E 结尾的通道视为北、东向；以 1、2 结尾的通道需要方位角，来自 StationXML 文件（`--response`）或 SAC 头段 `cmpaz`。

**起始模型。** 同一台阵已经反演过瑞雷波时，从它的模型开始：把瑞雷波的 `4_inv/data/start_model.csv` 复制到配置文件旁边，写进 `inv.start_model_file`，它的深度写进 `inv.depths_km`。

## 看结果

图的看法与[教程](../tutorial.zh.md)相同，只有几处区别：

- `2_cc` 画的是横向互相关，短台距处仍留有一些瑞雷波能量。
- `3_disp/figures/fj_reference.png` 同时使用两个分量，去掉了瑞雷波，谱上的脊是 Love 波各阶模式。引导点和频带按这张图选，不要照搬瑞雷波的。
- `4_inv/figures/start_model.png` 要比瑞雷波看得更仔细，因为起始模型有更多留在结果里。

## 注意

- 一定要核对方位角。填错会把瑞雷波混进测量，图上看不出来（[检查水平通道的方位](azimuths.zh.md)）。
- 波长相同时，Love 波感应的深度比瑞雷波浅，所以用瑞雷波的起始模型有帮助。
- 短路径上瑞雷波仍会使相速度有小的偏移：两种波一样强时，2 个波长处约 0.6 %。在意时把 `disp.min_wavelengths` 提到 4。
- `disp.direction_correction` 和 `swant sources` 只用于瑞雷波。

## 相关页面

- 示例：[Love 波和 Vsh](../examples/love.zh.md)
- 方法：[方法第 5b 节](../methods/5b_love_waves.zh.md)
- 设置：[参数](../parameters.zh.md#data)
