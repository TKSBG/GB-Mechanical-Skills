"""Offline invariants for the public Chinese mechanical reference index."""
import json
import re
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "catalog" / "sources.json"


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads(CATALOG.read_text(encoding="utf-8"))
        cls.by_id = {row["id"]: row for row in cls.rows}

    def test_complete_search_entries(self):
        self.assertEqual(len(self.by_id), len(self.rows))
        self.assertEqual(len(set(row["url"] for row in self.rows)), len(self.rows))
        for row in self.rows:
            with self.subTest(item=row["id"]):
                for name in ("id", "title", "topic", "use", "family"):
                    self.assertTrue(row[name].strip())
                self.assertIn(row["kind"], {"standard", "handbook"})
                self.assertIsInstance(row["tags"], list)
                self.assertGreaterEqual(len(row["tags"]), 2)
                self.assertTrue(all(tag.strip() for tag in row["tags"]))
                self.assertEqual("https", urlparse(row["url"]).scheme)
                date.fromisoformat(row["checked"])

    def test_official_records_and_dates(self):
        for row in self.rows:
            if row["kind"] != "standard":
                continue
            with self.subTest(item=row["id"]):
                self.assertRegex(row["id"], r"^(GB|JB)/T \d+(\.\d+)?-\d{4}$")
                self.assertEqual(row["family"], row["id"].split()[0])
                self.assertIn(urlparse(row["url"]).hostname,
                              {"std.samr.gov.cn", "openstd.samr.gov.cn"})
                checked = date.fromisoformat(row["checked"])
                effective = date.fromisoformat(row["effective"])
                published = date.fromisoformat(row["published"])
                self.assertLessEqual(published, min(checked, effective))
                self.assertIn(row["status"], {"现行", "即将实施", "废止"})
                self.assertEqual(row["status"] == "即将实施", effective > checked)

    def test_handbooks(self):
        for row in self.rows:
            if row["kind"] != "handbook":
                continue
            with self.subTest(item=row["id"]):
                self.assertIn(urlparse(row["url"]).hostname,
                              {"mhbook.cipece.com", "ebooks.cmpbook.com"})
                self.assertTrue(row["author"] and row["publisher"])
                self.assertEqual(row["effective"], "")
                self.assertEqual(row["status"], "已出版")
                if "isbn" in row:
                    digits = row["isbn"]
                    self.assertTrue(re.fullmatch(r"\d{13}", digits))
                    checksum = sum(int(d) * (3 if i % 2 else 1)
                                   for i, d in enumerate(digits))
                    self.assertEqual(checksum % 10, 0)

    def test_keep_distinct_editions_and_sources(self):
        self.assertEqual(self.by_id["GB/T 131-1993"]["status"], "废止")
        self.assertNotEqual(self.by_id["GB/T 131-1993"]["url"],
                            self.by_id["GB/T 131-2006"]["url"])
        self.assertEqual(self.by_id["GB/T 48124.1-2026"]["effective"], "2027-01-01")
        self.assertEqual(self.by_id["JB/T 9170-1998"]["status"], "废止")
        self.assertIn("GB/T 24742-2009", self.by_id)
        self.assertIn("GB/T 42124.3-2025", self.by_id)

    def test_readme_covers_every_entry(self):
        markdown = (CATALOG.parent / "README.md").read_text(encoding="utf-8")
        for row in self.rows:
            self.assertIn(f"[{row['id']}]({row['url']})", markdown)


if __name__ == "__main__":
    unittest.main()
