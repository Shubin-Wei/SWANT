# 0. 准备输入和配置

中文 | [English](0_prepare.zh.md)

需要连续记录和一张台站表。`swant init` 读取两者，写出一份填好建议值的配置文件，由你核对。

## 记录和台站表

准备连续地震记录（如 miniSEED 或 SAC），用垂直分量，测 [Love 波](../howto/love_waves.zh.md)时用两个水平分量，以及带表头的台站表（CSV 或空白分隔），或 StationXML。台站表示例：

```text
network station longitude latitude elevation
XX S001 10.12345 0.12345 0
```

经纬度单位为度，高程为米（可省略）。台网和台站代码须与波形头一致。台网列可在台站代码唯一时省略。仪器搬迁时的台站表格式见[输入与输出文件](../files.zh.md#台站表)。

## 写出配置

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

将三个输入输出路径换为自己的路径。面状台阵使用默认设置，线状测线加 `--array line`。没有先验瑞雷波相速度资料时，init 使用 0.15–3.2 km/s（最远台对超过 100 km 时为 2.5–4.5 km/s）（从硬土到结晶上地壳）。已有工区速度资料时，可用 `--velocity SLOW FAST`（km/s）给出范围。若场地含特别软的沉积层或速度明显超出默认范围，按当地资料调整。宽速度范围会增加互相关时延窗、段长和存储量，首轮之后可根据第 2、3 步的到时和频散结果调整。

init 读取记录头，终端显示 `headers read` 进度、已用时间和预计剩余时间。结束时打印选中的 UTC 日期、每日有记录的台站数、建议参数及磁盘量估计，并写出 `my.yaml`。这些覆盖估计基于记录头。先核对未匹配台站的警告，再读每日台站数（分母为选中布设的匹配台站数）；清洗后核对实际有效时长。

## 首次运行前核对

打开 `my.yaml`，首次运行前检查以下设置。

- **REQUIRED（必填）** 核对 `output_dir`、`data.raw_dir`、`data.station_file`。配置中相对路径以 YAML 所在目录为基准。
- **REVIEW（需核对）** 核对 `data.channel`（默认 `*Z`）、`data.array`、速度范围和起止日期。不同仪器混用时在 `data.response` 提供响应文件或目录。起止日均包含在内，可根据 init 列出的台站数先选一段覆盖好的连续日期试算。
- **REVIEW（采样与频带）** 对照磁盘量估计和研究目标检查 `clean.fs_hz`、`cc.fmin_hz`、`cc.fmax_hz`。建议的高频端是采样允许的上限。降低采样率时，所有原始采样率须为其整数倍，`cc.fmax_hz` 须不超过其 0.4 倍。时延窗与分段长度先用 init 建议值。
- **REVIEW（时间覆盖）** 检查终端的子叠加估计 `sub-stack hours`。子叠加是按时间分组的互相关，用于估计测量的时间重复性（刀切误差）。默认质控要求每个台对至少有三个有效子叠加。若缩短了日期范围，选择较短的 `cc.substack_hours`（须为 24 的整数因子），使需要的台对有足够组数。清洗开始时再次检查估计值。
- **ADVANCED（高级）** 首次运行保留默认值。`cores: auto` 使用空闲核的 80 %；要限制时改为具体核数。无需在线地形时可设 `plots.relief: null`。

init 要求新配置文件名；修改已有配置直接编辑 YAML。完整配置范例见 [example.yaml](../../examples/example.yaml)，速度范围的依据、采样和频带建议值的计算规则见[初始化怎样给出建议值](../init_rules.zh.md)。确认设置后运行[第 1 步](1_clean.zh.md)的 `swant clean -c my.yaml`。
