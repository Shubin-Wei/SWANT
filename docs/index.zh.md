# SWANT

中文 | [English](index.md)

**SWANT**（*Surface-Wave Ambient Noise Tomography*，面波背景噪声成像）用背景噪声里的面波给地下成像。输入是连续记录或现成的互相关，经过互相关和频散测量，得到各周期的速度分布图、三维横波速度模型和径向各向异性，每一步一条命令。面状台阵和测线都能用，从局部密集台阵到区域台网都适用。

## 得到什么结果

::::{grid} 2 2 4 4
:gutter: 4
:class-container: gallery

:::{grid-item-card} 速度分布图
:img-top: figures/gallery/maps.png
:img-alt: 相速度分布图
:link: tutorial/velocity_maps.zh
:link-type: doc

每个周期一张相速度或群速度图，不涉及深度
:::

:::{grid-item-card} 三维 Vs
:img-top: figures/gallery/quick.png
:img-alt: Vs 平面图
:link: tutorial/rayleigh.zh
:link-type: doc

用瑞雷波，垂直分量记录
:::

:::{grid-item-card} 三维 Vsh
:img-top: figures/gallery/love.png
:img-alt: Vsh 平面图
:link: tutorial/love.zh
:link-type: doc

用 Love 波，两个水平分量
:::

:::{grid-item-card} 径向各向异性
:img-top: figures/gallery/joint.png
:img-alt: 恢复的 Vsh/Vsv
:link: tutorial/joint.zh
:link-type: doc

两种波联合反演，求 Vsv 和 Vsh/Vsv
:::
::::

每种结果都有一篇可以单独跟着做完的教程，并与已知答案作对比；[结果对比](comparison.zh.md)汇总这些对比，以及与已发表模型的对比。另有[面状台阵、测线和区域台网](tutorial.zh.md#台阵类型)的做法，噪声方向、地形等[改正](tutorial.zh.md#改正)，[反演的选项](tutorial.zh.md#反演的选项)（群速度、波动走时），以及[模型的检验](tutorial.zh.md#选择和检验模型)。

## 从记录到模型

每个方框是一条命令和它写出的文件，点一下就到说明页。实线是从记录到模型的主流程，虚线是可选的步骤。结果在 `output/<步骤>/data` 里。

```{raw} html
:file: figures/flowchart.zh.html
```

## 从哪里开始

| 想做什么 | 从这里开始 |
|---|---|
| 看看程序能给出什么 | [图库](gallery.zh.md)和[结果对比](comparison.zh.md) |
| 装上试试 | [安装](installation.zh.md)，然后[快速开始](quickstart.zh.md)：用合成记录两分钟得到一个模型 |
| 处理自己的数据 | [教程](tutorial.zh.md)，按想得到的结果选一篇 |
| 查某项设置或公式 | [参数](parameters.zh.md)和[方法原理](methods.zh.md) |
| 了解噪声和面波 | [基础知识](basics.zh.md)，七篇短文 |

## 安装

需要 Linux、[conda](https://docs.conda.io/projects/conda/en/latest/user-guide/index.html) 和 git：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

## 帮助与引用

先查[常见报错](troubleshooting.zh.md)。提问和报告问题请在 GitHub 上[新建 issue](https://github.com/Shubin-Wei/SWANT/issues)。成果用到 SWANT 时，请引用本软件和所用的方法，写法见[怎样引用](citing.zh.md)。

```{toctree}
:hidden:

开始使用 <installation.zh>
教程 <tutorial.zh>
图库 <gallery.zh>
结果对比 <comparison.zh>
原理与参数 <reference.zh>
帮助 <help.zh>
```
