# 常见报错

中文 | [English](troubleshooting.md)

程序显示什么、为什么、怎么办。`…` 代表你这次运行里的名字和数字。提示会显示在屏幕上，也写在那一步 `log.txt` 的末尾。这里查不到时，带上这个日志[提一个 issue](https://github.com/Shubin-Wei/SWANT/issues)。

## 任何一步

### 设置名不认识

```text
unknown key '…'
```

**为什么。** 配置里有个键拼错了，或者放错了小节。提示里会给出最接近的名字。

**怎么办。** 改正即可，全部的键见[参数](parameters.zh.md)。

### 前面的步骤需要重跑

```text
… changed since `swant …` ran: … again
```

**为什么。** 改过的设置或输入文件是前面某一步用过的，那一步的结果与现在的配置对不上了。

**怎么办。** 重跑提示里写的那一步，再依次重跑后面各步。哪项设置属于哪一步，见[从哪一步重跑](commands.zh.md#从哪一步重跑)。

### 图没有画成

```text
the results are complete, the figures are not (…): `swant figures -c … --steps …` draws them without computing again
```

**为什么。** 这一步的结果已全部写完，之后有一张或几张图画的时候出错，例如内存或磁盘空间不足。其余的图照常画出，没画成的在日志里逐张写明（`not drawn`）。命令以退出码 3 结束。

**怎么办。** 不用重新计算，后面的步骤可以照常运行。`log.txt` 末尾有完整的报错；解决原因后运行 `swant figures -c my.yaml --steps`，后面写上这一步的名字。

### 前一步没有跑完

```text
the last `swant …` did not finish (…): … again
```

**为什么。** 那一步被中断了，或者出错退出，结果可能不完整。

**怎么办。** 看它的 `log.txt` 末尾，解决原因后重跑。`swant clean` 和 `swant cc` 会接着已完成的日期往下做。

### 结果目录正在使用

```text
… is in use by another run: …. Wait until it ends, or stop it, and start again
```

**为什么。** 另一个运行正在写这个目录，或者正在读这一步要替换的结果。

**怎么办。** 等它结束。提示里有它的进程号（PID），用 `ps -p PID` 看是不是你自己的。详见[同时运行两次](commands.zh.md#同时运行两份)。

### 工作进程中途退出

```text
a worker process died: …
```

**为什么。** 写着 `signal SIGKILL` 时，多半是内存用完，被系统终止了。

**怎么办。** 用 `dmesg` 确认。如果是，把配置里的 `cores` 调小（每个进程各占一份内存），再重跑这一步。

## `swant init` 和 `swant clean`

### 配置文件已经存在

```text
… exists: swant init writes a new file; give another name or remove it
```

**为什么。** `swant init` 不覆盖已有的配置。

**怎么办。** 用 `-o` 换一个名字，或者直接编辑已有的文件。

### 台站表的编码不对

```text
… is not in UTF-8: save it again in that encoding (Excel: CSV UTF-8)
```

**为什么。** 台站表用了其他编码，例如中文 Excel 默认的 CSV 格式（GBK）。

**怎么办。** 在 Excel 中另存为“CSV UTF-8（逗号分隔）”，或运行 `iconv -f GBK -t UTF-8 旧文件 > 新文件`。

### 记录与台站表对不上

```text
fewer than two stations of the table have … records
```

**为什么。** 台站表里的台网、台站代码与记录头段里的不同，或者通道的写法一个也没匹配上。提示里列出了找到的通道。

**怎么办。** 用 `python -c "import obspy; print(obspy.read('文件', headonly=True))"` 查看代码，改正台站表或 `data.channel`（`swant init` 的 `--channel`）。

### 没有两个台同时记录

```text
no two stations recorded together for 3 hours
```

**为什么。** 台站是轮流布设的，或者有的时钟不对。

**怎么办。** 查看 `1_clean/data/record_index.csv` 的 `start_utc` 和 `end_utc`。时钟没有问题的话，就需要两台有更长的共同记录时间。

### 频带太窄

```text
the suggested band …-… Hz is too narrow
```

**为什么。** 最低频率由最长的台对决定，最高频率由采样率决定。台阵小、快端速度又大，或者采样率太低时，两者之间就没有频带了。

**怎么办。** 用 `--velocity 慢 快` 给出当地的速度：快端小一些，频带下边缘就低一些。仍然不行，说明这个台阵对这批记录来说太小。

### 采样率不合适

```text
sampling rates not a whole multiple of clean.fs_hz = … Hz (swant clean only decimates): …
```

**为什么。** SWANT 先低通，再每隔几个点取一个，不做插值。

**怎么办。** 把 `clean.fs_hz` 设成能整除所有原始采样率的数（200 和 250 Hz 的记录可用 50、25 或 10），或者用 `data.exclude_stations` 去掉提示里的台站。

### 重叠的记录不一致

```text
… conflicting overlaps …
```

**为什么。** 两个文件在同一时间的采样值不同，例如两台仪器用了同一个台名。

**怎么办。** 比较这个台这一天的文件，把错的一个从数据目录里拿走。不处理时，这段时间按缺数据对待。

### 水平通道没有方位角

```text
the direction of these horizontal channels is not known: …
```

**为什么。** 以 1、2 结尾的通道本身不说明指向哪里。

**怎么办。** 把方位角写进 StationXML 文件（[怎样写](files.zh.md#只有方位角没有响应)），再填到 `data.response`。

## `swant cc`

### 分段对最大时延来说太短

```text
cc.segment_s … s is not longer than 2 x cc.maxlag_s
```

**为什么。** 一段记录的互相关，时延最多只到段长的一半。

**怎么办。** 加大 `cc.segment_s` 或减小 `cc.maxlag_s`。`swant init` 取时延的 2.5 倍（[规则](init_rules.zh.md#时延与分段长度)）。

### 频带超出采样率的上限

```text
cc.fmax_hz … Hz is above 0.4 x … = … Hz
```

**为什么。** 降采样之前的滤波器已经把这些频率滤掉了。

**怎么办。** 降低 `cc.fmax_hz`；或者提高 `clean.fs_hz`，重跑 `swant clean`。

### 有窄的谱线

```text
WARNING: … narrowband spectral line(s) detected in the unnotched stack; inspect data/spectral_lines.csv
```

**为什么。** 机器或电子设备在固定频率上产生干扰，在互相关里表现为各个时延上重复出现的条纹。

**怎么办。** 日志写明了每条谱线。它们在要用的周期上影响互相关时，把日志里的 `[中心频率, 半宽]` 列表抄进 `cc.notch_hz`，重跑 `swant cc`。

### 相位约定对不上

```text
WARNING: correlations.convention is … but the data look like …
```

**为什么。** 只在读入别的程序算的互相关时出现：文件里存的似乎不是你写明的那一种。

**怎么办。** 核对文件是怎样算出来的，改正 `correlations.convention`，重跑 `swant cc`（[详见](features/data.zh.md#现成的互相关)）。

## `swant disp`

### 子叠加太少

```text
… sub-stacks: the jackknife needs at least 3
```

**为什么。** 速度的误差要靠比较至少三段时间的结果得到。

**怎么办。** 把 `cc.substack_hours` 改短（24 的约数），重跑 `swant cc`。记录实在太短时，可设 `disp.max_jackknife_rel: null`，只测速度，不给误差。

### F-J 谱上拾取不到参考曲线

```text
the F-J spectrum gave … picks; at least 3 are needed for a reference curve
```

**为什么。** 在给定的速度范围和频带里看不到脊。

**怎么办。** 先看[互相关随距离的图](tutorials/regional.zh.md#互相关)：图上没有到时，就需要更多天的记录或换频带；有到时，就放宽 `data.velocity_range_kms` 或 `disp.fj_band_hz`，或[自己给参考曲线](features/dispersion.zh.md#参考曲线)。

### 参考曲线随频率上升

```text
WARNING: the reference phase velocity rises with frequency at …
```

**为什么。** 真实地层的相速度很少这样。多半是脊不清楚的地方拾取到了零散的峰，或者跳到了高阶模式。

**怎么办。** 看 [F-J 谱](features/dispersion.zh.md#参考曲线)。把 `disp.fj_band_hz` 限制在脊清楚的频段，或在脊上给[引导点](features/dispersion.zh.md#参考曲线)。脊在哪个频率结束，就测到哪个频率：再往上，整周数无从确定。

### 参考曲线与群速度不符

```text
WARNING: …; more than allowed at …, where the reference may be on another mode or off the ridge
```

**为什么。** 由测得的群速度推出的相速度曲线，形状与参考曲线不同。

**怎么办。** 两条曲线都在 `3_disp/data/reference_check.csv` 里。在 F-J 谱上看提示里那几个频率，参考曲线是否还沿着脊走（[原理](manual/4_array_spectrum.zh.md)）。

### 测线的空间假频

```text
WARNING: stations … km apart along the line: the F-J spectrum is spatially aliased above
```

**为什么。** 高于这个频率时，半个波长比台间距还短，真的脊旁边会出现假的脊。

**怎么办。** 黑线在那里离开了真的脊时，把 `disp.fj_band_hz` 的上端设到这个频率以下。

### 正负时延不一致

```text
WARNING: the positive and the negative lags differ by a quarter of a cycle or more for over …
```

**为什么。** 其中一侧有与直达波一样强的其他波，或者没有直达波。

**怎么办。** 面阵：看 `noise_direction.png`，噪声只来自一个方向时，属于后一种；前一种情况要[找台阵附近的源](features/correlation.zh.md#台阵附近的噪声源)。测线：比较 `ccf_image.png` 的左右两支，一支明显较弱时，属于后一种。

两种情况都可以用 `inv.band_hz` 去掉这些频率。如果两段台对之和的检查（`two_leg_check.csv`）中相差半周以上的比例很小，可以先保留，再看反演的残差（[背景](limits.zh.md#速度的误差)）。

## `swant inv` 及以后各步

### 周期或台对太少

```text
only … periods of the inversion grid have … pairs: too few for a 1-D model
```

**为什么。** 质量控制之后，`inv.band_hz` 里剩下的速度太少。反演大约每五个测量频率只取一个（1、1.5、2、3、4、5、7.5 × 10^k Hz 和频带两端），所以频散图上点很多，反演用到的也可能只有一两个。提示的后半段列出了所考虑的各频率有多少台对。

**怎么办。** 看 `3_disp/log.txt` 里主要的剔除原因（[各是什么意思](files.zh.md#值被剔除的原因)）；如果是 `inv.band_hz` 切掉了好的值，就放宽它。`inv.data: both` 会把另一种速度也用上。

### 反演没有收敛

```text
NOT CONVERGED: …
```

**为什么。** 这一行后面写着原因：迭代次数用完了，没有哪次更新还能降低目标函数，或者 Vs 的上下限不允许再更新。

**怎么办。** 次数用完：加大 `inv.iterations`。卡在上下限：放宽 `inv.vs_min_kms` 和 `inv.vs_max_kms`。更新不再起作用：在 `residuals.png` 上找始终拟合不好的周期（[迭代怎样结束](manual/6_inversion.zh.md)）。

### 棋盘的格子太小

```text
swant checker --size … km: at least twice the grid spacing of swant inv
```

**为什么。** 更小的格子在模型节点上表示不出来。

**怎么办。** 取大一些的 `--size`；间距写在提示里，也在 `4_inv/log.txt` 里。

### 地图没有地形底图

```text
relief … not available (…): … drawn without relief
```

**为什么。** GMT 没有取到高程数据，通常是因为电脑不能上网。其他结果不受影响。

**怎么办。** 在 `plots.relief` 里写一个网格文件，或设为 `null`，再用 `swant figures -c my.yaml` 重画。
