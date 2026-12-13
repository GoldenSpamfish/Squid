# Project Squid V9.6 — Visual IKEA Assembly Manual

**`19` Full-Width CAD Plates · `0` Endcap Machining · `121` Fasteners + `4` M6 Coupling Nuts + `25` Inserts + `2` Standoffs · `14.42 kg` · `75/75` Grounded (`0 FAIL`)**

> [!CAUTION]
> **3 GOLDEN RULES (READ ONCE — NEVER BREAK)**
> 1. **NO LOCTITE ON ASA PLASTIC!** Loctite 243 dissolves ASA. Use **Loctite 243 ONLY on Metal-to-Metal** (orange icons on Plate 00); **ZERO Loctite on ASA** (cyan icons).
> 2. **PDU `J3` PIN 1 = NC (OPEN)!** Verify `∞ Ω` between `J3 Pin 1` and `J1(+)` before plugging Lucid H7 FC (`50 V` kills FC).
> 3. **ORDER FLIPSKY `"FRONT OUTPUT SHAFT"` `5085`:** Flipsky's **"Front output shaft"** SKU puts the `Ø8 → M6×8` shaft and `3× 14 AWG` wires on the **same face** (`X = -198.5 mm`, `4× M4` @ `0/90/180/270°` clearing the `225°` wire notch)!

---

## Box 0 — Parts Inventory & Visual Hardware Key

![Box 0 — 17 Unique ASA Prints & 16-Item Visual Fastener Silhouette Key](img/v95_manual/plate_00_parts_inventory.png)

- [ ] **Print:** `28` ASA parts (`5.1 kg` total — `15%` gyroid for internal sled, **`100%` SOLID** for all external hull/pod parts).
- [ ] **Order:** SendCutSend `2×` laser-cut `5052` Al parts (`EndCap_Anchor_Ring` + `Rear_ESC_Bracket`) & Carrier PDU v3.1 (`4-Layer ENIG`).
- [ ] **Full BOM & Wire Cuts:** [`Squid_V8_6_Master_BOM.csv`](../Squid_V8_6_Master_BOM.csv) (`\$2,946.54` ROV) · [`cad/wire_lengths_v82.json`](../cad/wire_lengths_v82.json).

---

## Steps 1–2 — Zero-Machining Aft Endcap Stack

![Steps 1–2 — Zero-Machining Stock BR-102993-007 & SendCutSend Stack](img/v95_manual/plate_01_endcap_machining.png)

- [ ] Unbox stock Blue Robotics **`BR-102993-007` (15-port)** & **`BR-100665` (4" flange)** — **zero drilling, zero tapping!**
- [ ] Test-fit SendCutSend `EndCap_Anchor_Ring` (`Ø108 mm` ring) and `Rear_ESC_Bracket` (`Ø94 mm` factory M3 holes).

---

## Step 3 — Press `25×` Brass Heat-Set Inserts (`235–245 °C`)

![Step 3 — 25x Brass Heat-Set Inserts on Sled & Belly Clamshells](img/v95_manual/plate_02_heatset_inserts.png)

- [ ] **Sled (`22×`):** Use **`4.0 mm` SHORT** inserts for all 16 deck holes (`12× M2.5`, `4× M3`) so `>= 2.0 mm` ASA floor protects the LiPo bay!
- [ ] **Gate & Belly:** Press `2× M3×6.8` (6-o'clock gate stops), `4× M2×4.8` (camera face), and `3× M4×6.0` (belly pockets `-315, -140, -76`) `0.2 mm` below flush.

---

## Step 4 — Carrier PDU v3.1 Bench Smoke Test (Mandatory Gate!)

![Step 4 — Carrier PDU v3.1 Connector Map & 4-Point Multimeter Check](img/v95_manual/plate_03_pdu_smoke_test.png)

- [ ] Pass **ALL 4 checks on Panel 4B** (`44.4 V @ 200 mA` current limit) **before** plugging Pi 5 or Lucid H7 FC!

---

## Steps 5–6 — Splice Drawer (`X = 0`) & Bolt 5 Avionics Boards

![Steps 5–6 — Exploded X=0 Sled Splice & Top-Down 5-Board Orientation](img/v95_manual/plate_04_sled_splice_boards.png)

- [ ] Butt `Sled_Aft` + `Sled_Fore` flat → **`4× M3×18` SHCS** (`0.5 N·m`, **NO Loctite**) → stick `2 mm` EPDM preload strips inside LiPo roof.
- [ ] Bolt boards aft→fore (`12× M2.5×6`, `4× M3×8` w/ grommets, `4× M2×8` camera, `2× M3×8` reed @ 2:30) — confirm **FC USB-C/SD faces `+X` forward!**

---

## Step 7A — Open-Sided `-Y` `8 AWG` Drop-In Trunk & `XT90` Vise

![Step 7A — Bench-Solder 8 AWG Trunk, Open -Y Drop-In & Orange XT90 Keeper Clamp](img/v95_manual/plate_05_open_dropin_8awg.png)

- [ ] **Solder on desk first:** Front `XT90-S` + `100 A` MIDI fuse lugs + aft `XT90` + `20 AWG` PDU `J1` tap — **zero wires threaded through closed holes!**
- [ ] Drop entire trunk sideways into `-Y` channel & `45°` deck U-notches → bolt orange **`XT90_Keeper_Clamp`** (`2× M2.5×8`, **NO Loctite**).

---

## Step 7B — Starboard `+Y` Quiet Signal Loom & 2:30 Dome Reed Switch

![Step 7B — Starboard +Y Signal Raceway, 5V Rail & Front-Mouth Access](img/v95_manual/plate_06_starboard_signal_reed.png)

- [ ] Tuck **`18 AWG` `5 V` (`J6→Pi`)**, `12 V` (`J4→FC`), DShot (`J3→FC`), and **`Littelfuse 59140`** green reed pair (`270.4 mm` = zero splice!) strictly down `+Y`.
- [ ] Route Pi 5 MAVLink into FC rear `TELEM1` and camera USB around `-Y` into gate's open-top slot → **12:00 FC USB-C/SD stays 100% open!**

---

## Step 8 — Zero-Machining Aft Cold-Pod & Heatsink-Down ESC

![Step 8 — Exploded Zero-Machining Aft Stack & Heatsink-Down ESC](img/v95_manual/plate_07_aft_coldpod_esc.png)

- [ ] Bolt `EndCap_Anchor_Ring` (`6× M3×14`, `0.8 N·m`, **Loctite 243**) → clamp `Rear_ESC_Bracket` with `2× Ø5×15` standoffs + studs (**Loctite 243**).
- [ ] Mount AM32 ESC **heatsink-DOWN** on `1.0 mm` thermal pad (`4× M3×10` BH, `0.6 N·m`, **Loctite 243**); lay `63 V 1000 µF` cap **horizontally**!

---

## Step 9 — `15×` Penetrators, `12×` Motor Phases & Compact Aft Arches

![Step 9 — 15x Penetrators, 12x 14AWG Motor Risers & Populated Sled](img/v95_manual/plate_08_penetrators_wiring.png)

- [ ] Grease O-rings (`Molykote 111`) → install `4× M14` motor trefoils, `4× M10` active (Lumen, Fathom Slim, Bar30, Vent), and **`7×` WetLink blanks**.
- [ ] Solder `12× 14 AWG` phases to `M1–M4`, crimp `J2` Micro-Fit 12P (**depin ESC VBAT!**), drop `J7` leak sponge to aft bilge (`Z = -48 mm`), keep aft loops `X <= -22 mm`.

---

## Step 10 — Load `12S` Pack, Dock Tube & Pass `-10 inHg` Vacuum Gate!

![Step 10 — Front-Load 12S LiPo, DIN 464 Knobs & Mandatory -10 inHg Vacuum Gate](img/v95_manual/plate_09_vacuum_gate.png)

- [ ] Slide `12S 6000 mAh` pack in (**leads `+X`**) → swing orange gate shut → hand-tighten **`2× DIN 464`** knobs → one-hand click `XT90-S`.
- [ ] Dock sled onto twin rear standoffs → slide `4"` Al tube + front dome shut → **PASS `-10 inHg` for `20 min` (`< 0.5 inHg` loss) before any hull bolts!**

---

## Steps 11–12 — Assemble `4×` `Ø100 mm` MARIN Kort 19A Propulsion Pods

![Steps 11–12 — Exploded Flipsky 5085 Front-Output-Shaft Thruster Pod](img/v95_manual/plate_10_thruster_pod_exploded.png)

- [ ] Repeat `4×`: clock `225°` wire notch down conduit vane → bolt motor base **`4× M4×14` BH** (`1.8 N·m`, **Loctite 243**) → slip `Spinner_NoseBackplate` over `Ø21×5` nose boss (`4× M4×12` BH, `1.5 N·m`, **Loctite 243**) → lock `Motor_NoseCone` (`M5×20`, **NO Loctite**).
- [ ] Prop & Aft Spinner stack: slide `Ø8` spacer sleeve → insert **`Ø2 × 13.5 mm` cross-drive pin** → slide **`Ø96 mm` CW/CCW Kaplan prop** → tighten **`M6 × 20 mm` SS316 hex coupling nut** (`3.5 N·m`, **Loctite 243**) → slip `Motor_AftSpinner` over `10 mm` hex flats & bolt **`M6 × 16` SHCS** (`3.0 N·m`, **Loctite 243**).
- [ ] Spin each prop `360°` by hand: **zero rub, zero wobble, uniform `2.0 mm` tip gap** *(stock `Ø94.4 mm` Flipsky prop also fits at `2.8 mm` gap for bench testing!)*.

---

## Step 13 — Prop Handedness & Upper-Foam vs. Lower-Open Clock

![Step 13 — Aft Propulsion Reference & CW/CCW Channel Map](img/v95_manual/plate_11_thruster_clock.png)

- [ ] Tape-label all 4 pods now: **`T1_UR / T3_LL = CW (+1)`**, **`T2_UL / T4_LR = CCW (-1)`** — **ONLY upper `T1_UR` & `T2_UL` get foam!**

---

## Steps 14–15 — Pour `6×` Upper Foam Bays (`4.494 L`) & Epoxy-Seal

![Steps 14–15 — 6x Upper Watertight Pour-Foam Bays & Epoxy Seal](img/v95_manual/plate_06_pour_foam_bays.png)

- [ ] Tape equator rails, pour `8 lb/ft³` (`128 kg/m³`) 2-part urethane foam cleanly to the brim across all 6 upper bays (`Fore_Nose 1.05 L` + `Fore_Aft 1.31 L` + `Tail_Mid 1.75 L` + `2× QuadShroud 24 mL` + `Tail_Aft 0.33 L` = `4.494 L`), wait `2 h`, saw flush, brush `2×` coats West System `105/205` epoxy.

---

## Step 16 — `DO NOT POUR` Lower Clamshells (Free-Flood Check)

![Step 16 — Lower Clamshells Stay 100% Hollow Free-Flood](img/v95_manual/plate_13_lower_free_flood.png)

- [ ] Confirm **`ForeBlend_Nose_Lower`, `ForeBlend_Aft_Lower`, `Tailboom_Mid_Lower`, `T3_LL`, and `T4_LR`** are **100% foam-free** and all `Ø5.0 mm` vents pass light cleanly!

---

## Step 17 — Inverted Bench `Lumen R2` Chin Light Install

![Step 17 — Inverted Bench Lumen R2 Install in ForeBlend_Nose_Lower](img/v95_manual/plate_07_lumen_bench_install.png)

- [ ] Flip `ForeBlend_Nose_Lower` upside-down on bench → drop `Lumen R2` + `Ø15.2 mm` WetLink cable straight through U-slot → bolt **`2× M3×12` SHCS** (`0.8 N·m`, **Loctite 243**) down `89 mm` straight hex tunnel.

---

## Steps 18–19 — Bolt `QuadShroud` Ring & Mate `ForeBlend_Aft`

![Steps 18–19 — Bolt QuadShroud Ring to Anchor Ring & Mate ForeBlend_Aft](img/v95_manual/plate_15_hull_stage18_19.png)

- [ ] **Step 18:** Seat `4× QuadShroud` ring (`T1_UR/T2_UL` on top!) → **`4× M4×8` SHCS** (`1.8 N·m`, **Loctite 243**) down open aft troughs into `EndCap_Anchor_Ring`.
- [ ] **Step 19:** Route cyan Lumen cable around `+Y` aft bypass (`X = -259.5`) → lower chase → **`8× M4×16`** radial (`X = -189`) + **`4× M4×18`** bottom-entry equator (`1.2 N·m`, **NO Loctite**).

---

## Step 20 — `ForeBlend_Nose` Tube Clamp & `25°` Bayonet Nose Bezel

![Step 20 — ForeBlend_Nose EPDM Tube Clamp & 4-Lug 25° Bayonet Nose Bezel](img/v95_manual/plate_16_hull_stage20_bayonet.png)

- [ ] Wrap **`2× 1.5 mm` EPDM grip rings** at `X = +10 / +112 mm` on `4"` Al tube → key `ForeBlend_Nose` onto `4× Ø7.5` pins → **`4× M4×18`** bottom-entry (`1.2 N·m`, **NO Loctite**).
- [ ] Set **`2× M5×10` SS316 spring plungers** flush in bezel (`+90°, +195°`) → slide bezel aft at **`25°` CCW** → **twist `25°` CW** until both plungers *CLICK*!

---

## Step 21 — `Tailboom_Mid`, `Tailboom_Aft` & Mandatory Tether Strain Relief

![Step 21 — Tailboom_Mid, Tailboom_Aft & X=-687.5 Strain-Relief Groove](img/v95_manual/plate_17_hull_stage21_tail.png)

- [ ] Feed yellow `Ø4.0 mm` Fathom Slim tether down centerline sleeve → **`8× M4×22`** aft (`-252`) + **`2× M4×18`** equator (`-435`) + **`4× M4×14`** radial tenon (`-476`), all `1.2 N·m`, **NO Loctite**.
- [ ] **MANDATORY:** Anchor `4 mm` Kellums mesh grip / Dyneema whip in the **`X = -687.5 mm` (`Ø21 mm`) groove** so `0 N` pull reaches the M10 penetrator!

---

## Steps 22–24 — Belly Ballast, Firmware Safety & Field Ops Quick-Card

![Steps 22–24 — Flush Belly Ballast, 4-Clock Quick Access & Pre-Dive SOP](img/v95_manual/plate_18_field_ops_card.png)

- [ ] **Step 22 (Ballast):** Bolt SW (`2×` SS + `1×` spacer) or FW (`1×` SS + `2×` spacers) flush with **`3× M4×14` BH** (`1.2 N·m`, **NO Loctite**).
- [ ] **Step 23 (Firmware):** Flash `BlueOS` (Pi 5) + `ArduSub 4.7.3` + [`squid_control.lua`](../firmware/ardusub/squid_control.lua) + [`squid_sitl.parm`](../firmware/ardusub/squid_sitl.parm); configure AM32 `3D / 14 poles / DShot300 / 25 A` and verify CW/CCW **props OFF**; then set these mandatory wet-flight overrides:
  ```text
  ARMING_CHECK 1  | BARO_PROBE_EXT 4 | BATT_MONITOR 21 | LEAK1_PIN <pin> | BARO_SPEC_GRAV 1.025 (1.000 FW)
  FS_LEAK_ENABLE 2 | FS_GCS_ENABLE 2  | FS_PILOT_INPUT 2 | EK3_SRC1_POSXY 0 | EK3_SRC1_VELXY 0
  ```
- [ ] **Step 24 (First Dive):** `5-min -10 inHg` check → pitch `30°` nose-up `15 s` in pool to purge lower shells → **remove reset magnet before compass cal / dive!**

---

*Verified 1:1 against [`cad/asm_squid_rov.sc`](../cad/asm_squid_rov.sc) (`283` bodies, `0` interferences) & [`readiness_dossier.html`](../reports/env_dossier/readiness_dossier.html) (`100.0% CDR · 0 FAIL`).*
