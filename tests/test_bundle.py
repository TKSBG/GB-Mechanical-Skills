"""Cross-check the portable skills, standalone lookup, links and the optional server."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree

from gbmech.search import search
from gbmech.bundle import connect, digest, generate

ROOT = Path(__file__).resolve().parents[1]


class CatalogTest(unittest.TestCase):
    def test_identifier_and_date(self):
        self.assertEqual(search("ＧＢ／Ｔ 1182—2018")[0]["id"], "GB/T 1182-2018")
        self.assertIn("尚未实施", search("48124.1", "standard", "2026-12-23")[0]["note"])
        self.assertIn("须查", search("48124.1", "standard", "2027-01-01")[0]["note"])
        self.assertTrue(search("成大先", "handbook"))
        self.assertIn("gb-gps-tolerance", [r["id"] for r in search("公差设计", "skill")])
        with self.assertRaises(ValueError):
            search("", on="2026-02-30")

    def test_skills(self):
        skills = search("", "skill")
        self.assertEqual(len(skills), 13)
        for row in skills:
            base = ROOT / "skills" / row["id"]
            self.assertIn("name: " + row["id"], (base / "SKILL.md").read_text("utf8"))
            self.assertTrue((base / "references" / "sources.md").exists())
            self.assertIn("$" + row["id"], (base / "agents" / "openai.yaml").read_text("utf8"))
        for name, q in (("gb-reference-search", "1182"), ("gb-handbook-guide", "王先逵")):
            script = ROOT / "skills" / name / "scripts/search.py"
            self.assertEqual(script.read_bytes(), (ROOT / "gbmech/search.py").read_bytes())
            result = subprocess.check_output([sys.executable, "-I", script, q, "--json"])
            self.assertTrue(json.loads(result))

    def test_misaligned_input(self):
        model = dict(source_sha256="hash", annotation_handles={"C01":["35"]})
        report = dict(sources={"model":["file","other"]}, owners={"C02":"OP10"}, inspection=[])
        with self.assertRaisesRegex(ValueError, "revision"):
            connect(model, report)
        report["sources"]["model"][1] = "hash"
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            connect(model, report)

    @unittest.skipUnless(importlib.util.find_spec("OCP") and importlib.util.find_spec("ezdxf"),
                         "optional drawing extras")
    def test_trace(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "case"
            m = generate(out)
            self.assertFalse(m["release"])
            for name, sha in m["sha256"].items():
                self.assertEqual(digest(out / name), sha)
            rows = json.loads((out / "trace.json").read_text("utf8"))
            self.assertEqual(len(rows), 20)
            self.assertEqual(sum(len(r["checks"]) for r in rows), 30)
            ids = {g.get("id") for g in ElementTree.parse(out / "drawing.svg").iter()}
            self.assertTrue(all(r["id"] in ids for r in rows))
            self.assertEqual(next(r["operation"] for r in rows if r["id"]=="C05"), "OP40")
            with self.assertRaises(FileExistsError):
                generate(out)


@unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK")
class StdioTest(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        params = StdioServerParameters(command=sys.executable, args=["-B", "-m", "gbmech.mcp"], cwd=str(ROOT))
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as c:
                await c.initialize()
                tools = (await c.list_tools()).tools
                self.assertEqual(len(tools), 2)
                self.assertTrue(all(t.annotations.readOnlyHint for t in tools))
                result = await c.call_tool("gb_lookup", {"query":"GB/T 1182","kind":"standard"})
                self.assertFalse(result.isError, result.content)
                self.assertEqual(result.structuredContent["items"][0]["id"], "GB/T 1182-2018")
                result = await c.call_tool("gb_topic", {"skill_id":"gb-surface-texture"})
                self.assertFalse(result.isError, result.content)
                self.assertIn("GB/T 131-2006", [x["id"] for x in result.structuredContent["references"]])
                self.assertFalse(result.structuredContent["live_check"])
