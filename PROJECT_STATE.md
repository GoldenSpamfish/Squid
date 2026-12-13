# Project State & Interface Ledger — Project Squid V9.9 Pre-Order CDR

> **Single-page handoff sheet** shared across Mechanical, Electrical, and Software chats.

- **Rev / Phase:** `V9.9 Pre-Order CDR` · `313 bodies, 0 errors, 0 B-Rep interf., 0 thin-wall FAILs (16/16), 30/30 declared joints verified, 6/6 watertight foam bays (3.53 L)`
- **Machine Migration & New-Agent Guide:** `HANDOFF.md` (read this first on a new PC or new AI session!)
- **Spec Manifest:** `system.yaml` (Lock: `requirements.lock.json` via `env-reqs` / `env-lock`)
- **Pre-Order Pack:** `manufacturing/ORDER_CHECKLIST_V9_9.md` · `manufacturing/Squid_V9_9_Master_BOM.csv` · `manufacturing/V9_9_ORDER_MANIFEST.json`
- **Build & Wiring Manual:** `docs/SQUID_V9_9_BUILD_MANUAL.md` (10 live V9.9 CAD plates + exact 54-wire cut/corridor schedule + J1–J9 pinouts)
- **Verification Report (`.md`):** `reports/SQUID_V9_9_PREORDER_VERIFICATION.md`

## 1. Researched Core Components (Verified Specs)
| Part | Qty | Envelope / Mounting | Mass | Electrical / Bus | Source |
|---|---:|---|---|---|---|
| Blue Robotics `BR-100195-400` 4" Al Tube | 1 | `ID 104.16 / OD 112.03 × 400 mm` (`400 m`) | `1030 g` | Thermal hull (`167 W/m·K`) | Official BR STEP |
| Blue Robotics `BR-100665` Locking Flanges | 2 | `Ø103.91` piston, `Ø88.50` bore, `4×` factory M3 @ `Ø94` | `260 g` | Metal-to-metal O-ring seal | Official BR STEP |
| Blue Robotics `BR-102993-007` Aft End Cap | 1 | `8× M14 + 7× M10`, `±18.21°` pry tabs (`Ø120.30`), `0` machining | `215 g` | `8` active + `7` stock blanks | Official BR STEP |
| Flipsky 5085 Waterproof (**Front Output Shaft**) | 4 | `Ø49.5×85 mm`, `Ø35` M4 (0° shaft/wire, 45° nose+`Ø21×5` boss), `Ø8→M6×8` + `Ø2` pin | `850 g` ea | `12S` `140 KV`, `14 AWG` 3-ph | Official Flipsky dwg |
| MAD AM32 70A 3–12S 4-in-1 ESC | 1 | `40 × 43 × 7 mm` bare double-sided PCB (`24` FETs, `12` edge pads, front BAT tab) | `14.2 g` | `12S`, DShot300 + `2× 63V 1000µF` | Official MAD photo |
| ManiaX `MX6000-12-60` 12S Stick LiPo | 1 | `310 × 54 × 44 mm` (`X = -171.8..+138.2`, leads `+X`) | `1635 g` | `44.4 V` nom, `6.0 Ah` (`266 Wh`) | ManiaX spec |
| TBS Lucid H7 FC + Pi 5 + **Active Cooler (`SC1148`)** | 1+1+1 | FC `36×36` (`+138..+174`) · Pi 5 `85×56` + `63.5×42.5×13.7` cooler (`+49..+134`) | `11+46+25 g` | FC `12 V` (`J4`), Pi `5 V/5 A` (`J6`), blower stirs air | TBS / RPi official dwg |
| Blue Robotics Fathom Slim Tether + Fathom-X | 50 m+1 | `Ø4.0 mm` 1-pair (`WLP-M10-4.5MM-HC`) · PCB `32×42` (`+3..+35`) | `1.4 kg/100 m` | HomePlug AV (`1` UTP pair) | BR datasheet |
| Littelfuse `59140-1-S-02-A` Reed Hard-Reset | 1 | `23 × 14 × 6 mm`, `14 mm` M3 pitch, `300 mm` leads (`+212, +35, +15.5`) | `6 g` | SPST-NO → PDU v3.1 `J9` (`270.4 mm`, 0 splice!) | Littelfuse DS |

## 2. Frozen Cross-Subsystem Interfaces
- **Mechanical Envelope & Zero-Machining Aft Stack:**
  - `0` drilled/tapped endcap holes. Same-lot SendCutSend `0.125"` (`3.175 mm`) 5052-H32 `EndCap_Anchor_Ring` (`6× M3×14` metal-to-metal on `Ø108 mm`, `4× M4×0.7` taps @ `Ø106.8 mm` `15/105/195/285°`) + **Dual-Plate ESC Cooling Sandwich** (`Rear_ESC_Bracket` lower → factory `(±47, 0)` + `Rear_ESC_Bracket_Upper` upper → factory `(0, +47)` top M3 hole, `4×` captive `12 W/m·K` `1.5 mm` silicone pad strips covering all 24 MOSFETs, `Y = ±15.8 mm` keepout clear of all 12 gold edge phase pads, front `U`-notches for bottom JST-SH & top `330` inductor, `12× 14 AWG` edge-pad phase wires 100% outboard!).
  - **V9.9 Passive Seawater Cooling Jacket + Dome-Centered Optics:** Open lower inner-ASA cooling windows + flush flank slots (`ForeBlend_Aft_Lower` / `ForeBlend_Nose_Lower`), top-center watertight `Ø8 mm` aft-bay bleed chimney (`Tailboom_Mid_Upper` @ `X = -286`, `0` foam leaks) + lower aft flush ports (`Tailboom_Mid_Lower`); `Battery_Front_Gate` nudged `+2.3 mm` (`X = +196.8`) so `BR-100126` lens entrance pupil sits dead-center at the 4" dome's center of curvature (`X = +218.0 mm`, `0.0%` dome distortion).
  - **Option A Rev 2 Front-Access Sled (`Aft → Fore`):** `ESC (-168..-128)` → `PDU v3.1 (-102..-12)` + `100 A MIDI (-60..-28)` → `Fathom-X (+3..+35)` → `Pi 5 (+49..+134)` → **`Lucid H7 FC (+138..+174)`** (front-facing USB-C & microSD in wide-open 12-o'clock dome corridor!) → narrowed orange `Battery_Front_Gate` (`Y = ±22`, `2× DIN 464 Ø12×7.5 mm` high-grip knurled M3×28/30 thumbscrews @ 6 o'clock `±13, -33`) + starboard (`+Y`, 2:30) bolted dome reed cantilever (`+212, +35, +15.5`).
  - **Clamped Front `-Y` `XT90-S` & Open-Sided Drop-In Wire Chase:** Sled-side `XT90-S` (`+171, -31, -6.5`) locked 6-DOF inside `Sled_Fore` cradle + bolted orange `XT90_Keeper_Clamp` (`2× M2.5×8`, `> 150 N` 1-hand unplug, 0 screws!). Entire `8 AWG` trunk drops sideways into open `-Y` channel & `45°` deck U-notches (0 trapped connectors!). SW trim (`13.62 kg` dry): `2× BR-101039` belly ballast bars (`-140, -76`) (`+0.211 kg` positive, `BG_z = +12.5 mm`, `+7.4°`); FW removes 1 bar (`+0.034 kg` positive).
- **Power Rails & Thermal Budget:**
  - `12S` traction (`44.4 V`, `95 A` SW cap / `100 A` MIDI fuse) off-board `-Y` only. `Carrier PDU v3.1` (`J3 Pin 1 = NC`!): `U1 THL 40-4812WI` → `12.0 V` (`J4` FC, `J5` Fathom-X, `J2` Lumen) & `U2 RPM5.0-6.0` → `5.05 V / 6 A` (`J6` Pi 5). `J9` shorts `U1 Pin 6 CTRL` to `GND` for 3-sec magnetic avionics cold-reboot (`0` seal break).
- **Bus, Pinout & Penetrator Map (`BR-102993-007` 15-Port Exact Coords):**
  - **I2C Bus 1 (Zero collisions):** `0x40` INA238 (`PDU J8`), `0x76` Bar30 MS5837 (`+9.72, -12.58`), `0x0E` IST8310 Compass (`+160, +26`).
  - **Wet Ports:** `4× WLP-M14-9.5MM-HC` Motors (`±26.97,+24.27` UR/UL; `±30.28,-19.99` LL/LR — Option A `Ø9.0 mm` 3×12 AWG PUR/FEP subsea whips + potted 3-to-1 water-block splice boots inside `113 mm` aft bay) · `M10` Lumen `(+9.72,+37.03)` · `M10` Slim Tether `(0.00,+20.18)` · `M10` Bar30 `(+9.72,-12.58)` · `M10` Vent `(-9.72,-12.58)` · `7×` Stock Blanks (`4× M14 + 3× M10`).

## 3. Subsystem Ownership & Open Handoffs
| Subsystem | Scope / Files | Latest Status | Open Handoff / Decision Needed |
|---|---|---|---|
| Mechanical | `cad/`, `manufacturing/` | `313` bodies, `0` errors, `0` B-Rep interf., `0` thin-wall FAILs (`16/16`), `30/30` declared joints verified, `6/6` watertight foam bays (`3.53 L`) | **V9.9 Order-Ready:** `3/3` SendCutSend `0.125"` `5052` Al parts `ORDER-READY = True` (`0` taps on ESC brackets), `16/16` watertight Bambu H2D STLs (`4.76 kg` ASA), `2× CW + 2× CCW` V2 `316L` prop STEPs (`182.1 g/prop`), `docs/SQUID_V9_9_BUILD_MANUAL.md` (10 plates). Human review & `env-lock.exe system.yaml` pending before Gate-2 order. |
| Electrical | `electronics/carrier_pdu/` | Rev 3.1 `0` ERC / `0` DRC (`+35.4 dB` EMI) | Ready for Gate-2 JLCPCB + Mouser bench order |
| Software | `firmware/ardusub/`, `sim/` | Compiled ArduSub 4.7.3 SITL `PASS` | Restore hardware safety `.parm` overrides before wet dive |
