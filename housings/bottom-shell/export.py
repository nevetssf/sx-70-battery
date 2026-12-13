"""Export the bottom-shell parts in print orientation: python housings/bottom-shell/export.py

out/kit_door.step  exact B-rep (planes, true edges), for CAD
out/kit_door.stl   for the slicer
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build123d import export_step, export_stl
from kit_door import door

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

part = door()
export_step(part, os.path.join(OUT, "kit_door.step"))
export_stl(part, os.path.join(OUT, "kit_door.stl"), tolerance=0.01, angular_tolerance=0.1)
print("wrote", ", ".join(sorted(os.listdir(OUT))))
