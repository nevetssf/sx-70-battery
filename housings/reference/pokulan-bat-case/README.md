# SX-70 extended bottom shell (pokulan), as STEP

Source: "Polaroid SX-70 battery extended bottom shell" by **pokulan**, Thingiverse
thing 6607371 (<https://www.thingiverse.com/thing:6607371>), licensed **CC BY-SA**
(see `LICENSE.txt`). Anything derived from these files must keep that license and credit.

The original download (STLs, images, README) is kept outside the repo, in
`~/Sync/Projects/github-resources/sx-70-battery/`.

## Files

Converted from the STLs with the fdm-design skill's `scripts/stl_to_step.py` (in `~/.claude/skills`). All four are valid solids and
pass OCCT's boolean pre-check.

| File | Part | Faces | Size (mm) |
|---|---|---|---|
| `SX70_bat_case_attiny_v5.step` | Shell with LED and self-timer button holes | 3490 | 106.0 x 28.8 x 134.6 |
| `SX70_bat_case_simple_v5.step` | Shell, power only (no LED/button holes) | 2895 | 106.0 x 28.8 x 134.6 |
| `SX70_bat_case_v5_plate.step` | Inner cover plate for the v5 shells | 22 | 102.2 x 24.5 x 0.6 |
| `bat_case_kit_door.step` | Door from the older kit version | 75 | 97.3 x 19.5 x 3.8 |

## What "editable" means here

An STL is triangles only, so these are **faceted solids**: flat walls are merged into
single planar faces, but holes, fillets and curves are still many small flat faces.
They work well as a base for booleans: cut new openings, add bosses, extend by
splitting and adding material. They don't have feature history, so changing an
existing hole's diameter or a fillet radius means cutting it out and remodelling it.

For a part you'll keep changing, rebuild it as a parametric model and check the rebuild
against the STEP here. The door is done: `housings/bottom-shell/kit_door.py`.

## Left out

- `SX70_bat_case_attiny_v4`, `SX70_bat_case_simple_v4`, `SX70_pola_bat_kit_v3`: older
  revisions that v5 replaces. Their meshes have 3 self-intersections each, so they convert
  only as raw triangles (7-8k faces, 17-19 MB) that fail the boolean check.
- `SX70_pola_bat_kit_v3_longer` (not part of the download): kit_v3 made 1.1 mm longer,
  but as 4 separate overlapping bodies, two of them broken. It isn't a usable solid.
  To make a longer shell, extend a v5 STEP instead.

STEP versions of all of them are in the Sync folder's `step/` directory.
