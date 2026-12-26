# 反演与波长差不多大的异常体

中文 | [English](wave_travel_times.md)

走时默认沿射线计算。实际的波会从小异常体旁边绕过去，延迟比射线预测的小，所以小异常体反演出来偏弱。设 `inv.travel_times: waves` 后，相位走时按波本身计算。

## 什么时候用

关心直径在两个波长左右及以下的构造时。更大的构造，沿射线计算的结果相差很小，而且快得多。

下表是实际延迟占射线预测延迟的比例，异常体为圆形，速度比周围低 5 %，位于两台正中间：

| 异常体直径 | 路径长 4 个波长 | 6 个波长 | 10 个波长 |
|---|---|---|---|
| 0.5 个波长 | 30 % | 25 % | 19 % |
| 1 个波长 | 63 % | 51 % | 39 % |
| 2 个波长 | 116 % | 100 % | 78 % |

## 怎么跑

```yaml
inv:
  travel_times: waves
```

```bash
swant inv     -c my.yaml
swant checker -c my.yaml --size 2 --waves
```

`swant maps`、`swant lcurve`、`swant resolution` 和 `swant joint` 都采用这一设置。

## 看结果

- `4_inv/log.txt`：`end of the iterations` 一行说明是否收敛。
- `4_inv/figures/slices.png`：换一个 `output_dir` 用射线再跑一次作比较。大的构造应当一致，小的构造会变强。

## 注意

- 先在 `3_disp` 里检查整周数。按波计算时残差不会超过半周，整周数取错在残差里看不出来。
- 按波计算时，减小 `inv.weight` 能多恢复一些小异常体；用射线时几乎没有帮助。
- 直径小于约 0.3 个波长的异常体可以察觉，但分不清是“小而强”还是“大而弱”。
- 用时和内存会增加。100 台、22 000 个走时、81 × 81 个节点的台阵，用时约为射线的三倍，内存最多 17 GB。
- 只用于相速度，不能与 `data.topography` 同时使用。群速度走时始终沿射线计算。

## 相关页面

- 示例：[与波长差不多大的异常体](../examples/waves.zh.md)
- 方法：[方法第 6 节](../methods/6_inversion.zh.md#波的走时invtravel_times-waves)
- 设置：[参数](../parameters.zh.md#inv第-4-步)
