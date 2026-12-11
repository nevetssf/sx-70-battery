"""Convert STL meshes to STEP solids that CAD can edit.

    housings/.venv/bin/python housings/stl_to_step.py IN.stl [IN2.stl ...] [-o OUT_DIR]

An STL is only triangles. This sews them into a closed solid, then merges
coplanar triangles into single planar faces (ShapeUpgrade_UnifySameDomain), so
flat walls become one face each. Curved surfaces (holes, fillets) stay faceted:
fine for booleans (cut, union, add features), poor for editing a radius.
Each STEP is written next to its STL unless -o is given.
"""
import argparse
import sys
import time
from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Check
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.Message import Message
from OCP.ShapeFix import ShapeFix_Shape, ShapeFix_Solid
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.StlAPI import StlAPI_Reader
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Shape

MERGE_TOLERANCES = (1e-5, 1e-6, None)  # None: OCCT defaults

# Silence OCCT's console chatter (the STEP writer's statistics banner).
_messenger = Message.DefaultMessenger_s()
while not _messenger.Printers().IsEmpty():
    _messenger.RemovePrinter(_messenger.Printers().First())


def count(shape, kind):
    n, e = 0, TopExp_Explorer(shape, kind)
    while e.More():
        n += 1
        e.Next()
    return n


def convert(stl: Path, out: Path):
    t0 = time.time()
    mesh = TopoDS_Shape()
    if not StlAPI_Reader().Read(mesh, str(stl)):
        raise RuntimeError("could not read STL")
    tris = count(mesh, TopAbs_FACE)

    sew = BRepBuilderAPI_Sewing(1e-3)
    sew.Add(mesh)
    sew.Perform()
    sewn = sew.SewedShape()

    # Build one solid from every shell (a part may be several bodies).
    maker = BRepBuilderAPI_MakeSolid()
    e = TopExp_Explorer(sewn, TopAbs_SHELL)
    while e.More():
        maker.Add(TopoDS.Shell(e.Current()))
        e.Next()
    fix = ShapeFix_Solid(maker.Solid())
    fix.Perform()
    solid = fix.Solid()

    # Merge coplanar triangles. Looser tolerances merge more but can leave
    # invalid faces; take the loosest that is valid and boolean-ready.
    for tol in MERGE_TOLERANCES:
        unify = ShapeUpgrade_UnifySameDomain(solid, True, True, False)
        if tol:
            unify.SetLinearTolerance(tol)
            unify.SetAngularTolerance(tol)
        unify.Build()
        sfix = ShapeFix_Shape(unify.Shape())
        sfix.Perform()
        shape = sfix.Shape()
        valid = BRepCheck_Analyzer(shape).IsValid() and BRepAlgoAPI_Check(shape).IsValid()
        if valid:
            break
    else:
        shape, tol = solid, "none"  # unmerged triangles: valid but heavy
        valid = BRepCheck_Analyzer(shape).IsValid()

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    vol = props.Mass()

    w = STEPControl_Writer()
    w.Transfer(shape, STEPControl_AsIs)
    status = w.Write(str(out))
    if status != IFSelect_RetDone:
        raise RuntimeError("STEP write failed")
    print(f"{stl.name}: {tris} triangles -> {count(shape, TopAbs_FACE)} faces, "
          f"{vol / 1000:.2f} cm3, valid={valid}, merge tol={tol}, free edges={sew.NbFreeEdges()}, "
          f"{time.time() - t0:.0f}s -> {out}")
    return valid and sew.NbFreeEdges() == 0 and vol > 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stl", nargs="+", type=Path)
    ap.add_argument("-o", "--out-dir", type=Path)
    a = ap.parse_args()
    ok = True
    for stl in a.stl:
        d = a.out_dir or stl.parent
        d.mkdir(parents=True, exist_ok=True)
        try:
            ok &= convert(stl, d / (stl.stem + ".step"))
        except Exception as ex:  # keep going through the batch
            print(f"{stl.name}: FAILED ({ex})")
            ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
