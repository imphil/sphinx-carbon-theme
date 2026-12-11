"""Build tests: the demo docs build cleanly and the output has the theme's structure."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

DOCS = Path(__file__).parent.parent / "docs"


def build(srcdir: Path, outdir: Path) -> str:
    """Build HTML in a fresh process; return the warning output.

    A subprocess per build keeps Sphinx/docutils global state (registered
    nodes, directives) from leaking between builds.
    """
    result = subprocess.run(
        [sys.executable, "-m", "sphinx", "-b", "html", "-E", "-q", str(srcdir), str(outdir)],
        capture_output=True,
        text=True,
        env={**os.environ, "NO_COLOR": "1"},
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return result.stderr


@pytest.fixture(scope="module")
def demo(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("demo")
    warnings = build(DOCS, out)
    assert warnings == "", warnings
    return out


def soup(path: Path) -> BeautifulSoup:
    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")


def test_static_assets_copied(demo: Path) -> None:
    static = demo / "_static"
    assert (static / "scripts" / "carbon-sphinx.js").is_file()
    assert (static / "styles" / "carbon-sphinx.css").is_file()
    assert (static / "fonts" / "plex.css").is_file()
    assert (static / "fonts" / "IBMPlexSans-Regular.woff2").is_file()
    assert (static / "fonts" / "IBMPlexSerif-Regular.woff2").is_file()


def test_page_structure(demo: Path) -> None:
    page = soup(demo / "kitchen-sink" / "code.html")
    body = page.body
    assert "cds--white" in body["class"]
    assert body["data-light-theme"] == "white"
    assert body["data-dark-theme"] == "g100"
    # The UI shell is static HTML with Carbon's classes: complete on first
    # paint, no custom elements that wait for JavaScript.
    assert page.select_one("header.cds--header") is not None
    assert page.select_one("nav.cds--side-nav#carbon-side-nav") is not None
    assert not [tag.name for tag in page.find_all(lambda t: "-" in t.name)]
    assert page.find("main", id="main-content") is not None
    assert page.select_one("article.carbon-article h1").get_text(strip=True).startswith("Code")
    # Current page is marked in the navigation.
    current = page.select_one(".carbon-nav-tree a.current")
    assert current is not None and current.get_text(strip=True) == "Code"
    # Breadcrumbs and pager.
    assert page.select("nav.carbon-breadcrumb .cds--breadcrumb-item")
    assert page.select_one("a.carbon-pager__link--prev") is not None
    # Module script with cache-busting query.
    script = page.find("script", attrs={"type": "module"})
    assert "carbon-sphinx.js?v=" in script["src"]


def test_no_cdn_requests(demo: Path) -> None:
    """Everything is served locally; no third-party URLs in head."""
    page = soup(demo / "index.html")
    for tag in page.head.find_all(["link", "script"]):
        url = tag.get("href") or tag.get("src") or ""
        assert not url.startswith(("http://", "https://", "//")), url


def test_icons_inlined(demo: Path) -> None:
    page = soup(demo / "index.html")
    assert page.select(".cds--header__global .cds--header__action svg")


def test_search_page(demo: Path) -> None:
    page = soup(demo / "search.html")
    field = page.select_one("article .cds--search input[name=q]")
    assert field is not None


def test_header_actions(demo: Path) -> None:
    page = soup(demo / "kitchen-sink" / "index.html")
    # Without JavaScript the search action is a plain link to the search page.
    search = page.select_one("a[data-carbon-search-toggle]")
    assert search["href"] == "../search.html"
    # Each action is named by its Carbon tooltip.
    for action in page.select(".cds--header__global .cds--header__action"):
        tooltip = page.find(id=action["aria-labelledby"])
        assert tooltip is not None and tooltip["role"] == "tooltip"
        assert tooltip.get_text(strip=True)
    toggle = page.select_one("[data-carbon-menu-toggle]")
    assert toggle["aria-controls"] == "carbon-side-nav"


def test_options(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        "html_theme = 'carbon'\n"
        "html_theme_options = {\n"
        "    'light_theme': 'g10',\n"
        "    'dark_theme': 'g90',\n"
        "    'header_prefix': 'IBM',\n"
        "    'header_links': [{'name': 'Home', 'doc': 'index'}, {'name': 'Ext', 'url': 'https://example.com'}],\n"
        "    'show_toc': False,\n"
        "}\n"
    )
    (src / "index.rst").write_text("Title\n=====\n\nSection\n-------\n\nText.\n")
    warnings = build(src, tmp_path / "out")
    assert warnings == "", warnings
    page = soup(tmp_path / "out" / "index.html")
    assert page.body["data-light-theme"] == "g10"
    assert page.body["data-dark-theme"] == "g90"
    name = page.select_one("a.cds--header__name")
    assert name.select_one(".cds--header__name--prefix").get_text() == "IBM"
    items = page.select(".cds--header__nav a.cds--header__menu-item")
    assert [i["href"] for i in items] == ["#", "https://example.com"]
    assert page.select_one(".carbon-toc") is None
    assert page.select_one(".carbon-edit-link") is None


def test_edit_link(tmp_path: Path) -> None:
    src = tmp_path / "src"
    (src / "guide").mkdir(parents=True)
    (src / "conf.py").write_text(
        "html_theme = 'carbon'\n"
        "html_theme_options = {\n"
        "    'source_repository': 'https://github.com/org/proj/',\n"
        "    'source_branch': 'dev',\n"
        "    'source_directory': 'docs/',\n"
        "}\n"
    )
    (src / "index.rst").write_text("Title\n=====\n\n.. toctree::\n\n   guide/page\n")
    (src / "guide" / "page.rst").write_text("Page\n====\n")
    warnings = build(src, tmp_path / "out")
    assert warnings == "", warnings
    page = soup(tmp_path / "out" / "guide" / "page.html")
    header_link = page.select_one("a.cds--header__action[aria-labelledby='carbon-tooltip-repository']")
    assert header_link["href"] == "https://github.com/org/proj"
    link = page.select_one(".carbon-edit-link a")
    assert link["href"] == "https://github.com/org/proj/edit/dev/docs/guide/page.rst"
    assert link.get_text(strip=True) == "Edit this page on GitHub"
    # Generated pages have no source file to edit.
    assert soup(tmp_path / "out" / "genindex.html").select_one(".carbon-edit-link") is None


def test_edit_link_template(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        "html_theme = 'carbon'\n"
        "html_theme_options = {'source_edit_link': 'https://git.example.com/edit/{filename}'}\n"
    )
    (src / "index.rst").write_text("Title\n=====\n")
    warnings = build(src, tmp_path / "out")
    assert warnings == "", warnings
    page = soup(tmp_path / "out" / "index.html")
    link = page.select_one(".carbon-edit-link a")
    assert link["href"] == "https://git.example.com/edit/index.rst"
    assert link.get_text(strip=True) == "Edit this page"
    # No source_repository, no header link.
    assert page.select_one("[aria-labelledby='carbon-tooltip-repository']") is None


def test_repository_unknown_host(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        "html_theme = 'carbon'\n"
        "html_theme_options = {'source_repository': 'https://codeberg.org/org/proj'}\n"
    )
    (src / "index.rst").write_text("Title\n=====\n")
    warnings = build(src, tmp_path / "out")
    assert warnings == "", warnings
    page = soup(tmp_path / "out" / "index.html")
    # Header link with a generic icon; no edit link (URL layout unknown).
    repo = page.select_one("a[aria-labelledby='carbon-tooltip-repository']")
    assert repo["href"] == "https://codeberg.org/org/proj"
    assert page.select_one(".carbon-edit-link") is None


def test_toc_depth(demo: Path) -> None:
    page = soup(demo / "kitchen-sink" / "api.html")
    toc = page.select_one("aside.carbon-toc")
    assert toc["data-depth"] == "1"
    # Label for assistive technology only.
    assert "carbon-visually-hidden" in toc.select_one("#carbon-toc-title")["class"]


def test_invalid_theme_zone_warns(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    (src / "conf.py").write_text(
        "html_theme = 'carbon'\nhtml_theme_options = {'dark_theme': 'purple'}\n"
    )
    (src / "index.rst").write_text("Title\n=====\n")
    warnings = build(src, tmp_path / "out")
    assert "invalid dark_theme 'purple'" in warnings
    page = soup(tmp_path / "out" / "index.html")
    assert page.body["data-dark-theme"] == "g100"
