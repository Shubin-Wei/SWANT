# 用 Python 画图

中文 | [English](python.md)

`swant.api` 把结果读成 NumPy 数组，便于自己画图。这个例子用 PyGMT 画一个深度的 Vs 和一条剖面。

![一个深度的 Vs 和一条剖面](../figures/gallery/python.svg)

*左：0.4 km 深度的 Vs 和台站。右：沿黑线的 Vs。*

## 命令

```bash
python examples/methods/python/my_figure.py ../swant_quick/config.yaml my_figure.pdf
```

```{literalinclude} ../../examples/methods/python/my_figure.py
:language: python
```

画自己的结果时，复制这个文件，改掉开头的深度和剖面两端的坐标。

## 说明

- 其他结果用同样的方法读取：`api.read_correlations`、`api.read_dispersion`、`api.read_reference`、`api.read_maps`。全部函数见 [Python 函数](../api.zh.md)。
- 各个表格的列见[文件](../files.zh.md#输出文件)。
