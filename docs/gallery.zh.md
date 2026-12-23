# 示例图库

中文 | [English](gallery.md)

图来自仓库里的两个合成示例：100 个台站的面状台阵，和 81 个台站的测线。真值已知，每张图都可以把结果与真值放在一起看。数据怎样生成、示例怎样运行，见[示例说明](../examples/README.zh.md)；误差的具体数字见[方法第 9 节](methods/9_accuracy.zh.md)。

每个示例有两部分。第一部分从层状模型上 48 小时的模拟记录做到频散曲线；第二部分从带有盆地、断裂带和隐伏岩体的模型的互相关开始，做到三维反演和棋盘检验。

## 面状台阵

![面阵示例的噪声源、台站和构造](../examples/areal/figures/1_setup.png)

*(a) 第一部分第一个小时的噪声源及其所在的圆盘；(b) 第二部分的台站和构造。*

![面阵示例的原始记录](../examples/areal/figures/2_raw_records.png)

*第一部分：一道 48 小时的原始记录、沿台阵各台的 30 秒记录、振幅谱。*

![面阵示例的互相关](../examples/areal/figures/3_correlations.png)

*第一部分（`swant cc`）：两个频带的互相关随台距的变化和真实群到时；五个台距上实测与理论波形的对比（皮尔逊相关系数 r）。*

![面阵示例的频散与真值](../examples/areal/figures/4_dispersion.png)

*`swant disp`：实测相速度、群速度与真值。第一部分画各台对的中位数、F-J 参考曲线，以及第一高阶不弱于基阶的频段（`L1`）；第二部分逐台对、逐频率与真值比较（虚线为 ±10 %）。*

![面阵示例的真实模型与恢复模型](../examples/areal/figures/5_inversion.png)

*第二部分（`swant inv`、`swant checker`）：三个深度上 Vs 扰动的真值与恢复结果（虚线为真实轮廓，每幅 SWANT 结果上方标有 r 和斜率），以及同样深度上恢复的 2.5 km 棋盘（线框为输入的格子）。*

## 测线

![测线示例的噪声源、台站和构造](../examples/line/figures/1_setup.png)

*(a) 第一部分第一个小时的噪声源；(b) 第二部分的台站和构造。*

![测线示例的原始记录](../examples/line/figures/2_raw_records.png)

*第一部分：一道 48 小时的原始记录、沿测线各台的 30 秒记录、振幅谱。*

![测线示例的互相关](../examples/line/figures/3_correlations.png)

*第一部分：两个频带的互相关随台距的变化和真实群到时；五个台距上实测与理论波形的对比。*

![测线示例的频散与真值](../examples/line/figures/4_dispersion.png)

*实测速度与真值，画法同面状台阵。*

![测线示例的真实模型与恢复模型](../examples/line/figures/5_inversion.png)

*第二部分：测线下方剖面上 Vs 扰动的真值与恢复结果，以及恢复的棋盘。盆地和断裂带得到恢复，隐伏岩体没有恢复（[方法第 8 节](methods/8_limits.zh.md#高阶模式)）。*
