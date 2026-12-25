# 检查水平通道的方位

中文 | [English](azimuths.md)

## 做什么

`swant orient` 比较相邻台站的水平分量记录，找出方位角与其他台不一致、两个通道接反或有死道的仪器。它不改动任何东西。

## 什么时候用，什么时候不用

- 每次做 [Love 波](love_waves.zh.md)之前，以及[联合反演](joint_inversion.zh.md)之前。
- 只有垂直分量时用不着。台站太稀、频带里没有波长超过台间距 2.6 倍的波时也给不出结果，会显示 `too few stations near`。

## 怎么跑

```bash
swant orient -c my.yaml
```

在 `swant clean` 之后运行，一天的数据就够。它写出 `5_orientation/data/orientation.csv` 和一张图。

## 看哪张图，怎样判断

`turn_deg` 应加到填写的方位角上。`check` 列出需要查看的台站：

| `check` | 含义 |
|---|---|
| `turned` | 偏差大于 10° 且大于误差的两倍，邻近台站没有这样的偏差 |
| `turned like its neighbours` | 一片台站都偏：同一个施工组，或者地下差异、局部噪声源，而不是仪器本身 |
| `reversed` | 两个通道接反，或其中一个极性相反 |
| `one channel weak or dead` | 不要使用该台 |
| `too few stations near` | 无法判断 |

修改方位角之前先查野外记录；改正后的值写入 [StationXML 文件](../files.zh.md#只有方位角没有响应)，再重新运行 `swant clean`。图 (c) 中的乘积应当与 J₀ 相符。

## 局限

- 全台阵一起偏转（例如忘了加磁偏角）看不出来，需要一个方位已知的台站，或地震的 P 波。
- 需要低频，其波长须大于到几个邻台距离的 2.6 倍。给出 `data.response` 时记录按互相关频带滤波；误差大时，应先调低 `cc.fmin_hz` 再运行 `swant clean`。
- 台阵内部的噪声源使运动方向绕着它转。它在 3 km 处的强度为其余波总和的一半、且各频率都如此时，误差可达 10°；强度相等时结果不可用。这时应换用别的日期或较安静的时段。

## 相关页面

- 示例：[Love 波和 Vsh](../examples/love.zh.md)
- 原理和检验：[方法第 5b 节](../methods/5b_love_waves.zh.md#由噪声求方位角swant-orient)
- 把方位角写进 StationXML 文件：[输入文件](../files.zh.md#只有方位角没有响应)
