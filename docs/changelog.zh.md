# 更新记录

中文 | [English](changelog.md)

这里只写使用者关心的：新增了什么，哪些改动会改变数值，升级时要做什么。完整清单见[发布说明](https://github.com/Shubin-Wei/SWANT/releases)。`swant --version` 显示你用的版本。

升级之后，某一步读到其他版本算的结果时会写明。写论文需要全部数值出自同一版本时，从 `swant clean` 重新开始。

## 尚未发布

**新增**

- `inv.travel_times: waves`：相位走时按有限波长的波计算，不用射线（[什么时候有用](howto/wave_travel_times.zh.md)）。`swant checker --waves` 用这样的走时检验射线反演。
- `data.topography`：路径沿地面走，不再是海平面上的直线（[地形](howto/topography.zh.md)）。
- `swant orient`：把各台水平通道的方位角相互核对（[方位角](howto/azimuths.zh.md)）。
- `disp.higher_mode_model`：从速度里去掉第一高阶模式造成的偏差（[高阶模式](howto/higher_mode.zh.md)）。
- `inv.qs`：从 Vs 里去掉衰减造成的频散（[衰减](howto/attenuation.zh.md)）。
- `swant resolution --errors`：走时误差带来的 Vs 标准差。
- `swant joint` 写出 Vsh/Vsv 来自哪些深度。
- `swant disp` 会指出正负时延不一致的频率。

**改动**

- 更新不再降低目标函数时，反演随即结束，迭代次数通常比以前少。
- 原始记录和互相关文件在读入之后又被改动，后面的步骤会发现。
- 后面的步骤不再需要原始记录。
- Vs 不超过 6.8 km/s，再快就超出 Brocher（2005）公式的范围。更快的模型（例如误用 m/s）会报错；以前程序会一直算下去，停不下来。

## 4.0.0（2026-12-24）

程序改名为 SWANT，原名 `lant`。

**从 `lant` 升级**

- 先卸载旧的程序包：`pip uninstall lant`。再用 `environment.yml` 新建环境，环境名现在是 `swant`。
- 用 `git pull` 更新的，要删掉编译文件 `swant/**/*.nbi` 和 `swant/**/*.nbc`。
- 命令是 `swant`，环境变量是 `SWANT_RELIEF`。这一版里 `lant` 还能运行，并会提示新的命令。
- 在旧版本的结果上再运行 `swant clean`，全部日期会重做。

**新增**

- [Love 波](howto/love_waves.zh.md)，以及与瑞雷波的[联合反演](howto/joint_inversion.zh.md)，得到径向各向异性。
- [单个周期的速度分布图](howto/velocity_maps.zh.md)、[找局部噪声源](howto/noise_sources.zh.md)，可以读入[别的程序算的互相关](howto/existing_correlations.zh.md)。
- [噪声不均匀的校正](howto/noise_direction.zh.md)，用群速度核对参考曲线。
- `swant figures` 只重画图，不重新计算；[Python 函数](api.zh.md)。

**改动**

- 反演默认最多迭代 20 次（原来 6 次），日志写明是否收敛。
- `swant lcurve` 只在曲线有拐角时才推荐权重。

**改正**

- 改动 `data.array`、起始模型文件或互相关的来源之后，旧结果仍被使用。

## 3.11.0（2026-12-22）

- 新增 `swant download`（[公开数据中心](howto/download.zh.md)）、`swant resolution`（[平均核](howto/averaging_kernels.zh.md)）；测线的每一段有自己的参考曲线。
- `noise_direction.png` 改为显示噪声的波束能量。
- 改正：短路径在频带两端偏慢 1.4–1.9 %。**测量值和模型会变。**

## 3.10.0（2026-12-20）

- `init` 的 `--velocity` 可以不写。

## 3.9.0（2026-12-20）

- 去掉了大部分整周数错误：与该频率的平滑速度图不符的值会被剔除。**接受的相速度变少，差半周的值大大减少。**
- 测线的棋盘取四种图案位置的平均。
- 改正：核数很多时 `clean` 可能崩溃。

## 3.8.0（2026-12-19）

- `cc` 会找出窄的谱线并给出陷波建议（`ccf_spectrum.png`）；`disp` 标出每个引导点落到了哪个峰；`clean` 写明哪些台站没有用上以及原因。

## 3.7.0（2026-12-19）

- 反演的平滑不再随网格间距变化，`inv.weight` 默认 0.15。**模型会变。**
- 改正：参考曲线在拾取点的末端可能出现没有意义的值。

## 3.6.0（2026-12-18）

- 舍去分段和白化的规则更新；相位测量遇到整周跳变即停止。**互相关和速度会变。**
- 新增 `inv.vp_vs_ratio`，即固定的 Vp/Vs。

## 3.5.0（2026-12-17）

- 稳健叠加、改进的 F-J 谱（MFJ），反演改用相对残差和无量纲的权重。**更早版本的 `inv.weight` 不能沿用。** 反演速度约为原来的四倍。

## 3.4.0 至 3.4.2（2026-12-10 至 12-12）

- 几轮审查后的改正：改了设置后仍用到旧结果，棋盘错了一个节点。**测量值和模型会变。**
- 新增 `lcurve`，即平滑权重的 L 曲线。

## 3.3.0 至 3.3.2（2026-12-09）

- `disp.snr_min` 由 5 改为 10。在合成检验里，接受的相速度中偏差达到半个周期的，由约 7 % 降到不足 1 %。
- 新增两个可以直接运行的示例，以及在合成数据上的精度。

## 3.0.0 至 3.2.0（2026-11-27 至 12-08）

- 重写为每步一个命令，看过结果再做下一步。3.1 增加了 `clean` 和群速度；从 3.2 起，每步的文件夹里是图、`params.yaml` 和 `log.txt`，其他结果都在 `data/`。不能读 2.x 的项目。

## 1.5.0 至 2.0.2（2026-11-11 至 11-16）

- 最早公开的版本；从 2.0.0 起全部用 Python。
