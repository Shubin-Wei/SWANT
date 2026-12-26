# Contributing

[中文](contributing.zh.md) | English

## Ask a question or report a problem

Open an [issue](https://github.com/Shubin-Wei/SWANT/issues). For a problem use the bug template: `swant --version`, `swant check`, the command, and the `log.txt` of the step that failed. Do not attach data you may not share; a small example that shows the problem is the most useful. Many messages are explained in [Troubleshooting](troubleshooting.md).

## Change the code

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
| `docs/basics` | concepts, for readers new to ambient noise |
| `docs/tutorial` | the main line, one page per step |
| `docs/howto` | one page per task: when to use it, how to run it, how to read the result |
| `docs/methods` | principles, formulas and sources |
| `docs/examples`, `examples` | the pages and the code of the examples |
| `docs/scripts` | the scripts that draw the figures of the documents |

Build both languages before you send a change; `-W` turns a broken link into an error:

```bash
python -m venv docs-env
docs-env/bin/pip install -r docs/requirements.txt -e .
docs-env/bin/sphinx-build -W docs build/docs/en
docs-env/bin/sphinx-build -W -t zh docs build/docs/zh
```

Then open `build/docs/en/index.html` or `build/docs/zh/index.html` in a browser. No web server is needed, and each page links to the same page in the other language.
