# 水平通道的方位角

中文 | [English](azimuths.md)

测量 Love 波需要知道水平通道的方位角。`swant orient` 比较相邻台站的水平记录，找出装歪、接反或失效的仪器。它在 `swant clean` 之后运行，不改动数据。

![全部台站北向通道的实际方向](../figures/gallery/azimuths.svg)

*36 个台站各一个点，点的方向是北向通道相对于所给方位角的实际指向。为了演示检查效果，这里把 `SY.Q015` 的水平记录顺时针转了 35°：它标成红色并写出台名（`turn_deg = 34.8° ± 0.7°`，`turned`），其余 35 个台站集中在正上方。*

## 命令

```bash
swant orient -c my_love.yaml           # 在 swant clean 之后；一天的记录就够
```

结果表是 `output/5_orientation/data/orientation.csv`。`turn_deg` 是要加到所给方位角上的角度，`check` 标出需要核对的台站：

| `check` | 含义 |
|---|---|
| `turned` | 偏差大于 10° 且大于其误差的两倍，邻近台站没有 |
| `turned like its neighbours` | 一组台站一起偏 |
| `reversed` | 两个通道接反，或其中一个符号相反 |
| `one channel weak or dead` | 不要用这个台站 |
| `too few stations near` | 无法判断 |

先对照野外记录核实。没有野外记录时，标为 `turned` 的台站按 `turn_deg` 改正，这是现有的最好估计。`turned like its neighbours` 的一组台站，可能是附近噪声源或地下结构造成的，换几天的记录仍得到同样的角度时才改。

下面这段程序写出方位角表，再按[文件](../files.zh.md#只有方位角没有响应)一页生成 StationXML 文件；它假定原来都按通道指北处理：

```python
import csv

with open("azimuths.csv", "w") as out:
    out.write("network,station,longitude,latitude,azimuth\n")
    for r in csv.DictReader(open("output/5_orientation/data/orientation.csv")):
        turn = float(r["turn_deg"]) if r["check"] == "turned" else 0.0
        out.write("%s,%s,%s,%.1f\n" % (r["station"].replace(".", ",", 1), r["lon"], r["lat"], turn))
```

在 `data.response` 填上 StationXML 文件，把文件里没有的台站写进 `data.exclude_stations`，再运行一次 `swant clean`。

## 说明

- 整个台阵一起偏（例如忘了改磁偏角）看不出来，需要一个方位角已知的台站，或者用地震的 P 波。
- 波长要大于到几个邻近台站距离的 2.6 倍。误差大时，调低 `cc.fmin_hz`，再运行一次 `swant clean`。
- 台阵内有强噪声源时，它周围的运动方向会改变，应换用其他日期的记录。

[Love 波](love.zh.md) · [手册](../manual/5_dispersion.zh.md)
