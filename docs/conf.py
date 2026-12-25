"""Sphinx configuration: one site per language from the same folder (X.md English, X.zh.md Chinese).

pip install -r docs/requirements.txt
sphinx-build -W docs build/docs/en
sphinx-build -W -t zh docs build/docs/zh
"""

import posixpath
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__, "../..").resolve()))  # swant.api, for the page on the Python functions

zh = tags.has("zh")  # noqa: F821 (tags: defined by Sphinx)

project = "SWANT"
author = "SWANT contributors"
release = version = re.search(r'^version = "(.+)"', Path(__file__, "../../pyproject.toml").resolve().read_text(), re.M)[
    1
]
language = "zh_CN" if zh else "en"
locale_dirs = ["locale"]  # sphinx.po: words of the theme in Chinese

extensions = ["myst_parser", "sphinx_copybutton", "sphinx_design", "sphinx.ext.autodoc", "sphinx.ext.napoleon"]
root_doc = "index.zh" if zh else "index"
include_patterns = ["**.zh.md"] if zh else ["**.md"]
exclude_patterns = ["README.md"] if zh else ["README.md", "**.zh.md"]
myst_enable_extensions = ["colon_fence"]  # ::: blocks: the cards of the home page
myst_heading_anchors = 4  # links to headings as on GitHub
myst_fence_as_directive = ["math"]  # ```math, the block formulas of GitHub

html_theme = "furo"
html_title = "SWANT %s" % release
html_show_copyright = False
html_show_sourcelink = False
templates_path = ["_templates"]
html_static_path = ["_static"]
html_css_files = ["site.css"]
html_additional_pages = {"index": "to_home.html"} if zh else {}  # zh/index.html -> zh/index.zh.html

GITHUB = "https://github.com/Shubin-Wei/SWANT/blob/main/"


def site_links(app, docname, source):
    """Links that are right on GitHub but not on the site: to the other language, and to files outside docs/."""
    folder = posixpath.dirname(docname)
    up = "../" * (docname.count("/") + 1)

    def language_link(m):
        page = posixpath.join(folder, m[2])[: -len(".md")]
        return '<a href="%s%s/%s.html">%s</a>' % (up, "en" if zh else "zh", page, m[1])

    def outside(m):
        path = posixpath.normpath(posixpath.join("docs", folder, m[2]))
        return m[0] if path.startswith("docs/") else "%s(%s%s)" % (m[1], GITHUB, path)

    text = re.sub(r"\[(中文|English)\]\(([^)]+\.md)\)", language_link, source[0], count=1)
    source[0] = re.sub(r"(?<!!)(\[[^\]]*\])\((\.\./[^)]+)\)", outside, text)


def setup(app):
    app.connect("source-read", site_links)
