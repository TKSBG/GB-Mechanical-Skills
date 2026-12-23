"""Optional local read-only reference server. No network or CAD session."""
from typing import Any
from .search import search


def server():
    from mcp.server.fastmcp import FastMCP
    from mcp.types import ToolAnnotations

    app = FastMCP("GB Mechanical Skills")
    hints = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)

    @app.tool(annotations=hints)
    def gb_lookup(query: str, kind: str = "", on: str = "", limit: int = 12) -> dict[str, Any]:
        """Search offline Chinese standards, handbooks or skills. Optional kind is standard, handbook or skill. Date YYYY-MM-DD."""
        if not 1 <= limit <= 50:
            raise ValueError("Choose 1 to 50 results")
        rows = search(query, kind, on)
        return {"count": len(rows), "items": rows[:limit], "live_check": False}

    @app.tool(annotations=hints)
    def gb_topic(skill_id: str) -> dict[str, Any]:
        """Find an exact skill, its example prompt and related reference links."""
        matches = [s for s in search(skill_id, "skill") if s["id"] == skill_id]
        if not matches:
            raise ValueError("Unknown skill. Use gb_lookup with kind=skill.")
        refs = {}
        for term in matches[0]["refs"]:
            for item in search(term):
                number = item["id"].split()[-1].split("-")[0]
                if ((item["kind"] == "standard" and (number == term or number.startswith(term + ".")))
                        or (item["kind"] == "handbook" and term in item["id"])):
                    refs[item["id"]] = item
        return {"skill": matches[0], "references": list(refs.values()), "live_check": False}

    return app


if __name__ == "__main__":
    server().run(transport="stdio")
