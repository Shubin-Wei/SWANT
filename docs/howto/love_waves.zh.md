# 测量 Love 波

中文 | [English](love_waves.md)

## 做什么

把两个水平通道转到与每条路径垂直的方向，也就是 Love 波使地面运动的方向，测量相速度和群速度，再反演 Vsh。瑞雷波和 Love 波分两次运行，各用一个配置和一个输出目录，原始记录和台站表相同。

## 什么时候用，什么时候不用

- 台站有两个水平通道，方位角已知，想得到 Vsh，或接着求[径向各向异性](joint_inversion.zh.md)。
- 方位角无从核对时不要做：方位角错了会把瑞雷波混进 Love 波，图上看不出来。

## 怎么跑

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
swant clean  -c my_love.yaml
swant orient -c my_love.yaml
swant cc     -c my_love.yaml
swant disp   -c my_love.yaml
swant inv    -c my_love.yaml
```
`swant orient` 列出方位角与其他台不一致、两个通道接反或有死道的台站。对照野外记录改正后再往下做（[检查水平通道的方位](azimuths.zh.md)）。

通道：`data.horizontal_channels` 给出两个通道的代码（默认 `*[N1]` 和 `*[E2]`；其他代码用 `--horizontal FIRST SECOND`，如 `--horizontal "DPN" "DPE"`）。以 N、E 结尾的通道视为北、东向。以 1、2 结尾的通道需要方位角，来自 `--response` 给出的 StationXML 或 SAC 头段 `cmpaz`；没有时 `swant clean` 停止并列出台站。

同一台阵已经反演过瑞雷波时，`swant inv` 用它的起始模型和深度（[方法第 6 节](../methods/6_inversion.zh.md#love-波)）：把瑞雷波的 `4_inv/data/start_model.csv` 复制到配置文件旁边，写进 `inv.start_model_file`，它的深度写进 `inv.depths_km`。

从数据中心下载时，`swant download ... --wave love` 取得两个水平通道和含方位角的响应。

## 看哪张图，怎样判断

检查的办法与[教程](../tutorial.zh.md)相同，看的是 Love 波的图：

- **`2_cc`**：图中为横向分量的互相关。`stack.h5` 中 `ccf` 为横向，`ccf_rr` 为径向。短台距处仍留有一些瑞雷波能量。没有 `noise_direction.png`。
- **`3_disp`**：F-J 谱同时使用两个分量，去除了瑞雷波，谱上的脊是 Love 波各阶模式。不能用 `disp.direction_correction`。引导点、频带和质控设置按[第 3 步](../tutorial/3_dispersion.zh.md)的办法，根据 Love 波的图选择：Love 波的速度和适用频带与瑞雷波不同。
- **`4_inv/figures/start_model.png`**：起始模型里剩下的误差大多会留在三维模型里，所以先看这张图。

## 局限

- `disp.direction_correction` 会报错：噪声不均匀时，与路径斜交的瑞雷波也进入 TT，只用 TT 分不开两者。不画 `noise_direction.png`：各台对的横向不同，整个台阵的 TT 互相关合不成一个波束。
- 全台阵一起转了方向时，`swant orient` 看不出来，请核对仪器的布设方向。
- 短路径上仍留有一些瑞雷波：两种波一样强时，2 个波长处最多使 c 偏约 0.6 %，瑞雷波更强时偏得更多。在意时把 `disp.min_wavelengths` 提到 4（[方法第 5b 节](../methods/5b_love_waves.zh.md)）。
- 波长相同时，Love 波感应的深度比瑞雷波浅。用自己的起始模型时，反演的准确度比瑞雷波差得多：合成测线上误差中位数 6.4 %（瑞雷波 5.7 %），有宽的慢盆地的面阵上 11.2 %（瑞雷波 4.5 %）（[方法第 6 节](../methods/6_inversion.zh.md#love-波)）。

## 相关页面

- 示例：[Love 波和 Vsh](../examples/love.zh.md)
- 原理：[方法第 5b 节](../methods/5b_love_waves.zh.md)
- 设置：[参数](../parameters.zh.md#data)
- 把两种波合在一起：[联合反演](joint_inversion.zh.md)
