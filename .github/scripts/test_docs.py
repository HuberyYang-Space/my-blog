"""只核对仓内链接，不访问外部站点。"""
import re
import unittest
import zlib
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]


class TestDocs(unittest.TestCase):
    def test_png(self):
        for name in ("cover.png", "cover-small.png"):
            raw = (ROOT / ".github/media" / name).read_bytes()
            self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))
            pos = 8
            seen = []
            while pos < len(raw):
                end = pos + 8 + int.from_bytes(raw[pos:pos+4], "big")
                self.assertLessEqual(end + 4, len(raw))
                self.assertEqual(zlib.crc32(raw[pos+4:end]), int.from_bytes(raw[end:end+4], "big"))
                seen.append(raw[pos+4:pos+8])
                pos = end + 4
            self.assertEqual(seen[0], b"IHDR")
            self.assertIn(b"IDAT", seen)
            self.assertEqual(seen[-1], b"IEND")

    def test_guides(self):
        for file, other in (("README.md", "README.zh-CN.md"), ("README.zh-CN.md", "README.md")):
            text = (ROOT / file).read_text(encoding="utf-8")
            self.assertIn(f'href="./{other}"', text)
            for image in ("cover.png", "cover-small.png"):
                self.assertIn(f'="./.github/media/{image}"', text)
            for url in re.findall(r'(?:href="|src="|srcset="|\]\()([^")]+)', text):
                with self.subTest(file=file, url=url):
                    parsed = urlsplit(url)
                    if parsed.scheme in ("https", "http"):
                        continue
                    self.assertFalse(parsed.scheme or parsed.netloc)
                    path = (ROOT / (unquote(parsed.path) or file)).resolve()
                    self.assertTrue(path.is_relative_to(ROOT) and path.exists())
                    if parsed.fragment:
                        headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
                        self.assertIn(unquote(parsed.fragment), {h.lower().replace(" ", "-") for h in headings})
