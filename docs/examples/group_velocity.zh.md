# 群速度参加反演

中文 | [English](group_velocity.md)

`swant disp` 也测群速度。这个示例只用群速度反演一次，再与相速度一起反演一次，把三个模型与真值比较。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| [快速示例](quick.zh.md)的测量结果 | 1.5 分钟 | 0.4 GB | 0.3 GB |

## 怎么跑

做完快速示例后运行：

```bash
bash examples/methods/group_velocity/run.sh /path/to/quick /path/to/group_velocity 8
```

用哪种数据由 `inv.data` 决定：`phase`（默认）、`group` 或 `both`。脚本还让三次反演用同样的网格、深度节点和起始模型（相速度那次的），这样只有数据不同。

## 结果

![相速度、群速度、两者一起得到的模型与真值](../../examples/methods/group_velocity/figures/group_velocity.png)

*(a, b) 各深度上与真实 Vs 扰动的相关系数，以及幅度恢复的比例。(c–j) 两个深度上的真实扰动和三个模型。*

这里单用相速度的模型较好（r 0.65–0.83，单用群速度为 0.18–0.70），因为相速度的个数更多，每个也更准。加入群速度后，0.2–0.4 km 的幅度多恢复一些。处理自己的数据时，先在 `4_inv/log.txt` 里比较两种速度的残差，再决定要不要用 `both`。

## 相关页面

- [基础知识第 3 章](../basics/3_phase_and_group.zh.md)
- [方法第 5 节](../methods/5_dispersion.zh.md)
- [方法第 6 节](../methods/6_inversion.zh.md)
- [参数](../parameters.zh.md)
