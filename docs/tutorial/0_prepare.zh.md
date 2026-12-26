# 准备输入

中文 | [English](0_prepare.md)

`swant init` 读取记录和台站表，写出一份带建议值的配置文件。

## 记录和台站

记录是垂直分量的连续记录（做 [Love 波](love.zh.md)时用两个水平分量），ObsPy 能读的格式都行，目录结构不限。台站表要有表头，用逗号或空格分隔，也可以用 StationXML：

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

坐标以度为单位，高程以米为单位。代码要与记录头段一致。台站代码不重复时可以省略 `network`，`elevation` 可以不写。仪器中途搬动过的写法见[输入文件](../files.zh.md#台站表)。

## 写配置文件

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

| 选项 | 什么时候用 |
|---|---|
| `--wave love` | 测 Love 波；不写时测瑞雷波 |
| `--array line` | 台站排成一条线 |
| `--velocity 慢 快` | 知道当地的相速度范围（km/s） |
| `--channel "*Z"` | 记录里有多个通道 |
| `--response 文件` | 仪器型号不同，需要去仪器响应 |

不写 `--velocity` 时取 0.15–3.2 km/s，最长台对超过 100 km 时取 2.5–4.5 km/s。范围窄一些，互相关更短，后面各步也更快。

`swant init` 会显示日期、每天的台站数、各项建议值和所需的磁盘空间。

## 核对设置

第一次运行之前，打开 `my.yaml` 看下面几项，其他的先不用动。

| 设置 | 核对什么 |
|---|---|
| `data.start_date`、`data.end_date` | 这段时间里多数台站有记录；首尾两天都包含在内 |
| `data.velocity_range_kms` | 包含当地的面波速度 |
| `clean.fs_hz` | 降采样后的采样率，每个原始采样率都要是它的整数倍 |
| `cc.fmin_hz`、`cc.fmax_hz` | 想要的频带，上限不超过 `clean.fs_hz` 的 0.4 倍 |
| `cc.substack_hours` | 每个台对至少有三个子叠加；终端里有估计值 |
| `plots.relief` | 地图不要地形时设为 `null` |

文件里的相对路径从配置文件所在的目录算起。[`example.yaml`](../../examples/example.yaml) 是一份完整的配置，每项设置见[参数](../parameters.zh.md)，建议值怎么来的见 [`swant init` 怎样给出建议](../init_rules.zh.md)。

下一步：[清洗记录](1_clean.zh.md)。
