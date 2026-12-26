# 检查水平通道的方位

中文 | [English](azimuths.md)

`swant orient` 比较相邻台站的水平分量记录，找出方位角与其他台不一致、两个通道接反或有死道的仪器。它只报告，不改动任何东西。

**用在哪一步：** `swant clean` 之后、`swant cc` 之前，只用于 Love 波。

## 什么时候用

每次做 [Love 波](../tutorial/love.zh.md)之前，也就是[联合反演](../tutorial/joint.zh.md)之前。

## 怎么跑

在 `swant clean` 之后运行，一天的记录就够：

```bash
swant orient -c my.yaml
```

## 看结果

`5_orientation/data/orientation.csv` 每个台站一行。`turn_deg` 是应加到所填方位角上的角度，`check` 列出需要查看的情况：

| `check` | 含义 |
|---|---|
| `turned` | 偏差大于 10° 且大于误差的两倍，邻近台站没有这样的偏差 |
| `turned like its neighbours` | 一片台站都偏：同一个施工组、地下差异，或局部噪声源 |
| `reversed` | 两个通道接反，或其中一个极性相反 |
| `one channel weak or dead` | 不要使用该台 |
| `too few stations near` | 无法判断 |

图 (c) 中的乘积应当与 J₀ 相符。

修改方位角之前先查野外记录。改正后的值写入 [StationXML 文件](../files.zh.md#只有方位角没有响应)，再重新运行 `swant clean`。

[Love 波教程](../tutorial/love.zh.md)的 36 个台方位都正确，`turn_deg` 最大 2.6°，半数在 0.5° 以内，没有台站被标出。

## 注意

- 全台阵一起偏转（例如忘了加磁偏角）时，台站之间互相比较看不出来，需要一个方位已知的台站或地震的 P 波。
- 这个方法需要波长大于到几个邻台距离 2.6 倍的波。误差大时，调低 `cc.fmin_hz` 后重跑 `swant clean`。
- 台阵内部有强噪声源时，运动方向会绕着它转。这时换用别的日期或较安静的时段。

## 相关页面

- 方法：[方法第 5b 节](../methods/5b_love_waves.zh.md#由噪声求方位角swant-orient)
