# 6. 重跑与导出

中文 | [English](6_reruns.md)

## 从哪一步重跑

改了设置以后，从第一个用到它的步骤跑起，再依次跑后面的步骤。

| 改了什么 | 从哪一步重跑 |
|---|---|
| 记录、台站表、通道、响应、采样率，增加日期或台站 | `swant clean` |
| `cc.*`，减少日期或台站 | `swant cc` |
| 互相关频带超出去响应时保留的频带 | `swant clean` |
| 速度范围、`data.array`、`disp.*`、参考文件 | `swant disp` |
| `inv.*`、起始模型 | `swant inv` |
| 设了 `disp.reference: model` 或 `disp.higher_mode_model` 时的 `inv.vp_vs_ratio` | `swant disp` |
| 棋盘的格宽、反号深度或幅度 | `swant checker` |
| `plots.*` | 不用重跑，用 `swant figures` 重画 |

重跑会替换该步的结果和图。要比较两种设置，换一个 `output_dir`，或先把文件夹复制出去。

输入文件或前面的结果改过以后，后面的步骤会停下，并写明要重跑哪一步。

## 中断后继续

再运行同一条命令即可，`swant clean` 和 `swant cc` 会保留已经完成的日期。一步正常完成时打印 `done in ...`，`params.yaml` 中为 `status: finished`。

只有画图出错时，结果是完整的，之后用 `swant figures` 补画。因内存不足被系统中止时，减小 `cores` 再运行。

## 同时运行两份

只读取同一份结果的步骤可以同时运行，例如格宽不同的两个棋盘检验。要改动正在使用的结果时，这一步不会开始，并写明是哪个程序在用。

## 升级之后

旧版本的结果仍可使用。需要重跑哪一步，见[版本说明](../changelog.zh.md)。

## 导出与重画

```bash
swant export-sac -c my.yaml -o sac      # 叠加互相关导出为 SAC
swant figures -c my.yaml                # 重画所有步骤的图
swant figures -c my.yaml --steps inv    # 只重画 swant inv 的图
```

`plots.*` 设置切片深度、色标范围、地形和图的分辨率。模型和测量结果都是普通表格和 HDF5 文件，格式见[文件](../files.zh.md)，也可以用 [Python 函数](../api.zh.md)读取。
