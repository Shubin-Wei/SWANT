# 群速度

中文 | [English](group_velocity.md)

`swant disp` 同时测量相速度和群速度，反演默认用相速度。用 `inv.data` 可以改用群速度，或者两种都用。

![相速度、群速度和两者一起得到的 Vs](../figures/gallery/group_velocity.svg)

*用相速度、群速度和两者一起反演的 Vs，两个深度。三种结果里都出现的构造，得到两种数据的共同支持。*

## 命令

```yaml
output_dir: output_group        # output/ 的副本，含 1_clean、2_cc、3_disp
inv:
  data: group                   # phase（默认）、group 或 both
```

```bash
mkdir -p output_group
cp -r output/{1_clean,2_cc,3_disp} output_group/
swant inv -c group.yaml         # my.yaml 的副本，按上面修改
```

示例对 `group` 和 `both` 各做一次，网格和起始模型与第一次相同（8 核 1.5 分钟）：

```bash
bash examples/methods/group_velocity/run.sh ../swant_quick ../swant_group 8
```

## 说明

- 群速度不需要参考曲线，也不需要确定整周数，适合找不到参考曲线的情况。
- 相速度更准：[密集台阵](dense_array.zh.md)的记录里，相速度误差的中位数为 0.17 %，群速度为 1.0 %。
- 同一周期的群速度反映的深度更浅。
- `4_inv/data/residuals.csv` 按周期分别给出两种数据的残差。群速度拟合得差很多时，用 `phase`。

[与真实模型的对比](../validation/synthetic.zh.md#群速度) · [手册](../manual/5_dispersion.zh.md) · [参数](../parameters.zh.md#inv第-4-步)
