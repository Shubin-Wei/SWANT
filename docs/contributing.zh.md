# 参与

中文 | [English](contributing.md)

## 提问和报告问题

新建 [issue](https://github.com/Shubin-Wei/SWANT/issues)。报告问题时用 bug 模板：`swant --version`、`swant check`、运行的命令，以及出错那一步的 `log.txt`。不要附上不能公开的数据；能复现问题的小算例最有用。许多提示的含义见[常见报错](troubleshooting.zh.md)。

## 修改代码

哪个模块管什么、一个步骤怎样运行，见[程序怎么组织](architecture.zh.md)。

- 一次提交一件事；格式化单独提交。
- 一个模块一个职责；约 500 行时检查是否混了几个职责。
- 每个方法或默认值都要有出处（文献或理论），否则在[参数](parameters.zh.md)里标为“约定”。不为某一批数据加功能。
- 不静默失败：报错说明哪里不对、该改什么。
- 改了设置或方法：同步更新 `swant/config_template.yaml` 和文档（中英两版）。

提交 pull request 之前：

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
python -m pytest tests
```

## 修改文档

每页有两份，`page.md` 是英文，`page.zh.md` 是中文，标题相同、次序相同。一项内容只写在一处，别处用链接：

| 文件夹 | 内容 |
|---|---|
| `docs/tutorial` | 从下载到检验模型的一次完整运行：每步一句说明、命令、图和怎样看图 |
| `docs/gallery` | 每种结果、数据、改正和检验各一页：图、完整的命令，以及它的特别之处 |
| `docs/validation` | 与真值、已发表模型、其他程序的对比，只列数字 |
| `docs/manual` | 原理、公式和出处，每步一页 |
| `examples` | 示例的代码 |
| `docs/scripts` | 画文档插图的脚本 |

页面换了位置时，在 `docs/moved.txt` 里加一行，旧网址就仍能跳到新页。

提交之前两种语言都要生成一遍；加 `-W` 时，断掉的链接会报错：

```bash
python -m venv docs-env
docs-env/bin/pip install -r docs/requirements.txt -e .
docs-env/bin/sphinx-build -W docs build/docs/en
docs-env/bin/sphinx-build -W -t zh docs build/docs/zh
```

然后用浏览器打开 `build/docs/en/index.html` 或 `build/docs/zh/index.html`。不需要网页服务器，每一页都有到另一种语言同一页的链接。

```{toctree}
:hidden:

architecture.zh
```
