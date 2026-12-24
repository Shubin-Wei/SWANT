# 安装

中文 | [English](installation.md)

SWANT 在 Linux 上运行，需要 Python 3.11 至 3.13。先装好 conda（或 mamba）和 git，然后：

```bash
git clone https://github.com/Shubin-Wei/SWANT.git
cd SWANT
conda env create -f environment.yml
conda activate swant
swant check
```

整个过程约十分钟，主要是下载。conda 低于 23.10 时（`conda --version`），光是求解依赖就可能超过半小时：改用 `mamba env create -f environment.yml`，或先升级 conda。

`environment.yml` 已包含 `pip -e .`，创建环境时会从刚克隆的仓库以可编辑模式安装 SWANT。激活环境后，运行 `command -v swant` 和 `swant --version` 核对终端所用命令的路径及版本号。运行 `python -c 'import swant; print(swant.__file__)'` 核对 Python 实际导入的包所在位置，该路径应位于刚克隆的仓库内。

## 装成与我们完全相同的版本

`environment.yml` 装的是各个包的最新版本。要用与本版本测试时完全相同的一套包来重复结果（Linux，x86-64），改用完整清单创建环境：

```bash
conda create -n swant --file conda-linux-64.lock
conda activate swant
pip install --no-deps -e .
swant check
```

## 地图

地图由 GMT 通过 PyGMT 绘制（环境里已包含两者；用 pip 时装 `.[maps]` 并另装 GMT 库）；没有它们时仍可计算并输出数据，地图和剖面可能无法绘制。

## 更新

在克隆的仓库里运行：

```bash
git pull
conda env update -f environment.yml
swant --version
```

## 在自己的电脑上生成文档网站

各页在 GitHub 上可以直接阅读。要在本地生成这个网站，用一个单独的环境：

```bash
python -m venv docs-env
docs-env/bin/pip install -r docs/requirements.txt
docs-env/bin/sphinx-build docs build/docs/en
docs-env/bin/sphinx-build -t zh docs build/docs/zh
```

然后用浏览器打开 `build/docs/zh/index.html`（中文）或 `build/docs/en/index.html`（英文）。
