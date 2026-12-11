"""A Sphinx theme implementing the IBM Carbon Design System."""

from __future__ import annotations

import hashlib
from functools import cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

from sphinx.util import logging

if TYPE_CHECKING:
    from docutils.nodes import document
    from sphinx.application import Sphinx

try:
    __version__ = version("sphinx-carbon-theme")
except PackageNotFoundError:  # running from a source tree without installing
    __version__ = "0.0.0"

THEME_PATH = Path(__file__).parent / "theme" / "carbon"

#: Carbon theme zones that may be configured for light and dark mode.
CARBON_THEMES = ("white", "g10", "g90", "g100")

logger = logging.getLogger(__name__)


@cache
def _asset_query() -> str:
    """Return a cache-busting query string for the bundled JavaScript."""
    script = THEME_PATH / "static" / "scripts" / "carbon-sphinx.js"
    try:
        digest = hashlib.sha256(script.read_bytes()).hexdigest()[:12]
    except FileNotFoundError:
        msg = (
            f"{script} is missing. The theme's static assets have not been "
            "built; run `npm ci && npm run build` in the theme repository, or "
            "install a released wheel."
        )
        raise RuntimeError(msg) from None
    return f"?v={digest}"


def _theme_zone(context: dict[str, Any], option: str, default: str) -> str:
    value = str(context.get(f"theme_{option}", default)).strip()
    if value in CARBON_THEMES:
        return value
    logger.warning(
        "carbon theme: invalid %s %r, expected one of %s; using %r",
        option,
        value,
        ", ".join(CARBON_THEMES),
        default,
        type="carbon_theme",
        once=True,
    )
    return default


def _header_links(context: dict[str, Any]) -> list[dict[str, str]]:
    """Normalise the ``header_links`` option.

    Each entry is a mapping with ``name`` and either ``url`` (used as is)
    or ``doc`` (a document name resolved relative to the current page).
    """
    raw = context.get("theme_header_links") or []
    if isinstance(raw, str):
        if raw.strip():
            logger.warning(
                "carbon theme: header_links must be a list of dicts, not a string",
                type="carbon_theme",
                once=True,
            )
        return []
    links = []
    pathto = context["pathto"]
    for entry in raw:
        if not isinstance(entry, dict) or "name" not in entry:
            logger.warning(
                "carbon theme: ignoring header_links entry %r", entry, type="carbon_theme", once=True
            )
            continue
        if "doc" in entry:
            url = pathto(entry["doc"])
        else:
            url = entry.get("url", "#")
        links.append({"name": str(entry["name"]), "url": url})
    return links


def _theme_str(context: dict[str, Any], option: str) -> str:
    return str(context.get(f"theme_{option}") or "").strip()


#: Hosts whose URL layout is known: (substring of the host, display name,
#: icon, path of the edit view below the repository URL).
_REPOSITORY_HOSTS = (
    ("github", "GitHub", "logo--github", "edit"),
    ("gitlab", "GitLab", "logo--gitlab", "-/edit"),
)


def _repository(context: dict[str, Any]) -> dict[str, str] | None:
    """Describe the ``source_repository`` option (header icon, edit links)."""
    url = _theme_str(context, "source_repository").rstrip("/")
    if not url:
        return None
    host = urlsplit(url).netloc.lower()
    for marker, name, icon, edit_path in _REPOSITORY_HOSTS:
        if marker in host:
            return {"url": url, "name": name, "icon": icon, "edit_path": edit_path}
    return {"url": url, "name": "", "icon": "repo--source-code", "edit_path": ""}


def _edit_link(
    app: Sphinx, context: dict[str, Any], pagename: str, repository: dict[str, str] | None
) -> tuple[str, str]:
    """Return the "edit this page" URL and host name, or empty strings.

    Furo's options: ``source_edit_link`` (a URL with a ``{filename}``
    placeholder), or ``source_repository`` on GitHub or GitLab plus
    ``source_branch`` and ``source_directory``.
    """
    # Only pages built from a source file (not genindex, search, ...).
    if pagename not in app.env.found_docs:
        return "", ""
    filename = Path(app.env.doc2path(pagename, base=False)).as_posix()
    template = _theme_str(context, "source_edit_link")
    if template:
        return template.format(filename=filename), ""
    if not repository or not repository["edit_path"]:
        return "", ""
    branch = _theme_str(context, "source_branch") or "main"
    directory = _theme_str(context, "source_directory").strip("/")
    path = f"{directory}/{filename}" if directory else filename
    url = f"{repository['url']}/{repository['edit_path']}/{branch}/{path}"
    return url, repository["name"]


def _html_page_context(
    app: Sphinx,
    pagename: str,
    templatename: str,
    context: dict[str, Any],
    doctree: document | None,
) -> None:
    # Only act for the carbon theme (or a theme inheriting from it): those
    # are the only ones defining the carbon options.
    if "theme_light_theme" not in context or "theme_dark_theme" not in context:
        return
    context["carbon_version"] = __version__
    context["carbon_asset_query"] = _asset_query()
    context["carbon_light_theme"] = _theme_zone(context, "light_theme", "white")
    context["carbon_dark_theme"] = _theme_zone(context, "dark_theme", "g100")
    context["carbon_header_links"] = _header_links(context)
    repository = _repository(context)
    context["carbon_repository"] = repository
    context["carbon_edit_url"], context["carbon_edit_host"] = _edit_link(
        app, context, pagename, repository
    )


def setup(app: Sphinx) -> dict[str, Any]:
    app.add_html_theme("carbon", str(THEME_PATH))
    app.connect("html-page-context", _html_page_context)
    return {
        "version": __version__,
        "parallel_read_safe": True,
        "parallel_write_safe": True,
    }
