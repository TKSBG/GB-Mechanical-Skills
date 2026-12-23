"""Build the small GA-01 teaching model from a separate nominal definition."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory


def write_step(path: Path, *, hollow=True):
    """Produce a STEP exchange file without overwriting an existing model."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

    path = Path(path)
    if path.suffix.lower() not in (".step", ".stp") or path.exists():
        raise ValueError("Provide a new .step or .stp file")

    # Offset the axis so accidental projection about the world origin is detectable.
    def cylinder(start, width, diameter):
        axis = gp_Ax2(gp_Pnt(15 + start, -29, 52), gp_Dir(1, 0, 0))
        return BRepPrimAPI_MakeCylinder(axis, diameter / 2, width).Shape()

    solid = cylinder(0, 38, 46)
    for section in ((38, 30, 70), (68, 64, 56), (132, 6, 36), (138, 38, 42)):
        solid = BRepAlgoAPI_Fuse(solid, cylinder(*section)).Shape()
    if hollow:
        solid = BRepAlgoAPI_Cut(solid, cylinder(-2, 180, 22)).Shape()

    with TemporaryDirectory() as scratch:
        candidate = Path(scratch) / "shaft.step"
        writer = STEPControl_Writer()
        if (
            writer.Transfer(solid, STEPControl_AsIs) != IFSelect_RetDone
            or writer.Write(str(candidate)) != IFSelect_RetDone
        ):
            raise ValueError("Failed to export the sample model")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(candidate.read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    write_step(parser.parse_args().path)
