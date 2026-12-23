"""Unit-aware dispatch for local tolerance studies and STEP revision checks."""

import hashlib
import json
import tempfile
from pathlib import Path


def calculate(request):
    from chain_tools import (
        tolerance_allocator,
        tolerance_optimizer,
        tolerance_stack,
        process_capability,
    )
    from geometry_tools import (
        assembly_variation,
        datum_designer,
        fit_selector,
        gdt_designer,
    )
    from response_tools import fea_sensitivity
    from dimsift.tolerance import calculate as simple

    methods = {
        fn.__name__: fn
        for fn in (
            tolerance_allocator,
            tolerance_optimizer,
            tolerance_stack,
            process_capability,
            assembly_variation,
            datum_designer,
            fit_selector,
            gdt_designer,
            fea_sensitivity,
        )
    }
    if (
        type(request) is not dict
        or set(request) != {"tool", "data"}
        or not isinstance(request["tool"], str)
        or type(request["data"]) is not dict
    ):
        raise ValueError("Supply a tool name and data object")
    fn = methods.get(request["tool"])
    if not fn:
        return simple(request)
    return dict(tool=fn.__name__, release=False, result=fn(request["data"]))


def compare(before, after):
    """Compare selected features, not geometric equivalence or design intent."""
    from gbmech.draw_geometry import read_model

    def summarize(p):
        if p.suffix.lower() not in {".step", ".stp"}:
            raise ValueError("Expected a STEP file")
        content = p.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "input.step"
            src.write_bytes(content)
            _, data = read_model(src)
        return dict(
            sha256=hashlib.sha256(content).hexdigest(),
            bounds_mm=data["bounds_mm"],
            size_mm=data["size_mm"],
            volume_mm3=data["volume_mm3"],
            cylinders=sorted(
                data["cylinders"], key=lambda c: json.dumps(c, sort_keys=True)
            ),
        )

    old, new = map(summarize, (before, after))
    return dict(
        release=False,
        before=old,
        after=new,
        changed_fields=[key for key in old if old[key] != new[key]],
        scope="One solid in each file, no alignment. Bounds, volume and cylindrical faces only. Equal descriptors do not prove identical geometry.",
    )
