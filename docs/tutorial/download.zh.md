# 1. 下载数据

中文 | [English](download.md)

教程用 USArray 流动台阵三个月的公开记录（台网 TA，[doi:10.7914/SN/TA](https://doi.org/10.7914/SN/TA)）给黄石一带的地壳成像：92 个台站，间距约 60–70 km，每秒一个采样。

```bash
swant download -o ta --start 2008-10-01 --end 2008-12-31 --network TA \
    --region -117.5 -107 41 47.5 --channel LHZ
```

共 1 GB，约十分钟。加上 `--list` 可以先看台站和数据量。下载后，`ta` 文件夹里有记录、仪器响应和台站表。下载中断时，重复这条命令，它只请求缺少的部分。

写配置文件：

```bash
swant init -o yellowstone.yaml --raw ta/waveforms --stations ta/stations.csv \
    --response ta/responses --out output
```

![教程所用台站和地形](../figures/tutorial/stations.svg)

*92 个台站，范围约 810 × 650 km，最长的台对相距 930 km。*

最长的台对决定最长能用多长的周期，也就决定了深度：两台至少要相距两个波长，而面波能反映三分之一到二分之一波长以内的深度。相邻台站的间距决定能分清多小的构造。

整个教程需要约 10 GB 磁盘空间。用自己的记录时，从[准备数据](../prepare.zh.md)开始。下载的全部选项见[命令](../commands.zh.md#swant-download)。
