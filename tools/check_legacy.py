#!/usr/bin/env python3
"""Static compatibility checks for the IE11-oriented Predely build.

Uses only the Python standard library. Exit code 0 means all checks passed.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def css_without_comments(text: str) -> str:
    return re.sub(r"/\*.*?\*/", "", text, flags=re.S)


def check_css() -> None:
    css_path = ROOT / "assets" / "aero.css"
    if not css_path.exists():
        fail("assets/aero.css is missing")
        return
    raw = css_path.read_text(encoding="utf-8")
    css = css_without_comments(raw)
    if css.count("{") != css.count("}"):
        fail("aero.css: unbalanced braces")

    forbidden = {
        r"var\(": "CSS custom properties",
        r"display\s*:\s*(?:inline-)?grid\b": "CSS Grid",
        r"display\s*:\s*(?:inline-)?flex\b": "flexbox (not used in this layout)",
        r"(?<!column-)gap\s*:": "flex/grid gap",
        r"position\s*:\s*sticky\b": "position: sticky",
        r":focus-visible\b": ":focus-visible",
        r"\bflow-root\b": "display: flow-root",
        r"scroll-(?:margin|padding)": "scroll-margin/scroll-padding",
        r"(?<![-\w])(?:min|max|clamp)\(": "CSS min()/max()/clamp()",
        r"(?<![-\w])inset\s*:": "CSS inset",
        r"overflow-wrap\s*:\s*anywhere": "overflow-wrap: anywhere",
        r"\d+dvh\b": "dynamic viewport units",
        r"backdrop-filter\s*:": "backdrop-filter",
        r"@supports\b": "@supports",
    }
    for pattern, label in forbidden.items():
        if re.search(pattern, css):
            fail(f"aero.css contains IE11-incompatible feature: {label}")

    for needle in ("@font-face", "Amiri-Regular.woff", ".theme-dark", "@media print"):
        if needle not in raw:
            fail(f"aero.css: expected {needle!r}")


def strip_js_literals(text: str) -> str:
    """Remove comments and string literals so keyword checks do not hit text."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    text = re.sub(r"'(?:\\.|[^'\\])*'", "''", text)
    text = re.sub(r'"(?:\\.|[^"\\])*"', '""', text)
    return text


def check_js() -> None:
    files = [
        ROOT / "assets" / "polyfills.js",
        ROOT / "assets" / "app.js",
        ROOT / "assets" / "search.js",
    ]
    for path in files:
        if not path.exists():
            fail(f"{path.relative_to(ROOT)} is missing")
            continue
        text = strip_js_literals(path.read_text(encoding="utf-8"))
        es6 = {
            r"=>": "arrow function",
            r"\bconst\b": "const",
            r"\blet\b": "let",
            r"\bclass\b(?!\s*=)": "class",
            r"`": "template literal",
            r"\?\.(?!\d)": "optional chaining",
            r"\?\?": "nullish coalescing",
            r"\bURLSearchParams\b": "URLSearchParams",
            r"\bnew\s+URL\b": "URL constructor",
        }
        for pattern, label in es6.items():
            if re.search(pattern, text):
                fail(f"{path.relative_to(ROOT)} uses non-ES5 / unsupported feature: {label}")

    katex_js = ROOT / "assets" / "katex" / "katex.min.js"
    katex_css = ROOT / "assets" / "katex" / "katex.min.css"
    if not katex_js.exists() or not katex_css.exists():
        fail("KaTeX assets are missing")
    else:
        js = strip_js_literals(katex_js.read_text(encoding="utf-8"))
        if ("=>" in js or re.search(r"\b(?:const|let)\b", js)
                or re.search(r"\bclass\b(?!\s*=)", js) or re.search(r"\?\.(?!\d)", js)):
            fail("katex.min.js is not the ES5/IE11-compatible build")
        if "0.15.6" not in katex_css.read_text(encoding="utf-8"):
            fail("katex.min.css is not version 0.15.6")
        for ext in ("KaTeX_Main-Regular.woff", "KaTeX_Main-Regular.ttf"):
            if not (ROOT / "assets" / "katex" / "fonts" / ext).exists():
                fail(f"KaTeX font fallback is missing: {ext}")


def html_pages() -> list[Path]:
    return (
        list(ROOT.glob("*.html"))
        + list((ROOT / "articles").glob("*.html"))
        + list((ROOT / "terms").glob("*.html"))
    )


def check_pages() -> None:
    pages = html_pages()
    if len(pages) != 128:
        fail(f"expected 128 HTML pages, found {len(pages)}")
    if len(list((ROOT / "articles").glob("*.html"))) != 76:
        fail("expected 76 article pages")
    if len(list((ROOT / "terms").glob("*.html"))) != 39:
        fail("expected 39 term pages")

    formula_pages = 0
    katex_pages = 0
    for page in pages:
        rel = page.relative_to(ROOT)
        text = page.read_text(encoding="utf-8")
        for needle, label in (
            ('http-equiv="X-UA-Compatible" content="IE=edge"', "IE=edge meta"),
            ('name="viewport" content="width=1180"', "fixed legacy viewport"),
            ("assets/aero.css", "aero.css"),
            ("assets/polyfills.js", "polyfills.js"),
            ("assets/app.js", "app.js"),
        ):
            if needle not in text:
                fail(f"{rel}: missing {label}")
        for forbidden, label in (
            ("assets/style.css", "old stylesheet"),
            ("assets/img/cover.webp", "WebP in <img>"),
            ("favicon.svg", "SVG favicon"),
            ("llms.txt", "AI export link"),
        ):
            if forbidden in text:
                fail(f"{rel}: contains {label}")
        has_formulas = bool(re.search(r'class="tex(?:\s|")', text))
        has_katex = "assets/katex/katex.min.js" in text
        if has_formulas:
            formula_pages += 1
            if not has_katex or "assets/katex/katex.min.css" not in text:
                fail(f"{rel}: formulas exist but KaTeX is not connected")
        if has_katex:
            katex_pages += 1
            if not has_formulas:
                fail(f"{rel}: KaTeX loaded on a page without formulas")

        ids = set(re.findall(r'\bid="([^"]+)"', text))
        for anchor in re.findall(r'href="#([^"]+)"', text):
            if anchor and anchor not in ids:
                fail(f"{rel}: same-page anchor #{anchor} has no target")

        for value in re.findall(r'\b(?:href|src)="([^"]+)"', text):
            parsed = urlsplit(value)
            if parsed.scheme or value.startswith("//") or value.startswith("data:"):
                continue
            if not parsed.path:
                continue
            target = (page.parent / unquote(parsed.path)).resolve()
            try:
                target.relative_to(ROOT)
            except ValueError:
                fail(f"{rel}: link escapes repository: {value}")
                continue
            if not target.exists():
                fail(f"{rel}: broken local reference: {value}")

    if formula_pages != 19:
        fail(f"expected formulas on 19 pages, found {formula_pages}")
    if katex_pages != formula_pages:
        fail(f"KaTeX loaded on {katex_pages} pages, formulas on {formula_pages}")


def check_assets() -> None:
    required = [
        "assets/aero.css",
        "assets/polyfills.js",
        "assets/app.js",
        "assets/search.js",
        "assets/titles.js",
        "assets/search-data.js",
        "assets/fonts/Amiri-Regular.woff",
        "assets/fonts/Amiri-Regular.woff2",
        "assets/img/cover.jpg",
        "assets/favicon.ico",
        "assets/icons/icon-16.png",
        "assets/icons/icon-32.png",
        "predely-obosnovaniya.pdf",
        ".nojekyll",
    ]
    for rel in required:
        if not (ROOT / rel).exists():
            fail(f"required asset is missing: {rel}")


def main() -> int:
    check_css()
    check_js()
    check_pages()
    check_assets()
    if errors:
        print(f"FAILED: {len(errors)} issue(s)")
        for error in errors:
            print(" -", error)
        return 1
    print("OK: IE11 static checks passed (128 pages, 254 formulas on 19 pages)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
