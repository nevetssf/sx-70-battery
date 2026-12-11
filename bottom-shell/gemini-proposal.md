# Gemini proposal: smart 1S supply with diagnostics (not adopted)

Three Google Docs drafted with Gemini on 2026-12-11, kept in the owner's Google Drive (not
in this repo). This page records what they propose and what a review found, so the ideas
aren't lost and the errors aren't repeated. **Nothing here is adopted.** Where this page and
[README.md](README.md) or [design.md](../docs/design.md) disagree, those win.

| Doc | Content |
|---|---|
| *Polaroid SX-70 1S Power Supply, Load-Sensing & Electro-Acoustic Diagnostic System* | Architecture, power budget, sensing front end, DSP pipeline, shopping list |
| *Polaroid SX-70 Smart Power & Electro-Acoustic Diagnostic Firmware (v3 with BLE Telemetry)* | Complete Zephyr / nRF Connect SDK project (~700 lines) |
| *Polaroid SX-70 3D-Printable Extended Bottom Shell & Mechanical Guide* | Start from pokulan's shell; deepen it; cutouts |

## What it proposes

### Electronics

- **MCU:** Seeed XIAO nRF54LM20A Sense. Onboard nPM1300 PMIC (USB-C charging, fuel gauge),
  PDM microphone, BLE.
- **Power:** 1S LiPo, 3000 mAh, rated ≥ 2C (6 A). TI TPS61088 boost module set to 6.0 V,
  enabled by a GPIO. 330–470 µF polymer cap on the 6 V output, 100 µF at the MCU input,
  star ground at the cell negative.
- **Fold detection:** every second, drive a GPIO high through 10 kΩ onto the 6 V terminal and
  read it with the ADC. The claim is that unfolding closes camera switch S6 and presents a low
  impedance, which pulls the node down and turns the boost on. BAT54S clamp on the ADC input.
- **Sensing:** 15 mΩ low-side shunt + INA180A2 (50 V/V) for current, 0–4 A → 0–3 V, with an
  RC anti-alias filter at ~23 kHz. 10 k/10 k divider for rail voltage, gated by a 2N7002.
  Both sampled at 50 kSPS by the SAADC via EasyDMA.
- **Protection:** an SAADC limit event wired through DPPI to the boost-enable pin, claimed to
  cut power in < 1 µs. The shell doc also mentions an LM74700-Q1 ideal diode against
  battery-equipped film packs; the system doc and firmware don't include it.
- **UI:** SSD1306 128×64 I2C OLED (or Sharp Memory LCD), power-gated by a GPIO. One button:
  short press toggles 8/10-shot pack, long press resets the counter.

Shopping list: XIAO nRF54LM20A Sense, TPS61088 module, INA180-181EVM + 15 mΩ shunt, 3000 mAh
1S cell, Adafruit 1.3" OLED or Sharp Memory display, passives (470/100 µF, 2N7002, BAT54S),
and an empty film cartridge with copper-foil contacts as a bench interface.

### Power budget (as claimed)

| Mode | Claimed draw | Claimed runtime on 3000 mAh |
|---|---|---|
| Standby, folded, 1 Hz probe | 7–15 µA | 5–10 years (self-discharge limited) |
| Unfolded, idle, 6 V on, OLED on | 60–120 mA | 20–35 h |
| Ejection peak, 2–3 A at 6 V | 3.6–5.4 A from the cell | 35–50 min continuous |

### Diagnostics and firmware

- A 5-stage "shot signature" (shutter close + mirror lift, a ~40 ms mirror-bounce hold,
  exposure, shutter end + film pick, roller ejection) classified from the current waveform.
  A dark-slide ejection is identified by the missing stage 2 and resets the frame counter.
- FFT of the current waveform (512 points at 50 kSPS) for motor commutator ripple / RPM;
  FFT of the microphone (32 kSPS) for a "gear chatter" index; dynamic supply impedance
  dV/dI at peak ejection.
- Frame counter and lifetime shot count in NVS flash.
- Two-tier overcurrent: DPPI hardware trip (~4.3 A), and a firmware roller-jam watchdog
  (> 2.8 A for > 1.8 s).
- BLE GATT service "SX70-Diag": 20-byte shot summary and 12-byte live status (notify), plus
  a command characteristic (reset counter, toggle 8/10).
- A "passive" mode that monitors a camera running on a battery-equipped film pack.

### Shell

- Start from pokulan's shell ([README.md](README.md)); keep the original four screws, which
  may be non-metric, and match boss depth to them.
- Deepen it 8–12 mm for a 3000 mAh pouch alongside the boards.
- 1.5–2.0 mm microphone port over the PDM mic, facing into the camera body.
- Cutouts for USB-C, the display window and the button.
- References b3nsn0w's SX-70 skin template (Thingiverse 4879934) for bottom dimensions.
  Not checked here.

## Review (2026-12-11)

### What holds up

- The XIAO nRF54LM20A Sense is real: ~$14.90, nPM1300 PMIC, PDM mic, 6-axis IMU,
  ~4.8 µA deep sleep, shipping since July 2026. Zephyr / nRF Connect SDK supported; Arduino
  support was unclear on Seeed's own pages.
- The nRF54L SAADC does 250 kSPS at 12 bits, so 2 × 50 kSPS is within spec.
- The current + voltage front end is a good **bench instrument** for
  [testing.md](../docs/testing.md) steps 1–2.

### Electronics problems

1. **The TPS61088 has no output disconnect.** With EN low, VOUT ≈ VIN − a diode drop through
   the high-side FET's body diode (confirmed by TI on E2E). So:
   - "Off" still feeds the camera ~3 V and lets it draw from the cell.
   - The DPPI overcurrent trip drops EN but doesn't remove power from a jam, and the
     470 µF output cap dumps into it regardless.
   - The fold-detect probe and the "film pack present" check (> 1 V on the rail) both read
     that ~3 V, so the firmware would always conclude a film pack is fitted.
   - Fix: a real load switch after the boost (back-to-back P-FETs; TI PMP9779 approach), or
     a converter with load disconnect (TPS61178 boost; the TPS630702 buck-boost from Option B
     also disconnects in shutdown).
2. **No source impedance.** Our core requirement is to emulate the PolaPulse's ~0.5 Ω so a
   jam can't draw unlimited current ([design.md](../docs/design.md#output-regulation-and-source-impedance)).
   The proposal replaces R1 with firmware trips, which item 1 shows don't cut power.
3. **Backfeed from battery-equipped film packs is not handled** in the circuit or BOM,
   despite the shell doc saying it is.
4. **Camera currents are invented and stated as fact**: 2.5–3 A inrush, 1.2–2 A sustained,
   150–300 mA solenoid hold, a 40 ms stage 2. All are unmeasured
   ([testing.md](../docs/testing.md)), and every firmware threshold depends on them.
5. **The fold-detect premise is unverified.** It assumes the unfolded camera presents a low
   impedance through S6. If the camera draws ~nothing until the shutter button closes its
   circuit (to be measured), the probe never sees the unfold. The 60–120 mA "idle unfolded"
   figure looks inflated for the same reason.
6. **The fuel gauge would miss the main load.** The boost draws straight from the cell,
   outside the nPM1300's battery path, so its gauge current and state of charge would be wrong.
   A voltage-model gauge (MAX17048) doesn't have this problem.
7. **The sense GPIO is wired to the 6 V rail through 10 kΩ** with no clamp. When the boost
   is on, ~0.25 mA flows into the pin's protection diode.

### Firmware problems

- **The boost can never turn on.** Once a GPIOTE task owns P1.09, `gpio_pin_set_dt()` writes
  to that pin are ignored. The GPIOTE / nrfx calls also look like nRF52-era API
  (`NRF_GPIOTE`, no instance argument) and probably won't compile for the nRF54L.
- **Overcurrent is unwatched between ADC bursts.** The SAADC samples in 10 ms bursts.
  Between them (FFT work, OLED updates over I2C) nothing checks the limit, and Zephyr's ADC
  driver likely reconfigures the SAADC on every read, dropping the limit settings.
- **The 4.8 A software trip is unreachable.** The INA180 output saturates near its 3.3 V
  supply (~4.4 A).
- **The boost shuts off almost at once.** The "door open" check turns it off after one 10 ms
  frame under 5 mA, which is the camera's normal idle.
- **Timing counters are wrong.** They assume each loop is exactly 10 ms, and exposure is
  counted in 10 ms steps, too coarse for the SX-70's ~5.5 ms fastest speed.
- **The button ISR writes NVS flash from interrupt context,** with no debounce.
- **BLE never re-advertises after a disconnect** unless the power state changes.
- **The 20 µs sample interval may not be achievable.** Zephyr's generic ADC sequence with
  `interval_us = 20` may not reach it; it likely needs nrfx_saadc with the SAADC's internal
  timer.

### What to take from it

- Build the INA180 / divider / fast-ADC front end as a **standalone bench logger** first. It
  answers the testing.md questions the whole project is blocked on.
- An MCU-controlled **load switch** in the shared power path is a reasonable idea, as long as
  the path is safe with no firmware running: R1, D1 and F1 stay.
- A frame counter, BLE status and the shot-signature / acoustic diagnostics are optional
  extras. Revisit them after the power path works, using measured waveforms, not these
  numbers.
