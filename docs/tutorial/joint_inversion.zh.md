# 瑞雷波与 Love 波联合反演（选做）

中文 | [English](joint_inversion.md)

`swant joint` 把两种波的相速度走时放在一起反演：先求一个共用的 Vs，再在每个节点求 Vsv 和比值 Vsh/Vsv，后者反映径向各向异性。

## 开始之前

- 两种波各自跑完第 0 至 4 步，各用一个配置和一个输出目录（[Love 波](love_waves.zh.md)）。
- 两份配置的 `inv.data` 都是 `phase`，`data.array`、`inv.vp_vs_ratio`、`inv.qs` 和 `inv.qs_reference_hz` 相同。
- 再核对一次水平分量的方位角。方位角填错会把瑞雷波混进 Love 波，从拟合上看不出来。

## 运行

在瑞雷波的配置里写明 Love 波的配置：

```yaml
joint:
  love_config: my_love.yaml
```

```bash
swant joint -c my.yaml
swant checker -c my.yaml --size 2 --joint
```

网格、深度、起始模型和 Vs 的平滑都用瑞雷波的。任何一种波重新运行过 `swant inv`，都要再运行一次 `swant joint`；如果 Love 波反演用的深度节点和起始模型来自瑞雷波较早的一次反演，日志会给出警告。棋盘检验在面状台阵上做三次联合反演，在测线上做十二次。

## 按这个顺序看结果

1. **`5_joint/figures/fit.png`、`data/fit.csv`** —— 一个 Vs 对两种波的拟合，是否与各自单独反演相近？相近就说明数据不需要各向异性，可以到此为止。表怎样看，见[方法第 6b 节](../methods/6b_joint_inversion.zh.md#需不需要各向异性怎样看-fitcsv-和-fitpng)。
2. **`5_checker_joint_<size>km/figures/recovery.png`** —— 各深度上 Vsh/Vsv 的异常能恢复多少？Vsv 的异常又有多少被当成了 Vsh/Vsv？
3. **`5_joint/figures/anisotropy.png`** —— 只看两种波都有数据的地方，并避开[不要解释的情况](../methods/6b_joint_inversion.zh.md#哪些不要解释)：与 1 相差很小的值、最深的几个节点、浅部盆地的顶部。
4. **`5_joint/log.txt`** —— 各节点的 Vsh/Vsv 来自哪些深度？这些中心不再加深以后，更深的节点重复的是上方的值（[γ 能看到多深](../methods/6b_joint_inversion.zh.md#γ-能看到多深)）。
5. **换权重** —— 取几个不同的 `joint.gamma_weight` 和 `inv.weight` 重跑，只解释各种取值下都在的异常。
