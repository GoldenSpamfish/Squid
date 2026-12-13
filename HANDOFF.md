# Project Squid V9.9 — Machine Migration & New-Agent Handoff Guide

> **Read this file FIRST** on the new computer or at the start of a fresh AI agent session, together with [`PROJECT_STATE.md`](PROJECT_STATE.md).

---

## 1. Current State Snapshot (`V9.9 Pre-Order CDR` — `2026-12-13`)

**Project Squid** (`960 mm LOA × Ø296 mm`, `13.62 kg` dry, `40 m` rated, 12S quad-vectored Kort-nozzle interceptor ROV) is **verified and pre-order ready** across CAD, PCB, sheet metal, SLM propellers, Bambu Lab H2D prints, firmware, and build documentation:

| Domain | Verified Status | Key Proof / Deliverable |
|---|---|---|
| **3D CAD Assembly** | **PASS (`0` errors / `0` interferences)** | `cad/asm_squid_rov.sc` — `313` live-linked bodies, `0` B-Rep interferences across `1,693` pairs, `262` sketches (`0` Fix / `0` open DOF) |
| **Thin-Wall & 6-DOF Retention** | **`0 FAIL` across all checks** | `16/16` fabricated bodies `0 FAIL` (`min_wall = 1.251 mm`); `76/76` structural bodies grounded (`0` detached); `30/30` declared joints verified in 3D B-Rep (`0 FAIL`) |
| **SendCutSend (`0.125"` `5052-H32` Al)** | **`3/3` `ORDER-READY = True`** | `manufacturing/sendcutsend/` — Lower ESC Bracket (`0` taps), Upper ESC Bracket (`0` taps), EndCap Anchor Ring (`4× M4` taps); `Δ = 0.000 mm` STEP-to-DXF |
| **Bambu Lab H2D Prints (ASA)** | **`16/16` Watertight & Bed-Fit** | `manufacturing/stl_v99/` — `16` unique STLs (`28` pcs), `0.00%` overhang `> 48°`, **`4.76 kg`** total (`3.94 kg` Black + `0.82 kg` Orange) |
| **Carrier PDU v3.1 (4-Layer ENIG)** | **`0 ERC / 0 DRC` · `+35.4 dB` QP EMI** | `manufacturing/pcb_pdu_v31/` — JLCPCB Gerbers ZIP (`affcb687ea9b`), BOM, POS, Schematic PDF (`J3 P1 = NC`, `J9 REED`) |
| **Custom `V2` `316L` SLM Propellers** | **`SF = 11.68×` blade / `4.47×` clamp** | `manufacturing/propellers/` — `2× CW` (`UR`/`LL`) + `2× CCW` (`UL`/`LR`), `182.1 g/prop` (`-20%` weight-reduced), `R = 2.0 mm` root fillets, `f1_wet = 2,025 Hz` |
| **Thermal, Optics & Hydrodynamics** | **PASS** | ESC `53.1°C` cruise / `109.2°C` `40 W` sprint; Pi 5 `SC1148` `43.7°C`; Dome camera `0.0%` distortion (`X = +218.0 mm`); Top speed **`5.5–6.0 m/s`** untethered / **`4.3–4.7 m/s`** on `15 m` bowed Fathom Slim (**`5.2–5.7 m/s`** burst) |
| **Build Manual & Pre-Order Docs** | **COMPLETE** | [`docs/SQUID_V9_9_BUILD_MANUAL.md`](docs/SQUID_V9_9_BUILD_MANUAL.md) (`10` live CAD plates, `54`-wire schedule, `J1–J9` pinouts, `40` inserts, `123` fasteners) + [`manufacturing/ORDER_CHECKLIST_V9_9.md`](manufacturing/ORDER_CHECKLIST_V9_9.md) + [`reports/SQUID_V9_9_PREORDER_VERIFICATION.md`](reports/SQUID_V9_9_PREORDER_VERIFICATION.md) |

### What Is Pending Right Now (Immediate Next Steps for Human + Next Agent)
1. **User Build-Manual Review:** The user uses [`docs/SQUID_V9_9_BUILD_MANUAL.md`](docs/SQUID_V9_9_BUILD_MANUAL.md) to catch subtle assembly/wiring/fabrication issues before spending money. Expect review feedback or small pre-order tweaks.
2. **Human Lockfile Sign-Off (`env-lock`):** `T0 sys.requirements_integrity` intentionally flags the `30` B-Rep-verified `declared_joints` in `scripts/squid_retention_config.json` (`0` hard safety-floor violations, `0` loosened engineering specs) until the human reviews and runs:
   ```powershell
   env-lock system.yaml
   ```
   **NEVER run `env-lock` silently without explicit user sign-off!**
3. **Gate-2 Bench HITL Order (`~$1,045`):** Order JLCPCB Carrier PDU v3.1 + DigiKey 65-part BOM + TBS Lucid H7 + Raspberry Pi 5 + `SC1148` Active Cooler + `BR-100126` Cam + Fathom-X / FXTI + Bar30 per [`manufacturing/ORDER_CHECKLIST_V9_9.md`](manufacturing/ORDER_CHECKLIST_V9_9.md). Bench-verify BlueOS, ArduSub `4.7.3` + `squid_control.lua`, I2C bus (`0x40`/`0x76`/`0x0E`), and magnetic reed hard-reset (`J9`) **before** placing the Gate-3 full hardware order (`~$3,006`).

---

## 2. New-Computer Setup Checklist

Both repositories are self-contained on GitHub under `GoldenSpamfish`:
- **Verification & CAD Suite:** `https://github.com/GoldenSpamfish/VeriMent.git` (supersedes legacy `Antigravity-CAD` & `Environment`; see `VeriMent/docs/HANDOFF.md`)
- **This Hardware Project:** `https://github.com/GoldenSpamfish/Squid.git` (`main` branch)

### Step 1 — Clone Both Repos Side-by-Side & Install VeriMent (~2 min)
```powershell
mkdir C:\Engineering
cd C:\Engineering

# 1. Verification & CAD Suite (provides env-grade, env-lock, env-reqs, agcad-sheetmetal, sc_client)
git clone https://github.com/GoldenSpamfish/VeriMent.git
cd VeriMent
.\scripts\setup.ps1 -InstallPlugin -WithDev -WithPhysics

# 2. Project Squid
cd C:\Engineering
git clone https://github.com/GoldenSpamfish/Squid.git
cd Squid
```
Activate `VeriMent\.venv` (or invoke its executables directly) whenever running any Squid build or verification script:
```powershell
..\VeriMent\.venv\Scripts\Activate.ps1
```

### Step 2 — Native Tools Needed on the New Machine
| Tool | Required For | Notes |
|---|---|---|
| **SolidCraft CLI** (`>= 0.49.1`) | Rebuilding `.sc` CAD files, live interference checks, `agcad-sheetmetal`, rendering manual plates | Put `solidcraft-cli` on `PATH` or set `SOLIDCRAFT_EXE`. **Not needed** just to slice/order the already-exported V9.9 STLs, STEPs, DXFs, and Gerbers! |
| **KiCad 8 / 9 CLI** (`kicad-cli`) | Live ERC/DRC & Gerber regeneration if editing `electronics/carrier_pdu/` | Optional unless revising Carrier PDU v3.1 |
| **CalculiX (`ccx`) & OpenFOAM (WSL2)** | Optional Tier-2 FEA/CFD reruns (`env-fea`, `env-cfd`) | Not required for Gate-1 CAD/DFM/order-pack work |
| **Bambu Studio** | Slicing the 16 pre-exported STLs in `manufacturing/stl_v99/` for Bambu Lab H2D | All 16 STLs are already watertight & verified inside `300×320×320 mm` |

> **Portability Note:** All active V9.9 CAD, BOM, order-pack, and manual-plate scripts (`scripts/build_v8_*.py`, `scripts/generate_master_bom.py`, `scripts/export_v99_order_pack.py`, `scripts/generate_v99_manual_plates.py`, `scripts/calc_v99_top_speed.py`) now use relative `Path(__file__).resolve().parent.parent` paths and dynamic `agcad-sheetmetal` discovery (`shutil.which`). Only historical V2–V7 archive scripts still contain legacy `C:\Users\RYAN-PERSONAL\...` strings.

---

## 3. Hard-Won Design Invariants & User Preferences (DO NOT BREAK!)

### User Preferences (Always Follow)
- **Reports as Markdown (`.md`), NOT HTML** — whenever generating verification, prop, CFD, or pre-order reports for the user, write clean `.md` files (keep VeriMent's auto-generated HTML dossier secondary).
- **Skim-First Communication** — lead with 1-line verdict + visuals → short bullet deltas → compact table → crisp decisions.
- **High Image-to-Text Manuals** — the user inspects CAD cutaway/exploded plates in `docs/SQUID_V9_9_BUILD_MANUAL.md` specifically to catch errors. Always visually inspect rendered plates via `read_file` before presenting them.
- **Strict Anti-Reward-Hacking** — never loosen locked limits in `system.yaml`, never run `env-lock` silently, never add unbacked `declared_joints` strings (always model real screws/clamps/pins and verify in 3D B-Rep).
- **Clean Repo Split** — never hack `VeriMent` core solvers ad-hoc from inside a Squid chat; log reusable solver needs in `VeriMent/PROMOTION_QUEUE.md`.

### Critical V9.9 Mechanical & Electrical Invariants
1. **Zero Endcap Machining:** Stock Blue Robotics `BR-102993-007` (`8× M14 + 7× M10` — `8` active + `7` stock blanks) + SendCutSend `0.125"` `5052-H32` `EndCap_Anchor_Ring` (`6× M3×14` into factory `Ø108 mm` holes, `4× M4` tapped lugs). **Zero drilled or tapped holes in the Blue Robotics endcap.**
2. **Dual-Plate ESC Cooling Sandwich (`0` Taps on Both Brackets):** Both `Rear_ESC_Bracket` (lower, mounted on factory `(±47, 0)` `Ø94 mm` holes via `2× Ø5×15 mm` Al FPV standoffs + M3×14 studs) and `Rear_ESC_Bracket_Upper` (upper, mounted on factory `(0, +47)` via `1× M3×10`) are SendCutSend `0.125"` `5052-H32` with `Ø3.25 mm` close-fit clearance holes (zero sheet-metal taps!), clamped through the MAD AM32 70A ESC with `4× M3×16` BH + `4× M3` DIN 439 thin nuts (`1.8 mm` tall) + **`8× 2.5 mm` nylon compression-stop washers** compressing `4× 2.0 mm` silicone pads to `1.50 mm`. Both plates narrow to `Y = ±15.8 mm` (`1.45 mm` clear of all 12 gold edge phase pads).
3. **Flipsky 5085 "Front Output Shaft" SKU:** Shaft (`Ø8 → M6×8` + `Ø2×13.4 mm` cross-pin) AND `3× 14 AWG` phase wires exit the **same rear-facing motor face** into the hollow `42°` stator vane → potted `Ø15.5×34 mm` 3-to-1 water-block splice boot → `Ø9.0 mm` `12/3 PUR` subsea whip → `WLP-M14-9.5MM-HC`.
4. **8S Flight Controller on 12S Pack (`J3 Pin 1 = NC`!):** TBS Lucid H7 is **8S max**; pack is **12S (`50.4 V`)**. Carrier PDU v3.1 leaves `J3 Pin 1 (VBAT)` unconnected on the PCB AND the harness must have VBAT physically depinned. FC receives clean regulated `12.0 V` strictly from `PDU J4`.
5. **Exact `6` Watertight Pour-Foam Bays (`3.53 L`):** `ForeBlend_Nose_Upper`, `ForeBlend_Aft_Upper`, **ONLY the 2 UPPER `QuadShroud_Quadrant` (`UR` & `UL`, NOT `LL`/`LR`!)**, `Tailboom_Mid_Upper` (has walled-off `Ø8 mm` top bleed chimney at `X = -286`!), and `Tailboom_Aft`. All lower fairings are 100% free-flooded (`0` foam) with concentric `R = 56..64 mm` seawater cooling windows around the lower tube.
6. **Dome-Centered Camera Optics:** `Battery_Front_Gate` (`X = +196.8 mm`, held by `2× DIN 464 M3×28/30` knurled thumbscrews) places the `BR-100126` entrance pupil dead-center at `X = +218.0 mm` (4" acrylic dome center of curvature → `0.0%` distortion), while leaving the 12-o'clock corridor above the camera open for Lucid H7 USB-C & microSD, 9-o'clock (`-Y`) open for clamped one-hand `XT90-S` unplug, and 2:30 (`+Y`) hosting the Littelfuse `59140` magnetic reed switch (`PDU J9`).

---

## 4. Repository Map & Exact Rebuild / Verification Commands

### Key Directories & Files
- **CAD Source (SolidCraft `.sc`):** `cad/asm_squid_rov.sc` (top-level live-linked assembly) + `cad/parts/00..08b_*.sc` + `cad/parts/wire_lengths_v82.json`
- **Active V9.9 CAD Build Scripts (`scripts/`):**
  - `build_v8_part00_01.py` (`00_squid_cots_core.sc` + `01_internal_sled.sc`)
  - `build_v8_part02_quadrant.py` (`02_quad_shroud_module.sc`, `02b_fairings_lower.sc`, `02c_fairings_upper.sc`)
  - `build_v8_part03_dorsal.py` (`03_dorsal_light_cowl.sc` — `Nose_Bezel_Fairing` bayonet)
  - `build_v8_part04_tailboom.py` (`04_tailboom_modules.sc` — `Tailboom_Aft`)
  - `build_v8_part05_06_cables_screws.py` (`05_quad_cables_fasteners.sc` + `06_hull_cables_fasteners.sc` + `wire_lengths_v82.json`)
  - `build_v8_assembly.py` (rebuilds `cad/asm_squid_rov.sc`, runs 313-body interference audit, renders `renders/v8_production/`)
- **Export, BOM, Speed & Manual Generators (`scripts/`):**
  - `export_v99_order_pack.py` → exports `manufacturing/sendcutsend/`, `manufacturing/stl_v99/`, `manufacturing/pcb_pdu_v31/`, `manufacturing/V9_9_ORDER_MANIFEST.json`, and runs `agcad-sheetmetal` S1–S9
  - `generate_master_bom.py` → builds `manufacturing/Squid_V9_9_Master_BOM.csv` & `Squid_V9_9_BOM_Summary.json`
  - `generate_v99_manual_plates.py` → renders all `10` live CAD plates into `docs/img/v99_manual/`
  - `calc_v99_top_speed.py` → coupled BEMT + OpenFOAM CFD speed/endurance model (`reports/v99_top_speed.json`)
  - `squid_retention_config.json` & `squid_cavity_config.json` → 6-DOF retention & pour-foam verification configs
- **Electronics (`electronics/carrier_pdu/`):** `build_kicad_sch.py`, `build_kicad_pcb.py`, `kicad/Squid_Carrier_PDU_v3.kicad_*`, `squid_carrier_pdu_v3_bom_priced.csv`
- **Firmware & Simulation (`firmware/`, `sim/`):** `firmware/ardusub/squid_control.lua`, `firmware/blueos/`, `sim/bemt_hydro.py`, `sim/thermal_v99_dualplate.py`, `sim/squid_pilot.py`
- **Order-Ready Manufacturing Pack (`manufacturing/`):** `ORDER_CHECKLIST_V9_9.md`, `Squid_V9_9_Master_BOM.csv`, `V9_9_ORDER_MANIFEST.json`, `sendcutsend/`, `stl_v99/`, `pcb_pdu_v31/`, `propellers/`
- **Docs & Datasheets (`docs/`):** `SQUID_V9_9_BUILD_MANUAL.md`, `img/v99_manual/plate_01..10.png`, `datasheets/rpi5_dwg.pdf`, `datasheets/rpi_active_cooler_dwg.pdf`

### Standard Rebuild & Verify Loop (Inside Activated `VeriMent\.venv`)
```powershell
# 1. After editing any CAD part script, rebuild affected part(s) + top-level assembly (checks 313-body interferences):
python scripts\build_v8_part00_01.py
python scripts\build_v8_assembly.py

# 2. Re-export SendCutSend STEPs/DXFs + 16 watertight H2D STLs + SHA-256 manifest:
python scripts\export_v99_order_pack.py

# 3. Re-render all 10 live V9.9 Build Manual plates:
python scripts\generate_v99_manual_plates.py

# 4. Run full Gate-1 verification (ALWAYS run after CAD edits — never skip mech.thin_wall_sharp_edges!):
env-grade system.yaml --discipline mechanical --live-cad --force
# Full multi-domain grade:
env-grade system.yaml --live-cad --force

# 5. Launch Requirements Studio (human edit/lock UI):
env-reqs system.yaml
```

---

## 5. Live 3D Lake Simulator, ArduSub 4.7.3 SITL & BlueOS 1.4.7 + Cockpit Stack

All interactive launchers auto-detect `SQUID_ROOT` and locate Python in order: `$env:SQUID_PYTHON` → `..\VeriMent\.venv` → `..\Environment\.venv` → `.\.venv` → `PATH`.

### Quick Launch Commands (Windows PowerShell from `Squid/`)
```powershell
# 1. Full Emulated Companion Stack (3D Orbit Sim + 1080p30 Nose FPV + ArduSub 4.7 SITL + BlueOS 1.4.7 + Cockpit GCS)
.\firmware\blueos\launch_blueos_sitl.cmd

# 2. ArduSub 4.7.3 SITL + 3D Sim only (no Docker / BlueOS)
.\firmware\ardusub\launch_sitl_wsl.cmd

# 3. Standalone Python Surrogate 3D Sim (zero WSL2 / Docker needed)
..\VeriMent\.venv\Scripts\python.exe sim\squid_pilot.py
```

### WSL2 Prerequisites on the New PC (for Modes 1 & 2)
1. **ArduSub SITL (one-time build inside WSL2 Ubuntu 24.04):**
   ```bash
   git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git ~/ardupilot
   cd ~/ardupilot && Tools/environment_install/install-prereqs-ubuntu.sh -y
   ./waf configure --board sitl && ./waf sub
   ```
2. **Docker CE inside WSL2 (for Mode 1 — BlueOS + Cockpit):** Official images (`bluerobotics/blueos-core:1.4.7`, `bluerobotics/cockpit:v1.19.0`) pull automatically on first run of `launch_blueos_sitl.cmd`.

### Hard-Won BlueOS / WebRTC Video Invariants (DO NOT REGRESS!)
- **Dual-View Architecture (`sim/cockpit_3d.html` + `sim/squid_pilot.py`):** The 3D sim defaults to **Orbit** (`http://127.0.0.1:8766/`), while a dedicated offscreen **4× MSAA `1920×1080` Starvis Nose Dome FPV** WebGL2 pass (`FPV_EYE_FRD`, double-buffered async PBO, Starvis low-light tone curve + 1-LSB anti-banding dither) always streams Nose FPV into BlueOS independently of your sim camera. `squid_pilot.py` enforces single-owner `X-UVC-Client` arbitration so two open sim tabs never strobe `/uvc_frame`.
- **WebRTC Signaling Proxy (`firmware/blueos/webrtc_signaling_proxy.py`, `:6021 → 127.0.0.1:6022`):** Essential on WSL2 — injects RFC 6184 Constrained Baseline Level 4.0 `a=fmtp:96` (`42e028`, required by Firefox), buffers server ICE until browser SDP Answer (fixes Cockpit v1.19.0 `addIceCandidate` race), strips unreachable Linux Docker bridge IPs (`172.17/30/31.x`, `10.255.x`), and rewrites browser `.local` mDNS candidates to the peer IPv4 to punch Windows 11's WSL2 Hyper-V Firewall.
- **Flicker-Free 1080p30 H.264:** Keep `firmware/blueos/fathomx_link.sh` strictly FIFO (`delay 4ms rate 75mbit`, no random `netem` jitter that scrambles RTP bursts) and keep `firmware/blueos/rtsp_uvc_bridge.py` single-slice (`threads=1 speed-preset=superfast`, `8000 kbps`, `aq-mode=2`, `mtu=1200`).
- **Browser Tip:** Open the printed WSL2 Cockpit URL (`http://172.x.x.x:8086/`) in **Firefox** or **Chrome**. If Chrome stalls while Firefox streams cleanly, disable WebRTC local-IP hiding in Chrome extensions (e.g., uBlock Origin).
- **Optional Future Sync:** `sim/squid_v88_cad.bin` and `sim/squid_plant.py` currently reflect the V9.5 hull & OpenFOAM run (`108.04 N @ 3.5 m/s`); re-running `sim/build_cad_mesh_blender.py` and pointing `squid_plant.py` at `reports/prop_lab/cfd_rov_v98_fine_report.json` (`793k` cells) will sync the 3D cockpit visuals & drag to V9.9.
- **Pre-Wet-Dive Firmware Note:** Before flashing the physical TBS Lucid H7, restore hardware safety `.parm` overrides (`BRD_SAFETY_DEFLT`, `FS_GCS_ENABLE`, battery failsafes, live Bar30/IST8310/INA238 calibrations).

---

## 6. Git & Starter Prompt for the New Agent

- **Windows Git TLS Tip:** If `git push` hits a Schannel/TLS error on Windows, run:
  ```powershell
  git -c http.sslBackend=openssl push origin main
  ```
- **Copy-Paste Starter Prompt for the Next Agent:**
  > Read `HANDOFF.md`, `PROJECT_STATE.md`, and `reports/SQUID_V9_9_PREORDER_VERIFICATION.md` first. Confirm sibling `../VeriMent` is ready (`env-backends`), check `git status`, and tell me what's next before Gate-2 ordering or any build-manual edits.

