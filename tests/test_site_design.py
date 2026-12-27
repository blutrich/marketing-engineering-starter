"""The website style reader. Everything runs on local text, with no network."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import site_design  # noqa: E402

HTML = """<html><head><link rel="stylesheet" href="/a.css"><style>:root{--brand:#f60;--ink:rgb(20 20 30)}</style></head>
<body><h1>Hi</h1><a class="btn main">Go</a><a class="btn main">Go</a><p style="color:#777">x</p></body></html>"""
CSS = """body{font-family:"Acme Sans",sans-serif;color:var(--ink);background:#fff}
/* .old{color:red} */
.btn.main{background-color:var(--brand);color:white;border-radius:8px}
.btn.main:hover{background-color:#000}
.unused{background:#123456}
@media (min-width:9px){h1{font-size:48px;font-family:'Acme Display'}}
.see-through{color:rgba(0,0,0,.5)}"""


class SiteDesignTests(unittest.TestCase):
    def setUp(self) -> None:
        self.page = site_design.Page()
        self.page.feed(HTML)
        self.result = site_design.analyze(self.page, "\n".join([*self.page.css, CSS]))

    def values(self, role: str) -> list[str]:
        return [item["value"] for item in self.result["colors"][role]]

    def test_finds_the_brand_button(self):
        self.assertEqual(self.result["buttons"][0],
                         {"background": "#FF6600", "text": "#FFFFFF", "radius": "8px", "uses": 2})

    def test_reads_fonts_sizes_and_named_colors(self):
        self.assertEqual(self.result["elements"]["body"]["font"], "Acme Sans")
        self.assertEqual(self.result["elements"]["h1"], {"font-size": "48px", "font": "Acme Display"})
        self.assertEqual(self.result["named_colors"], {"--brand": "#FF6600", "--ink": "#14141E"})

    def test_ignores_styles_the_page_does_not_use(self):
        self.assertNotIn("#123456", self.values("background"))
        self.assertIn("#777777", self.values("text"))

    def test_color_formats(self):
        for given, expected in (("#abc", "#AABBCC"), ("rgb(255, 0, 0)", "#FF0000"), ("hsl(120 100% 50%)", "#00FF00"),
                                ("#11223344", None), ("rgba(0,0,0,.2)", None), ("oklch(62% 0.18 250)", "oklch(62% 0.18 250)")):
            self.assertEqual(site_design.hex_color(given), expected, given)

    def test_reads_every_stylesheet_in_page_order_and_reports_failures(self):
        links = "".join(f'<link rel="stylesheet" href="/{n}.css">' for n in range(60))

        dropped = []

        def fetch(url):
            if url.endswith("/9.css") and not dropped:
                dropped.append(url)
                raise OSError("brief failure")
            if url.endswith("/7.css"):
                raise OSError("gone")
            if url.endswith(".css"):
                return f"body{{color:#0000{int(url.split('/')[-1][:-4]):02d}}}", url
            return f"<html><head>{links}</head><body></body></html>", url

        with patch.object(site_design, "fetch", fetch):
            result = site_design.read_site("https://example.com")
        self.assertEqual(result["stylesheets_read"], 59)
        self.assertEqual(result["stylesheets_missed"], ["https://example.com/7.css"])
        self.assertEqual(result["elements"]["body"]["text"], "#000059")

    def test_only_reads_web_addresses(self):
        with self.assertRaises(ValueError):
            site_design.fetch("file:///etc/passwd")


if __name__ == "__main__":
    unittest.main()
