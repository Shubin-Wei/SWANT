# SWANT

**面波背景噪声成像，适用于从局部密集台阵到区域台网：从连续记录到三维横波速度模型。**

[![tests](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml/badge.svg)](https://github.com/Shubin-Wei/SWANT/actions/workflows/tests.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

中文 | [English](README.md)

SWANT（*Surface-Wave Ambient Noise Tomography*，面波背景噪声成像）是背景噪声成像的命令行工具，适用于从局部密集（节点）台阵到区域台网的面状或线状台阵。输入垂直分量连续记录和台站表，输出台对间的 Rayleigh 波相速度、群速度和三维横波速度（Vs）模型；用两个水平分量可测 Love 波的速度（[教程](docs/tutorial.zh.md#love-波选做)）。各处理步骤分别写出设置、日志、数据及诊断图，检查后再继续。

## 步骤

![SWANT 处理流程](docs/figures/workflow.png)

*合成面阵示例的处理流程。上排为一个台对从记录到频散曲线（红线为真值）；下排为全阵列频散、三维模型和 2.5 km 棋盘（第二部分，1 km 深）。c、U 分别为相速度和群速度，FTAN 为频率—时间分析，dVs 为相对 Vs 扰动。*

| 命令 | 用途 | 结果目录 |
|---|---|---|
| `swant download`（选做） | 从公开数据中心下载连续记录、仪器响应和台站表 | 由 `-o` 指定 |
| `swant clean` | 匹配台站、按日清洗及降采样 | `1_clean` |
| `swant cc` | 计算台对互相关并叠加 | `2_cc` |
| `swant disp` | 测量频散（波速随频率变化）并质控 | `3_disp` |
| `swant inv` | 用走时反演三维 Vs 模型 | `4_inv` |
| `swant lcurve`（选做） | 检查拟合和平滑程度的折中 | `5_lcurve` |
| `swant resolution`（选做） | 平均核：模型每一点是多宽、多厚范围内的平均 | `5_resolution` |
| `swant checker` | 检验不同尺度结构的恢复能力 | `5_checker_<size>km` |

## 安装

Linux，需要 conda（或 mamba）和 git：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

`environment.yml` 已包含 `pip -e .`，创建环境时会从刚克隆的仓库以可编辑模式安装 SWANT。激活环境后，运行 `command -v swant` 和 `swant --version` 核对终端所用命令的路径及版本号。运行 `python -c 'import swant; print(swant.__file__)'` 核对 Python 实际导入的包所在位置，该路径应位于刚克隆的仓库内。

地图由 GMT 通过 PyGMT 绘制（环境里已包含两者；用 pip 时装 `.[maps]` 并另装 GMT 库）；没有它们时仍可计算并输出数据，地图和剖面可能无法绘制。

## 快速开始

激活环境后，在自己的项目目录运行。准备：

- ObsPy 能读取的垂直分量连续记录（如 miniSEED、SAC），目录结构不限。
- 带表头的台站表（必填 `station longitude latitude`，可选 `network elevation`），或 StationXML。代码须与记录头一致。

没有自己的数据时，可用 `swant download` 从 FDSN 数据中心下载这两项和仪器响应（教程[从公开数据中心下载](docs/tutorial.zh.md#从公开数据中心下载选做)）。

先阅读[教程第 0 节](docs/tutorial.zh.md#0-准备输入和配置)，按自己的路径初始化：

```bash
swant init -o my.yaml --raw raw --stations stations.txt --out output
```

测线加 `--array line`；相速度范围默认 0.15–3.2 km/s（最远台对超过 100 km 时为 2.5–4.5 km/s），已有工区速度资料时可加 `--velocity SLOW FAST`（km/s）。核对生成的 my.yaml 后，按[教程](docs/tutorial.zh.md)逐步运行并检查结果。

```bash
swant clean -c my.yaml
swant cc    -c my.yaml
swant disp  -c my.yaml
swant inv   -c my.yaml
```

检查平滑权重时可运行 `swant lcurve -c my.yaml`，选择 `inv.weight` 后重新反演。由反演日志的水平间距选择棋盘格宽（至少两倍间距）。例如间距不大于 1 km 时：

```bash
swant checker -c my.yaml --size 2
```

`swant resolution -c my.yaml` 按深度给出最终模型是多宽、多厚范围内的平均。

## 结果

```text
output/<步骤>/figures/     诊断图
output/<步骤>/params.yaml  设置、推导值及依据
output/<步骤>/log.txt      进度、警告、汇总
output/<步骤>/data/        结果：
  1_clean   days/*.h5, stations_used.csv, availability.csv, record_index.csv
  2_cc      stack.h5, days/*.h5
  3_disp    dispersion.csv, measurements.h5, reference.csv, median_vs_reference.csv, fj.h5
  4_inv     vs_model.csv, start_model.csv, start_fit.csv, residuals.csv, dsurftomo/
  5_lcurve  lcurve.csv
  5_resolution  resolution.csv, depth_kernels.csv, centre_kernels.h5
  5_checker_<size>km  model.csv, recovery.csv
```

采用 model/file 参考时，`3_disp/data/reference_input_*` 保存输入副本。棋盘使用 `--flip-depth` 时目录另加 `_flip<depth>km` 后缀。主要数组为 HDF5，表格为 CSV；`swant export-sac` 可导出叠加后的互相关。`4_inv/data/dsurftomo/` 为 DSurfTomo 格式工程。

## 示例与文档

[两个合成数据示例](examples/README.zh.md)（面阵与测线）分别展示层状模型上的原始记录处理及带构造模型上的反演和棋盘检验。与真值的对比见[方法第 9 节](docs/methods.zh.md#9-合成数据上的准确度)。

![真实与恢复的模型](examples/areal/figures/5_inversion.png)

*面阵示例第二部分，Vs 扰动真值、恢复结果及 2.5 km 棋盘。更多过程图见[示例](examples/README.zh.md)。*

- [教程](docs/tutorial.zh.md)：每步怎样运行及检查结果
- [参数](docs/parameters.zh.md)：配置项、默认值及依据
- [方法](docs/methods.zh.md)：原理、公式、出处和局限
- [示例](examples/README.zh.md)：合成数据处理、图与精度评估
- [Releases](https://github.com/Shubin-Wei/SWANT/releases)：版本改动

## 引用

请引用所用方法的文献（见[方法](docs/methods.zh.md)），尤其是三维反演的 Fang et al. (2015)，以及本软件（[CITATION.cff](CITATION.cff)）。

## 许可

MIT。反演部分（`swant/inversion/dsurf_*.py`）是 DSurfTomo（Fang et al. 2015；MIT 许可）的 Python 移植，包括其中来自 FMST（Rawlinson & Sambridge 2005）的快速行进走时和 Computer Programs in Seismology 的 surfdisp96（Herrmann 2013；MIT 许可）；它们的许可声明见 [LICENSE](LICENSE)。
