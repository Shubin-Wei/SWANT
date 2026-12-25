# 群速度参加反演

中文 | [English](group_velocity.md)

`swant disp` 也测群速度。这个示例只用群速度反演一次，再与相速度一起反演一次，把三个模型与真值比较。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的测量结果 | 1.5 分钟 | 0.4 GB | 0.3 GB |

## 怎样运行

做完快速示例后运行：

```bash
bash examples/methods/group_velocity/run.sh /path/to/quick /path/to/group_velocity 8
```

用哪种数据由 `inv.data` 决定：`phase`（默认）、`group` 或 `both`。脚本还让三次反演用同样的网格、深度节点和起始模型（相速度那次的），这样只有数据不同。

## 应该看到什么

![相速度、群速度、两者一起得到的模型与真值](../../examples/methods/group_velocity/figures/group_velocity.png)

*(a, b) 各深度上与真实 Vs 扰动的相关系数，以及幅度恢复的比例。(c–j) 两个深度上的真实扰动和三个模型。*

- 只用群速度，模型较差：r 为 0.18–0.70，用相速度是 0.65–0.83。群速度的数量少（370 个走时，相速度 872 个），每个也不如相速度准。
- 两者都用，与只用相速度差不多：0.2–0.4 km 幅度恢复得多一些（68–73 %，原来 60–63 %），地表处相关系数低一些（0.74，原来 0.80）。

## 哪些不能信

- 只用群速度得到的深部。群速度的误差比相速度大，在[完整示例](../accuracy.zh.md)里约为 1 %，相速度是 0.2 %。
- 不要没看就以为 `both` 一定更好。先比较 `4_inv/log.txt` 里两种数据的残差，再比较模型，然后再决定。

**相关页面**：[基础第 3 页](../basics/3_phase_and_group.zh.md) · [方法第 5 节](../methods/5_dispersion.zh.md) · [方法第 6 节](../methods/6_inversion.zh.md) · [参数](../parameters.zh.md)
