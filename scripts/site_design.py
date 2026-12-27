#!/usr/bin/env python3
"""Read the colors, fonts and shapes a website really uses, as evidence for brand/DESIGN.md.

It downloads the page and its stylesheets, keeps the rules that match something on the page,
and counts them. It runs no scripts, so styles added in the browser are missed.
The result is evidence to interpret, not an approved brand guide.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import colorsys
from html.parser import HTMLParser
import json
import re
import sys
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

MAX_BYTES = 5_000_000
MAX_SHEETS = 200  # Far above a normal page. Anything skipped is reported as missed.
COLOR = re.compile(r"#[0-9a-f]{3,8}\b|(?:rgb|hsl)a?\([^()]*\)|(?:oklch|oklab|lab|lch)\([^()]*\)|\b(?:white|black)\b", re.I)
VAR = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*((?:[^()]|\([^()]*\))*))?\)")
GENERIC = {"inherit", "initial", "unset", "revert", "serif", "sans-serif", "monospace", "system-ui", "cursive",
           "ui-sans-serif", "ui-serif", "ui-monospace", "-apple-system", "blinkmacsystemfont"}
BUTTON = re.compile(r"(?:^|[-_.\s])(?:btn|button|cta)", re.I)


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: Counter = Counter()
        self.classes: Counter = Counter()
        self.sheets: list[str] = []
        self.css: list[str] = []
        self.in_style = False

    def handle_starttag(self, tag, attrs):
        values = {name: value or "" for name, value in attrs}
        self.tags[tag] += 1
        self.classes.update(set(values.get("class", "").split()))
        self.in_style = tag == "style"
        if tag == "link" and "stylesheet" in values.get("rel", "").lower() and values.get("href"):
            self.sheets.append(values["href"])
        if values.get("style"):
            self.css.append(f"{tag}{{{values['style']}}}")

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.css.append(data)


def fetch(url: str) -> tuple[str, str]:
    if urlparse(url).scheme not in ("http", "https"):
        raise ValueError(f"Not a web address: {url}")
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; site-design/1.0)", "Accept": "text/html,text/css,*/*"})
    with urlopen(request, timeout=20) as response:
        return response.read(MAX_BYTES).decode("utf-8", "replace"), response.geturl()


def hex_color(value: str) -> str | None:
    """Return #RRGGBB for a solid color, the original text for newer formats, or None if see-through."""
    value = value.strip().lower()
    if value in ("white", "black"):
        return "#FFFFFF" if value == "white" else "#000000"
    if value.startswith("#"):
        digits = value[1:]
        if len(digits) in (3, 4):
            digits = "".join(char * 2 for char in digits)
        if len(digits) == 8:
            if digits[6:] != "ff":
                return None
            digits = digits[:6]
        return f"#{digits.upper()}" if len(digits) == 6 else None
    kind = value.split("(")[0]
    if kind not in ("rgb", "rgba", "hsl", "hsla"):
        return value
    parts = re.findall(r"-?[\d.]+%?", value)
    try:
        numbers = [float(part.rstrip("%")) for part in parts]
        if len(numbers) == 4 and numbers[3] < (100 if parts[3].endswith("%") else 1):
            return None
        if kind.startswith("rgb"):
            red, green, blue = (n * 2.55 if p.endswith("%") else n for n, p in zip(numbers[:3], parts))
        else:
            red, green, blue = (c * 255 for c in colorsys.hls_to_rgb(numbers[0] % 360 / 360, numbers[2] / 100, numbers[1] / 100))
        return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, round(n))) for n in (red, green, blue)))
    except (ValueError, IndexError):
        return None


def rules(css: str):
    """Yield (selector, declarations) for plain rules, including those inside @media."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        found = {}
        for item in re.split(r";(?![^()]*\))", match[2]):
            name, separator, value = item.partition(":")
            if separator:
                found[name.strip().lower()] = value.replace("!important", "").strip()
        yield match[1].strip(), found


def uses(selector: str, page: Page) -> int:
    """How often the element a selector targets appears on the page."""
    selector = re.sub(r"\\(.)", r"\1", re.sub(r":{1,2}(?:root|where|is|not)?[\w-]*(?:\([^)]*\))?$", "", selector.strip()))
    if selector in ("", "html", "body", "*"):
        return 1
    last = re.split(r"[\s>+~]+", selector)[-1]
    counts = [page.classes[name] for name in re.findall(r"\.([^\s.#\[:]+)", last)]
    if tag := re.match(r"[a-z][a-z0-9]*", last):
        counts.append(page.tags[tag[0]])
    return min(counts) if counts else 0


def analyze(page: Page, css: str) -> dict:
    parsed = list(rules(css))
    variables: dict[str, str] = {}
    for selector, found in parsed:
        for name, value in found.items():
            if name.startswith("--"):
                variables.setdefault(name, value)

    def resolve(value: str) -> str:
        for _ in range(8):
            replaced = VAR.sub(lambda m: variables.get(m[1], m[2] or ""), value)
            if replaced == value:
                break
            value = replaced
        return value

    colors: dict[str, Counter] = defaultdict(Counter)
    fonts, radii, shadows, spacing = Counter(), Counter(), Counter(), Counter()
    elements: dict[str, dict] = {}
    buttons: Counter = Counter()
    for group, found in parsed:
        if group.lower().startswith("@font-face"):
            continue
        for selector in re.split(r",(?![^()]*\))", group):
            weight = uses(selector, page)
            if not weight:
                continue
            style = {}
            for name, raw in found.items():
                value = resolve(raw)
                role = {"color": "text", "background": "background", "background-color": "background"}.get(name) \
                    or ("border" if name.startswith("border") and "radius" not in name else None)
                if role:
                    for color in COLOR.findall(value):
                        if solid := hex_color(color):
                            colors[role][solid] += weight
                            style.setdefault(role, solid)
                elif name == "font-family":
                    names = [part.strip(" \"'") for part in value.split(",")]
                    if family := next((n for n in names if n and n[0] != "&" and n.lower() not in GENERIC), None):
                        fonts[family] += weight
                        style["font"] = family
                elif name == "border-radius" and re.search(r"[1-9]", value):
                    radii[value] += weight
                    style["radius"] = value
                elif name == "box-shadow" and value not in ("none", ""):
                    shadows[value[:120]] += weight
                elif name in ("padding", "margin", "gap", "row-gap", "column-gap"):
                    spacing.update({size: weight for size in re.findall(r"\b[1-9]\d*(?:\.\d+)?(?:px|rem)\b", value)})
                elif name in ("font-size", "font-weight", "line-height", "letter-spacing"):
                    style[name] = value
            bare = selector.strip().lower()
            if bare in ("html", "body", "h1", "h2", "h3", "p", "a", "button") and style:
                elements.setdefault(bare, {}).update(style)
            if BUTTON.search(bare) and "background" in style and not re.search(r":(?!root)", bare):
                look = {key: style[key] for key in ("background", "text", "radius") if key in style}
                buttons[json.dumps(look, sort_keys=True)] += weight

    def top(counter: Counter, limit: int) -> list[dict]:
        return [{"value": value, "uses": count} for value, count in counter.most_common(limit)]

    named = {name: solid for name, value in variables.items()
             if (match := COLOR.fullmatch(resolve(value).strip())) and (solid := hex_color(match[0]))}
    return {
        "colors": {role: top(colors[role], 10) for role in ("background", "text", "border")},
        "named_colors": dict(list(named.items())[:60]),
        "fonts": top(fonts, 8),
        "elements": elements,
        "buttons": [{**json.loads(look), "uses": count} for look, count in buttons.most_common(6)],
        "radius": top(radii, 6),
        "spacing": top(spacing, 10),
        "shadows": top(shadows, 4),
    }


def read_site(url: str) -> dict:
    html, final = fetch(url if "://" in url else f"https://{url}")
    page = Page()
    page.feed(html)
    css, missed = list(page.css), []
    sheets = list(dict.fromkeys(urljoin(final, sheet) for sheet in page.sheets))

    def download(sheet: str) -> str | None:
        for _ in range(2):  # One retry covers a brief network failure.
            try:
                return fetch(sheet)[0]
            except (OSError, ValueError):
                continue
        return None

    # Later rules override earlier ones, so keep the page's order.
    with ThreadPoolExecutor(max_workers=8) as pool:
        for sheet, text in zip(sheets, pool.map(download, sheets[:MAX_SHEETS])):
            if text is None:
                missed.append(sheet)
            else:
                css.append(text)
    missed += sheets[MAX_SHEETS:]
    return {"page": final, "stylesheets_read": len(sheets) - len(missed),
            "stylesheets_missed": missed, **analyze(page, "\n".join(css))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", nargs="+", help="One or more pages from the same brand")
    args = parser.parse_args()
    failed = False
    for url in args.url:
        try:
            print(json.dumps(read_site(url), indent=1, ensure_ascii=False))
        except (OSError, ValueError, URLError) as exc:
            print(f"Could not read {url}: {exc}", file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
