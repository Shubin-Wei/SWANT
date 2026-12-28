# 现成频散

中文 | [English](existing_dispersion.md)

可使用已接受的基阶台对频散，包括地震双台法测得的长周期频散。台站表提供位置。例如填写配置文件：

```yaml
output_dir: output
data:
  station_file: stations.txt
  velocity_range_kms: [2.5, 4.5]
dispersion:
  file: dispersion_input.csv
```

## 命令

```bash
swant disp -c my.yaml
swant inv -c my.yaml
```

Love 波用 `data.wave: love`，只有群速度用 `inv.data: group`。DSurfTomo 数据填 `dispersion.file: surfdata.dat`；周期表来自同目录的 DSurfTomo.in（或 `dispersion.control_file`）。

将按空白分隔的台名 1、台名 2、周期、相速度（km/s）表转为 CSV：

```python
import csv

with open("curves.txt") as src, open("dispersion_input.csv", "w") as out:
    writer = csv.writer(out)
    writer.writerow(["sta1", "sta2", "period_s", "c_kms"])
    writer.writerows(line.split() for line in src if line.strip())
```

## 说明

- 输入文件放在输出目录之外。原生测量网格上的标准 SWANT CSV 回读时沿用原来的周期选择；简单 CSV 或 DSurfTomo 文件保留给定周期，受已有最少路径数和 60 个周期上限约束。
- 把较长周期频散与噪声频散合并时，照常完成上游步骤，设 `dispersion.merge: true`。同台对、同周期和同速度类型的值取平均；日志写出有符号差值（中位数、标准差和对数）。其余周期保留，不插值、不外推。`3_disp/figures/dispersion.png` 用不同颜色区分来源，并画出合并后的中位值。
- 两个来源的距离约定、波型、单位、模式识别应一致。输入频散的质控由其来源负责。见[局限](../limits.zh.md#读入频散)。

[参数](../parameters.zh.md#dispersion现成的台对频散) · [文件](../files.zh.md#现成的台对频散)
