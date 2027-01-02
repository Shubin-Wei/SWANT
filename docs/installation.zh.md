# 安装

中文 | [English](installation.md)

SWANT 可以在 Linux、macOS 和 Windows 的 WSL 2 上运行，需要 Python 3.12 以上。依赖的软件包用 [conda](https://conda-forge.org/download/) 安装，包括画图用的 GMT 和 PyGMT；SWANT 本身用 pip 安装：

```bash
conda create -n swant -c conda-forge python gmt pygmt obspy numba h5py
conda activate swant
pip install swant
swant check
```

第一条命令可能要运行几分钟；停在 `Solving environment` 很久时，见[常见问题](#常见问题)。`swant check` 列出各软件包的版本，并指出缺少的软件包。每次打开新的终端，先运行 `conda activate swant`。

## 第一个例子

`swant example` 在一个已知的模型上计算 36 个台站一天的合成噪声。运行下面各步，就能由这些记录得到横波速度模型，用 6 个核约需 5 分钟。

各命令默认使用 80 % 的空闲核；与他人共用计算机时，加上 `--cores 6` 之类的选项限制核数。

```bash
swant example quick -o quick
swant init -o quick.yaml --raw quick/raw --stations quick/stations.txt \
    --out quick_output --velocity 0.4 3.4
swant clean -c quick.yaml
swant cc -c quick.yaml
swant disp -c quick.yaml
swant inv -c quick.yaml
```

每一步的结果写在 `quick_output/` 下各自的文件夹里，图在其中的 `figures/`。模型的平面图是 `quick_output/4_inv/figures/slices.png`：

![例子中六个深度的 Vs](figures/installation/quick.svg)

*六个深度的 Vs。低速（红）：断裂带和旁边的沉积盆地；高速（蓝）：花岗岩体。灰色底图是当地的地形，与模型无关。*

`swant disp` 会给出两条关于参考曲线的警告。台阵下方一半是岩石，一半是盆地，一条平均曲线不能同时适合两边，所以在这个例子中可以继续。处理自己的数据时，要按[常见报错](troubleshooting.zh.md#参考曲线随频率上升)检查。

各个步骤和各张图的说明见[教程](tutorials/regional.zh.md)。处理自己的数据，从[准备数据](prepare.zh.md)开始。

## 更新

```bash
pip install --upgrade swant
swant --version
```

[更新记录](changelog.zh.md)列出新内容，以及哪些步骤需要重新运行。

## 开发版

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant-dev
```

## 常见问题

**conda 查找软件包的时间很长。** 23.10 以前的版本较慢（用 `conda --version` 查看）。更新 conda，或者改用 `mamba`，选项相同。

**`swant: command not found`。** 环境没有激活，运行 `conda activate swant`。

**`swant check` 显示 `pygmt MISSING`。** 只用 pip 不会安装 GMT 库，运行 `conda install -c conda-forge gmt pygmt`。

**地图上没有地形。** GMT 在第一次用到时下载高程数据。不能联网时，在 `plots.relief` 中给出网格文件。
