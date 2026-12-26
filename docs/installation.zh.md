# 安装

中文 | [English](installation.md)

SWANT 在 Linux 上运行，需要 Python 3.11 至 3.13。conda 会装好全部依赖，包括画图用的 GMT 和 PyGMT。

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

安装约需十分钟。`swant check` 列出找到的软件包，缺少的会写明。SWANT 直接从克隆的文件夹运行，所以这个文件夹要保留。

## 两分钟的例子

这个例子生成 36 个台站一天的合成噪声，并走完全部步骤：

```bash
bash examples/quick/run.sh ../swant_quick 8
```

`../swant_quick` 是存放数据和结果的新文件夹（0.3 GB），8 是核数。图在 `../swant_quick/output/<步骤>/figures/` 里。屏幕最后几行把得到的模型与真实模型比较：1 km 以内的相关系数应为 0.71–0.83。

![例子中六个深度的 Vs](figures/gallery/quick.svg)

*例子在六个深度上的 Vs。[真实模型](validation/synthetic.zh.md#真实模型)的西南有一个低速盆地，另有一条低速断裂带，0.6 km 以下北部有一个高速体。*

这个文件夹请保留，图库里的许多例子要接着用。

## 更新

在克隆的文件夹里运行：

```bash
git pull
conda env update -f environment.yml
swant --version
```

新版本改了什么、哪些步骤要重跑，见[更新记录](changelog.zh.md)。

## 固定软件包版本

`environment.yml` 安装各软件包的最新版本。以后要用完全相同的版本重现结果时（Linux，x86-64），改用完整清单：

```bash
conda create -n swant --file conda-linux-64.lock
conda activate swant
pip install --no-deps -e .
```

## 常见问题

| 问题 | 解决办法 |
|---|---|
| conda 长时间停在查找软件包 | 23.10 以前的 conda 很慢（`conda --version`）：更新它，或改用 `mamba env create -f environment.yml` |
| `swant: command not found` | 每次打开新终端都要先运行 `conda activate swant` |
| `swant check` 显示 `pygmt MISSING` | `conda install -c conda-forge gmt pygmt`；只用 pip 不会装上 GMT 库 |
| 地图上没有地形 | GMT 第一次用到时才下载高程；不能上网时，在 `plots.relief` 里给出网格文件 |
