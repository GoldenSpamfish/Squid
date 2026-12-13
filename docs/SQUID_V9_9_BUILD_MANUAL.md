# Project Squid V9.9 — Exhaustive IKEA-Level Build, Wiring & Verification Manual

> **Built to catch errors before you turn a screw:** Every single phase leads with a live V9.9 CAD plate (exploded stackups, section cutaways, 15-port endcap map, dual-plate ESC sandwich, and full internal/external wire lanes), followed by the **exact install order** and a **complete 54-wire, 9-connector, 40-insert, 123-fastener master schedule**.
>
> **CAD Baseline:** [`asm_squid_rov.sc`](../cad/asm_squid_rov.sc) (`313` bodies · `0` errors · `0` B-Rep interferences across `1,698` pairs · `0 FAIL` 3D thin-wall/knife-edge audit · `6/6` watertight foam bays = `3.53 L`)

---

## 0. Master Overview & Mandatory 8-Phase Install Order

![Plate 01 — V9.9 Architecture & 8-Phase Install Order](img/v99_manual/plate_01_inventory_order_map.png)

### Four Non-Negotiable Golden Rules (Read Before Starting)
1. **NO LOCTITE ON ASA OR ACRYLIC — EVER:** Loctite 243 Blue goes **ONLY** on metal-to-metal threads (`Flipsky M4 motor cans`, `M6×20 coupling nuts`, `M6×16 aft spinner`, `EndCap_Anchor_Ring M3×14 & M4×8`, `ESC bracket M3 flange screws/standoffs`). Wipe away any squeeze-out before touching ASA plastic or the clear dome!
2. **DEPIN `J3 Pin 1 (VBAT)` BEFORE PLUGGING IN THE FLIGHT CONTROLLER:** The TBS Lucid H7 FC is **8S max**; the battery is **12S (`50.4 V`)**. Carrier PDU v3.1 leaves `J3 Pin 1 = NC` on the PCB, AND you MUST physically remove/depin the VBAT wire from both the MAD ESC's 8-pin JST-SH pigtail and the `J3 → FC` harness. The FC receives clean regulated **`12.0 V`** exclusively from **`PDU J4`**.
3. **SOLDER ALL 12 ESC PHASE PADS & PLUG BOTTOM JST-SH *BEFORE* BOLTING THE UPPER ESC PLATE:** Once `Rear_ESC_Bracket_Upper` is torqued down, the ESC MOSFETs and lower JST-SH header are sandwiched shut. Always complete all ESC soldering and bottom JST-SH mating on the Lower Plate first.
4. **VACUUM-TEST THE DRY TUBE (`-10 inHg` FOR 15 MIN) *BEFORE* POURING FOAM OR CLOSING THE HULL:** Finding a pinched O-ring or leaky WetLink penetrator takes 2 minutes on the bare tube and 45 minutes after the clamshells are bolted on.

### Quick Vehicle Reference Specs (V9.9 Verified)
| Parameter | Value | Notes |
|---|---|---|
| **Envelope / Dry Mass** | `960 mm LOA × Ø296 mm` · **`13.62 kg` dry** | Convex `R_max = 98.0 mm`, `Cd = 0.300` (`Cd·A = 0.01361 m²` 793k-cell OpenFOAM) |
| **Saltwater Trim (`1025 kg/m³`)** | **`+0.211 kg` positive** · `BG_z = +12.5 mm` · `+7.4°` | `2×` flush belly `BR-101039` (`191 g` ea) in `ForeBlend_Aft_Lower` (`X = -140, -76`) |
| **Freshwater Trim (`1000 kg/m³`)** | **`+0.034 kg` positive** | Remove `1×` belly ballast bar (`X = -76`), keep `1×` bar (`X = -140`) |
| **Thermal Margin (`22°C` SW)** | ESC **`53.1°C`** cruise / **`109.2°C`** `40 W` cont sprint | Dual `0.125"` 5052 Al plates (`49%/51%`, `R_par = 1.88 K/W`) + Pi 5 `SC1148` (`43.7°C` CPU) |
| **Dome Camera Optics** | **`0.0%` radial distortion** · `80.0°` UW H-FOV | `BR-100126` entrance pupil dead-center at `X = +218.0 mm` dome center of curvature |
| **Power & Propulsion** | `12S` `6000 mAh` (`266 Wh`) · `4× Flipsky 5085 140 KV` | Custom `V2 316L` `Ka4-55 P/D=0.95` `Ø96 mm` props (`2× CW` + `2× CCW`), `95 A` bus cap |

---

## Phase 1 — Bench Avionics Smoke-Test, Firmware & `40×` Brass Heat-Set Inserts

![Plate 02 — Exact 40x Brass Heat-Set Insert Map](img/v99_manual/plate_02_heatset_inserts_map.png)

### 1.1 Pre-Assembly Bench Electronics Gate (Do This Before Mounting Anything!)
1. **Inspect & Smoke-Test Carrier PDU v3.1 (`90 × 38 mm` 4-layer ENIG):**
   - Confirm **`F1` (`5 A` mini blade fuse)** is inserted and **`R18` (`0 Ω` star tie)** is populated.
   - Connect a current-limited bench PSU (`44.4 V`, `0.3 A` limit) to **`J1` (`XT30`)**:
     - Verify `LED1` (Red 12S), `LED2` (Blue 12V), and `LED3` (Green 5V) illuminate.
     - Measure **`J4` = `12.0 V ± 0.2 V`**, **`J6` = `5.05 V ± 0.1 V`**, **`J3 Pin 1` = `0.00 V` (OPEN / NC)**.
   - **Test Magnetic Reed Hard-Reset (`J9`):** Short `J9 Pin 1` to `J9 Pin 2` (or plug in the Littelfuse `59140-1-S-02-A` and hold the `N52` magnet against it). Both `LED2` (12V) and `LED3` (5V) MUST drop immediately to `0.0 V`, then cleanly power back up when the magnet is removed!
2. **Pre-Flash Firmware & Verify I2C Bus (`Bus 1` — Zero Address Collisions):**
   - Flash **ArduSub `4.7.3`** onto TBS Lucid H7 via USB-C; copy [`firmware/ardusub/squid_control.lua`](../firmware/ardusub/squid_control.lua) to `APM/scripts/` on the microSD card and enable `SCR_ENABLE = 1`, `SERVO1..4_FUNCTION = 94..97`, `BRD_SAFETY_DEFLT = 0`.
   - Flash **BlueOS** onto the `64 GB` SanDisk Max Endurance microSD for the Raspberry Pi 5.
   - Confirm all 3 I2C1 devices enumerate on bench without conflict: **`0x40`** (`INA238` on PDU `J8`), **`0x76`** (`Bar30 MS5837`), **`0x0E`** (`IST8310` external compass).
   - Connect **MAD AM32 70A 4-in-1 ESC** on bench (`12S` current-limited, NO props) to verify **AM32 bidirectional 3D** firmware (`1100–1900 µs`, `1500 µs` stop), `24 A/motor` current limit (keeps quad under `95 A` bus cap), and ESC telemetry enabled.

### 1.2 Press All `40×` Brass Heat-Set Inserts (Soldering Iron `235–250°C` for ASA)
Press inserts straight in until **`0.25 mm` recessed below flush** (do NOT leave proud burrs on mating seams; trim any melt lip cleanly with a flush cutter or countersink):

| Printed Part | Qty | Insert Size (OD × L) | Exact Locations | Fastener Mate |
|---|---:|---|---|---|
| `QuadShroud_Quadrant` (×4) | **8** | `M4 × 8.0` (`Ø5.4`) | `2` per quad in fore mortise tenons (`X = -189`) | `8× M4×16` radial ForeBlk |
| `ForeBlend_Aft_Lower` | **4** | `M4 × 8.0` (`Ø5.4`) | Top-entry `Z = 0` seam (`X = -52, -32`, `Y = ±68.0`) | `4× M4×18` top-entry clamshell |
| `ForeBlend_Aft_Lower` | **2** | `M4 × 6.0` (`Ø5.4`) | Flush belly ballast ceiling (`X = -140, -76`, `Y = 0`) | `2× M4×14` ballast bars |
| `ForeBlend_Nose_Lower` | **4** | `M4 × 8.0` (`Ø5.4`) | Top-entry `Z = 0` seam (`X = +10, Y = ±67.5`; `X = +112, Y = ±65.0`) | `4× M4×18` top-entry clamshell |
| `Sled_Aft` | **4** | `M2.5 × 4.0` (`Ø3.4`) | Carrier PDU v3.1 rails (`X = -82.5, -26.5`; `Y = +26.3, -4.3`) | `4× M2.5×6` PDU mount |
| `Sled_Fore` | **4** | `M2.5 × 4.0` (`Ø3.4`) | Fathom-X rails (`X = +6.0, +32.0`; `Y = ±18.0`) | `4× M2.5×6` Fathom-X |
| `Sled_Fore` | **4** | `M2.5 × 4.0` (`Ø3.4`) | Raspberry Pi 5 rails (`X = +72.5, +130.5`; `Y = ±24.5`) | `4× M2.5×6` Pi 5 |
| `Sled_Fore` | **4** | `M3 × 4.0` (`Ø4.0`) | Front Lucid H7 FC rails (`X = +140.75, +171.25`; `Y = ±15.25`) | `4× M3×8` Lucid H7 FC |
| `Sled_Fore` | **2** | `M3 × 6.8` (`Ø4.0`) | Front lower 6-o'clock gate boss (`X = +174.5, Y = ±13.0, Z = -33.0`) | `2× DIN 464 M3×28` thumbscrews |
| `Battery_Front_Gate` | **4** | `M2 × 4.8` (`Ø3.0`) | Front face (`X = +196.8, Y = ±14.0, Z = ±14.0`) | `4× M2×8` BR-100126 camera |
| **TOTAL** | **40** | — | *All other joints (`Sled splice`, `XT90 clamp`, `Reed`, `Tailboom`) are direct-thread!* | — |

---

## Phase 2 — Dual SendCutSend `5052-H32` Aluminum ESC Cooling Sandwich

![Plate 03 — Dual-Plate ESC Cooling Sandwich & Soldering Sequence](img/v99_manual/plate_03_dual_esc_sandwich.png)

> **STOP & CHECK ORDER:** Follow steps 2.1 → 2.6 in **exact order**! Once `Rear_ESC_Bracket_Upper` is installed in Step 2.6, the phase pads sit `1.45 mm` clear alongside the plates and the bottom JST-SH plug is enclosed beneath the ESC.

### Exact Install & Soldering Sequence
1. **Step 2.1 — Prep Stock Aft Locking Flange (`BR-100665`) + Lower ESC Bracket (`Rear_ESC_Bracket`):**
   - Clean the inner flat face of the stock Blue Robotics `BR-100665` aft locking flange and the vertical rear face of `Rear_ESC_Bracket` (`0.125"` `5052-H32`, `6× Ø3.25 mm` close-fit M3 clearance holes — zero tapping!) with IPA.
   - Apply a thin, even film of **Noctua NT-H1 thermal paste** to both mating vertical ears of `Rear_ESC_Bracket` (`Y = ±47.0, Z = 0.0`).
   - Thread **`2× M3×14` SS316 set-screw studs** (`Loctite 243` blue) into Blue Robotics' **factory `Ø94 mm` M3 holes at `(Y = ±47.0, Z = 0.0)`**, slide `Rear_ESC_Bracket` onto the studs, and torque down the **`2× Ø5.0 × 15 mm` round Al FPV drawer-guide standoffs** (`1.0 N·m`)! *(These two standoffs simultaneously clamp the lower heatsink metal-to-metal AND project `+15 mm` forward as your zero-machining slide-out drawer alignment pins!)*
2. **Step 2.2 — Cut `4×` Identical `12–15 W/m·K` Silicone Thermal Pad Strips:**
   - Using a sharp hobby knife and steel ruler on `2.0 mm` soft silicone sheet (`Gelid GP-Ultimate` or `Fujipoly XR-m`), cut **4 identical strips**: **`36.0 mm long × 9.3 mm wide`** (optional `2.0 mm` corner tabs out to `11.3 mm` at the M3 screw holes — see exact template on Plate 03!).
   - Punch `2× Ø3.0 mm` locator holes per strip at `30.5 mm` pitch (`±15.25 mm` from center).
   - **Verify:** Each strip covers all `6` MOSFETs in its bank while stopping **`1.65 mm` inboard of all 12 gold edge phase pads** and staying completely clear of the center MCU/MLCCs, bottom JST-SH, and top `330` inductor!
3. **Step 2.3 — Seat Lower Pads, `4×` Nylon Compression-Stop Washers & MAD AM32 ESC:**
   - Place **`4×` nylon `2.5 mm` thick insulating washers (`Ø5–6 mm OD, Ø3.2 mm ID`)** onto the 4 close-fit `Ø3.25 mm` M3 clearance holes on `Rear_ESC_Bracket` (these act as hard mechanical stops so clamping compresses the `2.0 mm` silicone pads to **exact `1.50 mm` (`25%`)** without ever crushing MOSFET packages or shorting corner ground vias!).
   - Lay **`2×` lower silicone pad strips** (`ESC_ThermalPad_Lo_P` & `Lo_N`) onto `Rear_ESC_Bracket`, then set the **MAD AM32 70A ESC** squarely on top (`front BAT+/GND tab facing +X forward toward the sled`, `bottom 8-pin JST-SH aligned cleanly over the Lower Plate front U-notch`).
4. **Step 2.4 — SOLDER ALL `14` ESC POWER/PHASE WIRES & `63 V 1000 µF` CAP NOW (BEFORE UPPER PLATE!):**
   - Pre-tin all `12` gold edge pads (`±Y` sides) and front `BAT+` / `GND` pads (`+X` nose) using `63/37` leaded or SAC305 rosin-core solder at `380–400°C` (wide chisel tip).
   - **Solder the included `Rubycon 63 V 1000 µF` low-ESR capacitor** directly across the front `BAT+` / `GND` tabs with leads trimmed **`≤ 8 mm`** (double-check `-` stripe to `GND`!).
   - **Solder the `2× 8 AWG ETFE` Aft Service Arches** (pre-cut to exact lengths in Section 5: **`278 mm` Red** on `BAT+` at `-Y` side of tab, **`362 mm` Black** on `GND` at `+Y` side of tab; route straight upward clearing the front edge of the Upper Plate by `5 mm`).
   - **Solder all `12× 14 AWG` Internal Motor Phase Leads** (pre-stripped `4 mm`, tinned, pre-labeled `UR/LR/UL/LL A/B/C`) directly onto their exact edge pads — **pointing strictly OUTBOARD (`±Y`)** so ZERO wire insulation ever enters the `|Y| ≤ 15.8 mm` cooling plate zone:
     - **Starboard `+Y` Edge (`6` pads, aft → fore):**
       - `M2` (**UR Motor**, `Tier 1 Z = +25.2`): `A` (`X = -159.2`, Cut `55 mm`) · `B` (`X = -154.8`, Cut `65 mm`) · `C` (`X = -150.5`, Cut `70 mm`)
       - `M1` (**LR Motor**, `Tier 2 Z = +29.4`): `A` (`X = -145.6`, Cut `155 mm`) · `B` (`X = -141.6`, Cut `165 mm`) · `C` (`X = -137.85`, Cut `170 mm`)
     - **Port `-Y` Edge (`6` pads, aft → fore):**
       - `M4` (**UL Motor**, `Tier 1 Z = +25.2`): `A` (`X = -159.2`, Cut `55 mm`) · `B` (`X = -154.8`, Cut `65 mm`) · `C` (`X = -150.5`, Cut `70 mm`)
       - `M3` (**LL Motor**, `Tier 2 Z = +29.4`): `A` (`X = -145.6`, Cut `155 mm`) · `B` (`X = -141.6`, Cut `165 mm`) · `C` (`X = -137.85`, Cut `170 mm`)
   - *(Tip: Keep solder joints low-profile `< 1.8 mm` tall and wash all flux residue with IPA!)*
5. **Step 2.5 — Plug Bottom `8-Pin JST-SH` DShot/Telemetry Harness (`Wire_IntESC_DShot`):**
   - **FIRST:** Depin and remove the **VBAT** pin from the MAD ESC's 8-pin JST-SH cable! Keep ONLY `6` wires (`GND`, `M1`, `M2`, `M3`, `M4`, `ESC_TELEM`, cut `270 mm` long).
   - Plug the 8-pin JST-SH firmly into the underside of the MAD ESC right through the Lower Plate's front U-notch, and sweep the bundle smoothly toward starboard (`+Y = +15.7 mm`) clear of the `8 AWG` service arches.
6. **Step 2.6 — Close the Upper Cooling Plate (`Rear_ESC_Bracket_Upper`) & Continuity-Check:**
   - Place **`2×` upper silicone pad strips** (`ESC_ThermalPad_Up_P` & `Up_N`) and **`4×` upper `2.5 mm` nylon washers** onto the top corners of the ESC.
   - Apply a thin film of Noctua NT-H1 thermal paste to the upper vertical flange face of `Rear_ESC_Bracket_Upper` (`Y = 0, Z = +47.0`).
   - Lower `Rear_ESC_Bracket_Upper` straight down over the ESC (confirm its front U-notch clears the top `330` inductor cleanly!).
   - Start all **`4× M3×16` ISO 7380 button-head screws** (`Screw_ESC_M3_1..4`) through the Upper Plate + nylon washers + ESC + lower washers + Lower Plate and thread **`4× M3` DIN 439 SS316 thin hex nuts (`1.8 mm` tall, Loctite 243)** underneath the Lower Plate (clears `Sled_Aft` below by `0.7 mm`!), AND start **`1× M3×10` SHCS (`Loctite 243`)** into Blue Robotics' **factory top-center `(0, +47.0)` M3 hole** on `BR-100665`.
   - Torque the `4× M3×16` BH + thin nuts evenly in a cross pattern (`0.55 N·m` snug — do NOT crush past the nylon stops!), then torque the top `(0, +47)` M3×10 flange screw (`1.0 N·m`).
   - **MANDATORY MULTIMETER CHECK:** Verify **OPEN CIRCUIT (`> 1 MΩ`)** between **BOTH** aluminum brackets and `BAT+`, `GND`, and ALL `12` phase pads before moving to Phase 3!

---

## Phase 3 — Stock `BR-102993-007` 15-Port Endcap & Rear-Bay Internal Wire Routing

![Plate 04 — 15-Port Endcap Map & Rear-Bay Internal Wire Routing](img/v99_manual/plate_04_endcap_15port_and_rear_wires.png)

### 3.1 Populate All `15` Ports on Stock `BR-102993-007` (ZERO Drilling / ZERO Machining!)
Lightly coat every penetrator O-ring with **Molykote 111** (hair-thin sheen only, zero grit!), torque bulkhead nuts to `1.5 N·m` (M10) / `2.5 N·m` (M14), and verify every port against Plate 04A (**viewed looking AFT from inside the dry tube**, `+Y` starboard right, `+Z` up):

| Port `(Y, Z)` mm | Thread | Hardware Installed | Internal Wire Termination |
|---|---|---|---|
| `(+26.97, +24.27)` | `M14` | `WLP-M14-9.5MM-HC` (**UR Motor**) | `3× 14 AWG` straight along `Tier 1 (Z = +25.2)` → ESC `+Y` aft **`M2`** pads |
| `(-26.97, +24.27)` | `M14` | `WLP-M14-9.5MM-HC` (**UL Motor**) | `3× 14 AWG` straight along `Tier 1 (Z = +25.2)` → ESC `-Y` aft **`M4`** pads |
| `(+30.28, -19.99)` | `M14` | `WLP-M14-9.5MM-HC` (**LR Motor**) | `3× 14 AWG` nested risers (`X=-197.5/-193/-188.5`) → `Tier 2 (Z = +29.4)` → ESC `+Y` fore **`M1`** |
| `(-30.28, -19.99)` | `M14` | `WLP-M14-9.5MM-HC` (**LL Motor**) | `3× 14 AWG` nested risers (`X=-197.5/-193/-188.5`) → `Tier 2 (Z = +29.4)` → ESC `-Y` fore **`M3`** |
| `(+9.72, +37.03)` | `M10` | `WLP-M10-5.5MM-LC` (**Lumen R2**) | `3` wires (`+12V`, `GND`, `PWM`) hug `+Y` outside Upper Plate → `PDU J2` pins `10, 11, 12` |
| `(0.00, +20.18)` | `M10` | `WLP-M10-4.5MM-HC` (**Fathom Slim**) | `1` UTP pair (`26 AWG`) hugs `+Y` outside Upper Plate → `PDU J2` pins `6, 5` (`TETHER_P/N`) |
| `(+9.72, -12.58)` | `M10` | **Blue Robotics Bar30 (`0x76`)** | `4`-wire I2C pigtail → spliced/daisy-chained onto FC `I2C1` (`PDU J8` bus, `3.3V/SCL/SDA/GND`) |
| `(-9.72, -12.58)` | `M10` | **`VENT-M10-R2` Vacuum Plug** | No internal wires (pre-dive `-10 inHg` vacuum test port!) |
| `4× M14 + 3× M10` | `M14/M10` | **`4× WLP-M14-BLANK` + `3× WLP-M10-BLANK`** | Seals all `7` spare ports (ready for future DVL/sonar/gripper!) |

### 3.2 Exact Rear-Bay Routing Order (Prevents Crossed Bundles!)
1. **Install the `7` Blank Plugs + `VENT-M10-R2` + `Bar30` FIRST** while the endcap is wide open.
2. **Thread the `4×` Motor `12/3 PUR` Whips** (pre-assembled with `WLP-M14-9.5MM-HC` glands — leave `160 mm` stripped inner `12 AWG` tails on the dry side for LR/LL, `75 mm` for UR/UL, OR solder the dry-side `14 AWG` silicone leads directly into the stripped `12 AWG` PUR conductors with staggered 3:1 adhesive heatshrink right behind the endcap!).
   - **CRITICAL:** Route **LR (`+Y`)** & **LL (`-Y`)** `Tier 2` risers FIRST (hugging `Y = ±16.5 mm` vertically right behind the Lower Bracket from `Z = -19.5` up to `Z = +29.4`, staggered aft-to-fore `C @ -197.5`, `B @ -193.0`, `A @ -188.5`), then route **UR (`+Y`)** & **UL (`-Y`)** straight horizontally at `Tier 1 (Z = +25.2)` right underneath them! **Zero wires cross; zero wires touch either aluminum cooling plate.**
3. **Terminate the `2` Quick-Disconnect Sled Umbilical Plugs (Enables 5-Min Sled Removal!):**
   - Crimp/solder the **female half of the Aft Service `XT90`** onto the two `8 AWG` ESC service arches (`Cable_12S_SplitLoop_Red` & `Blk`).
   - Crimp the **Molex Micro-Fit 3.0 `12-Pin` Receptacle (`43025-1200`)** matching **Carrier PDU v3.1 `J2`** pin-for-pin:
     - `Pin 6 = TETHER_P` · `Pin 5 = TETHER_N` · `Pin 4 = GND (shield)` · `Pin 3 = DSHOT_M1 (LR)` · `Pin 2 = DSHOT_M2 (UR)` · `Pin 1 = DSHOT_M3 (LL)`
     - `Pin 7 = DSHOT_M4 (UL)` · `Pin 8 = ESC_TELEM` · `Pin 9 = ESC GND` · `Pin 10 = LUMEN +12V` · `Pin 11 = LUMEN GND` · `Pin 12 = LUMEN_PWM`

---

## Phase 4 — Internal Sled Assembly, Pi 5 Active Cooler & Complete Bench Harness

![Plate 05 — Sled Layout, Pi 5 Active Cooler & Signal Looms](img/v99_manual/plate_05_sled_avionics_and_pi_cooler.png)

![Plate 06 — 100A Drop-In Traction Harness, Clamped XT90-S & Dome Camera](img/v99_manual/plate_06_traction_power_and_battery_gate.png)

### 4.1 Splice `Sled_Aft` + `Sled_Fore` & Mount All `5` Internal Modules
1. Mate `Sled_Fore` to `Sled_Aft` flush at `X = 0.0 mm` and drive **`4× M3×18` SHCS** (direct-thread, NO Loctite!) through the two outer side wrench slots (`Y = ±40.2, Z = +7.5`) and two lower keel wrench slots (`Y = ±14.0, Z = -39.2`).
2. **Mount the `4` Deck Boards (`Aft → Fore` — Option-A Minimum-Crossing Order):**
   - **Carrier PDU v3.1 (`X = -102..-12`):** `4× M2.5×6` SHCS into `Sled_Aft` brass inserts (`J1/J2` facing `-X` aft; `J3/J5/J6` facing `+X` fore!).
   - **Fathom-X PLC (`X = +3..+35`, rotated `90°`):** `4× M2.5×6` SHCS into `Sled_Fore` (RJ45 facing `+X` straight at Pi 5 RJ45!).
   - **Raspberry Pi 5 (`X = +49..+134`) + Official Active Cooler (`SC1148`):**
     - First peel thermal-pad liners on the **`SC1148` Active Cooler**, press both white spring-loaded push-pins cleanly through the Pi 5's `Ø3.0 mm` cooler mounting holes until they click, and plug its 4-pin PWM fan lead into the Pi 5 **`FAN`** header!
     - Bolt the Pi 5 to `Sled_Fore` with `4× M2.5×6` SHCS (RJ45 & USB ports facing `-X` aft toward Fathom-X!).
   - **TBS Lucid H7 Flight Controller (`X = +138..+174`):** Bolt at the **VERY FRONT** of `Sled_Fore` with `4× M3×8` SHCS + silicone grommets (**USB-C port & microSD slot facing `+X` straight forward into the wide-open `12-o'clock` dome tunnel!**).
   - **External `IST8310` Compass (`0x0E`):** Stick with non-magnetic `3M VHB` tape on `Sled_Fore` forward bay (`+160, +26`) aligned arrow-forward (`+X`).
3. **Mount Starboard Reed Switch (`Littelfuse 59140-1-S-02-A`):**
   - Bolt onto `Sled_Fore`'s starboard (`+Y`, `2:30` o'clock) cantilever arm (`X = +205, +219, Z = +15.5`) using **`2× M3×8` SHCS** (direct-thread). Route its `300 mm` integral leads (trim to `270 mm`, crimp 2-pin JST-GH) straight aft along `+Y` (`Z = +25.4`) into **`PDU J9`**!

### 4.2 Build the Off-Board `100 A` Traction Harness *ON THE BENCH* & Drop In Sideways!
> **Zero Trapped Connectors:** Because `Sled_Fore`'s `-Y` channel and `Sled_Aft`'s deck U-notches (`X = -18` and `-58`) are **100% open-sided**, solder the ENTIRE `8 AWG` traction harness on your bench first, inspect every joint, then drop it sideways into the sled!
1. Solder the **sled-side Amass `XT90-S` (Anti-Spark)** onto:
   - **Red `+` (`8 AWG ETFE`, Cut `240 mm`):** `XT90-S (+)` → M5 copper ring lug → **`100 A` MIDI Fuse Input Stud** (`X = -28`), then **`8 AWG` Red Bridge (Cut `25 mm` lug-to-lug)** from MIDI Output Stud (`X = -60`) → **Aft Service `XT90 (+)`**.
   - **Black `-` (`8 AWG ETFE`, Cut `290 mm`):** `XT90-S (-)` → **Aft Service `XT90 (-)`**.
2. **Tap the `20 AWG` Low-Current PDU Feed (`< 1.2 A`) onto `J1` (`XT30`):**
   - Double-sleeve **`Wire_12S_PDUTap_Pos` (`20 AWG` Red, Cut `90 mm`)** from the `100 A` MIDI output stud (`+`) and **`Wire_12S_PDUTap_Neg` (`20 AWG` Black, Cut `105 mm`)** from the `Aft XT90 (-)` lug → crimp/solder **`XT30` plug** → mate into **`PDU J1`**.
3. **Drop Harness into `-Y` Open Channel & Lock `XT90-S`:**
   - Seat the `XT90-S` center lip firmly into `Sled_Fore`'s 6-DOF vise pocket (`X = +150..+175, Y = -31, Z = -6.5`), lay Red (`Z = -1.5`) & Black (`Z = -11.5`) into the open `-Y` side channel, swing both leads up through the two open deck U-notches (`X = -18` Red, `X = -58` Black), and bolt the **`100 A` MIDI fuse holder** onto `Sled_Aft`.
   - Bolt the orange **`XT90_Keeper_Clamp`** over the `-Y` side face with **`2× M2.5×8` SHCS** (direct-thread). Pull hard by hand — the `XT90-S` must feel rock-solid (`> 150 N` retention!).

### 4.3 Route All Quiet Signal Looms (`+Y` Starboard) & Cooler-Clearing USB/UART (`-Y` Port)
1. **PDU `J5` → Fathom-X (`Wire_PDU_ToFathomX`, `15 mm`):** Straight hop (`+12V`, `GND`, `TETHER_P`, `TETHER_N`).
2. **Fathom-X → Pi 5 (`Wire_FathomX_ToPi_Eth`, `15 cm` slim Cat5e looped tidily or custom `40 mm` patch):** Direct RJ45-to-RJ45!
3. **PDU `J6` → Pi 5 GPIO `5 V / 5 A` (`Wire_PDU_ToPi_5V_Pos/Neg`, `2× 18 AWG`, Cut `180 mm` / `185 mm`):** Tuck cleanly down into the **`+Y` recessed trough** (`Y = +33.5/+36.5`), terminating onto `3×` parallel pins at `J6` (`1,3,5 = +5V`; `2,4,6 = GND`) and `2× +5V` (`Pins 2, 4`) + `2× GND` (`Pins 6, 9`) on the Pi 5 GPIO header.
4. **PDU `J3` → Front Lucid H7 FC (`Wire_PDU_ToFC_DShot`, `7`-wire sleeved, Cut `240 mm`):** Run along `+Y` quiet rail (`Y = +33.5, Z = +24.4`). **VERIFY `J3 Pin 1 = NC` (NO WIRE)!**
5. **PDU `J4` → Front Lucid H7 FC `12 V` (`Wire_PDU_ToFC_12V_Pos/Neg`, `2× 20 AWG`, Cut `270 mm`):** Run tucked low along `+Y` (`Z = +21.4`) to FC `BAT/VIN` input (rated `12 V` regulated!).
6. **PDU `J8` → Front Lucid H7 `I2C1` + `LEAK` (`5`-wire JST-GH):** Daisy-chain **`Bar30` (`0x76`)**, **`IST8310` (`0x0E`)**, and **`PDU J8` (`INA238 0x40 + LEAK_FLAG`)** onto Lucid H7 `I2C1` + `LEAK1_PIN`. Place the `J7` bilge leak sponge/probe at the lowest belly point inside the Al WTE tube!
7. **Pi 5 → Front Lucid H7 MAVLink UART (`Wire_FC_ToPi_USB`, Cut `160 mm`) & Pi 5 → Camera USB (`Wire_IntCam_USB`, Cut `260 mm`):**
   - Route **BOTH strictly along the `-Y` port edge (`Y = -33.0` and `Y = -25.5`)** — **NEVER across the top of the Pi 5 Active Cooler (`SC1148`)!** Keep the entire `13.6 mm` crown plenum above the blower fan `100%` unobstructed so it actively circulates dry air against the seawater-cooled Al tube wall.
   - Terminate Pi-to-FC MAVLink onto the Lucid H7's rear **`TELEM1` JST-GH** (leaves the front **USB-C port `100%` free** for laptop debugging!).

---

## Phase 5 — Dry-Tube Insertion, Dome-Centered Camera & Mandatory `-10 inHg` Vacuum Test

1. **Mount `BR-100126` Camera onto Orange `Battery_Front_Gate` (`X = +196.8 mm`):**
   - Bolt the `32 × 32 mm` `BR-100126` PCB to the front face of `Battery_Front_Gate` with **`4× M2×8` SHCS** (lens facing `+X` forward, rear JST-PH USB plug facing `-X`). Plug in `Wire_IntCam_USB`.
   - **Optics Check:** With `Battery_Front_Gate` seated against `Sled_Fore`, the camera lens entrance pupil lands dead-center at **`X = +218.0 mm`** (exact spherical center of curvature of the 4" dome → **`0.0%` optical distortion**).
2. **Install `3.0 mm` EPDM Cushion Strips & Mate Sled to Aft Endcap:**
   - Stick `3.0 mm` closed-cell EPDM pads inside the battery chute ceiling and front bumper ears.
   - Slide the populated sled rearward onto the **`2× Ø5.0 × 15 mm` guide standoffs** on `BR-100665` (round datum on `+Y`, kinematic `±0.35 mm` slot on `-Y` — slides on smoothly with zero binding!).
   - Plug the **ONLY 2** umbilical connectors: **Aft Service `XT90`** + **Carrier PDU `J2` (`12-Pin Molex Micro-Fit`)**.
3. **Load `ManiaX 12S 6000 mAh` Battery (Check Fit, Leave UNPLUGGED Until Ready!):**
   - Slide the stick pack (`310 × 54 × 44 mm`, leads facing `+X` forward) into the captive chute until it seats gently against `Sled_Aft`'s rear `45°` stops.
   - Park the two balance leads in `Sled_Fore`'s front `+Y` dual-slot balance dock (`X = +154..+174, Y = +28.5`).
   - Swing `Battery_Front_Gate` shut and hand-tighten **`2× DIN 464 M3×28` high-grip knurled stainless thumbscrews** (with `2×` captive silicone O-rings on shanks so they never drop out!).
   - Verify you can plug/unplug the pack's `XT90-S` one-handed at 9-o'clock (`-Y`) **without removing the camera or sled**, and plug a USB-C cable straight into the Lucid H7 FC at 12-o'clock!
4. **Seal `BR-100195-400` 4" Al Tube & RUN MANDATORY `-10 inHg` VACUUM LEAK TEST:**
   - Wipe all 4 radial O-rings (`2` fore, `2` aft) clean, apply a thin sheen of **Molykote 111**, slide the `400 mm` Al tube over the sled, snap in both Blue Robotics locking cords, and seat the clear acrylic front dome (`WTE4-DOME`).
   - Connect the **Blue Robotics Vacuum Hand Pump** to **`VENT-M10-R2`** (`-9.72, -12.58`), pull **`-10 inHg`**, and wait **15 minutes**.
   - **PASS GATE:** Pressure loss **`≤ 0.2 inHg` over 15 minutes**! Do NOT proceed to Phase 6/7 until the bare pressure hull holds dead-tight vacuum.

---

## Phase 6 — Motor Pods (`V2 316L` Props) & `113 mm` Aft-Bay `PUR` Whip Potting

![Plate 07 — Flipsky 5085 Pod, V2 316L Prop & Spinner Stackup](img/v99_manual/plate_07_motor_pod_and_v2_316l_prop.png)

![Plate 08 — Exterior 3-to-1 Water-Block Motor Splices & 113mm Aft Bay](img/v99_manual/plate_08_aft_bay_pur_potting.png)

### 6.1 Assemble All `4×` Thruster Pods (`QuadShroud_Quadrant` ×4)
1. **Verify Motor SKU:** Confirm every Flipsky 5085 is the **Front Output Shaft** variant (the `Ø8 → M6×8` shaft and `3× 14 AWG` silicone leads exit the **SAME end**!).
2. **Clock Wire Exit & Feed `42°` Single-Curve Chute:**
   - Clock each motor so its wire-exit notch points directly into `QuadShroud_Quadrant`'s **`225°` hollow conduit vane** (directly between the `180°` and `270°` M4 holes).
   - Tape the 3 motor lead tips into a smooth bullet and feed them gently through the `42°` single-curve `Ø9.4 mm` chute until they emerge cleanly into the aft bay (`X = -250`).
3. **Bolt Motor & Nose Fairing:**
   - Torque **`4× M4×14` ISO 7380 button-head screws** per motor (`16` total, `Loctite 243` on motor aluminum threads ONLY — wipe clean of ASA!) into `0/90/180/270°` holes (`1.8 N·m`).
   - Bolt **`Spinner_NoseBackplate`** onto the motor's stationary nose face (`45/135/225/315°`) using **`4× M4×12` ISO 7380 BH** per motor (`16` total, `Loctite 243` on motor threads ONLY).
   - Bolt **`Motor_NoseCone`** onto `Spinner_NoseBackplate` using **`1× M5×20` SHCS** per motor (`4` total, direct-thread into ASA — **NO Loctite!**).
4. **Install Custom `V2 316L` Props & Positively Bolted Aft Spinners (CHECK HANDEDNESS!):**
   - Slide the Flipsky `Ø8 mm` spacer sleeve onto the shaft and press the **`Ø2.0 × 13.4 mm` SS316 shear pin (`Dowel_PropDrive_2mm`)** cleanly through the shaft cross-hole.
   - Slide the **EXACT MATCHED HANDEDNESS `V2 316L` propeller** over the shear pin until the pin seats flush inside the hub slot:
     - **UR (`0°`, Top-Right looking forward from tail) & LL (`180°`, Bottom-Left):** **`Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CW`**
     - **UL (`90°`, Top-Left looking forward from tail) & LR (`270°`, Bottom-Right):** **`Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_CCW`**
   - Apply **Loctite 243** to the `M6×8` shaft tip and torque **`Nut_PropCoupling_M6` (`SS316 M6×20` hex coupling nut, 10 mm AF)** to **`3.5 N·m`** (`6.3 mm` = `1.05×D` full steel thread engagement!).
   - Slide orange **`Motor_AftSpinner`** over the coupling nut, apply **Loctite 243** to **`Screw_AftSpinner_M6` (`M6×16` SHCS, 5 mm hex)**, and torque to **`2.5 N·m`**.
   - **Spin Test:** Spin all 4 props by hand inside the `Ø100.0 mm` Kort 19A throats — verify smooth `2.0 mm` radial tip clearance with ZERO rub!

### 6.2 Water-Block Pot All `4×` Motor Splices (`14 AWG` → `Ø9.0 mm 12/3 PUR` Whips)
> **Why Water-Block Potting Matters:** Stranded wire wicks seawater down between copper strands at `40 m` (`4 bar`) if not epoxy-blocked!
1. Cut `4×` **`250 mm`** lengths of **Blue Robotics `BR-CABLE-T500-BULK` (`Ø9.0 mm 12/3 PUR`)** (final trimmed path `~145 mm` outside endcap + `60–150 mm` inside dry tube, or splice dry side too).
2. **BEFORE SOLDERING:** Slide the **`WLP-M14-9.5MM-HC` compression nut, rubber seal & bulkhead** onto each `PUR` whip AND slide a `45 mm` length of `Ø18 mm 3:1` adhesive-lined marine heatshrink boot onto the whip!
3. Trim Flipsky `14 AWG` motor leads to `~130 mm` past the motor base (`~30 mm` exiting the `42°` chute).
4. Strip `30 mm` of outer `PUR` jacket, **stagger the 3 splice cuts by `6 mm` each** (prevents bulk & shorts), solder each `14 AWG` lead to its matching `12 AWG` conductor, and shrink individual `3:1` adhesive sleeves over each strand.
5. **Inject Water-Block Epoxy:** Mix **3M Scotchcast 2131** or marine structural epoxy, work it thoroughly into the base of all 3 insulated wires and the `PUR` jacket crotch (`0` air voids!), slide the `Ø18 mm 3:1` outer boot centered over the splice (`X = -270..-304`, final `Ø15.5 × 34 mm`), and heat-shrink from the middle outward until epoxy beads out both ends. Cure 24 hrs!
6. **Clock Inside the `113 mm` Aft Bay (`X = -237..-350`):**
   - Seat each potted splice boot at its CAD lane (`UR: +38.8,+5.5` · `UL: -38.8,+5.5` · `LL: -13.0,-36.5` · `LR: +13.0,-36.5`), sweep each `Ø9.0 mm PUR` whip smoothly aft to `X = -336` (`R ≥ 10 mm`), U-turn forward straight into its `WLP-M14-9.5MM-HC` port, and keep the **top-center `Y = 0, Z > +35` zone completely clear** for the V9.9 `Ø8 mm` aft-bay air-bleed chimney!

---

## Phase 7 — Watertight Pour-Foam (`6/6` Bays = `3.53 L`), Anchor Ring & Lower Cooling Jacket

![Plate 09 — Watertight 3.53L Pour Foam & Lower Cooling Jacket / Ballast](img/v99_manual/plate_09_foam_pour_and_lower_hull.png)

### 7.1 Pour & Epoxy-Seal All `6` Upper Watertight Buoyancy Bays (`3.53 L` Total — ZERO Foam in Lower Hull!)
1. **Tape Precaution:** Place a piece of painter's tape over the top exterior exit of **`Tailboom_Mid_Upper`'s `Ø8 mm` bleed chimney (`X = -286, Y = 0`)** (the chimney has a solid `3.0 mm` ASA tube wall verified `0` leaks in voxel audit, and tape protects against accidental overpour drips).
2. **Stand Parts Vertically (Flat Pour Bulkhead Facing Straight UP — EXACT `6` Watertight Bays = `3.53 L`):**
   - **Bay 1 — `ForeBlend_Nose_Upper` (`×1`):** Stand on closed nose (`+176`), pour through open `X = -25.0 mm` face.
   - **Bay 2 — `ForeBlend_Aft_Upper` (`×1`):** Stand on closed front (`-25`), pour through open `X = -198.0 mm` face.
   - **Bays 3 & 4 — `QuadShroud_Quadrant` (`UR` & `UL` UPPER QUADRANTS ONLY, `×2` — DO NOT FOAM `LL` or `LR`!):** Stand on fore `-198` face, pour both contoured chambers (`Pocket A` & `Pocket B`) through open `X = -266.0 mm` face. *(Leaving `LL` & `LR` free-flooded keeps the center of buoyancy high for `BG_z = +12.5 mm` rock-solid upright stability!)*
   - **Bay 5 — `Tailboom_Mid_Upper` (`×1`):** Stand on aft `-487` face, pour through open `X = -266.0 mm` face (around the watertight `Ø8 mm` top bleed chimney).
   - **Bay 6 — `Tailboom_Aft` (`×1`):** Stand nose-up on aft tip (`-695`), pour cone bay through open `X = -487.5 mm` face (around the solid centerline tether tube!).
   - *(ZERO foam in `ForeBlend_Aft_Lower`, `ForeBlend_Nose_Lower`, `Tailboom_Mid_Lower`, `QuadShroud_LL`, or `QuadShroud_LR` — all lower hull bays stay 100% free-flooded!)*
3. Mix **U.S. Composites `8 lb/ft³` 2-part urethane pour foam (`1:1` by volume)** in small `300 mL` batches (~30 s mix time, expands `~8×`!). Pour in 2 lifts so foam rises slightly proud of each open bulkhead face.
4. After 2 hrs cure, saw flush with a fine hacksaw blade, sand smooth, and brush **2 coats of West System / TotalBoat penetrating marine epoxy** over EVERY trimmed cut foam face so it is `100%` sealed closed-cell (`SF = 4.28×` crush at `40 m`).

### 7.2 Install `EndCap_Anchor_Ring`, `4× QuadShrouds`, Lower Hull, Lumen R2 & Flush Belly Ballast
1. **Bolt SendCutSend `EndCap_Anchor_Ring` (`0.125"` 5052-H32):** Place flat metal-to-metal against the aft face of stock `BR-102993-007` and torque **`6× M3×14` SHCS (`Loctite 243`)** through Blue Robotics' factory `Ø108 mm` 6-bolt circle (`1.0 N·m`).
2. **Bolt All `4× QuadShroud_Quadrant` Modules:** Slide each quadrant onto the aft tube flange + anchor ring recess and drive **`1× M4×8` SHCS (`Loctite 243`, `4` total)** straight down the aft `Ø8.2 mm` Allen-key trough into `EndCap_Anchor_Ring`'s tapped `M4×0.7` holes (`1.8 N·m`).
3. **Apply `1.5 mm` EPDM Clamshell Grip Pads (DO NOT BLOCK COOLING WINDOWS!):**
   - Adhere `1.5 mm` EPDM friction grip strips onto the 4" Al tube **ONLY** at the three solid clamping bands: **`X = -198..-164`**, **`X = -68..+28`**, and **`X = +96..+176`**.
   - **VERIFY:** Leave the lower flanks at **`X = -164..-68`** and **`X = +28..+96`** (`θ = 22°..64°` below horizontal) **100% BARE ANODIZED ALUMINUM** so seawater flows directly through `ForeBlend_Aft/Nose_Lower`'s `20 × 7 mm` flank cooling slots and concentric `R = 56..64 mm` cooling windows onto the aluminum WTE tube!
4. **Mount `Lumen R2` & Route Chin Wet Cable (`Cable_Lumen_R2`, `515 mm`):**
   - Drop the Blue Robotics **Lumen R2** + its pre-installed `WLP-M10-5.5MM-LC` straight down through the open-top `15.2 mm` U-slot in **`ForeBlend_Nose_Lower`** (zero unpotting!) and bolt from the rear with **`2× M3×12` SHCS** through the `89 mm` open driver hatch.
   - Lay `Cable_Lumen_R2` cleanly along the bottom open U-channel chase (`Y = 0, Z = -61.5`) of `ForeBlend_Aft_Lower`, sweep upward along `+Y` at `X = -263` (ahead of all 4 motor splice boots!), and thread its `M10` WLP into port `(+9.72, +37.03)`.
5. **Bolt Flush Belly Ballast (`BR-101039`, `191 g` ea):**
   - **Saltwater (`1025 kg/m³`):** Install **`2×` SS bars** into `ForeBlend_Aft_Lower` belly pockets (`X = -140` & `-76`) using **`2× M4×14` SHCS** into the M4×6 brass inserts (`1.2 N·m`, NO Loctite!).
   - **Freshwater (`1000 kg/m³`):** Install **`1×` SS bar** (`X = -140`) + `1×` printed orange ASA blank (`X = -76`).
6. Seat `ForeBlend_Aft_Lower`, `ForeBlend_Nose_Lower`, and `Tailboom_Mid_Lower` onto the lower half of the tube/quadshrouds (`4× M4×16` lower radial ForeBlk + `4× M4×22` lower AftBlk).

---

## Phase 8 — Top-Entry Clamshell Closure, `25°` Bayonet Nose & Pre-Dive Sign-Off

![Plate 10 — Top-Entry Clamshell Closure, Bayonet Nose & 3-Tier Service](img/v99_manual/plate_10_clamshell_closure_and_service.png)

1. **Close Upper Forward Clamshells (`ForeBlend_Aft_Upper` + `ForeBlend_Nose_Upper`):**
   - Engage the integral `Ø7.5 mm` alignment pins between `ForeBlend_Aft_Upper` and `ForeBlend_Nose_Upper`, lower straight down onto the Al WTE tube, and drive **`8× M4×18` SHCS** straight down from the top into the 8 brass equator inserts (`1.2 N·m` evenly so the `0.60 mm` preload gap clamps the EPDM wrap cleanly — NO Loctite!).
   - Drive the remaining **`4× M4×16` SHCS** radially into the upper QuadShroud mortise inserts (`X = -189`).
2. **Close Tailboom (`Tailboom_Mid_Upper` + `Tailboom_Aft`):**
   - Seat `Tailboom_Mid_Upper` over the `113 mm` aft bay (double-check ZERO pinched `PUR` whips and confirm the top `Ø8 mm` bleed chimney sits clear!), drive **`4× M4×22` SHCS** (upper AftBlk direct-thread) and **`2× M4×18` SHCS** (Tailboom equator at `X = -435`, bottom-entry direct-thread).
   - Feed the **Fathom Slim `Ø4.0 mm` tether** through `Tailboom_Aft`'s centerline nozzle (`X = -695`), install the **`4 mm` Dyneema / Kellums strain-relief grip** (bears `100%` of tether pull — ZERO tension on the `M10` penetrator!), and bolt `Tailboom_Aft` with **`4× M4×14` SHCS** radially at `X = -476` (direct-thread).
3. **Install `Nose_Bezel_Fairing` (`25°` Bayonet Twist-Lock):**
   - Thread **`2× M5×8` SS316 pin-nose spring plungers (`McMaster 84985A72`)** flush into `Nose_Bezel_Fairing` (`90°` & `195°` radial bores).
   - Slide `Nose_Bezel_Fairing` straight aft onto the nose bayonet collar (`X = +176 mm`) and **twist `25°` CCW** until BOTH spring plungers snap positively into the collar detents!
4. **Final Wet-Launch Verification Checklist (Run Before Every Dive):**
   - [ ] Vacuum hold `-10 inHg` for 15 min (`≤ 0.2 inHg` loss) via `VENT-M10-R2`.
   - [ ] Touch `N52` magnet to `2:30` dome edge for 3 s → confirm clean Pi 5 + FC + Fathom-X reboot & BlueOS reconnect over Fathom Slim tether.
   - [ ] Verify live `1080p` camera stream (check straight-line grid for `0%` distortion), `Bar30` pressure reading (`~1013 mbar`), `IST8310` heading, `INA238` `12S` pack voltage, and `Lumen R2` dimming.
   - [ ] Brief 1-second low-throttle spin check in water: verify **UR (`M2`) & LL (`M3`) spin CW** and **UL (`M4`) & LR (`M1`) spin CCW** pushing water cleanly **AFT (`-X`)**, and verify pitch/yaw/roll torque directions!

---

## Appendix A — Complete Carrier PDU v3.1 Pin-by-Pin Connector Reference (`J1 – J9`)

| Conn | Part / Footprint | Pinout (Exact KiCad 10 Rev 3.1 Schematic) | Mating Harness |
|---|---|---|---|
| **`J1`** | Amass `XT30PW-M` (Rear `-X`) | `1 = VBAT_12S (+)` (thru `F1 5A` blade fuse) · `2 = PGND_12S (-)` | `Wire_12S_PDUTap_Pos/Neg` (`20 AWG`) |
| **`J2`** | Molex Micro-Fit `43045-1200` (`2×6`, Rear `-X`) | `6=TETH_P` · `5=TETH_N` · `4=GND(shld)` · `3=M1` · `2=M2` · `1=M3` · `7=M4` · `8=ESC_TLM` · `9=GND` · `10=+12V(Lum)` · `11=GND(Lum)` · `12=LUM_PWM` | Aft umbilical quick-disconnect (`43025-1200`) |
| **`J3`** | JST-SH 8-Pin (`SM08B-SRSS-TB`, Fore `+X`) | **`1 = NC (NO VBAT!)`** · `2=GND` · `3=M1` · `4=M2` · `5=M3` · `6=M4` · `7=ESC_TLM` · `8=LUM_PWM` | `Wire_PDU_ToFC_DShot` (`+Y` quiet lane) |
| **`J4`** | JST-GH 2-Pin (`SM02B-GHS-TB`, Fore `+X`) | `1 = +12V_REG` · `2 = GND` | `Wire_PDU_ToFC_12V_Pos/Neg` (`20 AWG`) |
| **`J5`** | JST-XH 4-Pin (`B4B-XH-A`, Fore `+X`) | `1 = +12V_REG` · `2 = GND` · `3 = TETHER_P` · `4 = TETHER_N` | `Wire_PDU_ToFathomX` (`15 mm` hop) |
| **`J6`** | `2×3` 2.54 mm Header (`68001-106HLF`) | `1,3,5 = +5.05V (9A rated)` · `2,4,6 = GND` | `Wire_PDU_ToPi_5V_Pos/Neg` (`18 AWG`) |
| **`J7`** | JST-XH 2-Pin (`B2B-XH-A`) | `1 = LEAK_PROBE` · `2 = GND` | Bilge water-ingress probe at tube belly |
| **`J8`** | JST-GH 5-Pin (`SM05B-GHS-TB`, Fore `+X`) | `1=+3V3` · `2=I2C_SCL` · `3=I2C_SDA` · `4=LEAK_FLAG (Active-LOW)` · `5=GND` | FC `I2C1` + `Bar30(0x76)` + `IST8310(0x0E)` |
| **`J9`** | JST-GH 2-Pin (`SM02B-GHS-TB`) | `1 = REED_RESET` (`U1 Pin 6 CTRL` via `R19 100 Ω`) · `2 = GND` | `Wire_ReedSwitch_Reset` (Littelfuse 59140) |

---

## Appendix B — Master `54`-Wire Cut, Corridor & Termination Schedule (100% CAD-Audited)

*(Every length below is exported directly from [`cad/parts/wire_lengths_v82.json`](../cad/parts/wire_lengths_v82.json). Cut Length = CAD Centerline + `15%` min `15 mm` strip/service allowance.)*

| # | Wire / Cable ID | AWG / OD | CAD (mm) | **Cut (mm)** | From → Exact Physical Corridor → To | Phase |
|---:|---|---|---:|---:|---|---|
| 1–3 | `Cable_Motor_UR_PhaseA/B/C` | `14 AWG` (`Ø3.5`) | `119–121` | **140** | UR Flipsky → `225°` `42°` vane chute → Potted Boot `(+38.8,+5.5)` | 6.2 |
| 4 | `Cable_MotorPUR_UR` | `12/3 PUR` (`Ø9.0`) | `143.9` | **250*** | UR Potted Boot → `X=-336` U-loop → `WLP-M14 (+26.97,+24.27)` | 6.2 |
| 5–7 | `Cable_Motor_UL_PhaseA/B/C` | `14 AWG` (`Ø3.5`) | `119–121` | **140** | UL Flipsky → `225°` `42°` vane chute → Potted Boot `(-38.8,+5.5)` | 6.2 |
| 8 | `Cable_MotorPUR_UL` | `12/3 PUR` (`Ø9.0`) | `143.9` | **250*** | UL Potted Boot → `X=-336` U-loop → `WLP-M14 (-26.97,+24.27)` | 6.2 |
| 9–11 | `Cable_Motor_LL_PhaseA/B/C` | `14 AWG` (`Ø3.5`) | `113–114` | **135** | LL Flipsky → `225°` `42°` vane chute → Potted Boot `(-13.0,-36.5)` | 6.2 |
| 12 | `Cable_MotorPUR_LL` | `12/3 PUR` (`Ø9.0`) | `145.6` | **250*** | LL Potted Boot → `X=-336` U-loop → `WLP-M14 (-30.28,-19.99)` | 6.2 |
| 13–15 | `Cable_Motor_LR_PhaseA/B/C` | `14 AWG` (`Ø3.5`) | `113–114` | **135** | LR Flipsky → `225°` `42°` vane chute → Potted Boot `(+13.0,-36.5)` | 6.2 |
| 16 | `Cable_MotorPUR_LR` | `12/3 PUR` (`Ø9.0`) | `145.6` | **250*** | LR Potted Boot → `X=-336` U-loop → `WLP-M14 (+30.28,-19.99)` | 6.2 |
| 17 | `Cable_Lumen_R2` | `18×3` (`Ø5.6`) | `514.7` | **Factory** | Chin Lumen → belly chase (`Z=-61.5`) → `+Y` sweep `@ -263` → `M10 (+9.72,+37.03)` | 7.2 |
| 18 | `Cable_Fathom_Tether` | `26 1pr` (`Ø4.0`) | `574.0` | **50 m** | `M10 (0,+20.18)` → smooth S-curve → `Tailboom_Aft` Kellums grip (`X=-695`) | 8.2 |
| 19–21 | `Wire_IntMotor_UR_A/B/C` | `14 AWG` (`Ø3.5`) | `46 / 53 / 61` | **60/65/75** | `M14 UR` → `Tier 1 (Z=+25.2, Y=+22.2..29.8)` → ESC `+Y` aft **`M2`** pads | 2.4 / 3.2 |
| 22–24 | `Wire_IntMotor_UL_A/B/C` | `14 AWG` (`Ø3.5`) | `46 / 53 / 61` | **60/65/75** | `M14 UL` → `Tier 1 (Z=+25.2, Y=-22.2..-29.8)` → ESC `-Y` aft **`M4`** pads | 2.4 / 3.2 |
| 25–27 | `Wire_IntMotor_LR_A/B/C` | `14 AWG` (`Ø3.5`) | `132 / 140 / 147` | **155/165/170** | `M14 LR` → nested riser `Y=+16.5` → `Tier 2 (Z=+29.4)` → ESC `+Y` fore **`M1`** | 2.4 / 3.2 |
| 28–30 | `Wire_IntMotor_LL_A/B/C` | `14 AWG` (`Ø3.5`) | `132 / 140 / 147` | **155/165/170** | `M14 LL` → nested riser `Y=-16.5` → `Tier 2 (Z=+29.4)` → ESC `-Y` fore **`M3`** | 2.4 / 3.2 |
| 31 | `Cable_12S_PackStub_Red` | `10 AWG` (`Ø5.5`) | `128.7` | **Factory** | ManiaX 12S `+` → nested under XT90 cradle (`Z=-27.5`) → Front `XT90-S (+)` | 5.3 |
| 32 | `Cable_12S_PackStub_Blk` | `10 AWG` (`Ø5.5`) | `101.0` | **Factory** | ManiaX 12S `-` → nested under XT90 cradle (`Z=-27.5`) → Front `XT90-S (-)` | 5.3 |
| 33 | `Cable_12S_ChasePos_Red` | `8 AWG ETFE` | `208.3` | **240** | Clamped `XT90-S (+)` → open `-Y` channel (`Z=-1.5`) → U-notch `-18` → `100A MIDI` | 4.2 |
| 34 | `Cable_12S_FuseOut_Red` | `8 AWG ETFE` | `7.6` | **25** | `100A MIDI` output stud → straight bridge → Aft Service `XT90 (+)` | 4.2 |
| 35 | `Cable_12S_ChaseNeg_Blk` | `8 AWG ETFE` | `251.9` | **290** | Clamped `XT90-S (-)` → open `-Y` channel (`Z=-11.5`) → U-notch `-58` → Aft `XT90 (-)` | 4.2 |
| 36 | `Wire_12S_PDUTap_Pos` | `20 AWG` (`Ø1.8`) | `74.1` | **90** | `100A MIDI` output stud (double-sleeved!) → `Carrier PDU J1 XT30 (+)` | 4.2 |
| 37 | `Wire_12S_PDUTap_Neg` | `20 AWG` (`Ø1.8`) | `87.6` | **105** | Aft Service `XT90 (-)` lug (double-sleeved!) → `Carrier PDU J1 XT30 (-)` | 4.2 |
| 38 | `Cable_12S_SplitLoop_Red` | `8 AWG ETFE` | `242.1` | **280** | MAD ESC front `BAT+` tab → compact aft arch (`Z=+37`) → Aft Service `XT90 (+)` | 2.4 / 3.2 |
| 39 | `Cable_12S_SplitLoop_Blk` | `8 AWG ETFE` | `315.1` | **365** | MAD ESC front `GND` tab → compact aft arch (`Z=+43→+37`) → Aft Service `XT90 (-)` | 2.4 / 3.2 |
| 40 | `Wire_IntESC_DShot` | `26×6` (`Ø3.8`) | `234.9` | **270** | ESC bottom `8-pin JST-SH` (**VBAT DEPINNED!**) → lower U-notch → `+Y` arch → `PDU J2` | 2.5 / 3.2 |
| 41 | `Wire_IntLumen_PWM` | `24 AWG` (`Ø1.6`) | `286.1` | **330** | `M10 Lumen` → `+Y` outboard arch (`Z=+33.6→40`) → `PDU J2 Pin 12` | 3.2 |
| 42 | `Wire_IntLumen_PwrNeg` | `18 AWG` (`Ø2.3`) | `295.9` | **340** | `M10 Lumen` → `+Y` outboard arch (`Z=+33.6→41`) → `PDU J2 Pin 11` | 3.2 |
| 43 | `Wire_IntLumen_PwrPos` | `18 AWG` (`Ø2.3`) | `296.0` | **340** | `M10 Lumen` → `+Y` outboard arch (`Z=+33.6→41`) → `PDU J2 Pin 10` | 3.2 |
| 44 | `Wire_IntTether_Yel` | `26 1pr` (`Ø2.4`) | `305.7` | **350** | `M10 Tether` → `+Y` outboard arch (`Z=+36.8→40.6`) → `PDU J2 Pins 6 & 5` | 3.2 |
| 45 | `Wire_PDU_ToFathomX` | `20×2+26×2` | `14.6` | **35** | `PDU J5` → straight 15 mm hop (`Z=+20.8`) → `Fathom-X` `12V + PLC` | 4.3 |
| 46 | `Wire_FathomX_ToPi_Eth` | `Cat5e Slim` | `12.0` | **150** | `Fathom-X RJ45` → direct patch (short loop) → `Pi 5 Gigabit RJ45` | 4.3 |
| 47 | `Wire_PDU_ToPi_5V_Pos` | `18 AWG` (`Ø2.3`) | `152.7` | **180** | `PDU J6 (Pins 1,3,5)` → `+Y` recessed trough (`Y=+33.5`) → `Pi 5 GPIO Pins 2,4` | 4.3 |
| 48 | `Wire_PDU_ToPi_5V_Neg` | `18 AWG` (`Ø2.3`) | `159.6` | **185** | `PDU J6 (Pins 2,4,6)` → `+Y` recessed trough (`Y=+36.5`) → `Pi 5 GPIO Pins 6,9` | 4.3 |
| 49 | `Wire_PDU_ToFC_DShot` | `26×7` (`Ø3.6`) | `205.4` | **240** | `PDU J3` (**Pin 1 NC!**) → `+Y` quiet rail (`Y=+33.5, Z=+24.4`) → `Front Lucid H7` | 4.3 |
| 50 | `Wire_PDU_ToFC_12V_Pos` | `20 AWG` (`Ø1.8`) | `233.1` | **270** | `PDU J4 Pin 1` → tucked `+Y` low (`Z=+21.4`) → `Front Lucid H7 +12V` | 4.3 |
| 51 | `Wire_PDU_ToFC_12V_Neg` | `20 AWG` (`Ø1.8`) | `237.1` | **275** | `PDU J4 Pin 2` → tucked `+Y` low (`Z=+21.4`) → `Front Lucid H7 GND` | 4.3 |
| 52 | `Wire_FC_ToPi_USB` | `28×4 Shld` | `133.1` | **160** | `Pi 5 USB-UART` → `-Y` lane (`Y=-33.0`, clears cooler!) → `Lucid H7 TELEM1` | 4.3 |
| 53 | `Wire_IntCam_USB` | `28×4 Shld` | `226.2` | **260** | `Pi 5 USB 2.0` → `-Y` lane (`Y=-25.5`, clears cooler!) → `BR-100126 JST-PH` | 4.3 |
| 54 | `Wire_ReedSwitch_Reset` | `24×2` (`Ø2.2`) | `270.4` | **275** | `Littelfuse 59140` (`300 mm` integral leads!) → `+Y` rail (`Z=+25.4`) → `PDU J9` | 4.1 |

*\*Note on #4/#8/#12/#16: `250 mm` PUR cut length includes `145 mm` wet U-loop + `35 mm` penetrator seal + `30 mm` wet strip + `40 mm` dry-side strip.*
