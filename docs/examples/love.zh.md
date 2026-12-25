# Love 波与 Vsh

中文 | [English](love.md)

台阵和地下模型与快速示例相同，记录换成两个水平通道。Love 波给出 Vsh，即水平振动的横波的速度。

| 数据 | 用时（8 核） | 内存 | 磁盘 |
|---|---|---|---|
| 合成的 10 Hz 记录，两个水平通道，36 个台；[快速示例](quick.zh.md)的起始模型 | 2 分钟 | 1.0 GB | 0.5 GB |

## 怎样运行

做完快速示例后运行；按 [测量 Love 波](../howto/love_waves.zh.md) 的建议，深度节点和起始模型用它的：

```bash
bash examples/methods/love/run.sh /path/to/quick /path/to/love 8
```

步骤中只有 `swant init --wave love` 不同：`swant cc` 把两个通道转到每个台对的横向，`swant disp` 测 Love 波，`swant inv` 得到 Vsh。`swant clean` 会提醒没有给方位角；这里的通道确实指向正北和正东。

## 应该看到什么

![Love 波：实测与真实速度，各深度的恢复程度，真实与恢复的 Vsh](../../examples/methods/love/figures/love.png)

*(a) 每个台对、每个频率的实测相速度对真值。(b) 各深度的相关系数和幅度恢复的比例。(c–h) 真实与恢复的 Vsh 扰动。*

相速度误差中位数 0.68 %，最长的周期偏慢约 2 %。模型在 0.2 km 以浅是好的（r 0.8），0.4 km 处差一些（r 0.62）。

## 哪些不能信

0.6 km 以下不要相信这个模型：恢复的幅度不到一半，岩体只剩一点痕迹。在这个频段，Love 波看不到 瑞雷波那么深；同一台阵的 瑞雷波模型在 1 km 还能看到岩体。

**相关页面**：[测量 Love 波](../howto/love_waves.zh.md) · [检查水平通道的方位](../howto/azimuths.zh.md) · [方法第 5b 节](../methods/5b_love_waves.zh.md) · [Vsv 与 Vsh/Vsv](joint.zh.md) · [快速示例](quick.zh.md#真实模型)
