# SWANT

中文 | [English](index.md)

**SWANT**（*Surface-Wave Ambient Noise Tomography*，面波背景噪声成像）用背景噪声得到地下横波速度（Vs）。它包含从连续记录到三维模型的全部步骤：数据清洗、互相关、相速度和群速度测量、反演、分辨率检验，每一步一条命令。面状台阵和测线都能用，从局部密集台阵到区域台网都适用，支持瑞雷波和 Love 波。

![一个台阵的互相关、频散和 Vs 模型](figures/home.png)

## 快速上手

用 [conda](https://docs.conda.io/projects/conda/en/latest/user-guide/index.html) 安装：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
```

然后处理自己的记录：

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
swant clean -c my.yaml      # 清洗记录
swant cc    -c my.yaml      # 互相关与叠加
swant disp  -c my.yaml      # 测相速度和群速度
swant inv   -c my.yaml      # 反演 Vs
```

手头没有数据？[快速开始](quickstart.zh.md)会生成一份小数据，约三分钟走完全部步骤。

## 文档

- [快速开始](quickstart.zh.md)：几分钟得到第一个模型
- [教程](tutorial.zh.md)：每一步的图和参数
- [示例图库](gallery.zh.md)：可以直接运行、照着改的例子
- [操作指南](howto.zh.md)：Love 波、径向各向异性、地形、公开数据等
- [基础知识](basics.zh.md)：背景噪声和面波，共七篇短文
- [参数](parameters.zh.md)、[文件](files.zh.md)、[Python 函数](api.zh.md)、[方法原理](methods.zh.md)：供查阅

## 获取帮助

先查[常见报错](troubleshooting.zh.md)。提问和报告问题请在 GitHub 上[新建 issue](https://github.com/Shubin-Wei/SWANT/issues)。

## 引用

成果用到 SWANT 时，请引用本软件和所用的方法，写法见[怎样引用](citing.zh.md)。

```{toctree}
:hidden:
:caption: 入门

installation.zh
quickstart.zh
```

```{toctree}
:hidden:
:caption: 使用指南

tutorial.zh
gallery.zh
howto.zh
basics.zh
```

```{toctree}
:hidden:
:caption: 参考

parameters.zh
files.zh
api.zh
methods.zh
limits.zh
references.zh
```

```{toctree}
:hidden:
:caption: 帮助与开发

troubleshooting.zh
changelog.zh
contributing.zh
citing.zh
```
