# Replacement bottom shell

The second design in this repo. The [external pack](../docs/design.md) bolts onto the outside
of the camera's bottom and feeds it through pogo pins. This one **replaces the camera's bottom
shell** with a deeper printed shell that holds the battery and electronics inside the camera.

**The electronics are meant to be shared between the two designs; the packaging is what
differs.** Whatever power path wins the bench measurements ([testing.md](../docs/testing.md))
should drop into either housing. Mechanical constraints are not shared: the external pack's
95 mm envelope, pogo spacing and standoff heights don't apply here, and this shell's envelope
doesn't apply there.

**Status: reference only.** Nothing designed, built or measured yet. The starting point is
an existing open design, imported as STEP.

## Files

| File | What |
|---|---|
| `README.md` | This page: starting point, differences, open questions |
| [gemini-proposal.md](gemini-proposal.md) | A microcontroller / firmware / shell proposal drafted with Gemini (Dec 2026), and a review of it. **Not adopted** |

The STEP models stay in the build123d workspace, under
[housings/reference/pokulan-bat-case/](../housings/reference/pokulan-bat-case/).
Parts rebuilt as editable parametric models are in
[housings/bottom-shell/](../housings/bottom-shell/):

| File | What |
|---|---|
| `kit_door.py` | pokulan's battery door from the older kit, rebuilt in build123d with named dimensions. Matches the converted STEP face for face |
| `check.py` | Confirms the rebuild still matches the reference, then runs the fdm-design printability checks |
| `export.py` | Writes `out/kit_door.step` (exact solid, for CAD) and `out/kit_door.stl`, in print orientation |

Edit a dimension in `kit_door.py` and rerun `export.py`. Once you change the design on
purpose, `check.py`'s comparison with the reference will fail, as it should: drop it then.

## Starting point: pokulan's extended bottom shell

"Polaroid SX-70 battery extended bottom shell" by **pokulan**,
[Thingiverse 6607371](https://www.thingiverse.com/thing:6607371), licensed **CC BY-SA**.
Anything derived from it must credit pokulan and stay CC BY-SA. Build notes are on the
author's [blog](https://pokulan.blogspot.com/2024/05/polaroid-sx-70-internal-battery-mod.html).

STEP conversions of the v5 parts are in
[housings/reference/pokulan-bat-case/](../housings/reference/pokulan-bat-case/). The original
download (STLs, images) is outside the repo, in `~/Sync/Projects/github-resources/sx-70-battery/`.

| Part | File | Size (mm) |
|---|---|---|
| Shell with LED and self-timer button holes | `SX70_bat_case_attiny_v5.step` | 106.0 × 28.8 × 134.6 |
| Shell, power only | `SX70_bat_case_simple_v5.step` | 106.0 × 28.8 × 134.6 |
| Inner cover plate (electronics go in from inside, then the plate) | `SX70_bat_case_v5_plate.step` | 102.2 × 24.5 × 0.6 |

### What the author fits in it (from the Thingiverse description, not verified here)

- 300 mAh HV LiPo cell
- Li-ion/LiPo USB-C charger module
- Boost converter to 6 V; the author recommends a TPS61088 module
- Power switch and a tact switch
- Optional ATtiny85 and WS2812B LED: self-timer, and a battery gauge that colours the LED
  green / yellow / orange / red from the cell voltage under load
- Print in PETG; strap mounts on the shell work in v5

**Caution on the TPS61088:** it has no output disconnect. With EN low its output sits at
about VIN minus a diode drop through the high-side FET's body diode, so "off" still feeds the
camera ~3 V. Any design that relies on switching it off needs a real load switch after it.
The TPS630702 buck-boost in the external pack's Option B disconnects the load in shutdown.

## How it differs from the external pack

| | External pack | Replacement bottom shell |
|---|---|---|
| Fits | Outside the camera's bottom, held by magnets | In place of the camera's bottom shell |
| Camera connection | Pogo pins on the base-plate contacts | Inside the camera (not yet worked out here) |
| Envelope limit | 95 mm along the long axis (camera bottom width) | Set by the camera's own shell; pokulan's is 106 × 134.6 |
| Electronics | Shared: Option A (4× AAA), Option B (2S LiPo + TPS630702), or 1S + boost; decided by [testing.md](../docs/testing.md) | Same |
| Room for a bigger cell | Tight (86 × 50 × 17.7 mm for Option B) | More: pokulan's shell is 28.8 mm deep, and could be deepened |
| Modelled in | OpenSCAD (`hardware/enclosure/`) | build123d (`housings/`) |

The electrical requirements from the external pack carry over: the camera needs about 6 V
from a source that isn't too stiff (the PolaPulse's ~0.5 Ω, see
[design.md](../docs/design.md#output-regulation-and-source-impedance)), and film with its own
battery can backfeed or be force-charged
([design.md](../docs/design.md#film-with-its-own-battery--partial-protection-and-a-real-gap)).

## Open questions

- [ ] **Where does it connect to the camera?** Which contacts or wires inside the camera the
      supply feeds, and whether that needs soldering to the camera's flex (the external
      pack moved to pogo pins to avoid exactly that).
- [ ] **Which power path?** Shared with the external pack and decided by the motor peak current
      ([testing.md](../docs/testing.md)). pokulan's 1S + TPS61088 is a third candidate alongside
      Options A and B; it needs a load switch (see the caution above).
- [ ] **Source impedance and backfeed.** pokulan's design has no R1, C1 or D1 equivalent that
      we know of. The shared electronics should carry them.
- [ ] **Microcontroller or not.** pokulan's optional ATtiny85 does a self-timer and gauge. The
      [Gemini proposal](gemini-proposal.md) goes much further. The power path must be safe with
      no firmware running either way.
- [ ] **Fit on this camera.** Check pokulan's shell against our SX-70 before modelling changes.
