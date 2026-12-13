"""Checks for the bottom-shell parts: python housings/bottom-shell/check.py

- the parametric kit door matches pokulan's door (converted from his STL) face for face: each
  face of one has a face in the other with the same area, centre and normal (to 0.001), and the
  volumes agree. (A boolean difference can't show this: OCCT returns nothing useful when every
  face of the two solids coincides.)
- printability: fdm.scan and fdm.mesh_check in print orientation.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/.claude/skills/fdm-design/scripts"))
import fdm
from build123d import import_step
from kit_door import door, door_in_reference

REF = os.path.join(os.path.dirname(__file__), "..", "reference", "pokulan-bat-case", "bat_case_kit_door.step")

bad = 0
ref = import_step(REF)
new = door_in_reference()


def unmatched(a, b, tol=1e-3):
    """Faces of a with no face in b of the same area, centre and normal."""
    sig = lambda f: (f.area, f.center(), f.normal_at())
    bs = [sig(f) for f in b.faces()]
    return [f for f in a.faces() if not any(abs(f.area - ar) < tol and (f.center() - c).length < tol
                                             and (f.normal_at() - n).length < tol for ar, c, n in bs)]


extra, missing = unmatched(new, ref), unmatched(ref, new)
ok = new.is_valid and not extra and not missing and abs(new.volume - ref.volume) < 0.01
print(f"{'OK  ' if ok else 'FAIL'} kit door vs reference: {len(new.faces())} vs {len(ref.faces())} faces, "
      f"{len(extra)} new and {len(missing)} reference faces unmatched; volume {new.volume:.3f} vs {ref.volume:.3f}")
for f in extra + missing:
    print(f"     unmatched face: area {f.area:.3f} at {tuple(round(c, 3) for c in f.center())}")
bad += not ok

bad += fdm.scan("kit_door", door())
fdm.mesh_check("kit_door", door())
print("FAILURES:", bad)
sys.exit(bad > 0)
