# 清洗记录

中文 | [English](1_clean.md)

```bash
swant clean -c my.yaml
```

这一步把记录和台站对应起来，按 UTC 日放到统一的时间网格上，去掉零漂，需要时去仪器响应，再降低采样率。缺数的地方保持空缺。

## 看台站

`figures/stations.png` 画出台站表里的所有台站。实心三角有清洗后的数据，空心圆没有用上。

![台站分布图](../figures/tutorial/stations.png)

- 台站位置不对：改正台站表里的坐标。
- 台站没有用上：`log.txt` 写明了原因，例如代码对不上，或者记录读不出来。

## 看时间

| `data/` 里的文件 | 看什么 |
|---|---|
| `availability.csv` | 每个台每天有多少小时有效数据 |
| `record_index.csv` | 每段记录的起止时间，时钟错误在这里能看出来 |

可以用 `data.start_date` 和 `data.end_date` 缩短时段，用 `data.exclude_stations` 去掉有问题的台站。

记录怎样处理见[方法 2](../methods/2_cleaning.zh.md)。下一步：[互相关与叠加](2_correlate.zh.md)；测 Love 波时先[检查方位角](../howto/azimuths.zh.md)。
