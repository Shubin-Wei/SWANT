# Contributing

[中文](contributing.zh.md) | English

## Ask a question or report a problem

Open an [issue](https://github.com/Shubin-Wei/SWANT/issues). For a problem use the bug template: `swant --version`, `swant check`, the command, and the `log.txt` of the step that failed. Do not attach data you may not share; a small example that shows the problem is the most useful. Many messages are explained in [Troubleshooting](troubleshooting.md).

## Change the code

[How the program is organised](architecture.md) shows which module does what and how a step runs.

- One purpose per commit; formatting in its own commit.
- One responsibility per module; about 500 lines is the point to check whether a module holds several.
- Every method or default needs a source (literature or theory), or is labelled "convention" in [Parameters](parameters.md). Nothing for one particular data set.
- No silent failures: errors say what is wrong and what to change.
- A changed setting or method: update `swant/config_template.yaml` and the documents (English and Chinese).

Before a pull request:

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
python -m pytest tests
```

## Change the documents

Every page exists twice, `page.md` in English and `page.zh.md` in Chinese, with the same headings in the same order. Each thing is written in one place and linked from the others:

| Folder | Holds |
|---|---|
| `docs/tutorial` | one run from the download to the tested model: for each step a sentence, the command, the figure and how to read it |
| `docs/gallery` | one page for each result, kind of data, correction and test: the figure, the complete commands, and what is particular |
| `docs/validation` | results against the truth, published models and other programs, as numbers |
| `docs/manual` | principles, formulas and sources, one page for each step |
| `examples` | the code of the examples |
| `docs/scripts` | the scripts that draw the figures of the documents |

A page that moves gets a line in `docs/moved.txt`, so that its old address still leads to it.

Build both languages before you send a change; `-W` turns a broken link into an error:

```bash
python -m venv docs-env
docs-env/bin/pip install -r docs/requirements.txt -e .
docs-env/bin/sphinx-build -W docs build/docs/en
docs-env/bin/sphinx-build -W -t zh docs build/docs/zh
```

Then open `build/docs/en/index.html` or `build/docs/zh/index.html` in a browser. No web server is needed, and each page links to the same page in the other language.

```{toctree}
:hidden:

architecture
```
