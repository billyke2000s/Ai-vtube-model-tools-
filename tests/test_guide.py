"""Smoke checks for the local links in the public guide, including a source ZIP."""
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def markdown(source):
    """Exclude fenced blocks such as embedded examples and Mermaid diagrams."""
    return re.sub(r"^```.*?^```[ \t]*$", "", source.read_text(encoding="utf-8"), flags=re.M | re.S)


def headings(path):
    for title in re.findall(r"^#+\s+(.+)$", markdown(path), flags=re.M):
        yield re.sub(r"[^\w -]", "", title.lower()).strip().replace(" ", "-")


class GuideLinks(unittest.TestCase):
    def test_local_destinations(self):
        for folder in ("", "docs", "examples", "reference"):
            for source in (ROOT / folder).glob("*.md"):
                for raw in re.findall(r"\]\(([^)\s]+)\)", markdown(source)):
                    ref = urlsplit(raw)
                    if ref.netloc or ref.scheme:
                        continue
                    path = (source.parent / unquote(ref.path)).resolve() if ref.path else source
                    with self.subTest(source=source.name, link=raw):
                        self.assertTrue(path.is_relative_to(ROOT), "Link leaves the project")
                        self.assertTrue(path.exists(), "Missing page, file or figure")
                        if ref.fragment and path.suffix == ".md":
                            self.assertIn(unquote(ref.fragment), set(headings(path)))
