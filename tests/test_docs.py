"""The documents against the program: the messages they quote, the settings they name, the pages the program names."""

import ast
import re
import runpy
from pathlib import Path

import pytest

from swant import config

ROOT = Path(__file__).parents[1]
DOCS = ROOT / "docs"
SOURCES = [p.read_text() for p in sorted((ROOT / "swant").rglob("*.py"))]


def texts():
    """Every string of the program, the pieces of one written over several lines joined."""
    nodes = (node for source in SOURCES for node in ast.walk(ast.parse(source)))
    return [node.value for node in nodes if isinstance(node, ast.Constant) and isinstance(node.value, str)]


def test_the_quoted_messages_are_those_of_the_program():
    program = texts()
    pages = [re.findall(r"```text\n(.+?)\n```", (DOCS / name).read_text(), re.S)
             for name in ("troubleshooting.md", "troubleshooting.zh.md")]  # fmt: skip
    assert pages[0] == pages[1] and len(pages[0]) >= 15
    for message in pages[0]:  # "…": a part that changes from run to run
        pattern = re.compile(".+?".join(re.escape(part) for part in message.strip("… ").split("…")), re.S)
        assert any(pattern.search(text) for text in program), message


@pytest.mark.parametrize("page", ["parameters.md", "parameters.zh.md"])
def test_the_page_on_the_parameters_lists_every_setting(page):
    text = (DOCS / page).read_text()
    names = [key for section in config.defaults().values() if isinstance(section, dict) for key in section]
    assert [name for name in names if not re.search(r"`(\w+\.)?%s`" % name, text)] == []


def test_every_page_has_its_translation_with_the_same_headings():
    for page in DOCS.rglob("*.md"):
        if not page.name.endswith(".zh.md") and page.name != "README.md":
            levels = [
                re.findall(r"^#+(?= )", re.sub(r"```.*?```", "", p.read_text(), flags=re.S), re.M)
                for p in (page, page.with_suffix(".zh.md"))
            ]
            assert levels[0] == levels[1], page
            for p, other in ((page, page.with_suffix(".zh.md")), (page.with_suffix(".zh.md"), page)):
                assert "](%s)" % other.name in "".join(p.read_text().splitlines(True)[:4]), p  # to the other language


def moved_pages():
    lines = (DOCS / "moved.txt").read_text().splitlines()
    return dict(line.split() for line in lines if not line.startswith("#"))


def test_the_old_addresses_lead_to_pages():
    moved = moved_pages()
    for old, new in moved.items():
        for end in (".md", ".zh.md"):
            assert (DOCS / (new + end)).exists() and not (DOCS / (old + end)).exists(), (old, new)


def test_the_flow_chart_is_that_of_its_script_and_links_to_pages():  # Sphinx does not check links in HTML
    chart = runpy.run_path(str(DOCS / "scripts" / "flowchart.py"))["chart"]
    for zh, name in enumerate(("flowchart.html", "flowchart.zh.html")):
        text = (DOCS / "figures" / name).read_text()
        assert text == chart(zh), "run docs/scripts/flowchart.py"
        links = re.findall(r'href="(.+?)\.html"', text)
        assert links and [link for link in links if not (DOCS / (link + ".md")).exists()] == []


def test_the_pages_named_by_the_program_exist():
    template = (ROOT / "swant" / "config_template.yaml").read_text()
    named = {m for source in [*SOURCES, template] for m in re.findall(r"docs/([\w/.]+?)\.md", source)}
    assert (
        named
        and [name for name in sorted(named) if not (DOCS / (moved_pages().get(name, name) + ".md")).exists()] == []
    )
