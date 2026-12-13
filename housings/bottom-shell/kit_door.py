"""Battery door from pokulan's older SX-70 shell kit (bat_case_kit_door), rebuilt as a
parametric build123d model so it can be edited by dimension.

Derived from "Polaroid SX-70 battery extended bottom shell" by pokulan (Thingiverse 6607371),
CC BY-SA: keep the license and credit on anything made from this (see
housings/reference/pokulan-bat-case/).

Every dimension below was measured off the faceted STEP converted from pokulan's STL
(housings/reference/pokulan-bat-case/bat_case_kit_door.step). check.py confirms the rebuild
matches it. pokulan doesn't describe the door, so features are named by shape, not purpose.

Frame: print orientation. z = 0 is the outer face (on the bed), +z is the inside of the door
(toward the battery). x runs along the door, y across it; x = y = 0 is the centre of the
outer plate. ORIGIN_IN_REFERENCE places this frame back in the reference STEP's coordinates.
"""
from build123d import (Axis, Box, Plane, Polygon, Pos, Rectangle, Rot, Part, chamfer,
                       extrude, mirror)

# --- outer plate: lies on the bed; its bottom edges are chamfered 45 deg ---
OUTER_L = 97.3       # along x
OUTER_W = 19.45      # along y
OUTER_T = 1.25       # thickness
OUTER_CHAMFER = 1.0  # 45 deg chamfer on the bed-side edges (leaves 0.25 mm vertical edge)

# --- inner plate: raised step on the inside face, inset on all four sides ---
INNER_INSET = 1.6    # from the outer plate's edge, each side
INNER_T = 1.25
TOP = OUTER_T + INNER_T  # z of the inner face = 2.5

# --- square through hole with a stepped 45 deg countersink from the outer face ---
HOLE_X, HOLE_Y = 32.35, -3.475   # centre
HOLE_OUTER = (7.5, 8.6)          # size at the outer face (x, y)
HOLE_STRAIGHT = 0.5              # straight depth at the outer face before the taper
HOLE_TAPER = 1.5                 # 45 deg taper: depth, and inset per side
# the inner opening is HOLE_OUTER - 2 * HOLE_TAPER = 4.5 x 5.6, straight for the last 0.5 mm

# --- end lips: wedge-shaped catches on the inside face at each end ---
# (outer face x, width along y). Each lip has a vertical outer face, a 1.5 mm flat top and a
# 45 deg slope back down to the inner face, and overhangs the inner plate's end.
LIP_H = 1.0
LIP_TOP = 1.5
LIPS = [(-48.0, 10.0), (48.1, 9.0)]   # left lip, right lip (not quite symmetric in the original)

# --- ridges along both long edges: vertical outer face, flat top, 45 deg slope inward ---
# (centre x, length along x, outer face |y|, height). Each also overhangs the inner plate's side.
RIDGE_BASE = 6.825   # |y| where the 45 deg slope meets the inner face
RIDGES = [
    (-36.425, 6.0, 8.825, 1.25),   # side ridges, both ends
    (42.0657, 6.0, 8.825, 1.25),
    (0.05, 6.0, 9.075, 1.0),       # centre ridges: lower, reach further out
]

ORIGIN_IN_REFERENCE = (62.9, 14.775, 146.45)


def _lip(x_out, width):
    s = 1 if x_out > 0 else -1   # which end: the slope always runs toward the middle
    pts = [(x_out, TOP), (x_out, TOP + LIP_H), (x_out - s * LIP_TOP, TOP + LIP_H),
           (x_out - s * (LIP_TOP + LIP_H), TOP)]
    return extrude(Plane.XZ * Polygon(*pts, align=None), amount=width / 2, both=True)


def _ridge(x, length, y_out, h):
    pts = [(RIDGE_BASE, TOP), (RIDGE_BASE + h, TOP + h), (y_out, TOP + h), (y_out, TOP)]
    one = Pos(x, 0, 0) * extrude(Plane.YZ * Polygon(*pts, align=None), amount=length / 2, both=True)
    return one + mirror(one, Plane.XZ)


def _hole():
    w, d = HOLE_OUTER
    straight = Pos(0, 0, (HOLE_STRAIGHT - 0.01) / 2) * Box(w, d, HOLE_STRAIGHT + 0.01)
    taper = extrude(Plane.XY.offset(HOLE_STRAIGHT) * Rectangle(w, d), amount=HOLE_TAPER, taper=45)
    w2, d2 = w - 2 * HOLE_TAPER, d - 2 * HOLE_TAPER
    rest = TOP - HOLE_STRAIGHT - HOLE_TAPER
    through = Pos(0, 0, HOLE_STRAIGHT + HOLE_TAPER + rest / 2) * Box(w2, d2, rest + 0.02)
    return Pos(HOLE_X, HOLE_Y, 0) * (straight + taper + through)


def door() -> Part:
    outer = Pos(0, 0, OUTER_T / 2) * Box(OUTER_L, OUTER_W, OUTER_T)
    outer = chamfer(outer.edges().group_by(Axis.Z)[0], OUTER_CHAMFER)
    inner = Pos(0, 0, OUTER_T + INNER_T / 2) * Box(OUTER_L - 2 * INNER_INSET, OUTER_W - 2 * INNER_INSET, INNER_T)
    part = outer + inner
    for x_out, width in LIPS:
        part += _lip(x_out, width)
    for r in RIDGES:
        part += _ridge(*r)
    part -= _hole()
    part.label = "kit_door"
    return part


def door_in_reference() -> Part:
    """The door in the reference STEP's coordinates, for comparing against it."""
    return Pos(*ORIGIN_IN_REFERENCE) * door()


if __name__ == "__main__":
    from ocp_vscode import show
    show(door())
