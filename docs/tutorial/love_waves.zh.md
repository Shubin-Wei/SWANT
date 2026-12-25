# Love 波（选做）

中文 | [English](love_waves.md)

台站有两个水平通道时，还可以测 Love 波。瑞雷波和 Love 波分两次运行，各用一个配置和一个输出目录，原始记录和台站表相同。

```bash
swant init -o my_love.yaml --raw raw --stations stations.txt --out output_love --wave love
```

然后用 `-c my_love.yaml` 运行第 1 至 3 步。第 1 步之后先运行 `swant orient -c my_love.yaml`：它列出方位角与其他台不一致、两个通道接反或有死道的台站。对照野外记录改正后再往下做（[方法第 5b 节](../methods/5b_love_waves.zh.md#检查方位角swant-orient)）。与瑞雷波不同之处：

- **通道**：`data.horizontal_channels` 给出两个通道的代码（默认 `*[N1]` 和 `*[E2]`；其他代码用 `--horizontal FIRST SECOND`，如 `--horizontal "DPN" "DPE"`）。以 N、E 结尾的通道视为北、东向。以 1、2 结尾的通道需要方位角，来自 `--response` 给出的 StationXML 或 SAC 头段 `cmpaz`；没有时 `swant clean` 停止并列出台站。全台阵一起转了方向时，`swant orient` 看不出来，请核对仪器的布设方向。
- **`2_cc`**：图中为横向分量的互相关。`stack.h5` 中 `ccf` 为横向，`ccf_rr` 为径向。短台距处仍留有一些瑞雷波能量。没有 `noise_direction.png`。
- **`3_disp`**：F-J 谱同时使用两个分量，去除了瑞雷波，谱上的脊是 Love 波各阶模式。不能用 `disp.direction_correction`。引导点、频带和质控设置按[第 3 步](3_dispersion.zh.md)的办法，根据 Love 波的图选择：Love 波的速度和适用频带与瑞雷波不同。

从数据中心下载时，`swant download ... --wave love` 取得两个水平通道和含方位角的响应。依据见[方法第 5b 节](../methods/5b_love_waves.zh.md)。

Love 波走时用 `swant inv -c my_love.yaml` 反演，得到 Vsh。同一台阵已经反演过瑞雷波时，用它的起始模型和深度（[方法第 6 节](../methods/6_inversion.zh.md#love-波)）。要把两种波合在一起，接着做[联合反演](joint_inversion.zh.md)。
