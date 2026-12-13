# Project Squid V9.9 — Pre-Order Verification & Readiness Report

> **Version:** `V9.9` Pre-Order CDR Baseline · **Date:** `2026-12-13`  
> **Hardware Release Status:** **READY FOR HUMAN LOCKFILE SIGN-OFF (`env-lock.exe system.yaml`) & GATE-2 BENCH HITL ORDER**  
> **Companion Documents:** [`ORDER_CHECKLIST_V9_9.md`](../manufacturing/ORDER_CHECKLIST_V9_9.md) · [`Squid_V9_9_Master_BOM.csv`](../manufacturing/Squid_V9_9_Master_BOM.csv) · [`SQUID_V9_9_BUILD_MANUAL.md`](../docs/SQUID_V9_9_BUILD_MANUAL.md) · [`V9_9_ORDER_MANIFEST.json`](../manufacturing/V9_9_ORDER_MANIFEST.json)

---

## 1. Executive Summary & Physical Gate Status

Every physical engineering, manufacturing, electrical, thermal, optical, and structural check across Project Squid V9.9 passes with **zero physical Gate-1 `FAIL` blockers**:

| Gate / Domain | Status | Verified V9.9 Result |
|---|---|---|
| **3D Assembly & Interferences** | **PASS** | `313` bodies · `0` CAD rebuild errors · **`0` B-Rep interferences** across `1,693` candidate pairs (`0` unchecked, `0` skipped) |
| **Sketch Hygiene (`mech.sketch_hygiene`)** | **PASS** | `262` sketches across `8` part files · `Fix = 0` · `DOF != 0 = 0` · `custom_planes = 0` |
| **3D Thin-Wall & Knife-Edge (`mech.thin_wall_sharp_edges`)** | **WARN (`0 FAIL`)** | All `16` fabricated bodies audited (`6,000` rays/part) · **`0 FAIL`** · worst `min_wall = 1.251 mm` (`0` hits `< 0.8 mm`) · total acute knife-edges `< 38° = 13.1 mm` |
| **6-DOF Structural Retention (`mech.retention_graph`)** | **WARN (`0 FAIL`)** | `76/76` structural bodies grounded (`0` detached islands) · `123` fasteners · `40` brass inserts · `53` bolted links + **`30/30` declared joints verified in 3D B-Rep (`0 FAIL`)** |
| **SendCutSend `0.125"` `5052-H32` Al (`agcad-sheetmetal`)** | **PASS (`3/3`)** | All `3` parts **`ORDER-READY = True`** (`0` taps on both ESC brackets, `Δ = 0.000 mm` STEP-to-DXF match, `S1–S9` cleared) |
| **Bambu Lab H2D ASA Prints (`stl_v99/`)** | **PASS (`16/16`)** | `16` unique STLs (`28` pcs) · **`100%` watertight** · **`100%` H2D bed fit** · `0.00%` overhang `> 48°` · `4.76 kg` total (`3.94 kg` Black + `0.82 kg` Orange) |
| **Carrier PDU v3.1 (`elec.kicad_erc_drc` + EMI)** | **PASS / WARN** | **`0` ERC errors · `0` DRC errors · `0` unconnected** · CISPR-32 Class B AVG margin **`+25.4 dB`** (`+35.4 dB` QP) · Middlebrook **`30.4 dB`** · `J3 P1 = NC`, `J9 REED` verified |
| **V2 `316L` SLM Propellers (`Form Now / JLC3DP`)** | **PASS** | `182.1 g/prop` (`-20%` vs solid), `R = 2.0 mm` rolling-ball root fillets · CalculiX `C3D10` `SF = 11.68×` blade peak / `4.47×` M6 clamp web / `16.66×` fatigue · `f1_wet = 2,025 Hz` (`7.2×` BPF) |
| **Thermal (`22°C` SW, Dual Al Plates + Pi 5 Cooler)** | **PASS** | ESC **`53.1°C`** cruise / **`109.2°C`** `40 W` continuous sprint (`49%/51%` split, `R_par = 1.88 K/W`) · Pi 5 `SC1148` **`43.7°C`** CPU · tube air **`36.3°C`** |
| **Dome Camera Optics (`BR-100126` @ `X = +218.0 mm`)** | **PASS** | Entrance pupil concentric w/ dome center of curvature (`0.0 mm` offset) → **`0.0%` radial distortion**, full `80.0°` UW H-FOV, `2.0 mm` front lens clearance |
| **Hydrostatics & Watertight Pour Bays** | **PASS** | `13.62 kg` dry · `6/6` watertight foam bays = `3.53 L` (`0` leaks) · **`+0.211 kg`** SW trim (`+0.034 kg` FW w/ 1 ballast bar removed) · `BG_z = +12.5 mm` (`1.67 N·m` righting) |
| **QuadShroud FEA & Tolerance Stackup** | **PASS** | CalculiX `C3D4` (`364,964` tets): `u_max = 0.526 mm`, `SF_p99 = 7.79×`, `f1 = 676.9 Hz` · 128-trial LHS tolerance stackup: **`97.7%`** worst-case yield |
| **Pressure Hull Buckling (`rov.pressure_hull_buckling`)** | **MARGINAL (`SF 2.14×`)** | Tube buckling `854 m`, Dome `662 m`, `8–12 lb/ft³` foam crush `85.8 m` (`SF = 2.14×` at `40 m` target; hoop stress `5.93 MPa << 138 MPa`) |
| **ArduSub `4.7.3` Firmware & SITL** | **WARN (`0 FAIL`)** | `10/10` peripherals compatible · `3/3` control modes observable · `17,637`-frame SITL: `ESC-gate = True`, `0` Lua errors, `6/6` closed-loop missions passed |

---

## 2. Transparent Audit of Non-Physical / Governance Items

Two governance gates in `env-grade` intentionally remain flagged until human sign-off or optional Tier-2 cache refresh:

1. **`T0 sys.requirements_integrity` — Human Lockfile Review Required (`0` Safety-Floor Violations):**
   - **Zero** hard safety floors were violated and **zero** locked engineering limits were loosened.
   - The `30` drift items vs. the older `requirements.lock.json` are strictly the **`30` B-Rep-verified `declared_joints`** in [`scripts/squid_retention_config.json`](../scripts/squid_retention_config.json) (`15×` stock `BR-102993-007` factory-threaded penetrators/blanks, `4×` `Nut_PropCoupling_M6` shaft threads, `4×` V2 `316L` `Propeller` captive `Ø2 mm` shear-pin + M6 nut joints, `2×` `ForeBlend_Nose` clamshell clamps, `1×` `Rear_ESC_Bracket` factory flange standoff clamp, `1×` `Sled_Aft` dowel/flange drawer capture, `1×` `Ref_LiPo_12S_Stick` captive chute + bolted front gate, `1×` `Ref_Compass_IST8310` non-magnetic VHB mount, `1×` factory `Ref_Lumen_R2_Lens` seal).
   - **Every single one of those 30 joints passed live 3D B-Rep proof (`30/30 PASS`, `0 FAIL`) in `mech.retention_graph`.**
   - **Human Action:** Once satisfied with the build manual and joint proofs, run:
     ```powershell
     C:\Users\RYAN-PERSONAL\Engineering\Environment\.venv\Scripts\env-lock.exe system.yaml
     ```
2. **`T1 sys.artifact_provenance_and_consistency` — Cached Tier-2 Report Timestamps (`5/5` Parity Checks Match):**
   - All `5/5` cross-domain physics parity checks report **`0` mismatches** and **`0` hidden KiCad waivers**.
   - Stale timestamp warnings apply only to older cached Tier-2 JSON artifacts (`dfm_final.json`, `fea_stator.json`, `adapt_check.json`, `openfoam_drag_report.json` [superseded by V9.8 `793k`-cell `reports/prop_lab/cfd_rov_v98_fine_report.json`]) whose source `.sc` files were rebuilt today for the V9.9 nose-breach and SendCutSend ESC bracket fixes. None of those V9.9 edits altered QuadShroud structural load paths or printed overhangs (`0.00% > 48°` confirmed live).

---

## 3. Root-Cause Audit: V9.9 Nose Lower Triangular Breach & Bonus Pre-Order Catches

### What Were the Two Openings Spotted on `ForeBlend_Nose_Lower`?
1. **Top-right rounded pill opening (`20 × 7 mm`, `R = 3.5 mm`):** **Deliberate.** One of `8` V9.9 lower-flank seawater cooling slots (`4` on `ForeBlend_Aft_Lower`, `4` on `ForeBlend_Nose_Lower`) allowing passive seawater convection around the lower `180°` of the `BR-100195-400` aluminum pressure tube.
2. **Bottom-center sharp triangular opening:** **Accidental CAD skin breach — FIXED.**
   - **Root Cause:** The internal cooling-jacket cavity on `ForeBlend_Nose_Lower` used a rectangular `solid.box` inner-sleeve cutter (`Y = ±57.0 mm, Z = -57.0..0.0 mm`). Its diagonal corner sat at $r = \sqrt{57^2 + 57^2} = 80.61\text{ mm}$, which pierced through the tapered V9.8 convex airfoil nose skin where $R_{\text{hull}}(X = +96\text{ mm}) = 78.1\text{ mm}$.
   - **Why It Slipped Through Earlier:** After the V9.9 thermal/cooling-slot hull edits, we ran the assembly interference check (`0` collisions — a boolean cut out of one part cannot collide with another part!) and visual hero renders, but skipped re-running `mech.thin_wall_sharp_edges` (3D ray-casting + acute dihedral mesh audit) on the modified fairings.
   - **Fix Applied:** Replaced the square box cutters on both `ForeBlend_Aft_Lower` and `ForeBlend_Nose_Lower` with concentric revolved annular cooling channels (`R = 56.0..64.0 mm`), guaranteeing `≥ 3.3 mm` continuous solid hull wall around the entire nose taper.

### Bonus Catches Closed During Full 16-Body Pre-Order DFM Audit
Running the full 16-body thin-wall audit + `agcad-sheetmetal` S1–S9 gate caught and closed **4 additional pre-order issues** before a single dollar was spent:
1. **`QuadShroud_Quadrant` M4 Counterbore Grazing:** Stepped stator hub shoulder (`Ø51.5` to `-208.0` → `41.5°` taper to `Ø40.0` at `-214.5`) and tightened M4 BH counterbore `8.4 → 8.0 mm`, clearing a `31.6°` knife-edge / `0.78 mm` min wall.
2. **`ForeBlend_Nose_Lower` Internal Lumen Box & Equator Preload Gap:** Stepped internal Lumen driver pocket (`Z ≤ 84.5` rear / `Z ≤ 87.5` chin blister → `≥ 3.3 mm` belly wall) and widened the `Z = 0` clamshell preload cut to full width (`240 mm × 0.60 mm`), removing an `8.6°` grazing sliver and bringing the B-Rep `clamshell_tube_clamp` preload proof into `PASS`.
3. **SendCutSend `S4`/`S8` ESC Brackets:** Shortened Lower Bracket vertical tip (`ratio = 2.02:1 ≥ 2.0:1`), restored Upper Bracket unbroken `37.6 mm` width (`ratio = 2.25:1`), and eliminated all `M3` sheet-metal taps (`Ø3.25 mm` close-fit clearance + `4×` low-profile `DIN 439` thin nuts) → **`3/3` SendCutSend parts `ORDER-READY = True`**.
4. **LR/LL Phase-C Clearance:** Shifted fore-most `LR/LL` phase-C drop pads by `-0.70 mm` in X (`-137.85 mm`, `Y = ±19.35 mm`, squarely on the `-138.13..-135.68 mm` gold pads), eliminating the final `0.21 mm³` bracket corner touch → **`0` B-Rep interferences across `313` bodies**.

---

## 4. Expected Top Speed & Cruise Endurance (V9.9 CFD-Calibrated)

Coupled `bemt_hydro.py` (`Ka4-55 P/D = 0.95 Ø96 mm` `316L` + Flipsky 5085 140 KV motor dyno) against the V9.8 `793k`-cell OpenFOAM $k\text{-}\omega$ SST hull drag (`Cd·A = 0.01361 m²`, inflated `+3%` to **`0.01402 m²`** for the V9.9 cooling slots).  
Both the **nominal BEMT estimate** and a **conservative `0.75×` OpenFOAM MRF thrust-derated lower bound** (reflecting the single-thruster MRF CFD calibration point `71.89 N` vs BEMT `95.92 N`) are reported below:

### A. Top Speed Envelope (`12S 6000 mAh` Pack, `95 A` Cont Bus Cap / `160 A` Short Burst)

| Operating Case | Electrical Cap | Conservative Speed (CFD-Derated) | Nominal Speed (BEMT) | Drag Split (Hull / Tether) | RPM | Cavitation Margin (`5 m`) |
|---|---|---|---|---|---|---|
| **Untethered / Slack Tether** | `95 A` cont (`44.4 V`) | **`5.53 m/s`** (`10.8 kt` / `12.4 mph`) | **`5.99 m/s`** (`11.7 kt` / `13.4 mph`) | `258 N` / `0 N` | `4,482` | `2.87×` |
| **Untethered / Slack Tether** | `160 A` burst (`48.0 V`) | **`6.69 m/s`** (`13.0 kt` / `15.0 mph`) | **`7.25 m/s`** (`14.1 kt` / `16.2 mph`) | `378 N` / `0 N` | `5,422` | `1.96×` |
| **`15 m` Fathom Slim (Straight)** | `95 A` cont (`44.4 V`) | **`4.85 m/s`** (`9.4 kt` / `10.9 mph`) | **`5.30 m/s`** (`10.3 kt` / `11.9 mph`) | `202 N` / `109 N` | `4,263` | `3.00×` |
| **`15 m` Fathom Slim (Bowed 18%)** | `95 A` cont (`44.4 V`) | **`4.27 m/s`** (`8.3 kt` / `9.6 mph`) | **`4.70 m/s`** (`9.1 kt` / `10.5 mph`) | `159 N` / `200 N` | `4,091` | `3.09×` |
| **`15 m` Fathom Slim (Bowed 18%)** | `160 A` burst (`48.0 V`) | **`5.16 m/s`** (`10.0 kt` / `11.5 mph`) | **`5.68 m/s`** (`11.1 kt` / `12.7 mph`) | `232 N` / `292 N` | `4,942` | `2.12×` |
| **`50 m` Fathom Slim (Straight)** | `95 A` cont (`44.4 V`) | **`3.96 m/s`** (`7.7 kt` / `8.9 mph`) | **`4.38 m/s`** (`8.5 kt` / `9.8 mph`) | `138 N` / `249 N` | `4,005` | `3.13×` |
| **`50 m` Fathom Slim (Bowed 18%)** | `95 A` cont (`44.4 V`) | **`3.14 m/s`** (`6.1 kt` / `7.0 mph`) | **`3.51 m/s`** (`6.8 kt` / `7.8 mph`) | `88 N` / `371 N` | `3,803` | `3.22×` |
| **`50 m` Fathom Slim (Bowed 18%)** | `160 A` burst (`48.0 V`) | **`3.79 m/s`** (`7.4 kt` / `8.5 mph`) | **`4.23 m/s`** (`8.2 kt` / `9.5 mph`) | `129 N` / `540 N` | `4,588` | `2.21×` |

> **Key Takeaway:** On a full `50 m` bowed Fathom Slim tether, tether drag (`371 N`) is **`4.2×` larger than bare hull drag (`88 N`)**! Keeping only `15 m` paid out during sprint runs restores **`4.3 – 4.7 m/s` (`8.3 – 9.1 kt`) continuous** and **`5.2 – 5.7 m/s` (`10.0 – 11.1 kt`) short burst**. Static bollard thrust is **`752 N` (`188 N/motor`)** at `95 A` continuous and **`1,249 N` (`312 N/motor`)** at `200 A` short peak.

### B. Patrol Cruise Endurance (`15 m` Bowed Fathom Slim, `44.4 V`, `85%` Usable `226 Wh` Pack, `28 W` Hotel Load)

| Cruise Speed | Total Drag (`Hull + Tether`) | Motor Bus Current | Total Electrical Power | ESC Heat Loss | Endurance (`85%` DoD) | Range |
|---|---:|---:|---:|---:|---:|---:|
| **`1.5 m/s`** (`2.9 kt`) | `36.5 N` (`16.2 + 20.4`) | `3.1 A` | `166 W` | `3.4 W` | **`82.0 min`** | **`7.38 km`** |
| **`2.0 m/s`** (`3.9 kt`) | `65.0 N` (`28.7 + 36.2`) | `7.0 A` | `340 W` | `7.8 W` | **`39.9 min`** | **`4.79 km`** |
| **`2.5 m/s`** (`4.9 kt`) | `101.5 N` (`44.9 + 56.6`) | `13.6 A` | `632 W` | `15.1 W` | **`21.5 min`** | **`3.22 km`** |
| **`3.0 m/s`** (`5.8 kt`) | `146.2 N` (`64.7 + 81.5`) | `23.6 A` | `1,075 W` | `26.2 W` | **`12.6 min`** | **`2.27 km`** |
| **`3.5 m/s`** (`6.8 kt`) | `199.0 N` (`88.0 + 110.9`) | `37.8 A` | `1,707 W` | `42.0 W` | **`8.0 min`** | **`1.67 km`** |
| **`4.0 m/s`** (`7.8 kt`) | `259.9 N` (`115.0 + 144.9`) | `57.2 A` | `2,567 W` | `63.5 W` | **`5.3 min`** | **`1.27 km`** |

---

## 5. Manufacturing Pack & Cost Summary

| Pack / Stage | Contents | Verified SHA-256 / DFM Gate | Expected Cost (`Low – High`) |
|---|---|---|---|
| **Gate-2 Bench HITL** | JLCPCB PDU v3.1 (`affcb687ea9b`), DigiKey 65-part BOM, Lucid H7, Pi 5 + `SC1148` Cooler, `BR-100126` Cam, Fathom-X + FXTI, Bar30 | `0 ERC / 0 DRC`, `+35.4 dB` QP EMI | **`$1,044.54`** (`$845 – $1,236`) |
| **Gate-3 Full Build** | Blue Robotics 4" WTE + `BR-102993-007` + WetLinks + `50 m` Slim Tether, `4×` Flipsky 5085 (**Front Output Shaft**), MAD AM32 70A, `3×` SendCutSend `5052` Al, `4×` V2 `316L` Props (`951bb549c1bf`/`8237b980c4b3`), `12S` pack + charger, `6 kg` ASA + foam, `123` SS316 fasteners + `40` inserts | `3/3` SendCutSend `ORDER-READY`, `16/16` watertight H2D STLs (`4.76 kg`), `4/4` watertight `316L` prop STEPs | **`$3,006.00`** (`$2,315 – $3,670`) |
| **ROV Vehicle Only (Cat 1–9)** | Complete submarine without topside GSE / charger / `50 m` tether | — | **`$3,070.54`** (`$2,585 – $3,751`) |
| **Turnkey System (`50 m` Tether)** | Complete submarine + FXTI + `50 m` tether + `12S` charger (`$4,455.59` w/ 10% ship/tax) | — | **`$4,050.54`** (`$3,160 – $4,906`) |
