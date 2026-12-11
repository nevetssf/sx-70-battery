"""Show STEP/STL files in the OCP CAD Viewer: python view.py file.step [more files...]

Also wired to the VS Code task "Show in OCP viewer" (the file open in the editor).
"""
import sys
from pathlib import Path

from build123d import import_step, import_stl
from ocp_vscode import show


def load(path):
    p = Path(path)
    if p.suffix.lower() in (".step", ".stp"):
        return import_step(p)
    if p.suffix.lower() == ".stl":
        return import_stl(p)
    sys.exit(f"not a STEP or STL file: {p.name}")


if __name__ == "__main__":
    files = sys.argv[1:] or sys.exit(__doc__)
    show(*[load(f) for f in files], names=[Path(f).name for f in files])
