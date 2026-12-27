# 2. 清洗记录

中文 | [English](clean.md)

`swant clean` 把各台每天的记录放到同一个时间网格上，去掉仪器响应，需要时降低采样率。缺数的地方保持空缺。

```bash
swant clean -c yellowstone.yaml
```

92 个台、92 天，12 个核约 3 分钟。结果在 `output/1_clean/`。

![几个台站清洗后记录的频谱随时间的变化](../figures/tutorial/spectrogram.svg)

*清洗后地面速度的功率谱密度（PSD，相对 1 (m/s)²/Hz 的分贝数）随时间的变化，三行依次为噪声最低、居中和最高的台站。某一行提前结束，表示该台之后没有数据。*

约 0.05–0.3 Hz 的横带是海浪产生的地脉动，每天都有，是后面各步所用信号中最强的部分。竖直的短条纹是地震，互相关时会降低它们的权重。某一行与其他台都不同，说明这个台有问题，用 `data.exclude_stations` 去掉。

![清洗前后的频谱](../figures/tutorial/spectra.svg)

*一个台站清洗前后的频谱，各以自己在频带内的中位数为 0 dB：只比较形状，不比较高低。*

清洗后，仪器响应的影响已经去掉，频谱到新采样率的 0.4 倍为止。

`output/1_clean/data/availability.csv` 列出每个台每天有多少小时的数据。台站表里的台没有用上时，`log.txt` 写明原因。

原理见[手册](../manual/2_cleaning.zh.md)。下一步：[互相关](correlate.zh.md)。
