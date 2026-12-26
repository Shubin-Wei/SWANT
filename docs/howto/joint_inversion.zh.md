# 瑞雷波与 Love 波联合反演

中文 | [English](joint_inversion.md)

`swant joint` 把两种波的相速度走时放在一起反演，先求一个共用的 Vs，再在每个节点求 Vsv 和比值 γ = Vsh/Vsv，后者反映径向各向异性。

![联合反演：拟合、随深度的 Vsh/Vsv、真实与恢复的 Vsh/Vsv](../../examples/methods/joint/figures/joint.png)

*合成台阵：两种波的拟合、Vsh/Vsv 随深度的恢复程度，以及真实的和恢复的比值。*

## 什么时候用

- 想得到 Vsv、Vsh 或径向各向异性。
- [两种波](love_waves.zh.md)的 `swant inv` 都已跑完，并且[核对过](azimuths.zh.md)水平通道的方位角。

## 怎么跑

两份配置的 `inv.data` 都须为 `phase`，`data.array`、`data.topography`、`inv.vp_vs_ratio`、`inv.qs` 和 `inv.qs_reference_hz` 须相同。在瑞雷波的配置里写明 Love 波的配置：

```yaml
joint:
  love_config: my_love.yaml
```

```bash
swant joint   -c my.yaml
swant checker -c my.yaml --size 2 --joint
```

网格、深度、起始模型和平滑都用瑞雷波的。任何一种波重新运行过 `swant inv`，都要再运行一次 `swant joint`。

## 看结果

先看数据需不需要各向异性，再看比值的分布：

1. **`5_joint/figures/fit.png`** 按周期比较三种拟合：两种波各自反演、共用一个 Vs、Vsv 加 γ。一个 Vs 的拟合与各自反演相近时，数据不需要各向异性。
2. 一个 Vs 明显拟合得差时，看两种波平均残差的符号。瑞雷波为负、Love 波为正，是 Vsh > Vsv；反过来是 Vsh < Vsv。放开 γ 后，拟合应回到与各自反演相近。
3. **`5_checker_joint_2km/figures/recovery.png`** 给出各深度上 γ 的异常能恢复多少，Vsv 的异常又有多少被当成了 γ。
4. **`5_joint/figures/anisotropy.png`** 是 γ 的分布。只看两种波都有数据、棋盘又能恢复的地方。

放开 γ 后某一种波仍拟合不好时，先检查它的测量：高阶模式、整周数、方位角。

## 注意

γ 稍微偏离 1，不一定是各向异性造成的。下面这些不要解释：

- 与 1 相差 3 % 以内的值；Vp/Vs 和密度没有独立资料时，相差 6 % 以内；
- 噪声大多来自一个窄扇区时，相差约 9 % 以内；
- 浅部低速盆地的顶部，以及最深的几个节点；
- 只有一种波经过的地方（图中的虚线边界）；
- 随 `joint.gamma_weight` 或 `inv.weight` 时有时无的高低值，应换几个取值重跑比较。

速度不同的薄互层也会使 Vsh > Vsv，所以单凭 γ 不能断定是矿物或裂隙的定向排列。

## 相关页面

- 示例：[Vsv 和 Vsh/Vsv](../examples/joint.zh.md)
- 方法：[方法第 6b 节](../methods/6b_joint_inversion.zh.md)
- 设置：[参数](../parameters.zh.md#jointswant-joint)；文件：[输出文件](../files.zh.md#5_joint)
