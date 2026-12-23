#!/usr/bin/env python3
"""Adapt the exported Predely HTML pages for the IE11-oriented legacy build.

The script is idempotent and only rewrites the heads, the footer AI link and
the article tab strip. The textual content of the book is never touched.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EARLY_THEME = """<script>
(function () {
  var theme = "light";
  try {
    var saved = window.localStorage.getItem("site-theme");
    if (saved === "dark" || saved === "light") {
      theme = saved;
    } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      theme = "dark";
    }
  } catch (e) {}
  document.documentElement.className = "theme-" + theme;
})();
</script>
"""

FAVICON = """<link rel="shortcut icon" href="{root}assets/favicon.ico">
<link rel="icon" type="image/x-icon" href="{root}assets/favicon.ico">
<link rel="icon" type="image/png" sizes="32x32" href="{root}assets/icons/icon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="{root}assets/icons/icon-16.png">
"""


def root_prefix(text: str) -> str:
    m = re.search(r"window\.SITE_ROOT\s*=\s*'([^']*)'", text)
    return m.group(1) if m else ""


def transform(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text
    root = root_prefix(text)

    # IE must be put into its newest engine mode before anything else.
    if 'http-equiv="X-UA-Compatible"' not in text:
        text = text.replace(
            '<meta charset="utf-8">',
            '<meta charset="utf-8">\n<meta http-equiv="X-UA-Compatible" content="IE=edge">',
            1,
        )

    # Theme is expressed as a class (no CSS custom properties in IE11).
    text = re.sub(
        r'<html lang="ru"[^>]*>',
        '<html lang="ru" class="theme-light">',
        text,
        count=1,
    )
    text = text.replace(
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta name="viewport" content="width=1180">',
    )
    text = re.sub(r'<meta name="color-scheme"[^>]*>\s*', "", text)

    # Drop main-site SEO block: canonical/OG/JSON-LD point to another site.
    text = re.sub(
        r"<!-- ai-seo begin -->.*?<!-- ai-seo end -->\s*",
        "",
        text,
        flags=re.S,
    )
    text = re.sub(
        r'<link rel="alternate" type="text/markdown"[^>]*>\s*',
        "",
        text,
    )

    # Icons: classic ICO/PNG instead of SVG.
    text = re.sub(
        r'<link rel="icon" href="[^"]*favicon\.svg"[^>]*>\s*',
        "",
        text,
    )
    if "assets/favicon.ico" not in text:
        text = text.replace(
            '<meta name="description"',
            FAVICON.format(root=root) + '<meta name="description"',
            1,
        )

    # Stylesheets and the early theme bootstrap.
    text = re.sub(
        r'<link rel="stylesheet" href="([^"]*)assets/style\.css">',
        lambda m: EARLY_THEME + f'<link rel="stylesheet" href="{m.group(1)}assets/aero.css">',
        text,
        count=1,
    )
    # KaTeX is heavy for IE11: load it only where formulas really exist.
    # (The original export included it on 118 pages, but .tex spans are on 19.)
    has_formulas = bool(re.search(r'class="tex(?:\s|")', text))
    if has_formulas:
        if "assets/katex/katex.min.js" not in text:
            text = text.replace(
                f'<link rel="stylesheet" href="{root}assets/aero.css">',
                f'<link rel="stylesheet" href="{root}assets/aero.css">\n'
                f'<link rel="stylesheet" href="{root}assets/katex/katex.min.css">',
                1,
            )
            text = re.sub(
                r'(<script defer src="' + re.escape(root) + r'assets/polyfills\.js"></script>)',
                f'<script defer src="{root}assets/katex/katex.min.js"></script>\n'
                f'<script defer src="{root}assets/katex/contrib/auto-render.min.js"></script>\n'
                r'\1',
                text,
                count=1,
            )
    else:
        text = re.sub(
            r'<link rel="stylesheet" href="[^"]*assets/katex/katex\.min\.css">\s*',
            "",
            text,
        )
        text = re.sub(
            r'<script defer src="[^"]*assets/katex/(?:katex\.min\.js|contrib/auto-render\.min\.js)"></script>\s*',
            "",
            text,
        )

    # Polyscript for IE11 first, then the rest of the application.
    if "assets/polyfills.js" not in text:
        text = re.sub(
            r'<script defer src="([^"]*)assets/app\.js"></script>',
            lambda m: (
                f'<script defer src="{m.group(1)}assets/polyfills.js"></script>\n'
                f'<script defer src="{m.group(1)}assets/app.js"></script>'
            ),
            text,
            count=1,
        )

    # No WebP in IE11.
    text = text.replace("assets/img/cover.webp", "assets/img/cover.jpg")

    # The book is not part of the AI export in this repository.
    text = re.sub(r'\s*<a href="[^"]*llms\.txt">[^<]*</a>\s*', "\n", text)

    # This is already the legacy site: drop links pointing back to itself
    # and the "legacy version" section from the about page.
    text = re.sub(
        r'\s*<a href="https://ikhlasulov\.github\.io/predely-legacy/"[^>]*>[^<]*</a>\s*',
        "\n",
        text,
    )
    text = re.sub(
        r'\s*<section class="article-section" id="legacy">.*?</section>\s*',
        "\n",
        text,
        flags=re.S,
    )

    # Theme switch is a text link in the quick-links row, not an icon button.
    text = re.sub(
        r'\s*<button[^>]*id="theme-toggle"[^>]*>.*?</button>',
        "",
        text,
        count=1,
        flags=re.S,
    )
    theme_button = (
        '\n      <button class="header-link theme-toggle" id="theme-toggle" type="button"'
        ' aria-label="Включить тёмную тему" title="Включить тёмную тему">Тёмная тема</button>'
    )
    text = re.sub(
        r'(<nav class="header-nav"[^>]*>.*?)(\s*</nav>)',
        lambda m: m.group(1) + theme_button + m.group(2),
        text,
        count=1,
        flags=re.S,
    )

    # Separators are standalone elements, not part of links/buttons.
    def rebuild_header_nav(match: re.Match[str]) -> str:
        inner = match.group(2)
        items = re.findall(
            r'<a\b[^>]*>.*?</a>|<button\b[^>]*>.*?</button>',
            inner,
            flags=re.S,
        )
        if not items:
            return match.group(0)
        separator = '<span class="nav-sep" aria-hidden="true">·</span>'
        return match.group(1) + "\n      " + separator.join(items) + "\n    " + match.group(3)

    text = re.sub(
        r'(<nav class="header-nav"[^>]*>)(.*?)(</nav>)',
        rebuild_header_nav,
        text,
        count=1,
        flags=re.S,
    )

    # Search page: tabs must sit on the border of the results panel.
    if 'class="search-toolbar"' in text and 'class="search-panel"' not in text:
        text = re.sub(
            r'(<div class="search-toolbar">.*?</noscript>)',
            lambda m: '<div class="search-panel">\n' + m.group(1) + '\n</div>',
            text,
            count=1,
            flags=re.S,
        )

    # Old-Vector-like order: tabs above the first heading.
    def move_tabs(match: re.Match[str]) -> str:
        block = match.group(0)
        tab = re.search(r'<div class="page-tabs"[^>]*>.*?</div>\s*', block, flags=re.S)
        if not tab:
            return block
        tabs = tab.group(0)
        block = block.replace(tabs, "", 1)
        return block.replace(
            '<header class="article-header">',
            '<header class="article-header">\n    ' + tabs.strip(),
            1,
        )

    text = re.sub(
        r'<header class="article-header">.*?</header>',
        move_tabs,
        text,
        count=1,
        flags=re.S,
    )

    if text != original:
        path.write_text(text, encoding="utf-8")
        return True
    return False


def main() -> None:
    pages = (
        list(ROOT.glob("*.html"))
        + list((ROOT / "articles").glob("*.html"))
        + list((ROOT / "terms").glob("*.html"))
    )
    changed = 0
    for page in sorted(pages):
        if transform(page):
            changed += 1
    print(f"legacyized {changed} of {len(pages)} pages")


if __name__ == "__main__":
    main()
