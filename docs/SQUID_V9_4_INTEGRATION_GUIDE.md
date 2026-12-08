# Project Squid V9.4 — Complete Integration & Assembly Guide (100% Flood-Proof Edition)

**Revision:** `V9.4` (Verified `CONDITIONAL_GO` | **`0.000 L` Infill Air Relied On** | `0` B-Rep Interferences across `290` bodies | `87/87` Coaxial Mates | `68/68` 6-DOF Retained | `9/9` Watertight Pour Bays = `3.966 L` | `0` Thin-Wall FAILs)  
**Coordinate Convention (CAD & Guide):** `+X` = Forward (Nose Dome) · `+Y` = Starboard (Right) · `+Z` = Up (Dorsal Light) · Origin `(0, 0, 0)` = Center of `4" × 400 mm` Aluminum WTE Tube.

> [!CAUTION]
> **Three Non-Negotiable Hardware Safety Rules (Read Before Turning a Wrench):**
> 1. **NEVER apply liquid threadlocker (Loctite 243) to ASA plastic** — anaerobic acrylics chemically craze and shatter ASA. Use Loctite 243 **strictly on metal-to-metal threads** (endcap aluminum, SendCutSend 5052 bracket, F5085 motor bases, and Lumen R2 body).
> 2. **Verify `J3 Pin 1 = NC` (No 50.4 V VBAT to Lucid H7 FC):** The TBS Lucid H7 is rated to 8S max; Squid runs native 12S (`50.4 V` full charge). Carrier PDU v3 leaves `J3 Pin 1` physically unconnected and powers the FC strictly at regulated `12.0 V` via `J4`. Confirm with a multimeter before plugging in the FC.
> 3. **Order REAR-OUTPUT-SHAFT F5085 Motors:** The shaft MUST exit the **same stationary base end as the 3 motor phase wires** (`X = -198.5 mm`) so the spinning rotor sits unobstructed in freestream ahead of the `68 mm` MARIN Kort 19A shroud.

---

## System Build Roadmap & Staged Order Gates

Follow the staged build sequence below to validate every high-risk subsystem (Carrier PDU v3, Lucid H7, Pi 5 BlueOS, Bar30, and enclosure vacuum seal) **before** committing to full hull printing, pour-foam potting, or wet testing.

```mermaid
flowchart TD
    P0["Phase 0: Prep & Fab<br/>34x 100%-Solid ASA Prints + EndCap Drilling + 29x Inserts"] --> P1["Phase 1: Gate-2 Bench HITL<br/>Carrier PDU v3 Bring-Up + Avionics Stack"]
    P1 --> P2["Phase 2: Internal Drawer<br/>Sled_Aft/Fore + 100A Bus + 37-Wire Harness"]
    P2 --> P3["Phase 3: Aft Endcap & Cold-Pod<br/>8x Penetrators + 5052 Bracket + AM32 ESC"]
    P3 --> P4["Phase 4: Dry WTE Vacuum Gate<br/>-10 inHg / 20 min Hold BEFORE Hull Build"]
    P4 --> P5["Phase 5: 4x Propulsion Modules<br/>F5085 + Haack Spinners + Ø120mm Kaplan Props"]
    P5 --> P6["Phase 6: Buoyancy Foam Potting<br/>3.966 L 12 lb/ft3 Fill (100% All 9 Bays) + Epoxy Seal"]
    P6 --> P7["Phase 7: Exterior Hull Integration<br/>QuadShrouds -> Fairings -> F-16 Canopy -> Keel"]
    P7 --> P8["Phase 8: Firmware, Trim & Dive<br/>ArduSub 4.7.3 Lua + AM32 3D + Pool Trim"]
```

![Project Squid V9.4 — Final Assembled Vehicle (Front 3/4 View)](img/v94_guide/guide_hero_front.png)

![Project Squid V9.4 — Centerline Y=0 Cutaway Packaging & Pour-Bay Reference](img/v94_guide/guide_cutaway_y0.png)

### Required Shop Tools & Consumables
- **Hex Drivers:** Metric precision ball-end + straight hex drivers (`1.5 mm`, `2.0 mm`, `2.5 mm`, `3.0 mm`, `4.0 mm`).
- **Soldering & Insert Press:** Temperature-controlled soldering iron (`235–245 °C` for ASA brass inserts; `380–420 °C` chisel tip for `8 AWG` / `10 AWG` XT90-S & ESC pads) + vertical heat-set insert tips (`M2`, `M2.5`, `M3`, `M4`).
- **Electrical Test:** Digital multimeter (continuity + DC voltage), current-limited `0–60 V` bench PSU (`200 mA` limit for initial PDU smoke test), crimpers for JST-SH/GH/XH & Molex Micro-Fit 3.0.
- **Mechanical & Subsea:** Drill press + `M3×0.5` & `M4×0.7` bottoming taps + `Ø5.0 mm` H7 reamer (or local machine shop), Blue Robotics Vacuum Leak-Test Pump (`WTE-VACUUM-PUMP-KIT`), Molykote 111 O-ring grease, MG Chemicals 422C silicone conformal coat, West System `105/205` penetrating marine epoxy, **U.S. Composites `12 lb/ft³` closed-cell 2-part marine urethane pour foam (`4-lb` kit, `~9.45 L` yield)**, `2.0 mm` closed-cell adhesive EPDM strip, `1.0 mm` (`>= 6 W/m·K`) silicone thermal pad, and `100%` isopropyl alcohol.

---

## Phase 0 — Pre-Build Fabrication, Printing & Endcap Prep

### 0.1 Bambu Lab Enclosed ASA 100% Flood-Proof Print Schedule (`23` Unique / `34` Total Parts)

All `34` printed parts fit on a `256 × 256 mm` Bambu Lab enclosed bed (`X1C / P1S / H2D`) with **`0.00%` unsupported overhang `> 48°`** when placed on the specified flat datum face. Total dry printed mass = **`7.00 kg`** (`7.075 L` total ASA; order `9 × 1 kg` matte black/slate spools + `1 × 1 kg` safety orange spool).

> [!IMPORTANT]
> **Zero-Infill-Air Subsea Rule (V9.4 Upgrade):** Every single exterior wetted ASA part prints **`100%` SOLID (`1.05 g/cm³`, `0.000 L` trapped air)** so seawater at `40 m` (`5 bar` / `58 psi` gauge) can **never** weep into hollow infill or alter buoyancy over time. Lower fairings (`ForeBlend_Lower_R/L`, `Tailboom_Mid_Lower_R/L`) use hollowed `4.0 mm` solid shells that **free-flood intentionally** through their built-in `Ø5.0 mm` belly/side vents to save `~1.7 kg` dry carry weight. Only the internal dry sled (`0 atm` inside the aluminum WTE) prints with `15%` gyroid infill.

| Print Profile | Slicer Settings (`0.4 mm` Nozzle, `0.20 mm` Layer, Enclosed ASA `260°C / 100°C Bed`) | Effective Density |
| :--- | :--- | :---: |
| **Exterior Solid (`SOLID`)** | `6` outer walls, **`100%` Rectilinear / Solid** infill (`0.000 L` trapped air!) | `1.05 g/cm³` |
| **Dry Sled (`SLED`)** | `4` walls, **`15%` Gyroid** infill (`0 atm` inside sealed aluminum WTE) | `0.42 g/cm³` |

| # | Part Body Name (`.sc` Source) | Qty | BBox (`mm`) | Print-Bed Datum Face (`0%` Support) | Profile | Target Mass (ea) |
| :-: | :--- | :-: | :--- | :--- | :-: | --: |
| 1 | `Sled_Aft` (`01_internal_sled.sc`) | `1` | `180 × 93 × 62` | Flat mid-splice face `X = 0` | `SLED` | `123.7 g` |
| 2 | `Sled_Fore` (`01_internal_sled.sc`) | `1` | `195 × 93 × 62` | Flat mid-splice face `X = 0` | `SLED` | `156.7 g` |
| 3 | `Battery_Rear_Stop` (`01_internal_sled.sc`) | `1` | `5.4 × 54 × 55` | Flat aft face `X = -136.5` *(Safety Orange ASA)* | `SLED` | `4.9 g` |
| 4 | `QuadShroud_Quadrant` (`02_quad_shroud_module.sc`) | `4` | `86 × 161 × 161` | Flat aft face `X = -266` *(All 4 identical solid!)* | **`SOLID`** | `370.7 g` |
| 5 | `Spinner_NoseBackplate` (`02_quad_shroud_module.sc`) | `4` | `14 × 50 × 50` | Flat aft mount face `X = -113.5` | **`SOLID`** | `12.1 g` |
| 6 | `Motor_NoseCone` (`02_quad_shroud_module.sc`) | `4` | `63 × 50 × 50` | Flat aft mount face `X = -108.0` | **`SOLID`** | `72.2 g` |
| 7 | `Motor_AftSpinner` (`02_quad_shroud_module.sc`) | `4` | `69 × 40 × 40` | Flat front face `X = -245.5` | **`SOLID`** | `35.5 g` |
| 8 | `ForeBlend_Upper_R` / `_L` (`02c_fairings_upper.sc`) | `1 + 1` | `233 × 104 × 104` | Flat aft bulkhead `X = -198` *(4mm shell + pour bay)* | **`SOLID`** | `401.9 g` |
| 9 | `ForeBlend_Lower_R` / `_L` (`02b_fairings_lower.sc`) | `1 + 1` | `233 × 104 × 104` | Flat aft bulkhead `X = -198` *(4mm free-flood shell)* | **`SOLID`** | `407.8 g` |
| 10 | `Tailboom_Mid_Upper_R` / `_L` (`02c_fairings_upper.sc`) | `1 + 1` | `221 × 104 × 154` | Flat front bulkhead `X = -266` *(w/ Aft Sail pour bay)* | **`SOLID`** | `423.0 g` |
| 11 | `Tailboom_Mid_Lower_R` / `_L` (`02b_fairings_lower.sc`) | `1 + 1` | `221 × 104 × 104` | Flat front bulkhead `X = -266` *(4mm free-flood shell)* | **`SOLID`** | `367.4 g` |
| 12 | `Dorsal_Spine_Aft` (`03_dorsal_light_cowl.sc`) | `1` | `155 × 123 × 98` | Flat splice face `X = -25` *(F-16 aft canopy bay)* | **`SOLID`** | `239.1 g` |
| 13 | `Dorsal_Light_Cowl` (`03_dorsal_light_cowl.sc`) | `1` | `173 × 123 × 136` | Flat splice face `X = -25` *(F-16 fore canopy bay)* | **`SOLID`** | `507.9 g` |
| 14 | `Cowl_TubeClamp_Lower` (`03_dorsal_light_cowl.sc`) | `1` | `32 × 124 × 110` | Flat aft face `X = +112` *(flush half-circle clamp)* | **`SOLID`** | `46.0 g` |
| 15 | `Nose_Bezel_Fairing` (`03_dorsal_light_cowl.sc`) | `1` | `54 × 124 × 124` | Flat aft face `X = +176` | **`SOLID`** | `87.2 g` |
| 16 | `Tailboom_Aft` (`04_tailboom_modules.sc`) | `1` | `230 × 108 × 108` | Flat front mouth `X = -465` *(w/ Ø18 tether sleeve)* | **`SOLID`** | `309.0 g` |
| 17 | `Ventral_Keel_Aft` (`07_keel_ballast.sc`) | `1` | `231 × 52 × 62` | Flat lap face `X = -194.5` | **`SOLID`** | `153.7 g` |
| 18 | `Ventral_Keel_Fore` (`07_keel_ballast.sc`) | `1` | `233 × 52 × 66` | Flat lap face `X = -205.3` | **`SOLID`** | `210.2 g` |
| 19 | `Ballast_Flush_Spacer` *(3× simple `57×35×14.5 mm` blocks)* | `3` | `57 × 35 × 14.5` | Flat top face *(Safety Orange ASA; `2` SW / `3` FW)* | **`SOLID`** | `30.3 g` |

> [!TIP]
> **Weigh Every Batch Off the Printer:** Compare actual gram weights against the **Target Mass** column. Keep all 4 `Motor_NoseCone` + `Spinner_NoseBackplate` + `Motor_AftSpinner` pairs matched within `±0.5 g` on a gram scale so spinning thrusters remain vibration-free up to `5,000 RPM`.

---

### 0.2 Custom Metal Fabrication & Aft Aluminum Endcap Machining Blueprint

1. **SendCutSend `Rear_ESC_Bracket` (`FAB-01`):** Order `0.125"` (`3.175 mm`) **5052-H32 Aluminum**, laser-cut, `90°` CNC-bent, and **`4× M3×0.5` factory tapped** (`30.5 × 30.5 mm` ESC mount pattern) from `Rear_ESC_Bracket_5052_0125in.step`. Deburr edges and confirm flatness on the ESC heatsink face.
2. **Aft `4"` Aluminum Endcap Secondary Blind-Hole Machining (`FAB-02`):** Starting from the Blue Robotics `WTE4-ENDCAP-AL` (`4× M14 + 4× M10` custom/blank-drilled 8-port configuration), machine the **`8` blind secondary features** below (verify drill depth stop carefully — **never break through the `18 mm` endcap pressure wall!**):

| Face | Feature | Qty | Exact `(Y, Z)` Coords (`mm`) | Radius `r` | Drill / Tap Spec | Max Depth | Purpose |
| :--- | :--- | :-: | :--- | :-: | :--- | :-: | :--- |
| **Inner Piston** (`X = -180.9`) | `Rear_ESC_Bracket` mounts | `2` | `(+27.0, +35.8)`, `(-27.0, +35.8)` | `44.84 mm` | Drill `Ø2.5 mm`, bottom-tap **`M3×0.5`** | `8.5 mm` blind | Bolts 5052 Al ESC thermal bracket into endcap |
| **Inner Piston** (`X = -180.9`) | Drawer guide dowels | `2` | `(+21.5, -39.2)`, `(-21.5, -39.2)` | `44.71 mm` | Ream **`Ø5.00 mm` H7** press-fit | `7.5 mm` blind | Captures `2× Ø5×18 mm` SS316 slide-out alignment pins |
| **Outer Aft** (`X = -218.0`) | Hull anchor bolts (C4) | `4` | `(+48.5, +16.0)`, `(-16.0, +48.5)`, `(-48.5, -16.0)`, `(+16.0, -48.5)` | `51.07 mm` | Drill `Ø3.3 mm`, bottom-tap **`M4×0.7`** | `7.0 mm` blind | Anchors all `4× QuadShroud_Quadrant` axially to WTE |

#### 8-Port Penetrator Clock Map (Viewed Looking Forward at Aft Face `X = -218 mm`)
- **4× M14 High-Current Motor Ports** (`r = 33.94 mm`, `45°` diagonals):
  - `UR (+24, +24)` = **T1_UR** · `UL (-24, +24)` = **T2_UL** · `LL (-24, -24)` = **T3_LL** · `LR (+24, -24)` = **T4_LR**
- **4× M10 Centerline Spine Ports** (`Y = 0.0 mm`, top to bottom):
  - `(0, +38)` = **Lumen R2 Light** (`Ø5.6 mm` seal)
  - `(0, +16)` = **Fathom ROV Tether** (`Ø7.4 mm` seal)
  - `(0, -16)` = **Bar30 300m Depth Sensor** (`I2C 0x76`)
  - `(0, -36)` = **M10 Vacuum Test / Relief Vent Plug**

---

### 0.3 Brass Heat-Set Insert Installation (`29` Total Inserts)

Squid V9.4 eliminates `70%` of typical ROV inserts by using self-tapping direct-thread `Ø3.8 mm` ASA pilots on permanent hull seams. Install **only these `29` high-cycle brass inserts** (CNC Kitchen / Ruthex standard) using a `235–245 °C` soldering iron pressing slowly and squarely flush (`-0.2 mm` below surface), then let cool untouched for `30 s`:

| Part | Insert Thread | Qty | Insert Length | Purpose |
| :--- | :---: | :-: | :-: | :--- |
| `Sled_Aft` (Top Deck) | **M2.5** | `4` | `4.0 mm` short | Carrier PDU v3 (`4×` corners) — **MUST use `4.0 mm` short inserts** (`>= 2.0 mm` floor above battery chute!) |
| `Sled_Aft` (Rear Gate) | **M3** | `2` | `6.8 mm` | Removable `Battery_Rear_Stop` U-gate (unscrewed every pack swap) |
| `Sled_Fore` (Top Deck) | **M3** | `4` | `4.0 mm` short | TBS Lucid H7 FC (`30.5 × 30.5 mm`) — **MUST use `4.0 mm` short inserts** |
| `Sled_Fore` (Top Deck) | **M2.5** | `4` | `4.0 mm` short | Rotated Blue Robotics Fathom-X PLC (`26 × 36 mm`) |
| `Sled_Fore` (Top Deck) | **M2.5** | `4` | `4.0 mm` short | Raspberry Pi 5 (`58 × 49 mm`) |
| `Sled_Fore` (Nose Vault) | **M2** | `4` | `4.8 mm` | Blue Robotics Low-Light USB Camera (`28 × 28 mm`) |
| `Dorsal_Light_Cowl` (`Y = ±54.0`) | **M4** | `4` | `7.5 mm` | Flush half-circle `Cowl_TubeClamp_Lower` horizontal bolts (`X = +122, +134; Z = +40.0`) |
| `Ventral_Keel_Aft` (`X = -239`) | **M4** | `1` | `6.0 mm` | Rear `BR-101039` stainless ballast weight (active SW slot!) |
| `Ventral_Keel_Fore` (`X = -160, -99`) | **M4** | `2` | `6.0 mm` | Mid & Fore flush ASA spacers (or optional extra ballast trim) |

---

## Phase 1 — Carrier PDU v3 Bring-Up & Gate-2 Bench HITL

Complete Phase 1 on the bench **before** fabricating or assembling the wet hull.

![Squid Carrier PDU v3 — 4-Layer EMI-Hardened PCB (90 × 38 mm, J3-P1=NC silkscreen)](img/v94_guide/guide_pdu_3d_iso.png)

### 1.1 Carrier PDU v3 Connector Pinout Table (`J1`–`J8`)

| RefDes | Connector Part | Function | Pin-by-Pin Net Assignment |
| :-: | :--- | :--- | :--- |
| **`J1`** | Amass `XT30PW-M` | `12S` Aux Input (from `100 A` MIDI tap) | **Pin 2** = `+VBAT_12S` (`+`) · **Pin 1** = `PGND_12S` (`-`) *(Check `+`/`-` silkscreen!)* |
| **`J2`** | Molex Micro-Fit 3.0 `12P` RA | Rear Split-Sled Umbilical | **6** `TETHER_P` · **5** `TETHER_N` · **4** `GND` (shield) · **3/2/1/7** `DSHOT_M1..M4` · **8** `ESC_TELEM` · **9/11** `GND` · **10** `+12V` (Lumen) · **12** `LUMEN_PWM` |
| **`J3`** | JST-SH `8P` (`1.0 mm`) | Lucid H7 ESC + Lumen PWM | **1 = NC (OPEN — NO VBAT!)** · **2** `GND` · **3/4/5/6** `DSHOT_M1..M4` · **7** `ESC_TELEM` · **8** `LUMEN_PWM` |
| **`J4`** | JST-GH `2P` (`1.25 mm`) | Lucid H7 Regulated `12 V` Power | **1** `+12V` · **2** `GND` |
| **`J5`** | JST-XH `4P` (`2.50 mm`) | Fathom-X Power + HomePlug Pair | **1** `+12V` · **2** `GND` · **3** `TETHER_P` · **4** `TETHER_N` |
| **`J6`** | `2×3` `2.54 mm` Header | Raspberry Pi 5 `5 V / 5 A` Rail | **Pins 1, 3, 5** = `+5V` (3× parallel) · **Pins 2, 4, 6** = `GND` (3× parallel) |
| **`J7`** | JST-XH `2P` (`2.50 mm`) | Bilge Leak Sponge Probe | **1** `LEAK_PROBE` · **2** `GND` |
| **`J8`** | JST-GH `5P` (`1.25 mm`) | Lucid H7 I2C Bus + Leak Interrupt | **1** `+3V3` · **2** `I2C_SCL` · **3** `I2C_SDA` · **4** `LEAK_FLAG` (Active-LOW) · **5** `GND` |

### 1.2 Mandatory Bench Smoke-Test Checklist (Pass All 6 Before Connecting Avionics)
1. **Conformal Coat (Optional Pre-Test Masking):** Tape off all connector pins (`J1–J8`), fuse clip `F1`, and status LEDs; apply thin MG Chemicals 422C silicone coat to both PCB faces and cure `24 h`.
2. **Pre-Power Resistance Check:** Verify `> 10 kΩ` between `J1(+)`/`J1(-)`, `J4(+12V)`/`GND`, and `J6(+5V)`/`GND`. Verify **`J3 Pin 1` is ∞ Ω (open circuit)** to `J1(+)` and `+12V`.
3. **Current-Limited `44.4 V` Power-Up:** Insert `5 A` mini-blade fuse in `F1`. Feed `44.4 V` (`200 mA` current limit) to `J1`. Confirm idle draw `< 35 mA` and all three power LEDs (`LED1` Red `12S`, `LED2` `12V`, `LED3` `5V`) illuminate.
4. **Rail Voltages:** Measure `J4 = 12.00 V ± 0.15 V`, `J6 = 5.05 V ± 0.10 V`, `J8 Pin 1 = 3.30 V ± 0.05 V`.
5. **Bilge Leak Comparator (`U4 LM393`):** Verify `J8 Pin 4 (LEAK_FLAG)` reads **`3.3 V` (dry)**. Touch a damp finger across `J7` Pins `1–2` → confirm `LEAK_FLAG` snaps cleanly to **`< 0.2 V` (wet)**!
6. **I2C Bus & HITL Check:** Connect Lucid H7 via `J4` + `J8` (+ temporary Bar30 & IST8310 breakout on I2C Bus 1). Verify all three I2C devices respond with zero address conflict: **`0x45` (INA238)**, **`0x76` (Bar30 MS5837)**, **`0x0E` (IST8310 Compass)**. Connect Pi 5 + Fathom-X and run BlueOS + `env-pilot.exe` bench HITL before ordering Phase 5–7 hull hardware.

---

## Phase 2 — Internal Avionics Drawer (`Sled_Aft` + `Sled_Fore`) & 100A Harness

![Bare Warren-Truss Internal Sled (`Sled_Aft` + `Sled_Fore` + `Battery_Rear_Stop` + `Rear_ESC_Bracket`)](img/v94_guide/guide_05_sled_truss_side.png)

![Populated Internal Avionics Bay & Color-Coded 37-Wire Harness Inside 4" WTE](img/v94_guide/guide_02_internal_avionics_clean.png)

### 2.1 Mechanical Sled Splice & Battery Chute Preload
1. **Splice `Sled_Fore` to `Sled_Aft` (`X = 0`):** Align the flat `X = 0` mating faces and drive **`4× M3×18` SHCS** from the `+X` counterbores in `Sled_Fore` directly into the `Ø2.8 mm` self-tapping pilots in `Sled_Aft` (`Y = ±40.2, Z = +7.5` and `Y = ±14.0, Z = -39.2`). Hand-snug (`0.5 N·m`, NO Loctite on ASA!).
2. **Apply EPDM Preload Strips:** Stick two longitudinal strips of `2.0 mm` closed-cell adhesive EPDM foam along the underside of the `Z = +12.0 mm` battery chute ceiling and one `2.0 mm` bumper pad on the front face of `Sled_Fore` so the `1.635 kg` ManiaX 12S LiPo and drawer compress rattle-free when the front flange closes.
3. **Mount All 5 Internal Boards** (using the `20` pre-installed short brass inserts — verify screw tip never pierces `Z = +12` chute roof!):
   - **Carrier PDU v3 (`X = -91..-1`):** `4× M2.5×8` SHCS (`J1/J2` facing `-X` aft!).
   - **TBS Lucid H7 FC (`X = +4..+40`):** `4× M3×8` SHCS + silicone grommets (USB-C on `+Y`, microSD on `-Y`, `J3` 8-pin facing `-X` toward PDU, `AHRS_ORIENTATION = 0` nose `+X`!).
   - **Blue Robotics Fathom-X (`X = +44..+76`, rotated `90°`):** `4× M2.5×8` SHCS with RJ45 port facing **`+X`** straight toward the Pi 5 RJ45 port (`17 mm` direct Cat5e hop!).
   - **Raspberry Pi 5 (`X = +95..+180`):** Install low-profile `24×24×7 mm` SoC heatsink + flashed `64 GB` BlueOS microSD; mount with `4× M2.5×8` SHCS with **RJ45 & 4× USB-A ports facing `-X` (aft)** toward Fathom-X and Lucid H7!
   - **Low-Light HD USB Camera (`X = +194.5` Nose Vault):** `4× M2×8` SHCS facing forward through the optical dome.
   - **External IST8310 Compass (`I2C 0x0E`):** Mount on the front non-magnetic shelf ahead of Pi 5 (`> 120 mm` from the 100A traction trunk to minimize magnetic interference).

### 2.2 Complete CAD-Audited 37-Wire Cut & Routing Table (`wire_lengths_v82.json`)

> [!TIP]
> Add **`+15 mm` strip/crimp allowance** per terminated end to the exact CAD centerline lengths below. Route **ALL `8 AWG` high-current traction cables strictly down the `-Y` (port) raceway**, and **ALL `5 V`, `12 V`, `I2C`, `USB`, and `HomePlug` signal lines down the `+Y` (starboard) raceway** for maximum EMI isolation.

| Group | Wire / Cable ID | Gauge | CAD Length | Routing Path & Termination |
| :--- | :--- | :---: | --: | :--- |
| **12S Traction (`-Y`)** | `Cable_12S_PackStub_Red` / `_Blk` | `10 AWG` | `50.5 mm` ea | ManiaX 12S pack leads → transverse `41 mm` mated **XT90** in rear bay (`X = -158`) |
| **12S Traction (`-Y`)** | `Cable_12S_ChasePos_Red` | **`8 AWG` ETFE** | `203.8 mm` | Pack XT90 `(+)` → `-Y` lower chase → deck slot 1 → **`100 A` MIDI Fuse In** (`X = -48`) |
| **12S Traction (`-Y`)** | `Cable_12S_FuseOut_Red` | **`8 AWG` ETFE** | `13.1 mm` | `100 A` MIDI Fuse Out (`X = -16`) → **`XT90-S` Anti-Spark `(+)`** (Green hood, fixed on deck) |
| **12S Traction (`-Y`)** | `Cable_12S_ChaseNeg_Blk` | **`8 AWG` ETFE** | `143.0 mm` | Pack XT90 `(-)` → `-Y` lower chase → deck slot 2 → **`XT90-S` Anti-Spark `(-)`** |
| **12S PDU Tap** | `Wire_12S_PDUTap_Pos` / `_Neg` | `20 AWG` | `71.2 / 79.8 mm` | Double-sleeved tap from `100 A` MIDI Out & Neg bus → **Carrier PDU `J1` XT30** |
| **Option B Split Loops** | `Cable_12S_SplitLoop_Red` / `_Blk` | **`8 AWG` ETFE** | `365.1 / 416.1 mm` | Rear AM32 ESC `BAT+/BAT-` → upper dome U-loop → mating **`XT90-S` Anti-Spark** *(Quick-Disconnect #1)* |
| **Option B Split Loops** | `Wire_IntESC_DShot` | `26 AWG × 6` | `344.7 mm` | AM32 ESC signal plug (**VBAT pin physically depinned!**) → **`J2` Micro-Fit 12P** *(Quick-Disconnect #2)* |
| **Option B Split Loops** | `Wire_IntLumen_PwrPos` / `_Neg` / `_PWM` | `18 / 18 / 24 AWG` | `425.7 / 420.3 / 404.2 mm` | Aft M10 Lumen penetrator → upper U-loop → **`J2` Micro-Fit Pins 10, 11, 12** |
| **Option B Split Loops** | `Wire_IntTether_Yel` | `26 AWG 1pr` | `409.7 mm` | Aft M10 Tether penetrator (Blue/White HomePlug pair) → **`J2` Micro-Fit Pins 6, 5** *(top quiet pins!)* |
| **Sled Jumpers (`+Y`)** | `Wire_PDU_ToFC_DShot` | `26 AWG × 7` | `4.6 mm` | PDU `J3` → Lucid H7 ESC port *(7-wire harness — **Pin 1 VBAT empty/NC!**)* |
| **Sled Jumpers (`+Y`)** | `Wire_PDU_ToFC_12V_Pos` / `_Neg` | `20 AWG` | `4.6 mm` ea | PDU `J4` → Lucid H7 `12 V` power input |
| **Sled Jumpers (`+Y`)** | `Wire_PDU_ToFathomX` | `20G×2 + 26G×2` | `44.6 mm` | PDU `J5` → rotated Fathom-X (`+12 V`, `GND`, `TETHER_P/N`) |
| **Sled Jumpers (`+Y`)** | `Wire_PDU_ToPi_5V_Pos` / `_Neg` | `18 AWG` | `148.3 mm` ea | PDU `J6` (split across 3+3 pins) → `+Y` raceway → Pi 5 GPIO Pins `2/4` (`+5V`) & `6/9/14` (`GND`) |
| **Sled Data (`+Y`)** | `Wire_FC_ToPi_USB` | `28 AWG Shld` | `52.6 mm` | Lucid H7 USB-C (right-angle) → Pi 5 USB-A (`MAVLink`) |
| **Sled Data (`+Y`)** | `Wire_FathomX_ToPi_Eth` | `Cat5e Slim` | `17.0 mm` | Fathom-X RJ45 → Pi 5 Gigabit RJ45 *(direct straight hop)* |
| **Sled Data (`+Y`)** | `Wire_IntCam_USB` | `28 AWG Shld` | `153.5 mm` | Pi 5 USB-A → over Pi → USB Camera `JST-PH` |
| **Internal Motor Phases** | `Wire_IntMotor_UR/UL_A..C` (`6×`) | `14 AWG` | `54.2 / 58.7 / 63.2 mm` | Upper `M14` penetrators → Rear U-portal → AM32 ESC `M1`/`M2` solder pads |
| **Internal Motor Phases** | `Wire_IntMotor_LR/LL_A..C` (`6×`) | `14 AWG` | `102.3 / 106.3 / 113.2 mm` | Lower `M14` penetrators → Rear U-portal → AM32 ESC `M3`/`M4` solder pads |
| **Wet Exterior Cables** | `Cable_Lumen_R2` | `18 AWG × 3` | `363.3 mm` | Lumen R2 rear gland → `Dorsal_Light_Cowl` swept tunnel → `ForeBlend_Upper` chase → M10 Lumen penetrator |
| **Wet Exterior Cables** | `Cable_Fathom_Tether` | `26 AWG 4pr` | `567.5 mm` *(hull)* | M10 Tether penetrator → straight down `Ø11 mm` conduit & `Tailboom_Aft` integral `Ø18 mm` sleeve (`X = -695`) |

---

## Phase 3 — Aft Endcap, 8× Penetrators & Rear ESC Thermal Cold-Pod

![Aft Aluminum Endcap, 5052 Al Thermal Bracket, Heatsink-Down AM32 ESC, Motor Phase Risers & Split-Sled Interface](img/v94_guide/guide_01_endcap_esc.png)

1. **Press Twin Drawer Alignment Dowels:** Lightly grease and press **`2× Ø5 × 18 mm` SS316 dowel pins** (`HDW-05`) into the `Y = ±21.5, Z = -39.2 mm` blind piston holes (`7.5 mm` seated, `10.5 mm` protruding into `Sled_Aft`'s round `+Y` datum bore and `-Y` `±0.50 mm` kinematic slot).
2. **Mount `Rear_ESC_Bracket` (`5052-H32 Al`):** Place a `1.0 mm` (`>= 6 W/m·K`) silicone thermal pad between the vertical flange of `Rear_ESC_Bracket` and the upper aluminum endcap piston face. Bolt with **`2× M3×10` SHCS** + a tiny drop of **Loctite 243** (metal-to-metal!) at `(Y = ±27.0, Z = +35.8)` (`0.8 N·m`).
3. **Mount MAD AM32 4-in-1 ESC Heatsink-Down:** Place a `34 × 38 × 1.0 mm` silicone thermal pad on the top flat of `Rear_ESC_Bracket`. Seat the ESC **integrated metal MOSFET heatsink DOWN** so all `12` motor solder pads, `BAT+/BAT-`, and the front `8-pin` JST-SH face UP (`Z = +29.2 mm`). Secure with **`4× M3×10` ISO 7380 button-head screws** + **Loctite 243** (`0.6 N·m`). Verify screw tips sit flush (`Z = +19.18 mm`, `2.68 mm` clear above the slide-out drawer!).
4. **Solder Horizontal Low-ESR Bulk Capacitor:** Trim and solder the included `63 V 1000 µF` electrolytic capacitor **horizontally across the front `BAT+/BAT-` pads (`X = -135, Z = +36.0 mm`)** so the rear U-portal remains `100%` unobstructed for the `12` `14 AWG` motor phase wires!
5. **Install All `8` WetLink Penetrators & Bar30 Sensor:**
   - Clean all `8` endcap O-ring seating faces with IPA and lubricate radial/face O-rings lightly with Molykote 111.
   - Torque the **`4× M14` High-Current Motor WetLinks** (`UR/UL/LL/LR`), **`2× M10` WetLinks** (Lumen at `Z = +38`, Tether at `Z = +16`), **`Bar30` Depth Sensor** (`Z = -16`), and **`M10` Vacuum Vent Plug** (`Z = -36`) per Blue Robotics WetLink specs (`1.5–2.0 N·m` hand-tight + `1/4` turn).
   - **Pre-thread the `4×` F5085 motor 3-phase `14 AWG` leads** (`Ø7.72 mm` triangular trefoil with M14 high-current rubber seal plug) through their respective `UR / UL / LL / LR` M14 penetrators, leaving `~190 mm` exterior length from the endcap to reach the stator base cleanly inside the quadrant chase.
6. **Solder Internal Phase Leads & Option B Split U-Loops:**
   - Solder all `12` internal `14 AWG` phase wires straight up through the rear U-portal onto the AM32 ESC pads (`M1 = T1_UR`, `M2 = T2_UL`, `M3 = T3_LL`, `M4 = T4_LR`). *(Phase order A/B/C can be reversed in AM32 software later.)*
   - Solder the **`8 AWG` ETFE `Cable_12S_SplitLoop_Red` (`365 mm`) & `_Blk` (`416 mm`)** to ESC `BAT+/BAT-`, terminating in the mating **XT90-S** plug.
   - Terminate the `4` upper umbilical leads (`Wire_IntESC_DShot` with **VBAT depinned!**, `Wire_IntLumen_PwrPos/Neg/PWM`, `Wire_IntTether_Yel`) into the mating **Molex Micro-Fit 3.0 `12P` plug** (`J2` pinout above).
   - Route the Bar30 `4-pin` JST-GH lead forward along the `+Y` chase to plug into Lucid H7 I2C Bus 1 (`0x76`).
   - Route the `J7` Bilge Leak sponge probe to the lowest point (`Z = -48 mm`) inside the aft aluminum endcap well.

---

## Phase 4 — Dry Enclosure Mate & Mandatory Pre-Hull Vacuum Gate

> [!IMPORTANT]
> **Always complete the full `-10 inHg` (`-34 kPa`) dry vacuum test BEFORE assembling the exterior printed hull.** Finding a pinched O-ring or leaky penetrator now takes `2 minutes`; finding one after bolting `30` ASA fairings around the tube takes `45 minutes`.

1. **Insert 12S Battery & Lock Drawer:** Slide the `ManiaX 12S 6000 mAh` stick pack into the lower chute (`X = -130..+180`, leads facing `-X`), mate the rear transverse `XT90` pack plug, and bolt the orange `Battery_Rear_Stop` U-gate with **`2× M3×14` SHCS** into `Sled_Aft`'s `M3` brass inserts.
2. **Dock Drawer onto Aft Endcap:** Mate the **2 Option B Quick-Disconnect plugs** (`XT90-S` anti-spark + `J2` Micro-Fit `12P`) and tuck the smooth dome U-loops cleanly into the upper arch above the sled. Slide `Sled_Aft` straight onto the **`2× Ø5 mm` SS316 rear alignment dowels** until seated cleanly.
3. **Close `4" × 400 mm` Anodized 6061-T6 Aluminum Tube:** Clean both tube bores and locking-flange O-rings with IPA, apply a whisper-thin film of Molykote 111, slide the tube over the sled onto the aft flange, and seat the front optical dome & locking flange.
4. **Execute 20-Minute Vacuum Hold Test:** Unscrew the `M10` vent plug cap (`Z = -36 mm`), attach the Blue Robotics vacuum hand pump, pull **`-10 inHg` (`-34 kPa`)**, isolate the gauge, and hold for **`20 minutes`**.
   - **Pass Criteria:** `< 0.5 inHg` loss over `20 min` (zero steady drop). If it leaks, inspect the `4× M14` trefoil seals and endcap O-rings before continuing.

---

## Phase 5 — `4×` Rear-Output-Shaft MARIN Kort 19A Propulsion Modules

![Canonical Single Propulsion Quadrant (`02_quad_shroud_module.sc`): Rear-Shaft F5085, Haack Nose Cone, Ø120mm Kaplan Prop, Boat-Tail Spinner & R=3.2mm Root-Filleted Kort 19A Shroud](img/v94_guide/guide_03_quad_thruster.png)

![Sculpted R=3.2mm Concave Wing-Body Structural Root Fillet Detail (`CalculiX SF = 7.79x`)](img/v94_guide/guide_kort_root.png)

Assemble all `4` quadrants identically on the bench (in V9.4, **all `4` shrouds and spinners print `100%` solid ASA** — no upper/lower infill mismatch possible!):

### 5.1 Thruster Numbering & Propeller Handedness Map (Viewed Looking Forward from Tail)

| Thruster ID | Quadrant Position | ESC Channel | Pour Bays | Propeller Pitch Hand | Spin Direction (Looking Aft→Fore) |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **`T1_UR`** | Upper-Right (`+Y, +Z`) | `M1` (`SERVO1`) | **Pour Foam (`27 mL`)** | **CW** (`+1`) | Clockwise |
| **`T2_UL`** | Upper-Left (`-Y, +Z`) | `M2` (`SERVO2`) | **Pour Foam (`27 mL`)** | **CCW** (`-1`) | Counter-Clockwise |
| **`T3_LL`** | Lower-Left (`-Y, -Z`) | `M3` (`SERVO3`) | Leave Open | **CW** (`+1`) | Clockwise |
| **`T4_LR`** | Lower-Right (`+Y, -Z`) | `M4` (`SERVO4`) | Leave Open | **CCW** (`-1`) | Counter-Clockwise |

### 5.2 Per-Quadrant Assembly Steps (Repeat `4×`)
1. **Route Motor Leads & Bolt Stationary Stator Base:** Feed the F5085 3-phase leads cleanly through the radial cable chase inside the `QuadShroud_Quadrant` lower stator strut. Seat the stationary rear base (`X = -198.5 mm`) coaxially into the shroud hub socket and fasten from the aft recessed counterbores (`X = -207.5 mm`) using **`4× M4×14` ISO 7380 button-head screws** + **Loctite 243** (metal motor threads ONLY! `1.8 N·m`).
2. **Mount Spinning Haack Nose Cone (`2`-Piece):**
   - Bolt `Spinner_NoseBackplate` directly to the front face of the F5085 spinning rotor (`X = -113.5 mm`, `0/90/180/270°` BCD `35 mm`) with **`4× M4×10` ISO 7380 button-head screws** + **Loctite 243** (`1.5 N·m`).
   - Mate `Motor_NoseCone` coaxially onto `Spinner_NoseBackplate` (`0.50 mm` running relief) and secure with the single central coaxial **`M5×20` SHCS** self-threaded into the `Ø4.75 mm` backplate pilot (`1.5 N·m`, NO Loctite on ASA!).
3. **Install `Ø120 mm` 3-Blade Kaplan Prop & Flush Boat-Tail `Motor_AftSpinner`:**
   - Slide the correct **CW or CCW `Ø120 mm` Kaplan propeller** (`Ø8 mm` bore) onto the rear motor shaft inside the Kort 19A throat (`X = -233.5 mm`) and tighten the **M8 locknut** (`4–5 N·m`).
   - Spin the propeller by hand and verify uniform **`2.4 mm` radial tip clearance** all `360°` around the `Ø124.8 mm` Kort 19A throat with zero rub.
   - Seat `Motor_AftSpinner` dead-flush against the aft face of the prop hub (`X = -245.5 mm`), secured over the M8 shaft nut.

---

## Phase 6 — Full-Bay Closed-Cell Buoyancy Pour-Foam Potting (`9` Watertight Bays = `3.966 L`)

> [!IMPORTANT]
> **100% Full-Bay Pours — Zero Guesswork Metered Fills!** Unlike V9.3's partial tail fill, every single one of V9.4's **`9` watertight upper/aft pour bays fills `100%` flush to its flat bulkhead plane** using **`12 lb/ft³` (`0.192 g/cm³`, `2.2 MPa` / `220 m` crush rating)** closed-cell marine polyurethane pour foam (`SF = 2.74×` at `40 m`). Do **not** use `2–8 lb/ft³` foam (insufficient 40 m crush safety factor). Leave lower fairings (`ForeBlend_Lower_R/L` and `Tailboom_Mid_Lower_R/L`) **100% UNFILLED** — they free-flood cleanly through their `Ø5.0 mm` vents!

### 6.1 Exact Voxel-Verified Pour-Foam Fill Table (`cavity_audit.json`)

All `9` cavities have been 3D voxel flood-fill verified **`100% WATERTIGHT` (`0` leaks into bolt bores, Lumen service bays, or cable tunnels)** with open flat mouths facing straight up on the workbench:

| # | Part & Bay Name | Qty | Open Pour Face | Verified Full Volume | **Target V9.4 Fill** | `12 lb/ft³` Liquid Mix (`~1:5.5` Exp.) |
| :-: | :--- | :-: | :--- | --: | --: | --: |
| 1 | `Dorsal_Light_Cowl` F-16 Fore Canopy Bay | `1` | Flat `X = -25` | `1,001.1 cm³` | **`100%` Full** | `~210 g` mixed A+B *(2 lifts)* |
| 2 | `Dorsal_Spine_Aft` F-16 Aft Canopy Bay | `1` | Flat `X = -25` | `575.3 cm³` | **`100%` Full** | `~125 g` mixed A+B |
| 3 | `ForeBlend_Upper_R` Main Chamber | `1` | Flat `X = -198` | `239.9 cm³` | **`100%` Full** | `~55 g` mixed A+B |
| 4 | `ForeBlend_Upper_L` Main Chamber | `1` | Flat `X = -198` | `239.8 cm³` | **`100%` Full** | `~55 g` mixed A+B |
| 5 | `QuadShroud_Upper` (`T1_UR`) Pockets A+B | `2` | Flat `X = -266` | `27.0 cm³` | **`100%` Full** | `~7 g` mixed A+B |
| 6 | `QuadShroud_Upper` (`T2_UL`) Pockets A+B | `2` | Flat `X = -266` | `27.0 cm³` | **`100%` Full** | `~7 g` mixed A+B |
| 7 | `Tailboom_Mid_Upper_R` Chamber + Aft Sail | `1` | Flat `X = -266` | `761.4 cm³` | **`100%` Full** | `~165 g` mixed A+B *(2 lifts)* |
| 8 | `Tailboom_Mid_Upper_L` Chamber + Aft Sail | `1` | Flat `X = -266` | `761.3 cm³` | **`100%` Full** | `~165 g` mixed A+B *(2 lifts)* |
| 9 | `Tailboom_Aft` Annular Cone *(around Ø18 sleeve)* | `1` | Flat `X = -465` | `333.3 cm³` | **`100%` Full** *(to `-487.5` tenon step!)* | `~72 g` mixed A+B |
| — | **TOTAL CLOSED-CELL FOAM** | **`9` bays** | — | **`3,966.1 cm³`** | **`3.966 L` (`100%`)** | **`~861 g` liquid (out of 1,814 g 4-lb kit!)** |

### 6.2 Potting & Epoxy Sealing Procedure
1. **Mask & Stand Vertically:** Stand each part vertically on its closed end (open pour face straight UP) and mask adjacent mating faces, bolt holes, `Tailboom_Aft`'s `Ø10.5 mm` central tether bore, and `Tailboom_Aft`'s `X = -465..-487.5 mm` front slip-socket ring with blue painter's tape.
2. **Pour in 2 Lifts for Deep Bays:** Mix **U.S. Composites `12 lb/ft³` closed-cell marine polyurethane foam** strictly `1:1` by weight (`22 °C` shop temp, stir vigorously `15–20 s`, pour immediately before cream time!). For the 3 deep bays (`Dorsal_Light_Cowl` & `Tailboom_Mid_Upper_R/L`), pour in two `50%` lifts `15 min` apart so foam fills every upper corner cleanly without void pockets or excessive exotherm.
3. **Flush Trim:** Allow `30 min` to cure, then flush-trim mushroomed foam cleanly to the flat bulkhead plane (`X = -487.5 mm` inner shoulder inside `Tailboom_Aft`) with a pull-saw / razor blade.
4. **Mandatory Waterproof Seal:** Brush **2 thin coats of West System `105/205` penetrating marine epoxy** over all trimmed open-cell foam skin faces and cure `24 h` so seawater at `40 m` (`5 bar`) can never waterlog trimmed foam pores. *(Confirm `ForeBlend_Lower_R/L` and `Tailboom_Mid_Lower_R/L` cavities remain completely empty and their `Ø5.0 mm` drain/bleed holes are clear!)*

---

## Phase 7 — Modular Exterior Hull, F-16 Dorsal Canopy & Ventral Keel Integration

Follow this **exact assembly sequence** — it has been verified by `assembly_sequence` and `retention_audit` for `100%` unobstructed external hex-driver access (`0` trapped screws):

![V9.4 F-16 Fastback Canopy, 30° Stealth Chine, Beveled Clamp Saddle & Flush Half-Circle Collar](img/v94_guide/guide_dorsal_clamp.png)

![V9.4 Class-A Wake-Shadow Aft Dorsal Sail on Tailboom_Mid_Upper Feathering Flush into Tailboom_Aft](img/v94_guide/guide_aft_sail.png)

![V9.4 Underside View: Sculpted 1-Layer Ventral Keel, Ballast Bays & Centerline Tail-Tip Tether Exit](img/v94_guide/guide_04_ventral_keel_tail.png)

### Step 7.1 — Bolt `4× QuadShroud_Quadrant` Ring to Aft Aluminum Endcap
- Position the vacuum-tested WTE tube horizontally in a padded cradle.
- Dress each motor's 3-phase cable cleanly into its quadrant split-plane conduit and mate all `4` quadrants (`T1_UR` & `T2_UL` foam-potted on top; `T3_LL` & `T4_LR` open on bottom) around the `X = -266..-198` section of the WTE.
- Anchor each quadrant axially into the `4` blind `M4` tapped holes on the rear solid aluminum endcap (`X = -218 mm`) using **`4× M4×12` SHCS** + **Loctite 243** (metal aluminum threads ONLY! `1.8 N·m`).

### Step 7.2 — Install `4× ForeBlend` Fairing Quadrants
- **Route Lumen R2 Wet Cable First:** Lay `Cable_Lumen_R2` (`Ø5.6 mm`) from the `Z = +38 mm` M10 penetrator straight forward inside the top split-seam cable chase (`Y = 0, Z = +61.5 mm`) of `ForeBlend_Upper_R/L`.
- Slide `ForeBlend_Upper_R`, `ForeBlend_Upper_L` (foam-potted), and `ForeBlend_Lower_R`, `ForeBlend_Lower_L` (free-flooded) cleanly over the `QuadShroud` interlocking forward protrusions (`X = -198 mm`).
- Fasten all **`8×` straight-in radial side-entry `M4×16` SHCS** (`2` per quadrant at `X = -189 mm`, zero overhang, external hex access!) into the `QuadShroud` protrusions (`1.2 N·m`, NO Loctite).
- Clamp the `4` circumferential `ForeBlend` seams with **`8× M4×18` SHCS** (`2` per seam at `X = -52` & `X = -20 mm`, `1.2 N·m`).

### Step 7.3 — Install `4× Tailboom_Mid` Fairings (with Aft Dorsal Sail) & `Tailboom_Aft` Torpedo Cone
- Feed the **Fathom ROV Tether** from the `Z = +16 mm` M10 penetrator straight aft down the central `Ø11.0 mm` axial conduit.
- Mate `Tailboom_Mid_Upper_R/L` (foam-potted `761 mL` each including integral Aft Dorsal Sail) and `Tailboom_Mid_Lower_R/L` (free-flood vented) against the aft `X = -266 mm` faces of the `4× QuadShroud_Quadrant`.
- Fasten **`8× M4×22` SHCS** (`2` per quadrant, driven aft from `QuadShroud` `X = -252` into `Tailboom_Mid` `Ø3.8 mm` pilots) + **`4× M4×18` SHCS** circumferential seam clamp bolts (`X = -435 mm`).
- Thread the Fathom Tether straight through `Tailboom_Aft`'s **integral `Ø18.0 mm` watertight solid tether guide sleeve** and out the **`X = -695 mm` axial tail-tip bellmouth**, slip `Tailboom_Aft` onto the concentric `Ø78.6 mm` aft tenon (`X = -465..-487 mm`), and lock with **`4×` flush radial `M4×14` SHCS** (`X = -476 mm`, `45/135/225/315°`).
- **Tether Strain Relief (CRITICAL):** Wrap a **Kellums wire-mesh grip or whipped Dyneema loop** tightly into the recessed `45°`-beveled groove at `X = -687.5 mm` (`Ø21.0 mm`) on `Tailboom_Aft` so **100% of tether pull force transfers to the torpedo tail cone and `0 N` reaches the M10 penetrator!**

### Step 7.4 — Assemble F-16 Dorsal Canopy, Flush Half-Circle Clamp & Nose Bezel
1. Feed `Cable_Lumen_R2` up through the `R7` swept tunnel inside `Dorsal_Light_Cowl`. Seat the **Blue Robotics Lumen R2** into the `Ø45.1 mm` front socket and bolt from behind via the twin underside service bays (`X = +74 mm`) with **`2× M3×12` SHCS** + **Loctite 243** (metal Lumen housing ONLY!).
2. Seat `Dorsal_Light_Cowl` (`X = -25..+148`) and `Dorsal_Spine_Aft` (`X = -180..-25`) flush onto the unbroken circular `ForeBlend_Upper` canopy (`0.000 mm` visual gap, `>= 66°` blunt stealth chines!) and fasten all **`6×` flush vertical `M4×16` SHCS** (`X = -60, -38, -8 mm`, `1.2 N·m`, NO Loctite).
3. Wrap the flush half-circle **`Cowl_TubeClamp_Lower`** (`X = +112..+144`) upward around the `4"` aluminum tube until it drops cleanly into the precision-keyed `Y = ±54.00 mm` side pockets of `Dorsal_Light_Cowl` (`0.05 mm` slip fit!). Lock with **`4×` flush horizontal `M4×12` SHCS** (`Z = +40.0 mm`) into the `4` `M4` brass inserts (`1.6 N·m`).
4. Slip **`Nose_Bezel_Fairing`** (`X = +176..+230.4`) coaxially over the front aluminum locking flange (`pops off effortlessly with the front dome for 60-second battery swaps`).

### Step 7.5 — Bolt Sculpted Ventral Keel & Field-Tunable Ballast Weights
1. Mate `Ventral_Keel_Aft` (`X = -325..-194.5`) and `Ventral_Keel_Fore` (`X = -205.3..+28`) at their center lap splice (`X = -200`) with **`1× M4×14` SHCS** (`1.2 N·m`).
2. Anchor the keel assembly into the belly seams of `Tailboom_Mid_Lower` and `ForeBlend_Lower` using **`4×` flanged M4 SHCS** (`2× M4×20` aft @ `X = -294, Y = ±8.2`; `2× M4×30` fore @ `X = -60, Y = ±6.5` — DIN 125A washers/flanged heads span the `±0.45 mm` axial tolerance slots!).
3. Install the **Blue Robotics `BR-101039` (`191 g` actual) 316 SS Ballast Weight** and **Flush ASA Spacers** (`30.3 g` each) using **`3× M4×16` SHCS** into the `M4` brass inserts:
   - **Saltwater (`1025 kg/m³`) Default:** Install **`1× BR-101039` in the Aft (`-239`) slot** + **`2×` flush ASA spacers in Mid (`-160`) & Fore (`-99`)** → **`+515 g` positive buoyancy**, **`BG_z = +15.0 mm`** (`2.38 N·m`), **`+1.3°` level pitch**, and **`79 s` passive emergency surface from `10 m`**.
   - **Freshwater (`1000 kg/m³`) Field Swap (`15 seconds`):** Remove the single Aft `BR-101039` bar and bolt in the 3rd flush ASA spacer (`0×` steel weights) → **`+269 g` positive buoyancy**, **`BG_z = +13.7 mm`** (`2.15 N·m`).

---

## Phase 8 — Firmware Commissioning, AM32 3D Calibration & First-Dive Checklist

### 8.1 Flash & Configure Hardware Firmware
1. **Raspberry Pi 5 (`BlueOS`):** Flash latest **BlueOS** image to the `64 GB` high-endurance microSD, power up via Ethernet/Fathom-X (`blueos.local`), verify **1080p Low-Light USB Camera** stream (`UVC` H.264), and confirm **MAVLink** heartbeat from TBS Lucid H7.
2. **TBS Lucid H7 (`ArduSub 4.7.3`):** Flash `ArduSub 4.7.3` (`TBS_LUCID_H7` target). Copy [squid_control.lua](../firmware/ardusub/squid_control.lua) onto the FC microSD at `/APM/scripts/squid_control.lua`.
3. **Load Parameters & Restore Mandatory Hardware Safety Overrides:** Upload [squid_sitl.parm](../firmware/ardusub/squid_sitl.parm), then **immediately set these hardware overrides** (which were disabled only for SITL):
   ```text
   ARMING_CHECK     1        # Restore full pre-arm safety checks!
   BARO_PROBE_EXT   4        # Enable wet Bar30 MS5837-30BA on I2C 0x76
   BATT_MONITOR     21       # Enable Carrier PDU v3 INA238 on I2C 0x45
   LEAK1_PIN        <pin>    # Map Lucid H7 GPIO connected to PDU J8 Pin 4 (Active-LOW)
   FS_LEAK_ENABLE   2        # Emergency surface/disarm on bilge water ingress
   FS_GCS_ENABLE    2        # Disarm on topside tether loss (1 is warn-only!)
   FS_PILOT_INPUT   2        # Disarm on pilot RC loss
   EK3_SRC1_POSXY   0        # Disable GPS XY underwater
   EK3_SRC1_VELXY   0        # Disable GPS Vel XY underwater
   ```
4. **AM32 4-in-1 ESC 3D Bidirectional Calibration:** Connect via AM32 Configurator (`ESC passthrough` through Lucid H7):
   - Enable **`Bi-Directional / 3D Mode`** on all `4` channels (`M1–M4`), **`14` Motor Poles**, **`DShot300`** + **`EDT / Bidirectional DShot Telemetry`**, and set per-motor current protection to **`25 A` continuous** (`<= 95 A` total bus under the `100 A` MIDI fuse).
   - **Dry Prop-Off Spin Test:** With propellers **REMOVED**, arm briefly in `MANUAL` (`CH7 = 1900`) and verify:
     - `T1_UR (M1)` & `T3_LL (M3)` spin **CW** (looking aft→fore) on forward surge.
     - `T2_UL (M2)` & `T4_LR (M4)` spin **CCW** (looking aft→fore) on forward surge.
     - Reverse any inverted channel cleanly inside AM32 Configurator (no resoldering needed!).

### 8.2 Pool Trim & First-Dive Verification Sequence
1. **Pre-Dive Vacuum Check:** Pull `-10 inHg` via the `M10` vent port; verify `0` leak over `5 min` before every dive day.
2. **Static Pool Trim Check (Unarmed):** Submerge Squid gently in a calm pool, **pitch nose-up `30°` and rock gently for `15 s`** to purge trapped air bubbles completely out of the `4` lower free-flooded fairing shells (`ForeBlend_Lower` + `Tailboom_Mid_Lower`), then release. Confirm:
   - Steady positive rise (`+270 g` FW with `0×` SS / `+515 g` SW with `1×` Aft SS).
   - Snaps upright briskly (`BG_z = 13.7–15.0 mm`).
   - Static pitch within `±2°` of level (fine-tune by moving the `1×` Aft bar to Mid or adding the spare 2nd `BR-101039` if actual pour-foam density runs slightly lighter than `12 lb/ft³`).
3. **Low-Throttle Wet Handling Checkout (`<= 40%` Throttle):**
   - Test `MANUAL` (`CH7 = 1900`): surge forward, reverse, pitch nose-up/down, yaw left/right, roll left/right.
   - Switch to **`ANGLE_HOLD` (`CH7 = 1100`, Default):** confirm automatic roll leveling to `0°` and smooth persistent pitch/yaw hold (`CH8 > 1750` snaps pitch level).
   - Switch to **`DEPTH_CRUISE` (`CH7 = 1300`):** confirm Bar30 depth lock (`±0.11 m`).
   - **Shallow-Depth Cavitation Note:** Above `2 m` depth, `squid_control.lua`'s built-in cavitation guard (`sigma >= 0.38`) automatically caps prop tip speed to avoid shallow cavitation; full `4.96 m/s` (`9.6 kt`) tethered surge unlocks cleanly below `5–10 m` depth.

### 8.3 60-Second Field Battery Swap SOP
1. Pull `Nose_Bezel_Fairing` and release the front locking flange + optical dome (`0` tools required on the hull!).
2. Slide the entire internal avionics drawer straight out the front of the `4"` tube (`~150 mm`) and unplug the **2 Option B Quick-Disconnects** (`XT90-S` anti-spark + `J2` Micro-Fit `12P`).
3. Unscrew `2× M3×14` SHCS on the orange `Battery_Rear_Stop`, unplug the rear `XT90`, slide the spent `12S` stick out, slide a fresh `12S 6000 mAh` stick in, and reverse Steps `1–3`. Re-pull a quick `5-min` `-10 inHg` vacuum verification before re-launching!

---

## Appendix A — Master Fastener & Hardware Ledger (`124` Screws + `29` Inserts + `2` Dowels)

Every single fastener in `asm_squid_rov.sc` (`05_quad_cables_fasteners.sc` + `06_hull_cables_fasteners.sc`) accounted for 1:1 against [Squid_V8_6_Master_BOM.csv](../Squid_V8_6_Master_BOM.csv):

| Build Step | Fastener Size & Type (All A4-316 SS) | Qty | Hex Key | Mating Interface | Threadlocker |
| :---: | :--- | :-: | :-: | :--- | :---: |
| **3.1** | `Ø5 × 18 mm` SS316 Dowel Pin | `2` | Press | Aft Aluminum Endcap → `Sled_Aft` rear alignment | None |
| **3.2** | `M3 × 10` SHCS | `2` | `2.5 mm` | `Rear_ESC_Bracket` → Aft Aluminum Endcap piston | **Loctite 243** |
| **3.3** | `M3 × 10` ISO 7380 Button Head | `4` | `2.0 mm` | `AM32 4-in-1 ESC` → `Rear_ESC_Bracket` (5052 Al) | **Loctite 243** |
| **2.1** | `M3 × 18` SHCS | `4` | `2.5 mm` | `Sled_Fore` → `Sled_Aft` mid-splice (`X = 0`) | None (ASA) |
| **2.1** | `M2.5 × 8` SHCS *(+ `12×` M2.5 short inserts)* | `12` | `2.0 mm` | Carrier PDU v3 (`4`) + Fathom-X (`4`) + Pi 5 (`4`) | None |
| **2.1** | `M3 × 8` SHCS *(+ `4×` M3 short inserts)* | `4` | `2.5 mm` | TBS Lucid H7 FC → `Sled_Fore` | None |
| **2.1** | `M2 × 8` SHCS *(+ `4×` M2 inserts)* | `4` | `1.5 mm` | Low-Light USB Camera → `Sled_Fore` nose vault | None |
| **4.1** | `M3 × 14` SHCS *(+ `2×` M3 inserts)* | `2` | `2.5 mm` | `Battery_Rear_Stop` U-gate → `Sled_Aft` | None |
| **5.2** | `M4 × 14` ISO 7380 Button Head (`4×4`) | `16` | `2.5 mm` | `QuadShroud_Quadrant` → F5085 stationary bases | **Loctite 243** |
| **5.2** | `M4 × 10` ISO 7380 Button Head (`4×4`) | `16` | `2.5 mm` | `Spinner_NoseBackplate` → F5085 spinning rotors | **Loctite 243** |
| **5.2** | `M5 × 20` SHCS (`1×4`) | `4` | `4.0 mm` | `Motor_NoseCone` → `Spinner_NoseBackplate` | None (ASA) |
| **7.1** | `M4 × 12` SHCS (`1×4`) | `4` | `3.0 mm` | `QuadShroud_Quadrant` → Aft Aluminum Endcap | **Loctite 243** |
| **7.2** | `M4 × 16` SHCS (`2×4`) | `8` | `3.0 mm` | `ForeBlend` → `QuadShroud` radial side protrusions | None (ASA) |
| **7.2** | `M4 × 18` SHCS (`2×4`) | `8` | `3.0 mm` | `ForeBlend` circumferential clamp seams | None (ASA) |
| **7.3** | `M4 × 22` SHCS (`2×4`) | `8` | `3.0 mm` | `QuadShroud` → `Tailboom_Mid` front bulkhead | None (ASA) |
| **7.3** | `M4 × 18` SHCS (`1×4`) | `4` | `3.0 mm` | `Tailboom_Mid` circumferential clamp seams | None (ASA) |
| **7.3** | `M4 × 14` SHCS (`1×4`) | `4` | `3.0 mm` | `Tailboom_Aft` → `Tailboom_Mid` concentric tenon | None (ASA) |
| **7.4** | `M3 × 12` SHCS | `2` | `2.5 mm` | `Dorsal_Light_Cowl` → Blue Robotics Lumen R2 | **Loctite 243** |
| **7.4** | `M4 × 16` SHCS | `6` | `3.0 mm` | `Dorsal_Spine_Aft` (`4`) + `Dorsal_Light_Cowl` (`2`) → Hull | None (ASA) |
| **7.4** | `M4 × 12` SHCS *(+ `4×` M4 inserts)* | `4` | `3.0 mm` | `Cowl_TubeClamp_Lower` → `Dorsal_Light_Cowl` (`Y = ±54, Z = +40`) | None |
| **7.5** | `M4 × 14` SHCS | `1` | `3.0 mm` | `Ventral_Keel_Aft` ↔ `Ventral_Keel_Fore` lap splice | None (ASA) |
| **7.5** | `M4 × 20` / `M4 × 30` Flanged SHCS (`2 + 2`) | `4` | `3.0 mm` | Ventral Keel X-slots → Lower Fairings (`-294` & `-60`) | None (ASA) |
| **7.5** | `M4 × 16` SHCS *(+ `3×` M4 inserts)* | `3` | `3.0 mm` | `1× BR-101039` Aft + `2×` Flush ASA Spacers → Ventral Keel | None |
| — | **TOTAL AUDITED HARDWARE** | **`124` screws + `29` inserts + `2` dowels** | — | **100% matched to V9.4 CAD & Master BOM** | — |
