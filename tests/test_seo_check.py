# SPDX-License-Identifier: Apache-2.0
"""Tests of the search engine checks, on pages written for the test."""

import struct
import sys
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import seo_check  # noqa: E402 - after the path above

BASE = "https://example.com/docs"
URL = BASE + "/guides/x"


def page_html(**changes: str) -> str:
    parts = {
        "lang": "en-US",
        "title": "A page",
        "description": '<meta name="description" content="About the page">',
        "canonical": f'<link rel="canonical" href="{URL}">',
        "alternates": "".join(
            f'<link rel="alternate" hreflang="{code}" href="{BASE}/{code}/guides/x">'
            for code in ("en-US", "de-DE", "x-default")
        ),
        "og": "".join(
            f'<meta property="{key}" content="https://example.com/og.png">'
            for key in ("og:title", "og:description", "og:image", "og:url", "og:type")
        )
        + '<meta name="twitter:card" content="summary_large_image">',
        "body": "<h1>Page</h1>",
        **changes,
    }
    return (
        f'<html lang="{parts["lang"]}"><head><title>{parts["title"]}</title>{parts["description"]}'
        f"{parts['canonical']}{parts['alternates']}{parts['og']}</head><body>{parts['body']}</body></html>"
    )


def findings(**changes: str) -> list[str]:
    page = seo_check.parse_page(page_html(**changes))
    return seo_check.check_page(page, URL, "/docs", seo_check.LOCALES)


class CheckPage(unittest.TestCase):
    def test_a_complete_page_has_no_finding(self) -> None:
        self.assertEqual(findings(), [])

    def test_a_missing_title_is_found(self) -> None:
        self.assertIn("no title", findings(title=""))

    def test_a_missing_description_is_found(self) -> None:
        self.assertIn("no description", findings(description=""))

    def test_two_h1_are_found(self) -> None:
        self.assertIn("2 h1 elements, want 1", findings(body="<h1>A</h1><h1>B</h1>"))

    def test_a_canonical_link_that_differs_in_the_slash_is_found(self) -> None:
        slash = f'<link rel="canonical" href="{URL}/">'
        self.assertIn(f"the canonical link is {URL}/, want {URL}", findings(canonical=slash))

    def test_a_canonical_link_to_another_page_is_found(self) -> None:
        other = '<link rel="canonical" href="https://example.com/other">'
        self.assertTrue(any("canonical link is" in item for item in findings(canonical=other)))

    def test_a_missing_alternate_is_found(self) -> None:
        only_english = '<link rel="alternate" hreflang="en-US" href="https://example.com/docs/x">'
        result = findings(alternates=only_english)
        self.assertIn("no alternate link for de-DE", result)
        self.assertIn("no alternate link for x-default", result)

    def test_an_alternate_outside_the_base_path_is_found(self) -> None:
        wrong = "".join(
            f'<link rel="alternate" hreflang="{code}" href="https://example.com/{code}">'
            for code in ("en-US", "de-DE", "x-default")
        )
        self.assertTrue(any("want it below" in item for item in findings(alternates=wrong)))

    def test_a_preview_picture_on_another_origin_is_found(self) -> None:
        other = (
            '<meta property="og:image" content="https://cdn.example.org/og.png">'
            '<meta property="og:title" content="t"><meta property="og:description" content="d">'
            '<meta property="og:url" content="u"><meta property="og:type" content="website">'
            '<meta name="twitter:card" content="summary">'
        )
        self.assertTrue(any("not on the origin" in item for item in findings(og=other)))

    def test_structured_data_must_be_json(self) -> None:
        bad = '<script type="application/ld+json">{nope</script>'
        self.assertIn("the structured data is no JSON", findings(body="<h1>x</h1>" + bad))


class Helpers(unittest.TestCase):
    def test_reads_the_addresses_of_a_sitemap(self) -> None:
        text = (
            "<urlset><url><loc>https://a/x</loc></url><url><loc> https://a/y </loc></url></urlset>"
        )
        self.assertEqual(seo_check.parse_sitemap(text), ["https://a/x", "https://a/y"])

    def test_reads_the_size_of_a_png(self) -> None:
        header = (
            b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 1200, 630)
        )
        self.assertEqual(seo_check.png_size(header), (1200, 630))
        self.assertIsNone(seo_check.png_size(b"GIF89a" + bytes(30)))

    def test_titles_must_differ(self) -> None:
        result = seo_check.check_unique_titles(
            {"https://a/1": "Same", "https://a/2": "Same", "https://a/3": "Other"}
        )
        self.assertEqual(len(result), 1)
        self.assertIn("https://a/2", result[0])

    def test_the_language_of_an_address(self) -> None:
        self.assertEqual(seo_check.locale_of("https://a/docs/de-DE/x", "/docs"), "de-DE")
        self.assertEqual(seo_check.locale_of("https://a/docs/x", "/docs"), "en-US")


class CheckSite(unittest.TestCase):
    def serve(self, files: dict[str, tuple[int, bytes]]) -> seo_check.Fetch:
        def get(url: str) -> tuple[int, dict[str, str], bytes]:
            status, body = files.get(url, (404, b""))
            return (
                status,
                {"Content-Type": "image/png" if url.endswith(".png") else "text/html"},
                body,
            )

        return get

    def test_a_site_whose_robots_names_no_sitemap_fails(self) -> None:
        get = self.serve({"https://a/robots.txt": (200, b"User-agent: *\n")})
        result = seo_check.check_site("s", "https://a", "", "/sitemap.xml", get=get)
        self.assertTrue(any("does not name" in item for item in result))

    def test_a_listed_page_that_answers_404_fails(self) -> None:
        get = self.serve(
            {
                "https://a/robots.txt": (200, b"Sitemap: https://a/sitemap.xml\n"),
                "https://a/sitemap.xml": (
                    200,
                    b"<urlset><url><loc>https://a/en-US</loc></url></urlset>",
                ),
            }
        )
        result = seo_check.check_site("s", "https://a", "", "/sitemap.xml", get=get)
        self.assertIn("s: https://a/en-US answers 404", result)

    def test_a_missing_extra_sitemap_in_robots_fails(self) -> None:
        get = self.serve(
            {
                "https://a/robots.txt": (200, b"Sitemap: https://a/sitemap.xml\n"),
                "https://a/sitemap.xml": (200, b"<urlset></urlset>"),
            }
        )
        result = seo_check.check_site(
            "s", "https://a", "", "/sitemap.xml", ["https://a/docs/sitemap_index.xml"], get=get
        )
        self.assertTrue(any("robots.txt does not name https://a/docs" in item for item in result))


class Redirects(unittest.TestCase):
    PAGE = "https://a/en-US"

    def check(self, location: str, slash_redirects: bool = False, picture: int = 200) -> list[str]:
        head = (
            f'<link rel="canonical" href="{self.PAGE}">'
            '<meta property="og:image" content="https://a/og.png">'
        )
        files: dict[str, tuple[int, dict[str, str], bytes]] = {
            "https://a/robots.txt": (200, {}, b"Sitemap: https://a/sitemap.xml\n"),
            "https://a/sitemap.xml": (200, {}, f"<loc>{self.PAGE}</loc>".encode()),
            self.PAGE: (301, {"Location": location}, b""),
            self.PAGE + "/": (200, {}, f"<html><head>{head}</head></html>".encode()),
            "https://a/og.png": (picture, {"Content-Type": "image/png"}, b""),
        }

        def get(url: str) -> tuple[int, dict[str, str], bytes]:
            return files.get(url, (404, {}, b""))

        return seo_check.check_site(
            "s", "https://a", "", "/sitemap.xml", get=get, slash_redirects=slash_redirects
        )

    def test_a_listed_page_that_redirects_is_reported_with_its_target(self) -> None:
        self.assertEqual(self.check("/en-US/"), [f"s: {self.PAGE} redirects to {self.PAGE}/"])

    def test_an_accepted_redirect_to_the_slash_checks_the_page_behind_it(self) -> None:
        result = self.check("/en-US/", slash_redirects=True)
        # The page behind the redirect is read, so its own findings appear.
        self.assertIn(f"s: {self.PAGE}: no title", result)
        self.assertFalse([item for item in result if "redirects" in item], result)

    def test_a_redirect_to_another_address_is_reported(self) -> None:
        self.assertEqual(
            self.check("/de-DE/", slash_redirects=True),
            [f"s: {self.PAGE} redirects to https://a/de-DE/"],
        )

    def test_the_preview_picture_is_checked_behind_an_accepted_redirect(self) -> None:
        result = self.check("/en-US/", slash_redirects=True, picture=404)
        self.assertIn("s: the preview picture https://a/og.png answers 404", result)


def backend(name: str) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            body = f"{name} {self.path}".encode()
            if self.path.endswith("/moved"):
                self.send_response(301)
                self.send_header("Location", self.path + "/")
            else:
                self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class FrontServer(unittest.TestCase):
    def test_it_passes_a_redirect_on(self) -> None:
        landing = backend("landing")
        front = seo_check.front_server({"": landing.server_address[1]})
        for server in (landing, front):
            self.addCleanup(self.close, server)
        status, headers, _ = seo_check.fetch(f"http://127.0.0.1:{front.server_address[1]}/moved")
        self.assertEqual((status, headers.get("Location")), (301, "/moved/"))

    def close(self, server: ThreadingHTTPServer) -> None:
        server.shutdown()
        server.server_close()

    def test_it_binds_its_own_port_and_takes_routes_after_the_start(self) -> None:
        routes: dict[str, int] = {}
        front = seo_check.front_server(routes)
        self.addCleanup(self.close, front)
        landing, docs = backend("landing"), backend("docs")
        for server in (landing, docs):
            self.addCleanup(self.close, server)
        routes.update({"": landing.server_address[1], "/docs": docs.server_address[1]})
        origin = f"http://127.0.0.1:{front.server_address[1]}"
        for path, want in (("/docs/x", b"docs /docs/x"), ("/", b"landing /")):
            with urllib.request.urlopen(origin + path, timeout=5) as response:  # noqa: S310
                self.assertEqual(response.read(), want)


if __name__ == "__main__":
    unittest.main()
