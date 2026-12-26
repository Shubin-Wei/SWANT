# 程序怎么组织

中文 | [English](architecture.md)

写给想读懂或修改代码的人。怎么用程序见[教程](tutorial/download.zh.md)，每一步算什么见[方法原理](manual/index.zh.md)，改代码的规矩见[参与](contributing.zh.md)。

## 从命令到结果

有哪些步骤、先后次序怎样，见[首页的流程图](index.zh.md#流程)。每一步单独运行：读前面步骤的文件，写自己的文件夹。在代码里，各步走的路都一样：

1. `swant/cli.py` 读命令行，`swant/config.py` 读配置文件。
2. `swant/steps.py` 里的 `STEPS` 表写明每一步的函数、文件夹、前一步、选项，以及结果取决于哪些设置。`api.run` 调用这个函数，所以在脚本里运行和用命令运行是一回事。
3. 函数用 `with Step(...)`（`swant/step.py`）打开自己的文件夹，日志和 `params.yaml` 由它来写。前面步骤的文件用 `need(...)` 取，它先检查结果是否过期。
4. 结果写完后，`step.draw()` 根据这些文件画图。

## 各个步骤

| 命令 | 读什么 | 主要结果 | 入口 |
|---|---|---|---|
| `swant init` | 记录或互相关、台站表 | 配置文件 | `init.py` |
| `swant clean` | 记录、台站表、仪器响应 | `1_clean`：`days/*.h5` | `clean.py` |
| `swant cc` | `days/*.h5`，或互相关文件 | `2_cc`：`stack.h5` | `correlate.py`、`read_correlations.py` |
| `swant disp` | `stack.h5`，算误差时还读 `2_cc` 的 `days/*.h5` | `3_disp`：`dispersion.csv`、`measurements.h5` | `disp_run.py` |
| `swant inv` | `dispersion.csv` | `4_inv`：`vs_model.csv`、`dsurftomo/` | `inversion/run.py` |

可选步骤的文件夹以 `5_` 开头，各自的模块见 `STEPS`。全部文件和各列的含义见[输入与输出文件](files.zh.md)。

## 仓库里的文件夹

```text
swant/                    到频散为止的各步，以及各步共用的部分
  steps.py  step.py       步骤表；一步的文件夹、日志和检查
  config_template.yaml    全部设置和默认值
  api.py                  公开的 Python 函数
  resources.py  lock.py   核数、内存和工作进程；防止两次运行同时改一份结果
  inversion/              swant inv 和它后面的步骤，以及 swant maps
    dsurf_*.py            按 DSurfTomo 写的走时、核函数和迭代
  plotting/               每一步的图各一个模块，用 GMT 绘制；颜色在 colours.py
tests/                    单元测试，以及整个流程的小算例
examples/                 有已知答案的算例，目录见 examples/README.md
docs/                     本网站，中英两种语言
.github/workflows/        每次推送后的测试，以及网站
```

每个模块开头的说明写着它算什么、读写哪些文件、依据哪些文献。

## 重用与中断

`params.yaml` 记着这次运行的设置、输入文件的校验和、前面各步完成的时间，以及状态：`running`、`finished` 或 `stopped`。`need` 据此判断结果能不能用；不能用时，写明要重跑哪条命令。哪些设置影响哪一步，写在 `STEPS` 的 `inputs` 里。

`swant clean` 和 `swant cc` 每天写一个文件，设置和输入都没变的日期直接沿用；其余步骤每次从头算。每天的文件写完整之后才改成正式的文件名。使用时怎样重跑，见[重跑与导出](commands.zh.md)。

## 设置

全部设置和默认值只写在 `config_template.yaml` 里，配置文件中出现它没有的键就报错。与数据有关的值由 `swant init` 填写（[规则](init_rules.zh.md)）。各步自己推算的值连同规则写进 `params.yaml`。每项设置的含义和依据见[参数](parameters.zh.md)。

加一项设置：写进模板并加注释，在 `config.py` 里检查取值，影响结果的还要写进 `inputs`，再在中英两版“参数”页里说明。

加一个步骤：写好它的函数和画图模块，在 `STEPS` 里加一项，并把文件夹列进“输入与输出文件”。命令、`api.run` 和 `swant figures` 都从这一项得来，不用另写。

## 测试与文档

测试文件按所测的内容命名。`test_pipeline.py` 用小数据把各步依次跑一遍，`test_docs.py` 和 `test_steps.py` 核对文档与程序是否一致。`tests/data` 里的数值由原版程序算出，不能换成 SWANT 自己的结果。改了计算以后，还要跑一遍[安装页的例子](installation.zh.md#两分钟的例子)，与那里给出的数值对照。

各类页面放在哪里，见[参与](contributing.zh.md#修改文档)。

## 常见的坑

- **旧的编译结果。** Numba 把编译好的函数存在模块旁边。改了一个被别的模块调用的编译函数，调用它的模块可能仍在用旧代码。删掉 `swant/` 下的 `*.nbi` 和 `*.nbc`，或把 `NUMBA_CACHE_DIR` 设成一个新文件夹。
- **与 DSurfTomo 一致的数值。** `dsurf_*.py` 的求和次序和单精度都照原版，整理代码时可能改变结果。
- **时移的正负。** 台对里的台站按名称排序，正时移是从台站 1 传到台站 2 的能量。
- **工作进程。** 用 `resources.processes` 启动，步骤停下时它们也跟着停。每个进程里要用 `limit_threads` 限制 BLAS 的线程数，否则都会去占所有的核。
- **画图。** 画图模块只根据结果文件画图，否则 `swant figures` 没法重画。
