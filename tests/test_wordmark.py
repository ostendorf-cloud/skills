# SPDX-License-Identifier: Apache-2.0
"""Tests of the wordmark generator."""

import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import wordmark  # noqa: E402 - after the path above

SVG = "{http://www.w3.org/2000/svg}"


class WordmarkTest(unittest.TestCase):
    def parse(self, svg: str) -> ElementTree.Element:
        return ElementTree.fromstring(svg)  # noqa: S314 - the SVG that the script under test made

    def text_of(self, svg: str) -> ElementTree.Element:
        """The text element of a wordmark. Fails the test when there is none."""
        element = self.parse(svg).find(f"{SVG}text")
        if element is None:
            self.fail("the wordmark has no text element")
        return element

    def test_is_valid_xml_with_fixed_height_and_name(self) -> None:
        svg = wordmark.wordmark("windkraft", "#00656e")
        root = self.parse(svg)
        self.assertEqual(root.get("height"), str(wordmark.HEIGHT))
        self.assertEqual(root.get("aria-label"), "windkraft")
        self.assertEqual(self.text_of(svg).text, "windkraft")

    def test_uses_the_accent_color(self) -> None:
        text = self.text_of(wordmark.wordmark("ui", "#5ecbcb"))
        self.assertEqual(text.get("fill"), "#5ecbcb")

    def test_width_grows_with_the_name(self) -> None:
        short = int(self.parse(wordmark.wordmark("ui", "#00656e")).attrib["width"])
        long = int(self.parse(wordmark.wordmark("windkraft", "#00656e")).attrib["width"])
        self.assertGreater(long, short)

    def test_escapes_the_name(self) -> None:
        svg = wordmark.wordmark('a<b&"c', "#00656e")
        self.assertEqual(self.text_of(svg).text, 'a<b&"c')

    def test_rejects_a_bad_color_and_an_empty_name(self) -> None:
        with self.assertRaises(ValueError):
            wordmark.wordmark("ui", "teal")
        with self.assertRaises(ValueError):
            wordmark.wordmark(" ", "#00656e")

    def test_writes_both_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            files = wordmark.write("ui", Path(directory) / "assets")
            self.assertEqual([file.name for file in files], ["wordmark.svg", "wordmark-dark.svg"])
            light = self.text_of(files[0].read_text(encoding="utf-8")).get("fill")
            dark = self.text_of(files[1].read_text(encoding="utf-8")).get("fill")
            self.assertEqual((light, dark), (wordmark.ACCENT, wordmark.ACCENT_DARK))

    def test_main_reports_an_error(self) -> None:
        self.assertEqual(wordmark.main(["wordmark", "ui", "--accent", "red"]), 1)


if __name__ == "__main__":
    unittest.main()
