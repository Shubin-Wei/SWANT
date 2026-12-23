# 6. 重跑、导出与故障排查

中文 | [English](6_reruns.md)

## 从哪一步重跑

根据改变的设置确定从哪一步重跑，再按顺序运行依赖该步的步骤直至获得所需结果。

| 改变的设置 | 从哪一步重跑 |
|---|---|
| 原始记录、台站表、通道、响应、采样率、增加未清洗的日期或台站 | `swant clean` |
| 互相关频带扩大到去响应预滤波平顶之外 | `swant clean` |
| 缩小已清洗的日期/台站范围、`cc.*` 处理设置（若去响应，频带仍在预滤波范围内） | `swant cc` |
| 仅改速度范围、`disp.*` 或其参考文件 | `swant disp`（重画 CC 图更新速度提示线） |
| 模型参考使用的 `inv.vp_vs_ratio` | `swant disp` |
| 其他 `inv.*` 设置或起始模型输入 | `swant inv` |
| 棋盘格宽、反号深度、振幅或噪声 | `swant checker` |
| 平均核的节点数（`--nodes`） | `swant resolution` |
| `plots.*` | 需更新图件时重绘 CC 或重跑相应步骤 |
| `cores` | 后续运行采用新值 |

## 某一步中断时

清洗和互相关复用符合条件的已完成日期。重跑会更新该步的图件和结果，日志按运行追加、`params.yaml` 更新状态。比较设置前保存旧结果。正常完成时 `status: finished`，日志打印 `done in ...`。中断时先检查日志再重跑；工作进程异常退出会报告信号或退出码，清洗时还报告涉及的台站日。若 `dmesg` 确认内存不足导致进程被杀，减少 `cores` 后再运行。

## 导出与重画

若需导出叠加互相关为 SAC，或将互相关图重画到独立目录，运行：

```bash
swant export-sac -c my.yaml -o sac
python -m swant.plotting.cc_figures -c my.yaml -o cc_redrawn
```

各项设置和诊断见[参数](../parameters.zh.md)，原理和局限见[方法](../methods.zh.md)。
