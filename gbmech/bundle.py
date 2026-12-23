"""Connect versioned inputs, projection tags and downstream records."""
import hashlib
from html import escape
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from . import drawing, process
from .route import suggest


def sample():
    here = Path(__file__).resolve().parent
    for path in (here / "sample", here.parent / "examples" / "spindle"):
        if (path / "plan.json").is_file():
            return path
    raise FileNotFoundError("Missing DS-002 inputs")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                    encoding="utf8", newline="\n")


def connect(model, report):
    """Require drawing, operation and inspection evidence for every ID."""
    if report["sources"]["model"][1] != model["source_sha256"]:
        raise ValueError("Model revision mismatch")
    links = model["annotation_handles"]
    controls = report["owners"]
    recorded = {row["id"] for row in report["inspection"]}
    if not controls or set(controls) != set(links) or recorded != set(links):
        raise ValueError("Unmatched drawing, process or inspection IDs")
    result = []
    for key in sorted(controls):
        rows = [row for row in report["inspection"] if row["id"] == key]
        if not links[key] or any(r["owner"] != controls[key] for r in rows):
            raise ValueError("Incomplete annotation or operation link " + key)
        first = rows[0]
        result.append(dict(id=key, title=first["name"], raw=first["raw"], unit=first["unit"],
                           method=first["method"], datum=first["datum"], operation=controls[key],
                           handles=links[key], checks=[r["mark"] for r in rows]))
    return result


def landing(out, traces, route):
    if traces:
        # Embed only the SVG generated from the pinned teaching part.
        sheet = (out / "drawing.svg").read_text("utf8")
        data = json.dumps(traces, ensure_ascii=False).replace("<", "\\u003c")
        template = Path(__file__).with_name("case.html").read_text("utf8")
        html = template.replace("__TRACE__", data).replace("__SHEET__", sheet)
    else:
        def ordered(rows):
            return "<ol>" + "".join("<li>" + escape(s) + "</li>" for s in rows) + "</ol>"
        html = ('<!doctype html><html lang="zh"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1">'
                '<title>投影和工艺候选</title><main style="max-width:1000px;margin:auto;font:16px/1.7 sans-serif">'
                '<h1>投影与候选工艺 · ' + escape(route["route_type"]) + '</h1>'
                '<p>几何推断仅供讨论。工序、基准、公差、检测条件待设计确认。禁止直接加工。</p>'
                '<a href="drawing.dxf">DXF</a> · <a href="projection.json">投影记录</a> · '
                '<a href="route.json">工艺建议</a><a href="drawing.svg">'
                '<img alt="投影预览" style="width:100%" src="drawing.svg"></a>'
                '<h2>候选顺序</h2>' + ordered(route["steps"]) + '<h2>待核事项</h2>' +
                ordered(route["holds"]) + '</main></html>')
    (out / "index.html").write_text(html, encoding="utf8", newline="\n")


def generate(output: Path, step=None):
    """With no step, reproduce DS-002. New models get an unannotated proposal."""
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError("Choose a new output directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    demo = step is None
    source = sample() / "spindle.step" if demo else Path(step)
    with TemporaryDirectory(dir=output.parent) as folder:
        out = Path(folder) / "review"
        model = drawing.generate(source, out, example=demo)
        route = suggest(model)
        save(out / "route.json", route)
        traces = []
        if demo:
            origin = sample()
            report = process.generate(origin / "plan.json", out)
            traces = connect(model, report)
            for _, (filename, checksum) in report["sources"].items():
                if filename not in ("spindle.step", "after.pdf", "workshop.json"):
                    raise ValueError("Unexpected example reference")
                shutil.copyfile(origin / filename, out / filename)
                if digest(out / filename) != checksum:
                    raise ValueError("Evidence changed during generation")
            save(out / "trace.json", traces)
        landing(out, traces, route)
        manifest = dict(mode="DS-002-B" if demo else "proposal", release=False,
                        source_sha256=model["source_sha256"], dimensions=model["dimension_count"],
                        linked_controls=len(traces), route=route["route_type"],
                        sha256={p.name: digest(p) for p in sorted(out.iterdir())})
        save(out / "manifest.json", manifest)
        out.rename(output)
    return manifest
