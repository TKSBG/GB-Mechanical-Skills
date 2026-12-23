"""STEP to layered DXF, A3 SVG and auditable geometry JSON."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory


SPINDLE_SHA256 = "b7fedeba8a16a469bd906a5736739b2ccdd2279921dc7dda0da8aa4a0108b28d"
FILES = ("drawing.dxf", "drawing.svg", "projection.json")


def generate(step: Path, output: Path, *, example: bool = False) -> dict:
    """Project a trusted single-solid file. Refuse replacement or ambiguous intent."""
    step = Path(step)
    output = Path(output)
    if step.suffix.lower() not in {".step", ".stp"} or not step.is_file():
        raise ValueError("Choose a STEP or STP file")
    content = step.read_bytes()
    digest = hashlib.sha256(content).hexdigest()
    if example and digest != SPINDLE_SHA256:
        raise ValueError("Example annotations require the exact DS-002 STEP file")
    if any((output / name).exists() for name in FILES):
        raise FileExistsError("Use a fresh output directory")
    try:
        import ezdxf
        from .draw_geometry import extract
        from .draw_sheet import generic_sheet
        from .draw_spindle import spindle_sheet
    except ImportError as exc:
        raise RuntimeError(
            "Install cadquery-ocp and ezdxf to project STEP geometry."
        ) from exc

    # Read precisely the bytes covered by the input hash, even if a CAD process
    # replaces the source file during projection.
    with TemporaryDirectory() as folder:
        scratch = Path(folder)
        staged = scratch / "source.step"
        staged.write_bytes(content)
        model = extract(staged, example)
        model.update(
            source_sha256=digest,
            example=example,
            release=False,
            files=list(FILES),
            sheet_mm=[420, 297],
            projection="first-angle",
        )
        scene = spindle_sheet(model) if example else generic_sheet(model)
        scene.save(scratch / FILES[0], scratch / FILES[1])
        dxf = ezdxf.readfile(scratch / FILES[0])
        audit = dxf.audit()
        if audit.has_errors or audit.has_fixes:
            raise ValueError("DXF round-trip audit failed")
        dims = dxf.modelspace().query("DIMENSION")
        model["dimension_count"] = len(dims)
        model["annotation_handles"] = scene.annotations
        for control, handles in scene.annotations.items():
            if not handles or any(
                dxf.entitydb[h].get_xdata("GBMECH")[0].value != control for h in handles
            ):
                raise ValueError("Annotation lost its inspection reference")
        if len(dims) != (13 if example else 0):
            raise ValueError("Unexpected number of dimension objects")
        (scratch / FILES[2]).write_text(
            json.dumps(model, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
            encoding="utf-8",
        )
        output.mkdir(parents=True, exist_ok=True)
        for name in FILES:
            with (output / name).open("xb") as out:
                out.write((scratch / name).read_bytes())
    return model
