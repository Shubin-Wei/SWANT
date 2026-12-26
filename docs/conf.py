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

GITHUB = "https://github.com/Shubin-Wei/SWANT"

html_theme = "pydata_sphinx_theme"
html_title = "SWANT %s" % release
html_favicon = "_static/logo/favicon.svg"
html_theme_options = {
    # the top bar is dark in both colour modes
    "logo": {"image_light": "_static/logo/logo-dark.svg", "image_dark": "_static/logo/logo-dark.svg"},
    "icon_links": [{"name": "GitHub", "url": GITHUB, "icon": "fa-brands fa-github"}],
    "navbar_center": ["site-menu.html"],
    "navbar_persistent": ["search-button-field.html", "language.html"],
    "secondary_sidebar_items": {"**": ["page-toc"], root_doc: [], "gallery.zh" if zh else "gallery": []},
    "primary_sidebar_end": [],
    "footer_start": ["site-footer.html"],
    "footer_end": [],
    "search_bar_text": "搜索文档……" if zh else "Search the documentation",
    "navigation_with_keys": False,
}
html_sidebars = {"**": ["site-tree.html"]}
html_show_copyright = False
html_show_sourcelink = False
templates_path = ["_templates"]
html_static_path = ["_static"]
html_css_files = ["site.css"]
html_additional_pages = {"index": "to_home.html"} if zh else {}  # zh/index.html -> zh/index.zh.html


def site_links(app, docname, source):
    """What is right on GitHub but not on the site: the line with the other language, links to files outside docs/."""
    folder = posixpath.dirname(docname)

    def outside(m):
        path = posixpath.normpath(posixpath.join("docs", folder, m[2]))
        return m[0] if path.startswith("docs/") else "%s(%s%s)" % (m[1], GITHUB + "/blob/main/", path)

    # the top bar has the link to the other language
    text = re.sub(
        r"^(\[中文\]\([^)]+\) \| English|中文 \| \[English\]\([^)]+\))\n", "\n", source[0], count=1, flags=re.M
    )
    source[0] = re.sub(r"(?<!!)(\[[^\]]*\])\((\.\./[^)]+)\)", outside, text)


def other_language(app, pagename, templatename, context, doctree):
    """For the templates: the address of this page in the other language, and what page names end with in this one."""
    page = pagename
    if pagename in app.env.found_docs:  # not the search page, which has one name
        page = pagename.removesuffix(".zh") if zh else pagename + ".zh"
    context["other_language"] = "%s%s/%s.html" % ("../" * (pagename.count("/") + 1), "en" if zh else "zh", page)
    context["page_suffix"] = ".zh" if zh else ""


def setup(app):
    app.connect("source-read", site_links)
    app.connect("html-page-context", other_language)
