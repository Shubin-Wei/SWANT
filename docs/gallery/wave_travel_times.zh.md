# 按波动方程计算走时

中文 | [English](wave_travel_times.md)

走时默认沿射线计算。真实的波经过一个小的异常体之后会愈合，延迟比射线算出的小，反演得到的异常就偏弱。设 `inv.travel_times: waves` 后，SWANT 在每个周期的速度图上求解波动方程。

![真实模型、射线的结果和波动方程的结果](../figures/gallery/wave_travel_times.svg)

*0.4 km 深度的 Vs 变化：真实模型、按射线、按波动方程。圆圈：两个真实异常体，宽 1.5 km 和 3 km，速度低 15 %。小的那个与波长一样宽。*

## 命令

先按射线反演，再复制测量结果，反演第二次：

```yaml
output_dir: output_waves
inv:
  travel_times: waves
```

```bash
mkdir -p output_waves
cp -r output/{1_clean,2_cc,3_disp} output_waves/   # 从文件读入互相关时没有 1_clean
swant inv     -c waves.yaml                    # my.yaml 的副本，按上面修改
swant checker -c waves.yaml --size 2 --waves   # 检验数据也按波动方程计算
```

示例从合成的互相关开始，8 核 5.5 分钟：

```bash
bash examples/methods/waves/run.sh ../swant_waves 8
```

## 说明

- 适用于宽度在两个波长以内的构造。更宽的构造两种算法结果相同，射线更快：本例为 25 秒，波动方程为 50 秒。
- 两台相距六个波长，正中有一个圆形异常体：它宽半个波长时，波的延迟是射线的 25 %；宽一个波长时为 51 %，两个波长时为 100 %。
- 最小的构造上大约要有四个网格节点（`inv.grid_km`）。
- 事先要核对整周数（[测频散](../tutorial/dispersion.zh.md#参考曲线)）。按波动方程计算时，残差不会超过半周，整周数错了在残差里看不出来。
- 100 个台站、81 × 81 个节点，内存最多用到 17 GB。它不能与 `data.topography` 同用；群速度始终按射线计算。

[与真实模型的对比](../validation/synthetic.zh.md#按波动方程计算走时) · [手册](../manual/6_inversion.zh.md) · [参数](../parameters.zh.md#inv第-4-步)
