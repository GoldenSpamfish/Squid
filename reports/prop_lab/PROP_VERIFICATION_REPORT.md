# Squid V9.6 Custom Propeller Verification & Material Trade Report (`Ka4_55_PD95`)

> **System:** Flipsky `5085 140 KV` Front-Output-Shaft · `Ø96.000 mm` Curved-Tip Kaplan Prop in `Ø100.0 mm` MARIN Kort 19A Shroud (`2.000 mm` uniform tip gap)  
> **Solvers:** Dyno-calibrated Kort-19A BEMT (`±4.7%` vs Flipsky 42V/48V dyno) + 3D CalculiX 2.21 `C3D10` FEA + Automated Seam/Duct-Clearance Gate

---

## 1. Executive Summary & Recommended Pick

**Recommended Production Build:** **Weight-Reduced JLC3DP SLM 316L Stainless Steel (`V2`)** — **`182 g/prop`** (`-20%` vs solid 316L), **~\$90** for the full 4-prop set (2 CW + 2 CCW), **zero galvanic corrosion** with SS316 motor shaft/pin, **true `R = 2.0 mm` rolling-ball blade-root fillets**, and **exact concentric `Ø96.00 mm` curved tips** (`+2.00 mm` uniform radial gap to the `Ø100.0 mm` Kort 19A wall).

| Verification Metric | Solid SLM 316L | **Weight-Reduced SLM 316L (Final)** | Gate / Spec | Status |
| :--- | :---: | :---: | :---: | :---: |
| Volume / Mass per Prop | `28.55 cm³` / `227 g` | **`22.84 cm³` / `182 g`** | Trim-safe | **PASS** |
| Est. JLC3DP 4× Set Cost | ~\$104 | **~\$90** | Low cost | **PASS** |
| Max Cylindrical Dia / Kort Duct Gap | — | **`Ø96.00 mm` (`+2.00 mm`)** | `<= Ø96.1 mm` | **PASS** |
| Exposed Root Cap / Pocket Stubs | — | **`0.00 mm²` / `0.00 mm²`** | `0.0 mm²` | **PASS** |
| Blade Root Fillet | None | **`R = 2.0 mm` rolling-ball `solid.fillet`** | 360° tangent | **PASS** |
| Blade Root Shock SF (`1.5× 50 A`) | `14.96×` | **`15.30×` (p99) / `11.68×` (peak)** | `>= 1.8×` | **PASS** |
| Ø2.0 mm Pin Hub / Spokes / M6 Web SF | `13.92×` / — / — | **`30.54×` / `19.60×` / `4.47×`** | `>= 1.8×` | **PASS** |
| Seawater 10⁷ Fatigue SF (Blade / Hub) | `16.22×` / `15.12×` | **`16.66×` / `35.36×`** | `>= 1.5×` | **PASS** |
| Tip Flex / Pitch Washout / $f_{1,\text{wet}}$ | `0.042 mm` / `-0.01°` / `2,183 Hz` | **`0.038 mm` / `-0.004°` / `2025 Hz`** | `> 340 Hz` | **PASS** |
| Thrust (`25 A` / `50 A` 48 V) | `194.1 N` / `312.2 N` | **`194.6 N` / `313.0 N`** | `>= 195 N` burst | **PASS** |
| Hydro Efficiency $\eta_0$ / 5 m Cav Margin | `69.9%` / `3.10×` | **`70.4%` (`74.2%` polished) / `3.79×`** | `>= 1.30×` cav | **PASS** |

- **Trim & Ballast Impact:** Adds `+617 g` submerged aft across 4 props → slide `~415 g` of existing keel lead forward `220 mm` for `0.0°` level static pitch (zero foam redesign).
- **Ø2.0 mm Cross-Drive Pin Check:** `108 MPa` steady (`50 A`) / `191 MPa` shock (`4.8 N·m`). Use Flipsky's hardened factory pin or an **ISO 8734 hardened A4 / 17-4PH dowel pin** (`SF = 2.41×` shock; avoid soft annealed 316 wire at `SF = 0.87×`).

### Weight-Reduced 316L Visual Inspection & 3D CalculiX FEA

![Post-Fix 6-Tile Macro Seam, R=2.0mm Rolling-Ball Fillet & Duct Fit Audit](seam_audit_after.png)

![Weight-Reduced SLM 316L CalculiX Stress & Cost Comparison](prop_316l_lw_fea.png)

---

## 2. Full 12-Material Form Now vs JLC3DP Trade Study (Solid Baseline Geometry)

Evaluated on `54,784` `C3D10` elements (`91,509` nodes) at `1.5× 50 A` peak shock (`292.5 N` rotor, `4.80 N·m`, `5,200 RPM`) + `25 A` seawater fatigue + Blevins submerged added-mass resonance vs `4× BPF` (`282 Hz`).

| Material (Vendor / Process) | Verdict | Blade SF | Ø2 Pin SF | SW Fat. SF | Tip Flex / Δβ | $f_{1,\text{wet}}$ | $\eta_0$ ($R_a$) | Mass | 4× Cost | Governing Note |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **SLM AlSi10Mg Aluminum** *(JLC3DP (JLCPCB))* | **PASS (COAT)** | `8.26×` | `7.73×` | `7.50×` | `0.12 mm` / `-0.04°` | `1733 Hz` | `69.9%` | `76 g` | \$96 | CAUTION: Anodic vs SS316 shaft/pin in saltwater! Requires Alodine/epoxy coat + freshwater rinse |
| **SLM TC4 Titanium (Ti6Al4V)** *(JLC3DP (JLCPCB))* | **PASS** | `29.86×` | `27.95×` | `36.90×` | `0.07 mm` / `-0.03°` | `1951 Hz` | `69.9%` | `126 g` | \$272 | Zero marine corrosion, galvanically compatible with SS316 |
| **SLM 316L Stainless Steel** *(JLC3DP (JLCPCB))* | **PASS** | `14.96×` | `13.92×` | `16.22×` | `0.04 mm` / `-0.01°` | `2183 Hz` | `69.9%` | `227 g` | \$104 | Noble match to SS316 shaft, Ø2 pin & M6 coupling nut (zero galvanic corrosion!) |
| **Rigid 10K Resin (Glass-Filled)** *(Form Now (Formlabs))* | **FAIL** | `2.18×` | `2.04×` | `1.70×` | `0.87 mm` / `-0.30°` | `690 Hz` | `73.8%` | `46 g` | \$168 | Blade shock SF 2.18x < 3.0x; Ø2 pin hub SF 2.04x < 3.0x; Brittle resin (1.7% elong -> kelp/impact shatter risk) |
| **SLS PA12-GF (Glass-Filled Nylon)** *(JLC3DP (JLCPCB))* | **FAIL** | `1.42×` | `1.34×` | `1.29×` | `3.14 mm` / `-1.08°` | `375 Hz` | `68.4%` | `35 g` | \$48 | Blade shock SF 1.42x < 2.4x; Ø2 pin hub SF 1.34x < 2.4x; Blade SW fatigue SF 1.29x < 1.5x; Pin hub SW fatigue SF 1.22x < 1.25x |
| **Nylon 11 CF Powder (Carbon-Filled)** *(Form Now (Formlabs))* | **FAIL** | `1.64×` | `1.51×` | `1.62×` | `2.09 mm` / `-0.80°` | `466 Hz` | `68.9%` | `30 g` | \$152 | Blade shock SF 1.64x < 2.2x; Ø2 pin hub SF 1.51x < 2.2x |
| **JLC SLA 8201 / C-UV 9400 Resin** *(JLC3DP (JLCPCB))* | **FAIL** | `1.03×` | `0.97×` | `0.67×` | `5.31 mm` / `-1.84°` | `290 Hz` | `73.8%` | `33 g` | \$18 | Blade shock SF 1.03x < 2.5x; Ø2 pin hub SF 0.97x < 2.5x; Blade SW fatigue SF 0.67x < 1.5x; Pin hub SW fatigue SF 0.63x < 1.25x; Submerged f1=290Hz near 4x BPF (282Hz) |
| **PA12-CF / PAHT-CF (FDM)** *(JLC3DP / Bambu H2D)* | **FAIL** | `0.97×` | `0.89×` | `0.75×` | `1.96 mm` / `-0.77°` | `477 Hz` | `66.8%` | `34 g` | \$12 | Blade shock SF 0.97x < 2.5x; Ø2 pin hub SF 0.89x < 2.5x; Blade SW fatigue SF 0.75x < 1.5x; Pin hub SW fatigue SF 0.69x < 1.25x |
| **HP MJF PA12 Nylon** *(JLC3DP (JLCPCB))* | **FAIL** | `1.15×` | `1.08×` | `1.04×` | `6.34 mm` / `-2.19°` | `269 Hz` | `69.3%` | `29 g` | \$34 | Blade shock SF 1.15x < 2.2x; Ø2 pin hub SF 1.08x < 2.2x; Blade SW fatigue SF 1.04x < 1.5x; Pin hub SW fatigue SF 0.99x < 1.25x; Submerged f1=269Hz near 4x BPF (282Hz) |
| **Tough 2000 Resin** *(Form Now (Formlabs))* | **FAIL** | `1.12×` | `1.05×` | `0.81×` | `4.87 mm` / `-1.68°` | `302 Hz` | `73.8%` | `34 g` | \$136 | Blade shock SF 1.12x < 2.2x; Ø2 pin hub SF 1.05x < 2.2x; Blade SW fatigue SF 0.81x < 1.5x; Pin hub SW fatigue SF 0.77x < 1.25x; Submerged f1=302Hz near 4x BPF (282Hz) |
| **Nylon 12 Powder (SLS)** *(Form Now (Formlabs))* | **FAIL** | `1.27×` | `1.20×` | `1.15×` | `5.84 mm` / `-2.02°` | `280 Hz` | `68.6%` | `29 g` | \$104 | Blade shock SF 1.27x < 2.2x; Ø2 pin hub SF 1.20x < 2.2x; Blade SW fatigue SF 1.15x < 1.5x; Pin hub SW fatigue SF 1.09x < 1.25x; Submerged f1=280Hz near 4x BPF (282Hz) |
| **Nylon 12 GF Powder (Glass-Filled)** *(Form Now (Formlabs))* | **FAIL** | `1.10×` | `1.04×` | `1.00×` | `3.59 mm` / `-1.24°` | `351 Hz` | `68.2%` | `35 g` | \$120 | Blade shock SF 1.10x < 2.5x; Ø2 pin hub SF 1.04x < 2.5x; Blade SW fatigue SF 1.00x < 1.5x; Pin hub SW fatigue SF 0.94x < 1.25x |

![Form Now vs JLC3DP Material Trade Matrix](prop_material_trade.png)

![CalculiX 3D FEA Stress, Deflection & Submerged Modal Spectrum](prop_fea_stress_map.png)

---

## 3. Hydrodynamic Calibration & Kort-19A Performance

![BEMT Dyno Calibration, Kort-19A Characteristics & Radial Loading](prop_hydro_curves.png)

---

## 4. Upload-Ready Manufacturing Files & Print Settings

- **Vendor / Material:** JLC3DP — **SLM 316L Stainless Steel** (order **2× CW + 2× CCW**, fore-face-down orientation so all 4 aft lightening pockets open upward with zero internal supports or trapped powder; standard bead blast).
- **Post-Processing:** Lightly deburr `Ø8.16 mm` bore & `Ø2.15 mm` pin cradle with 400-grit; wet-sand blade faces `400 → 600 → 1000 grit` for `+3.8%` free efficiency (`70.4% → 74.2%`).
- **CW (2×):** `manufacturing/propellers/Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CW.step` (`.stl`)
- **CCW (2×):** `manufacturing/propellers/Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CCW.step` (`.stl`)

---

## 5. 3D OpenFOAM RANS CFD Verification (Ducted `V2` Prop + Whole Squid V9.6 ROV)

### 5.1 Ducted `V2` Propeller 3D MRF CFD (`Ø96 mm` Prop in `Ø100 mm` MARIN Kort 19A Shroud)

Solved with OpenFOAM v2606 steady RANS (`simpleFoam` + `kOmegaSST` + Moving Reference Frame at `3600 RPM`, `U∞ = 3.50 m/s`, `J = 0.608`, `236,819` cells).

| 3D OpenFOAM MRF Metric (Upgraded `02_quad_shroud_module.sc`) | Before (Flat Hub) | **After (25.8° Cone + Trimmed Vanes)** | Notes |
| :--- | :---: | :---: | :--- |
| Blade-to-Stator Axial Clearance (`r = 24–30 mm`) | `-0.28 mm` (rub) | **`+5.23 mm`** | `+1.00 mm` hub labyrinth gap, `0` asm interferences |
| Motor Hub Aft Pressure Force (`r < 26 mm`) | `-54.3 N` (suction drag) | **`+2.69 N`** | Flat `-30 kPa` suction cavity completely eliminated! |
| MARIN Kort 19A Ring Thrust (`r = 49.5–56 mm`) | `+5.8 N` | **`+6.49 N`** | Positive nozzle lip thrust |
| Duct Exit Jet Velocity (`X = -250 mm`) / Shaft Power | `4.25 m/s` / `800 W` | **`5.43 m/s` / `572 W`** | `+28%` faster exit jet at `-28%` shaft power (`3,600 RPM`) |
| Prop + Kort Ring Thrust (`3,600 RPM`, `U∞ = 3.50 m/s`) | `147.5 N` (choked) | **`71.9 N`** | `4× = 288 N` vs `102.9 N` whole-ROV drag (`2.8×` margin at `~12 A/48 V`) |
| Min Blade Pressure / 5 m Cavitation Margin | `-84.8 kPa` / `1.76×` | **`-78.7 kPa` / `1.89×`** | Improved cavitation margin |

![Upgraded Conical Motor Hub & Trimmed Stator Vanes CAD Cutaway](shroud_cone_fix_closeup.png)

![Ducted V2 Propeller 3D MRF Surface Pressure & Helical Streamlines](cfd_prop_mrf_3d_hero.png)

![Ducted V2 Propeller Axial Mid-Plane Velocity & Pressure Slices](cfd_prop_mrf_slices.png)

### 5.2 Whole Squid V9.6 ROV 3D External RANS CFD (`U∞ = 3.50 m/s`)

Full assembled `cad/asm_squid_rov.sc` wetted geometry (`7` hull body groups with shrunk `Ø100 mm` Kort 19A ducts, Flipsky 5085 pods, recessed chin Lumen beam channel, flush belly ballast, ForeBlend fairings, and Tailboom; `190,769` cells, `Re = 3.20M`, drag oscillation `0.01%`).

| Whole-ROV 3D RANS Metric | V9.6 Value | Notes |
| :--- | :---: | :--- |
| Total Drag Force (`Fd` @ `3.50 m/s`) | **`102.92 N`** | Open unpowered Kort 19A ducts |
| Pressure (Form) / Viscous (Skin) Drag | **`93.46 N` (`91%`)** / **`9.47 N` (`9%`)** | Streamlined form-drag balance |
| STL Frontal Area `A` / Drag Coeff `Cd` | **`487.3 cm²`** / **`0.336`** | `Cd·A = 163.9 cm²` |

![Squid V9.6 Whole-ROV 3D Surface Cp & 64 RK4 Velocity Streamlines](cfd_rov_v96_3d_hero.png)

![Squid V9.6 Centerline & 45° Thruster-Plane Slices + Component Drag Breakdown](cfd_rov_v96_slices.png)
