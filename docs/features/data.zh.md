# 数据

中文 | [English](data.md)

## 下载公开记录

记录存放在 FDSN 数据中心时，用 `swant download` 下载。它保存连续记录、仪器响应和 `swant init` 可以直接读取的台站表。

```bash
swant download -o ta --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ --list
```

`--list` 只列出台站和估计的数据量，去掉它才开始下载。`--wave love` 下载两个水平分量，`--provider` 指定数据中心。全部选项见[命令](../commands.zh.md#swant-download)。

:::{note}
下载中断后重复同一条命令即可，已完整的文件会保留。如果某个数据中心限制请求次数或停止服务，SWANT 不再向它发送请求，继续从其他中心下载，结束时给出提示。过一段时间再重复命令，下载其余部分。
:::

## 现成的互相关

数据集提供的是互相关函数而不是连续记录时使用。`swant cc` 从 SAC 文件读取，每个台对一个文件，不需要运行 `swant clean`。

```bash
swant init -o my.yaml --correlations sac --stations stations.txt --out output
swant cc   -c my.yaml
swant disp -c my.yaml
swant inv  -c my.yaml
```

按数据说明，在 `my.yaml` 中写明文件里存的是什么：

```yaml
correlations:
  convention: minus_dC/dt       # C、minus_C、dC/dt 或 minus_dC/dt
```

`C` 是互相关函数，`minus_dC/dt` 是经验格林函数。对于 Love 波，加上 `--wave love`，用 `--correlations` 给出切向互相关，在 `correlations.folder_rr` 中给出径向互相关。需要的头段变量见[输入文件](../files.zh.md#现成的互相关)。

:::{warning}
约定填错会使所有走时偏移四分之一或半个周期，而频散曲线看起来仍然光滑。`swant cc` 会用数据检查约定，不一致时给出 `WARNING`。
:::

## 现成的频散

已经测得台站之间的相速度或群速度时使用，例如由地震测得的长周期频散。

```yaml
dispersion:
  file: curves.csv              # 列名 sta1、sta2、period_s，以及 c_kms（相速度）或 u_kms（群速度）
```

```bash
swant disp -c my.yaml
swant inv  -c my.yaml
```

`file` 也可以是 DSurfTomo 的 `surfdata.dat`，同一文件夹中需有 `DSurfTomo.in`。只有群速度时设 `inv.data: group`。设 `dispersion.merge: true` 时，与 SWANT 由噪声测得的值合并；同一台对、同一周期两者都有时取平均，差别写在 `log.txt` 中。

:::{note}
文件中应当是整周数正确的基阶频散。没有波形，SWANT 无法检查这一点。
:::

## 水平分量的方位

测量 Love 波之前使用。`swant orient` 比较相邻台站的水平分量记录，找出方位偏转、分量接反或有故障的仪器。

```bash
swant orient -c love.yaml       # 在 swant clean 之后
```

![地图上各台北向分量的方向](../figures/anisotropy/orientation.svg)

*各台北向分量所指的方向，相对于多数台站。92 个台站，三个月。*

`output/5_orientation/data/orientation.csv` 列出每个台站的偏差（`turn_deg`，顺时针为正）和误差，并在 `check` 一列注明需要核对的情况：`turned`（偏转）、`turned like its neighbours`（与相邻台一起偏转）、`reversed`（接反）、`one channel weak or dead`（一个分量很弱或没有信号）、`too few stations near`（附近台站太少）。

出现偏差时：

1. 先与野外记录核对；如果记录到地震，再与 P 波的偏振方向核对，以 P 波为准。
2. 偏差得到证实后，用 [StationXML 文件](../files.zh.md#只有方位角没有响应)给出正确的方位，重新运行 `swant clean`。
3. 只偏 10–15° 的台站应当核对，但不要仅凭这一结果修正。

:::{note}
结果是相对的。所有台站共同的偏差（例如漏改磁偏角）看不出来。相邻台站比较的方法依据 Grigoli 等（2012，[doi:10.1111/j.1365-246X.2011.05316.x](https://doi.org/10.1111/j.1365-246X.2011.05316.x)），10° 的界限是 SWANT 的约定。
:::

## 台站时钟

怀疑某些台站的时钟有误时使用，例如 GPS 曾经失锁。时钟误差会使正、负时延上的面波向相反方向移动。

```bash
swant clock -c my.yaml          # 在 swant cc 之后
```

![各台时钟偏差随时间的变化](../figures/features/clocks.svg)

*36 个台站 30 天的合成记录，其中一台有固定偏差，一台漂移，一台跳变。上：各台各时间窗的偏差。下：同样的结果画成曲线，彩色为有误差的台站。*

`output/5_clock/data/stations.csv` 给出每个台站的偏差和变化范围，并在 `check` 中注明：`offset`（固定偏差）、`drift/jump`（漂移或跳变）、`uneven noise`（噪声不均匀）或 `unmeasurable`（无法测量）。`offset_s` 为正表示时间标记偏早。这个命令不改动数据：需要自行修正记录，或去掉这些台站或日期。

:::{note}
偏差是相对于全台阵中位数的。如果噪声主要来自一侧，到时也会移动，这时只报告随时间的变化，固定偏差留空。
:::

## 有问题的日期

`swant cc` 把每个台站每一天的互相关函数与其余各天的叠加结果比较。`output/2_cc/data/station_days.csv` 给出相似度（1 为完全相同），`log.txt` 列出最低的几个。程序不会自动去掉任何数据。

查看这些台站和日期的记录，需要时用 `data.exclude_stations` 去掉台站，或缩短时间范围（`data.start_date`、`data.end_date`），再运行 `swant cc`。

:::{note}
当天噪声较弱时，相似度也会偏低。每天都存在的错误，例如极性接反，看不出来。
:::
