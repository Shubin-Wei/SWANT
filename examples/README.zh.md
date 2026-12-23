# 示例

中文 | [English](README.md)

两个合成数据示例：面阵（`areal/`，100 个台：间距 1.5 km 的 10 × 10 网格，每个节点随机移动）和测线（`line/`，81 个台，间距 0.20 km）。从仓库根目录运行（输出为工作目录中的 `figures/`、`part1/output/`、`part2/output/`）：

```bash
bash examples/areal/run.sh /path/to/work_areal 8
bash examples/line/run.sh  /path/to/work_line  8
```

为原始记录、处理结果和临时文件准备数 GB 磁盘空间，按 init 的估计核对。核数参数控制波形生成及后续处理，脚本中 init 使用 auto。

每次运行还在工作文件夹里写 `score.txt`：测量（第二部分还有反演和棋盘）相对已知答案的精度，由 `scripts/score.py` 计算；[方法第 9 节](../docs/methods.zh.md#9-合成数据上的准确度)的表就是这些数字。

`example.yaml` 是教程引用的带注释配置范例。

## 两部分

每个示例分两部分：在层状模型上计算噪声记录，在带三维构造的模型上直接合成路径互相关，以降低模拟成本。

- **第一部分，层状模型**（速度只随深度变，`scripts/models.txt`，深至 3.2 km）：点源在台阵半径 3 倍的圆盘内均匀分布，模拟 48 小时垂向噪声记录（`scripts/make_waveforms.py`，另加局部噪声、毛刺、缺数和一个无记录的台），然后 `swant init`、`clean`、`cc`、`disp`。展示从原始记录到频散曲线的各步，并与真实曲线对比。
- **第二部分，带构造的模型**（`scripts/model3d.py`：深至 0.6 km、慢 30 % 的盆地，深至 1.8 km、慢 20 % 的倾斜断裂带，0.6–1.6 km 深、快 15 % 的隐伏岩体）：穿过它的记录需要三维波场模拟，因此按理论直接算出同样台对的互相关（`scripts/make_ccfs.py`，噪声来自各个方向），然后 `swant disp`、`inv`、`checker --size 2.5`。展示反演结果与真实模型的对比。

脚本初始化时指定 0.8–3.4 km/s 的先验相速度范围。其他与 init 建议值不同的设置在各自的 `settings.yaml` 中（均设 `plots.relief: null`）。面阵：`inv.weight: 1.0` 取 `swant lcurve` 弯折最尖处（159°，不够拐角标准，图上不标），`disp.fj_points` 保持 `null`；测线：`disp.snr_min: 5`，`inv.grid_km: 0.4`（台间距的两倍），`inv.weight: 0.5` 取 `swant lcurve` 的拐角。

## 五张图（`figures/`，由 `scripts/chain_figures.py` 画）

| 图 | 内容 |
|---|---|
| `1_setup.png` | (a) 第一部分第一小时的噪声源及其所在圆盘；(b) 第二部分的台站与构造 |
| `2_raw_records.png` | 第一部分：48 小时的原始记录、沿台阵 30 s 的记录、振幅谱 |
| `3_correlations.png` | 第一部分（`swant cc`）在两个频段的互相关随台距排列（叠加真实群速度到时），以及五个代表台距的实测与理论波形逐道对比（Pearson 相关系数 `r`） |
| `4_dispersion.png` | 实测与真值：第一部分每个台对的 `c`、`U` 与真实基阶曲线；第二部分每个台对每个频率的实测值对真值 |
| `5_inversion.png` | 第二部分：真实与恢复的 Vs 扰动（叠加真实异常边界与 `r`、斜率）及恢复的 2.5 km 棋盘（细线为输入的棋盘格）；扰动相对同一深度上构造以外的速度，真实图用真实模型的，恢复图用反演模型的 |
| `workflow.png` | 仅面阵：每一步做了什么，上排一个台对、下排所有台对（主 README 的流程图） |

工作文件夹里各步骤目录保留 SWANT 自己的图和日志（见[教程](../docs/tutorial.zh.md)）。

在之前的 8 核试算中，面阵约 40 分钟，测线约 20 分钟；实际耗时随机器和设置变化。

## 面阵精度对照图

![面阵示例的互相关](areal/figures/3_correlations.png)

*第一部分（`swant cc`）：两个频带的互相关随台距排列（叠加真实群速度到时），以及五个代表台距的实测与理论波形逐道对比（Pearson 相关系数 r）。*

![实测与真实频散](areal/figures/4_dispersion.png)

*实测相速度、群速度与真值对比。第一部分含台对中位数、F-J 参考及 L1 频段（第一高阶在互相关中不弱于基阶）；第二部分为每个台对、频率的测量值与真值（±10% 参考线）。*

![真实与恢复的模型](areal/figures/5_inversion.png)

*第二部分：三个深度上真实与恢复的 Vs 扰动（虚线为真实异常边界，SWANT 图上方为相关系数 r 与斜率），以及相同深度的 2.5 km 棋盘恢复图（细线为输入格）。精度统计见[方法第 9 节](../docs/methods.zh.md#9-合成数据上的准确度)。*
