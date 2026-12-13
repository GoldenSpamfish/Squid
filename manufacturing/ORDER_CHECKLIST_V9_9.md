# Project Squid V9.9 — Complete Pre-Order Fabrication & Vendor Checklist

> **Pre-Order Status:** Ready for staged purchasing (**Gate-2 Bench HITL** first, then **Gate-3 Full Build**).
> **Master Priced BOM CSV:** [`Squid_V9_9_Master_BOM.csv`](Squid_V9_9_Master_BOM.csv) (`54` line items · Gate-2 `~$1,045` · Gate-3 `~$3,006` · Turnkey 50 m Tether `~$4,051` · `~$4,456` w/ 10% ship/tax)
> **Build & Wiring Manual:** [`../docs/SQUID_V9_9_BUILD_MANUAL.md`](../docs/SQUID_V9_9_BUILD_MANUAL.md)
> **Machine-Readable SHA-256 Order Manifest:** [`V9_9_ORDER_MANIFEST.json`](V9_9_ORDER_MANIFEST.json)

---

## 1. Custom Fabrication Files (Upload-Ready Packs)

### A. JLCPCB — 4-Layer EMI-Hardened Carrier PDU v3.1 (`Gate-2`, `~$32` / 5 pcs)
- **Upload Folder:** [`pcb_pdu_v31/`](pcb_pdu_v31/)
  - **Gerbers ZIP:** [`Squid_Carrier_PDU_v31_JLCPCB_Gerbers.zip`](pcb_pdu_v31/Squid_Carrier_PDU_v31_JLCPCB_Gerbers.zip)
  - **BOM / Pick-and-Place:** [`Squid_Carrier_PDU_v3_BOM.csv`](pcb_pdu_v31/Squid_Carrier_PDU_v3_BOM.csv) · [`Squid_Carrier_PDU_v3_POS.csv`](pcb_pdu_v31/Squid_Carrier_PDU_v3_POS.csv) · [`squid_carrier_pdu_v3_bom_priced.csv`](pcb_pdu_v31/squid_carrier_pdu_v3_bom_priced.csv)
  - **Schematic PDF:** [`Squid_Carrier_PDU_v3_schematic.pdf`](pcb_pdu_v31/Squid_Carrier_PDU_v3_schematic.pdf)
- **JLCPCB Fab Settings:** `4 Layers` · `90.0 × 38.0 mm` · `1.6 mm` FR4 · Stackup **`JLC04161H-7628`** · `1 oz` outer / `0.5 oz` inner · **ENIG-RoHS** surface finish · Matte Black or Green soldermask · Verified `0 ERC / 0 DRC`, `+35.4 dB` CISPR 32 Class B EMI margin.
- **DigiKey / Mouser Components (`~$126` for 1 board + spares):** Order all 65 components per [`squid_carrier_pdu_v3_bom_priced.csv`](pcb_pdu_v31/squid_carrier_pdu_v3_bom_priced.csv), including **`U1` TRACO `THL 40-4812WI`**, **`U2` RECOM `RPM5.0-6.0`**, **`U3` TI `INA238AIDGSR`**, **`U4` TI `LM393DR`**, Würth magnetics (`744227`, `744777122`, `744777004`, `742792112`), **`Littelfuse 59140-1-S-02-A`** magnetic reed switch, and mating plugs/crimps for `J1–J9` (`Molex 43025-1200` 12P Micro-Fit, JST-SH/GH/XH, Amass XT30).

### B. SendCutSend — 3-Part Same-Lot `0.125"` (`3.175 mm`) `5052-H32` Marine Aluminum (`Gate-3`, `~$64` total)
- **Upload Folder:** [`sendcutsend/`](sendcutsend/) *(Order ALL 3 parts in ONE cart for automatic same-material lot pricing! ZERO DIY machining required!)*
  1. **Lower ESC Cooling Bracket (Qty `1`):** [`Rear_ESC_Bracket_V99_5052_0125in.step`](sendcutsend/Rear_ESC_Bracket_V99_5052_0125in.step) *(companion flat DXF: [`Rear_ESC_Bracket_V99_5052_0125in_flat.dxf`](sendcutsend/Rear_ESC_Bracket_V99_5052_0125in_flat.dxf) · `103.80 × 71.74 mm` flat · SHA-256 `38d9bd90aa31` · `ORDER-READY = True`)*
     - **Material:** `0.125"` (`3.175 mm`) **5052 Aluminum**
     - **Services:** **Bending (`1× 90°` bend, `R_in = 0.125"` / `3.175 mm`)** · **`0` taps** (all `6× Ø3.25 mm` holes are close-fit M3 clearance; clamped w/ `4×` low-profile DIN 439 M3 SS316 thin nuts under shelf!) · Standard deburring.
  2. **Upper ESC Cooling Bracket (Qty `1` — NEW V9.9!):** [`Rear_ESC_Bracket_Upper_V99_5052_0125in.step`](sendcutsend/Rear_ESC_Bracket_Upper_V99_5052_0125in.step) *(companion flat DXF: [`Rear_ESC_Bracket_Upper_V99_5052_0125in_flat.dxf`](sendcutsend/Rear_ESC_Bracket_Upper_V99_5052_0125in_flat.dxf) · `37.60 × 69.09 mm` flat · SHA-256 `561610423bd5` · `ORDER-READY = True`)*
     - **Material:** `0.125"` (`3.175 mm`) **5052 Aluminum**
     - **Services:** **Bending (`1× 90°` bend, `R_in = 0.125"` / `3.175 mm`)** · **`0` taps** (all `5× Ø3.25 mm` holes are close-fit M3 clearance!) · Standard deburring.
  3. **EndCap Anchor Ring (Qty `1`):** [`EndCap_Anchor_Ring_V99_5052_0125in.step`](sendcutsend/EndCap_Anchor_Ring_V99_5052_0125in.step) *(`119.58 × 119.59 mm` flat · SHA-256 `b61d342e33d4` · `ORDER-READY = True`)*
     - **Material:** `0.125"` (`3.175 mm`) **5052 Aluminum**
     - **Services:** Flat laser cut + **Tapping (`4× M4 × 0.7` on the `4× Ø3.41 mm` pilot holes ONLY; leave `6× Ø3.60 mm` M3 flange holes UN-TAPPED clearance!)** · Standard deburring.

### C. Form Now / JLC3DP — Custom Weight-Reduced `V2` `316L` SLM Propellers (`Gate-3`, `~$152` / set of 4)
- **Upload Folder:** [`propellers/`](propellers/)
  - **Qty `2` CW (`UR` & `LL`):** [`Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CW.step`](propellers/Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CW.step)
  - **Qty `2` CCW (`UL` & `LR`):** [`Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CCW.step`](propellers/Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CCW.step)
- **Fabrication Settings:** **316L Stainless Steel (SLM metal 3D print)** · Bead-blasted / tumbled smooth finish · Units **`mm`** (`Ø96.000 mm` OD, `R = 2.0 mm` rolling-ball root fillets, weight-reduced `181.5 g/prop` [`-20%` vs solid], CalculiX C3D10 FEA `SF = 11.7×` blade peak / `4.47×` M6 clamp web / `16.7×` fatigue, `f1_wet = 2,025 Hz`).
- **Receiving QC:** Confirm `Ø2.0 × 13.4 mm` cross-pin slot & `Ø8.0 / Ø6.1 mm` stepped bore slide cleanly onto the Flipsky 5085 Front-Output-Shaft (light `600`-grit deburr if SLM powder clings inside bore).

### D. Bambu Lab H2D — In-House ASA 3D Prints (`16` Unique STLs / `28` Total Pieces, `4.76 kg` ASA: `3.94 kg` Black + `0.82 kg` Orange)
- **Print Folder:** [`stl_v99/`](stl_v99/) *(ALL 16 STLs exported fine quality, verified watertight, 100% inside `300 × 320 × 320 mm` H2D build volume!)*
- **CRITICAL PRINT RULE:** Every **exterior wet hull part** MUST print **`100% SOLID` (6 walls + 100% rectilinear infill, `0.00 L` trapped infill air!)** so zero air voids can implode or waterlog at `40 m`. Only dry internal sled parts (`Sled_Aft`, `Sled_Fore`, `Battery_Front_Gate`) use gyroid infill!

| STL File (`stl_v99/`) | Qty | Filament | Infill Policy | Flat Bed Face |
|---|---:|---|---|---|
| `Squid_V99_Sled_Aft.stl` | 1 | Black ASA | `20%` gyroid, 4 walls | `X = 0.0` splice face |
| `Squid_V99_Sled_Fore.stl` | 1 | Black ASA | `20%` gyroid, 4 walls | `X = 0.0` splice face |
| `Squid_V99_Battery_Front_Gate.stl` | 1 | **Orange ASA** | `40%` gyroid, 4 walls | `X = +196.8` front face |
| `Squid_V99_XT90_Keeper_Clamp.stl` | 1 | **Orange ASA** | **`100%` SOLID** | `Y = -39.6` outer face |
| `Squid_V99_QuadShroud_Quadrant.stl` | **4** | Black ASA | **`100%` SOLID** | `X = -266.0` aft face |
| `Squid_V99_Spinner_NoseBackplate.stl` | **4** | Black ASA | **`100%` SOLID** | `X = -113.5` aft face |
| `Squid_V99_Motor_NoseCone.stl` | **4** | **Orange ASA** | **`100%` SOLID** | `X = -106.5` base face |
| `Squid_V99_Motor_AftSpinner.stl` | **4** | **Orange ASA** | **`100%` SOLID** | `X = -241.15` base face |
| `Squid_V99_ForeBlend_Aft_Lower.stl` | 1 | Black ASA | **`100%` SOLID** | `X = -198.0` aft face |
| `Squid_V99_ForeBlend_Nose_Lower.stl` | 1 | Black ASA | **`100%` SOLID** *(opt. HIPS)* | `X = -25.0` aft face |
| `Squid_V99_Tailboom_Mid_Lower.stl` | 1 | Black ASA | **`100%` SOLID** | `X = -266.0` fore face |
| `Squid_V99_ForeBlend_Aft_Upper.stl` | 1 | Black ASA | **`100%` SOLID** | `X = -198.0` aft face |
| `Squid_V99_ForeBlend_Nose_Upper.stl` | 1 | Black ASA | **`100%` SOLID** | `X = -25.0` aft face |
| `Squid_V99_Tailboom_Mid_Upper.stl` | 1 | Black ASA | **`100%` SOLID** | `X = -266.0` fore face |
| `Squid_V99_Nose_Bezel_Fairing.stl` | 1 | Black ASA | **`100%` SOLID** | `X = +176.0` aft face |
| `Squid_V99_Tailboom_Aft.stl` | 1 | **Orange ASA** | **`100%` SOLID** | `X = -465.0` fore face |

---

## 2. Staged COTS Shopping Checklists (Zero Wrong-SKU Traps!)

### GATE-2 BENCH HITL ORDER (`~$1,045` Expected — Test Avionics, BlueOS, Video & Tether First!)
- [ ] **JLCPCB:** `5×` Carrier PDU v3.1 4-layer ENIG PCBs (`$32`)
- [ ] **DigiKey / Mouser:** All 65 PDU v3.1 components + `J1–J9` mating plugs/crimps + `Littelfuse 59140-1-S-02-A` reed switch (`$134`)
- [ ] **GetFPV / PyroDrone:** `1×` **TBS Lucid H7** Flight Controller (`$80`) + `1×` `IST8310` I2C compass (`$16`)
- [ ] **PiShop / DigiKey:** `1×` **Raspberry Pi 5 (`4 GB`)** (`$80`) + **`1×` Official Raspberry Pi 5 Active Cooler (`SC1148`, `$6`)** + `64 GB` SanDisk Max Endurance microSD (`$14`)
- [ ] **Blue Robotics (Gate-2 Items):** `1×` `BR-100126` Low-Light HD USB Camera (`$125`) + `1×` `FATHOM-X-R2` ROV Board (`$145`) + `1×` `FXTI-R2` Topside Tether Box (`$260`) + `1×` `BAR30-SENSOR-R2-RP` (`$84`)
- [ ] **Amazon / Monoprice:** USB gamepad + slim `15 cm` Cat5e + USB-to-UART JST-GH `TELEM1` cable + `Ø12×5 mm` N52 magnet (`$69`)

### GATE-3 FULL BUILD ORDER (`~$3,006` Expected — Order After Gate-2 Bench HITL Passes!)
- [ ] **Blue Robotics (Gate-3 Subsea Hull & Tether — `~$1,095`):**
  - `1×` **`BR-100195-400`** 4" × 400 mm Anodized 6061-T6 Al Tube (`$160`)
  - `2×` **`BR-100665`** 4" O-Ring Locking Flange Assemblies (`$104`)
  - `1×` **`WTE4-DOME`** 4" Clear Optical Dome (`$55`)
  - `1×` **`BR-102993-007`** Stock 4" Aft Al Endcap (`8× M14 + 7× M10` — **ZERO machining!** `$76`)
  - `4×` **`WLP-M14-9.5MM-HC`** (`$72`) + `1×` **`WLP-M10-5.5MM-LC`** (`$16`) + `1×` **`WLP-M10-4.5MM-HC`** (`$16`) + `1×` **`VENT-M10-R2`** (`$14`)
  - `4×` **`WLP-M14-BLANK`** + `3×` **`WLP-M10-BLANK`** (`$61`)
  - `2.0 m` **`BR-CABLE-T500-BULK`** (`Ø9.0 mm` `12/3 PUR` bulk cable, `$24`) + `50 m` **`FATHOM-SLIM-TETHER`** (`Ø4.0 mm` 1-pair, `$250`)
  - `1×` **`LUMEN-R2-SINGLE`** (`$200`) + `2×` **`BR-101039`** 200 g SS316 Ballast Bars (`$28`) + `1×` **`WTE-VACUUM-PUMP-KIT`** (`$35`)
- [ ] **Flipsky / Xsteady (`~$380`):** `4×` **Flipsky 5085 Waterproof 140 KV — ⚠️ CRITICAL: SELECT "FRONT OUTPUT SHAFT" SKU (shaft & 3 phase wires exit SAME face, `Ø8 → M6×8` + `Ø2` cross-pin)!**
- [ ] **MAD Components (`~$143`):** `1×` **MAD AM32 70A 3–12S 4-in-1 Brushless ESC** (`40 × 43 mm` double-sided PCB + Rubycon `63 V 1000 µF` cap)
- [ ] **Form Now / JLC3DP (`~$152`):** `2× CW` + `2× CCW` `V2 316L` SLM propellers (Section 1C)
- [ ] **SendCutSend (`~$64`):** `3×` `0.125"` `5052-H32` Al parts in same-lot cart (Section 1B)
- [ ] **Battery, Charger & `100 A` Traction Harness (`~$716`):**
  - `1×` **ManiaX `MX6000-12-60`** Native 12S 6000 mAh 60C Stick LiPo (`310 × 54 × 44 mm`, `$240`) + `12S` balance charger/PSU (`$380`)
  - `1×` `XT90-S` anti-spark + `1×` `XT90` mated pairs, `100 A` Littelfuse `0498100.M` MIDI fuse + holder, `2.5 m` `8 AWG ETFE` (`M22759/16-8`), `14/18/20/24/26 AWG` silicone wire, `3M Scotchcast 2131` epoxy, `3:1` marine adhesive heatshrink (incl. `Ø18 mm` boots), M5 lugs (`$96`)
- [ ] **Filament, Buoyancy Foam & Thermal/Sealing Consumables (`~$292`):**
  - `5× 1 kg` Matte Black/Slate ASA + `1× 1 kg` Safety Orange ASA (`$156`)
  - `1×` **U.S. Composites `8 lb/ft³` 4-lb Pour Foam Kit** (`$36`) + penetrating marine epoxy sealer (`$24`)
  - `1×` **Gelid GP-Ultimate `15 W/m·K` `2.0 mm` soft silicone pad** (`120 × 120` or `2× 90 × 50 mm`, `$22`) + Noctua `NT-H1` paste + `1.5 mm` & `3.0 mm` closed-cell EPDM sheet (`$16`) + Molykote 111 + MG Chemicals 422C + Loctite 243 Blue (`$38`)
- [ ] **McMaster-Carr / BoltDepot / CNC Kitchen — `123` SS316 Fasteners + `40` Brass Inserts (`~$134`):**
  - **M6:** `4×` M6×20 hex coupling nuts (10 mm AF) · `4×` M6×16 SHCS · `4×` spare `Ø2.0 × 13.4 mm` SS316 dowel pins
  - **M5:** `4×` M5×20 SHCS · **`2×` M5×8 SS316 pin-nose spring plungers (`McMaster 84985A72`)**
  - **M4:** `16×` M4×14 ISO 7380 BH · `16×` M4×12 ISO 7380 BH · `4×` M4×8 SHCS · `6×` M4×14 SHCS · `8×` M4×16 SHCS · `10×` M4×18 SHCS · `8×` M4×22 SHCS
  - **M3:** `6×` M3×14 SHCS · **`4×` M3×16 ISO 7380 BH + `4×` M3 DIN 439 SS316 thin hex nuts (1.8 mm tall) + `8×` `2.5 mm` thick nylon washers (`Ø5–6 mm OD, Ø3.2 mm ID`)** · **`1×` M3×10 SHCS** · **`2×` `Ø5.0 × 15 mm` round Al FPV standoffs + `2×` M3×14 SS316 studs** · **`2×` DIN 464 High-Type Knurled `M3×28` (or `M3×30`) Stainless Thumbscrews** (`Ø12 mm` crown + `2×` small captive O-rings) · `4×` M3×18 SHCS · `2×` M3×12 SHCS · `6×` M3×8 SHCS
  - **M2.5 / M2:** `12×` M2.5×6 SHCS · `2×` M2.5×8 SHCS · `4×` M2×8 SHCS · `4 mm` Dyneema/Kellums tether grip
  - **Brass Inserts (`40` req + spares):** `16× M4×8.0` (`OD 5.4`) · `2× M4×6.0` (`OD 5.4`) · `2× M3×6.8` (`OD 4.0`) · `4× M3×4.0` (`OD 4.0`) · `12× M2.5×4.0` (`OD 3.4`) · `4× M2×4.8` (`OD 3.0`)
