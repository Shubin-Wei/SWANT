# 示例图库

中文 | [English](gallery.md)

图来自仓库里的合成示例：四个小示例用 36 个台站的台阵；两个完整示例是 100 个台站的面状台阵和 81 个台站的测线。真值已知，每张图都可以把结果与真值放在一起看。数据怎样生成、示例怎样运行，见[示例说明](../examples/README.zh.md)；误差的具体数字见[方法第 9 节](accuracy.zh.md)。

两个完整示例各有两部分。第一部分从层状模型上 48 小时的模拟记录做到频散曲线；第二部分从带有盆地、断裂带和隐伏岩体的模型的互相关开始，做到三维反演和棋盘检验。

## 小示例

每个几分钟跑完。怎样运行、哪些深度不能信，见[示例说明](../examples/README.zh.md)。

![快速示例：互相关、相速度、真实与恢复的 Vs](../examples/quick/figures/quick.png)

*快速示例，36 个台站一天的记录：(a) 互相关，(b) 相速度，(c–e) 真实的和 (f–h) 恢复的 Vs 扰动。*

![平均核，以及用平均核平均后的真实模型](../examples/methods/resolution/figures/resolution.png)

*在快速示例上运行 `swant resolution`：(a、b、d、e) 两个节点的平均核；(c) 十字处的模型、真实模型和用平均核平均后的真实模型；(f) 平均核的厚度和宽度。*

![Love 波：实测与真实速度，各深度的恢复程度，真实与恢复的 Vsh](../examples/methods/love/figures/love.png)

*同一台阵的 Love 波：(a) 实测相速度对真值，(b) 各深度的恢复程度，(c–e) 真实的和 (f–h) 恢复的 Vsh 扰动。*

![联合反演：拟合、随深度的 Vsh/Vsv、真实与恢复的 Vsh/Vsv](../examples/methods/joint/figures/joint.png)

*`swant joint`：(a) 每种波单独反演、共用一个 Vs、用 Vsv 和 Vsh/Vsv 时的残差；(b) Vsh/Vsv 随深度的变化；(c–e) 真实的和 (f–h) 恢复的 Vsh/Vsv。*

## 面状台阵

![面阵示例的噪声源、台站和构造](../examples/workflows/areal/figures/1_setup.png)

*(a) 第一部分第一个小时的噪声源及其所在的圆盘；(b) 第二部分的台站和构造。*

![面阵示例的原始记录](../examples/workflows/areal/figures/2_raw_records.png)

*第一部分：一道 48 小时的原始记录、沿台阵各台的 30 秒记录、振幅谱。*

![面阵示例的互相关](../examples/workflows/areal/figures/3_correlations.png)

*第一部分（`swant cc`）：两个频带的互相关随台距的变化和真实群到时；五个台距上实测与理论波形的对比（皮尔逊相关系数 r）。*

![面阵示例的频散与真值](../examples/workflows/areal/figures/4_dispersion.png)

*`swant disp`：(a、b) 第一部分，每个台对的相速度、群速度和真实的基阶曲线；(c、d) 第二部分，每个台对、每个频率的实测值对真值。*

![面阵示例的真实模型与恢复模型](../examples/workflows/areal/figures/5_inversion.png)

*第二部分（`swant inv`、`swant checker`）：三个深度上 Vs 扰动的真值与恢复结果（虚线为真实轮廓，每幅 SWANT 结果上方标有 r 和斜率），以及同样深度上恢复的 2.5 km 棋盘（线框为输入的格子）。*

## 测线

![测线示例的噪声源、台站和构造](../examples/workflows/line/figures/1_setup.png)

*(a) 第一部分第一个小时的噪声源；(b) 第二部分的台站和构造。*

![测线示例的原始记录](../examples/workflows/line/figures/2_raw_records.png)

*第一部分：一道 48 小时的原始记录、沿测线各台的 30 秒记录、振幅谱。*

![测线示例的互相关](../examples/workflows/line/figures/3_correlations.png)

*第一部分：两个频带的互相关随台距的变化和真实群到时；五个台距上实测与理论波形的对比。*

![测线示例的频散与真值](../examples/workflows/line/figures/4_dispersion.png)

*实测速度与真值，画法同面状台阵。*

![测线示例的真实模型与恢复模型](../examples/workflows/line/figures/5_inversion.png)

*第二部分：测线下方剖面上 Vs 扰动的真值与恢复结果，以及恢复的棋盘。盆地和断裂带得到恢复，隐伏岩体没有恢复（[方法第 8 节](limits.zh.md#高阶模式)）。*
