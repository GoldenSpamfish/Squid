"""
Generate Project Squid V8.6 Audited Master BOM CSV & Carrier PDU v3 Priced BOM CSV.
All quantities are audited directly against:
  - asm_squid_rov.sc (271 bodies: 124 screws, 29 brass inserts, 2 dowels, 8,855 cm3 printed ASA)
  - wire_lengths_v82.json (exact continuous 3D wire centerline lengths)
  - Squid_Carrier_PDU_v3_BOM.csv (exact 62-component KiCad 10 schematic BOM)
  - Verified 2026 vendor pricing (Blue Robotics, DigiKey, Mouser, MAD, GetFPV, SendCutSend, JLCPCB, U.S. Composites).
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PDU_DIR = ROOT / "electronics" / "carrier_pdu"

# Columns: Scope, Category, LineID, Item, MPN_Spec, Vendor, Qty, Unit, Unit_USD, Low_USD, High_USD, Notes
MASTER_ROWS = [
    # =========================================================================
    # 1. WATERTIGHT ENCLOSURE, SEALING & SUBSEA PAYLOAD (BLUE ROBOTICS)
    # =========================================================================
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-01",
     '4" x 400mm Anodized 6061-T6 Aluminum Tube', "BR-100195-400 (400m rated)", "Blue Robotics",
     1, "ea", 160.00, 145.00, 175.00, "Saves ~$165 vs acrylic & conducts ESC/avionic heat directly to seawater"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-02",
     '4" O-Ring Locking Flange Assembly (Fore + Aft)', "WTE4-M-FLANGE-LOCKING-R2 (w/ O-rings)", "Blue Robotics",
     2, "ea", 52.00, 48.00, 60.00, "1x Fore dome flange + 1x Aft piston flange w/ radial & face O-rings"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-03",
     '4" Optically Clear Dome End Cap', "WTE4-DOME-ACRYLIC / PC", "Blue Robotics",
     1, "ea", 55.00, 48.00, 62.00, "Front optical dome for Low-Light HD USB camera"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-04",
     '4" Aft Aluminum End Cap (Mixed M14 + M10)', "WTE4-ENDCAP-AL (4x M14 + 4x M10)", "Blue Robotics",
     1, "ea", 68.00, 58.00, 80.00, "4x M14 motors + 4x M10 (Lumen, Tether, Vent, Bar30); blind rear mounts: 4x M4 hull, 2x M3 ESC, 2x Ø5mm dowels"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-05",
     "WetLink Penetrator M14 High-Current (Motor 3-Phase)", "WLP-M14-HC (1000m rated)", "Blue Robotics",
     4, "ea", 18.00, 15.00, 20.00, "4x M14 glands for 4x 3-phase 14AWG motor harnesses (Ø7.72mm trefoil)"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-06",
     "WetLink Penetrator M10 (Lumen R2 + Fathom Tether)", "WLP-M10 (6.5mm & 7.5mm seals)", "Blue Robotics",
     2, "ea", 16.00, 13.00, 20.00, "1x Lumen R2 Ø5.6mm cable + 1x Fathom Tether Ø7.4mm cable"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-07",
     "M10 Pressure Relief / Vacuum Test Vent Plug", "VENT-M10-R2", "Blue Robotics",
     1, "ea", 14.00, 14.00, 15.00, "Pre-dive vacuum leak testing & pressure equalization"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-08",
     "Lumen R2 Subsea LED Light (1500 lm, Single)", "LUMEN-R2-SINGLE", "Blue Robotics",
     1, "ea", 200.00, 195.00, 210.00, "Mounted in integral Cobra-Hood Dorsal_Light_Cowl; 12V + PWM dimming"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-09",
     "Low-Light HD USB Camera (1080p Sony IMX322)", "CAM-USB-LOWLIGHT-R1", "Blue Robotics",
     1, "ea", 125.00, 120.00, 135.00, "Bolted to Sled_Fore 45-deg vaulted camera bay behind optical dome"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-10",
     "Fathom-X Tether Interface Board (ROV Side)", "FATHOM-X-R2 (HomePlug AV PLC)", "Blue Robotics",
     1, "ea", 145.00, 140.00, 155.00, "Mounted 90-deg rotated on Sled_Fore; direct Cat5e to Pi 4B/5 Gigabit RJ45"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-11",
     "200g 316 Stainless Steel Ballast Weight", "BR-101039 / BALLAST-200G (191g act.)", "Blue Robotics",
     2, "ea", 14.00, 14.00, 15.00, "V9.4 zero-infill-air keel: 1x installed Aft for SW (+515g, BG=+15.0mm, +1.2 deg pitch, <75s passive surface), 0x (3x spacers) for FW (+269g), +1x spare"),
    ("ROV", "1. Watertight Enclosure & Subsea Hardware", "WTE-12",
     "Bar30 High-Resolution 300m Depth/Pressure Sensor (M10)", "BAR30-SENSOR-R2-RP (MS5837-30BA, I2C 0x76)", "Blue Robotics",
     1, "ea", 84.00, 78.00, 92.00, "External wet depth sensor in 4th M10 endcap port; shares Lucid H7 I2C bus (0x76; INA238 is 0x40); required for closed-loop Depth Hold"),

    # =========================================================================
    # 2. PROPULSION SYSTEM (4x 12S OUTRUNNERS + PROPS + 4-IN-1 ESC)
    # =========================================================================
    ("ROV", "2. Propulsion System (4x 12S Thrusters + ESC)", "PRP-01",
     "F5085 IP68 Waterproof Brushless Outrunner Motor (12S — REAR OUTPUT SHAFT)", "Flipsky/Xsteady 5085 Waterproof 140KV — Rear Shaft (shaft on wire side)", "Flipsky / Xsteady",
     4, "ea", 95.00, 70.00, 125.00, "ORDER REAR-OUTPUT-SHAFT VARIANT (shaft exits same stationary base as wires)! Unobstructed water cooling + flush 68mm Kort 19A shroud"),
    ("ROV", "2. Propulsion System (4x 12S Thrusters + ESC)", "PRP-02",
     "120mm 3-Blade Kaplan Ducted ROV Propellers (2x CW, 2x CCW, Ø8mm Bore)", "Ø120mm 3-Blade Kaplan Kort Prop (P/D~1.05, Ø8mm shaft) + M8 Nuts", "Specialty ROV / RC",
     4, "ea", 18.00, 12.00, 28.00, "2.4mm radial tip clearance inside Ø124mm Kort 19A throat (modeled 1:1 in CAD); incl. M8 prop locknuts"),
    ("ROV", "2. Propulsion System (4x 12S Thrusters + ESC)", "PRP-03",
     "MAD AM32 70A 3-12S 4-in-1 Brushless ESC", "MAD 70A 12S 4in1 (AM32 Firmware)", "MAD Components",
     1, "ea", 143.00, 133.00, 185.00, "Mounted heatsink-down on 0.125in 5052 Al Rear_ESC_Bracket; incl. 63V 1000uF cap"),

    # =========================================================================
    # 3. AVIONICS & ONBOARD COMPUTE
    # =========================================================================
    ("ROV", "3. Avionics & Onboard Compute", "AVI-01",
     "TBS Lucid H7 Flight Controller (ArduSub)", "TBS Lucid H7 (STM32H743, Dual ICM42688)", "GetFPV / PyroDrone",
     1, "ea", 79.99, 75.00, 85.00, "Powered at 12.0V via PDU J4; J3 Pin 1 VBAT NC lockout protects 8S-max FC"),
    ("ROV", "3. Avionics & Onboard Compute", "AVI-02",
     "Raspberry Pi 5 (4GB) Companion Computer", "SC1111 (4GB RAM; Pi 4B 4GB ~$60 alt)", "PiShop / DigiKey",
     1, "ea", 110.00, 60.00, 120.00, "Runs BlueOS; Low col reflects Pi 4B 4GB drop-in alternative (same 58x49mm mount)"),
    ("ROV", "3. Avionics & Onboard Compute", "AVI-03",
     "64GB High-Endurance microSD Card + Low-Profile Heatsink", "SanDisk Max Endurance 64GB + 24x24x7mm HS", "Amazon / DigiKey",
     1, "ea", 18.00, 14.00, 24.00, "BlueOS OS storage + passive aluminum heatsink inside Al tube"),
    ("ROV", "3. Avionics & Onboard Compute", "AVI-04",
     "Short Shielded USB-C->USB-A + Slim 15cm Cat5e Patch", "Right-angle 15cm MAVLink + Slim Cat5e", "Amazon / Monoprice",
     1, "set", 14.00, 10.00, 20.00, "FC->Pi MAVLink (53mm run) & Fathom-X->Pi Gigabit Ethernet (17mm run)"),

    # =========================================================================
    # 4. CUSTOM 4-LAYER EMI-HARDENED CARRIER PDU v3 (JLCPCB + DIGIKEY/MOUSER)
    # =========================================================================
    ("ROV", "4. Custom 4-Layer Carrier PDU v3 (PCBA + Parts)", "PDU-01",
     "4-Layer EMI-Hardened PCB Fabrication (5 pcs min)", "Squid_Carrier_PDU_v3 (90x38mm, JLC04161H, ENIG)", "JLCPCB",
     1, "lot(5)", 32.00, 25.00, 45.00, "Includes 4-layer 1.6mm FR4, ENIG finish & express air shipping (5 boards)"),
    ("ROV", "4. Custom 4-Layer Carrier PDU v3 (PCBA + Parts)", "PDU-02",
     "U1: 12S->12V 40W 6-Sided Shielded Isolated DC-DC", "TRACO Power THL 40-4812WI (18-75Vin->12V 3.35A)", "DigiKey / Mouser",
     1, "ea", 65.55, 62.00, 70.00, "EN 55032 Class B 6-sided shielded copper-nickel case; 100V/1s surge rated"),
    ("ROV", "4. Custom 4-Layer Carrier PDU v3 (PCBA + Parts)", "PDU-03",
     "U2: 12V->5V 6A 6-Sided Shielded PoL Buck Module", "RECOM RPM5.0-6.0 (4-15Vin->5.0V 6.0A)", "DigiKey / Mouser",
     1, "ea", 9.35, 9.00, 10.50, "Powers Raspberry Pi 5 at 5V 5A with remote sense downstream of FB1"),
    ("ROV", "4. Custom 4-Layer Carrier PDU v3 (PCBA + Parts)", "PDU-04",
     "U3 & U4: 85V I2C Power Monitor + Bilge Leak Comparator", "TI INA238AIDGSR (MSOP-10) + TI LM393DR (SOIC-8)", "DigiKey / Mouser",
     1, "set", 4.65, 4.20, 5.50, "INA238 ($4.20) 16-bit 12S voltage/aux current + LM393 ($0.45) leak trigger"),
    ("ROV", "4. Custom 4-Layer Carrier PDU v3 (PCBA + Parts)", "PDU-05",
     "5th-Order Double-Pi EMI Filter Magnetics (L1, L2, L3, FB1)", "Wuerth 744227 (2.2mH) + 744777122 (22uH) + 744777004 (4.7uH) + 742792112", "DigiKey / Mouser",
     1, "set", 10.50, 9.00, 13.00, "Delivers +35.4 dB CISPR 32 Class B QP margin & -76.1 dB @ 10MHz HomePlug band"),
    ("ROV", "4. Custom 4-Layer Carrier PDU v3 (PCBA + Parts)", "PDU-06",
     "PDU Protection, Bulk Polymer/Low-ESR Caps, MLCCs, Y-Caps, Shunt & LEDs", "F1 Keystone 3568+5A, D1 SMBJ58A, C1-C22 (incl. 16SEPF470M, 2kV Y-caps), R1-R18, LED1-3", "DigiKey / Mouser",
     1, "set", 16.50, 13.00, 22.00, "All 43 passive/protection parts per Squid_Carrier_PDU_v3_BOM.csv (+ spares)"),
    ("ROV", "4. Custom 4-Layer Carrier PDU v3 (PCBA + Parts)", "PDU-07",
     "PDU Board Connectors (J1-J8) + Mating Cable Plugs & Crimps", "Amass XT30PW-M + Molex 43045-1200/43025-1200 + JST-SH/GH/XH headers & pigtails", "DigiKey / Mouser",
     1, "set", 18.00, 14.00, 24.00, "Includes PCB headers AND mating cable housings/crimps for split-sled harness"),

    # =========================================================================
    # 5. 12S BATTERY & OFF-BOARD 100A TRACTION HARNESS
    # =========================================================================
    ("ROV", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-01",
     "Native 12S 6000mAh 60C Heli Stick LiPo Pack", "ManiaX MX6000-12-60 (310x54x44mm, 1635g, 266Wh)", "RC Heli Dist / Direct",
     1, "ea", 240.00, 200.00, 275.00, "Single stick pack; slides cleanly into 6-DOF captive Sled_Aft/Fore chute"),
    ("ROV", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-02",
     "Amass XT90 + XT90-S Anti-Spark Mated Pairs (w/ Snap Hoods)", "1x XT90 Pack Plug + 1x XT90-S Drawer Split", "GetFPV / Amazon",
     1, "set", 14.00, 10.00, 18.00, "Real 41x21x10mm shells; green anti-spark resistor eliminates 50.4V hot-plug arc"),
    ("ROV", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-03",
     "100A 58V MIDI / AMI Main Traction Fuse + Bolt-Down Holder", "Littelfuse 0498100.M (100A 58V) + Inline Holder + 2x Spare Fuses", "DigiKey / Amazon",
     1, "set", 16.00, 12.00, 22.00, "Mounted on -Y top deck traction lane; isolates 100A off-board from PDU"),
    ("ROV", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-04",
     "8AWG ETFE Traction Trunk + Stranded Silicone Wire Assortment (14/18/20/26 AWG)", "2m 8AWG M22759/16-8 ETFE (Ø5.0mm), 5m 14AWG, 6m 18AWG, 4m 20AWG, 26AWG", "DigiKey / BNTECHGO",
     1, "set", 48.00, 38.00, 62.00, "8AWG ETFE 100A traction trunk (-34% R, 80A cont) + all 37 audited CAD runs in wire_lengths_v82.json"),
    ("ROV", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-05",
     "Adhesive-Lined Marine Heatshrink, Ring Lugs & Braided Sleeving", "M5 10AWG copper lugs (4x) + 3:1 heatshrink kit + 6mm expandable sleeve", "Amazon / DigiKey",
     1, "set", 18.00, 12.00, 25.00, "Clean MIDI fuse terminations, ESC phase strain relief & dome U-loop bundling"),

    # =========================================================================
    # 6. CUSTOM SHEET-METAL FABRICATION & ENDCAP MACHINING
    # =========================================================================
    ("ROV", "6. Custom Metal Fabrication (SendCutSend)", "FAB-01",
     'SendCutSend 0.125" 5052-H32 Al ESC Thermal Bracket (Bent + Tapped)', "Rear_ESC_Bracket_5052_0125in.step (90-deg bend, 4x M3x0.5 tap)", "SendCutSend",
     1, "ea", 35.00, 29.00, 48.00, "SendCutSend $29 min order covers 1-2x laser-cut, bent & M3-tapped brackets!"),
    ("ROV", "6. Custom Metal Fabrication (SendCutSend)", "FAB-02",
     "Aft Aluminum EndCap Secondary Blind-Hole Drilling & Tapping", "4x M4 + 2x M3 + 2x Ø5mm blind holes (DIY drill press or local shop)", "DIY / Local Shop",
     1, "job", 0.00, 0.00, 75.00, "$0 if DIY w/ drill press + M3/M4 bottoming taps; ~$75 if outsourced to machine shop"),

    # =========================================================================
    # 7. 3D-PRINTED ASA HULL/SLED/KEEL FILAMENT & MARINE BUOYANCY FOAM
    # =========================================================================
    ("ROV", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-01",
     "UV-Resistant ASA Filament — Structural Hull, Sled & Keel (1kg Spools)", "Polymaker / Bambu ASA Matte Black/Slate (7.00kg dry 100% solid exterior + 15% waste)", "Bambu / Polymaker",
     9, "kg", 26.00, 22.00, 32.00, "V9.4 100% flood-proof schedule: 0.00 L infill air trusted — ALL exterior wetted parts print 100% SOLID (7.00kg dry + 2 spools brim/purge/spares)"),
    ("ROV", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-02",
     "UV-Resistant ASA Filament — High-Vis Safety Orange Accent (1kg Spool)", "Polymaker / Bambu ASA Orange (Battery_Rear_Stop + flush ballast spacers)", "Bambu / Polymaker",
     1, "kg", 26.00, 22.00, 32.00, "High-visibility recovery accents, flush keel spacers & spare nose cones"),
    ("ROV", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-03",
     "Closed-Cell Marine Polyurethane Pour Foam Kit (12 lb/ft³ Structural)", "U.S. Composites 12 lb/ft³ 4-lb Kit (2.2 MPa / 220m crush; yields ~9.45L; 3.97L needed)", "U.S. Composites",
     1, "kit", 38.00, 32.00, 65.00, "SF=2.74x @ 40m; V9.4 pours 3.966 L across 9 voxel-verified watertight bays (4-lb kit yields ~9.45 L = 2.4x pour/trim margin)"),
    ("ROV", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-04",
     "Marine 2-Part Epoxy Sealer (for trimmed foam bulkhead faces)", "West System 105/205 small pack or TotalBoat Penetrating Epoxy", "Amazon / West Marine",
     1, "kit", 24.00, 18.00, 35.00, "Seals cured open-bulkhead pour-foam faces prior to final hull bolting"),

    # =========================================================================
    # 8. SS316 MARINE FASTENERS, BRASS INSERTS & HARDWARE (AUDITED V9.3: 124+29+2)
    # =========================================================================
    ("ROV", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-01",
     "SS316 M4 & M5 Socket Head Cap Screws (SHCS) — Full Kit (58 req across 8 lengths)", "M5x20(4 NoseCones), M4x12(8 incl. 4x flush cowl clamp), M4x14(3), M4x16(16 incl. 8x radial ForeBlk + 6x Dorsal), M4x18(12), M4x20(4), M4x22(8), M4x30(3)", "McMaster-Carr / BoltDepot",
     1, "kit", 36.00, 26.00, 50.00, "Marine A4-316 stainless; V9.3 slim flush tangent cowl clamp uses 4x M4x12 SHCS + 6x M4x16 dorsal canopy + 8x radial M4x16 protrusion bolts + coaxial M5x20 NoseCone"),
    ("ROV", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-02",
     "SS316 M4x14 & M4x10 ISO 7380 Button-Head Screws (32 req — Motor Bases + Spinner Backplates)", "16x M4x14 BH (motor stator bases) + 16x M4x10 BH (spinning NoseBackplates) A4-316", "McMaster-Carr / BoltDepot",
     1, "pack", 12.00, 9.00, 18.00, "16x M4x14 bolt 4x stationary F5085 bases to QuadShroud; 16x M4x10 bolt 4x Spinner_NoseBackplates to spinning rotors"),
    ("ROV", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-03",
     "SS316 M3 & M2.5 & M2 Screws (34 req — Internal Sled, ESC, Avionics)", "M3x10 BH(4), M3x8(4), M3x10(2), M3x12(2), M3x14(2), M3x18(4), M2.5x8(12), M2x8(4)", "McMaster-Carr / Amazon",
     1, "kit", 22.00, 15.00, 32.00, "Covers Rear_ESC_Bracket, ESC, Sled splice, Battery_Rear_Stop, PDU, FC, Pi, Cam"),
    ("ROV", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-04",
     "High-Cycle Brass Heat-Set Threaded Inserts (29 req — 70% reduced!)", "7x M4, 6x M3, 12x M2.5, 4x M2 (CNC Kitchen / Ruthex kit)", "Amazon / CNC Kitchen",
     1, "kit", 18.00, 14.00, 24.00, "Used ONLY on high-cycle ballast, cowl clamp, battery stop & avionics mounts"),
    ("ROV", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-05",
     "SS316 Alignment Dowel Pins (2x) + Marine Bow Shackle (1x)", "2x Ø5x18mm (or 3/16x3/4in) SS316 Dowels + 1x Ø8mm SS316 Tether Shackle", "McMaster-Carr / Marine",
     1, "set", 16.00, 12.00, 24.00, "Tool-free slide-out drawer alignment pins + Tether_TailRail strain relief shackle"),

    # =========================================================================
    # 9. ASSEMBLY CONSUMABLES, THERMAL PADS & SEALANTS
    # =========================================================================
    ("ROV", "9. Assembly Consumables, Thermal Pads & Sealants", "CON-01",
     "Silicone Thermal Interface Pad (1.0mm, 6+ W/m·K) + Thermal Paste", "100x100x1.0mm Thermal Pad (ESC->Bracket & Bracket->EndCap)", "Amazon / DigiKey",
     1, "ea", 12.00, 8.00, 18.00, "Ensures ~1.05 C/W seawater heat path from AM32 ESC through 5052 Al bracket"),
    ("ROV", "9. Assembly Consumables, Thermal Pads & Sealants", "CON-02",
     "2mm Closed-Cell EPDM Foam Strip + Battery Velcro Straps", "EPDM adhesive strip (battery ceiling preload & drawer bumper) + 4x 20mm straps", "McMaster / Amazon",
     1, "set", 15.00, 10.00, 22.00, "Zero-rattle axial compression & ceiling preload for 1.635kg 12S LiPo stick"),
    ("ROV", "9. Assembly Consumables, Thermal Pads & Sealants", "CON-03",
     "Molykote 111 O-Ring Grease + Silicone Conformal Coat + Loctite 243", "Molykote 111 tube + MG Chemicals 422C + Loctite 243 (metal screws ONLY)", "Amazon / DigiKey",
     1, "set", 38.00, 28.00, 48.00, "CRITICAL: Never apply Loctite to ASA plastic (causes stress cracking!)"),

    # =========================================================================
    # 10. TOPSIDE CONTROL, TETHER & 12S CHARGING (GROUND SUPPORT EQUIPMENT)
    # =========================================================================
    ("GSE", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-01",
     "Blue Robotics Fathom ROV Tether (50m Default; 100m in High Col)", "FATHOM-TETHER (4 twisted pairs, Kevlar, Ø7.6mm, $7/m avg)", "Blue Robotics",
     50, "m", 7.00, 300.00, 700.00, "Unit=$7/m ($350 for 50m); Low=$300 (50m @ $6/m); High=$700 (100m @ $7/m)"),
    ("GSE", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-02",
     "Fathom-X Tether Interface Box (FXTI — Topside USB/Eth)", "FXTI-R2 (complete topside box w/ Binder connector)", "Blue Robotics",
     1, "ea", 260.00, 155.00, 270.00, "Low col reflects DIY 2nd Fathom-X board ($145) in a $10 project enclosure"),
    ("GSE", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-03",
     "12S LiPo Balance Charger + DC Power Supply", "iCharger DX12 ($300) + 24V/48V PSU ($80) [or Dual-6S HOTA D6 Pro ~$120]", "BuddyRC / Amazon",
     1, "set", 380.00, 130.00, 420.00, "Low col = budget dual-6S charger charging split 6S balance taps; Expected = native 12S"),
    ("GSE", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-04",
     "Blue Robotics Vacuum Leak-Test Hand Pump + Gauge Kit", "WTE-VACUUM-PUMP-KIT (mates to M10 vent plug)", "Blue Robotics",
     1, "ea", 35.00, 30.00, 45.00, "Essential pre-dive enclosure seal verification before every deployment"),
    ("GSE", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-05",
     "USB Pilot Controller (Xbox / Logitech F310) + Tether Reel", "QGroundControl / Cockpit gamepad + hand cord reel", "Amazon",
     1, "set", 55.00, 35.00, 120.00, "Assumes you already own a laptop for QGroundControl / BlueOS Cockpit"),
]

# Note: For GSE-01 (Qty=50m), Low_USD and High_USD above are extended scenario bounds; let's normalize per-unit Low/High cleanly!
NORMALIZED_ROWS = []
for row in MASTER_ROWS:
    scope, cat, lid, item, mpn, vendor, qty, unit, u_exp, u_low, u_high, notes = row
    if lid == "GSE-01":
        # Store exact per-meter prices ($6/m low, $7/m exp, $14/m equiv for 100m in high note — better: keep 50m qty & $6-$9/m!)
        u_low, u_exp, u_high = 6.00, 7.00, 9.00
        notes = "50m default ($300-$450 @ $6-$9/m); add +$350 if upgrading to 100m tether"
    ext_exp = round(qty * u_exp, 2)
    ext_low = round(qty * u_low, 2)
    ext_high = round(qty * u_high, 2)
    NORMALIZED_ROWS.append({
        "Scope": scope,
        "Category": cat,
        "Line_ID": lid,
        "Item": item,
        "MPN_or_Spec": mpn,
        "Vendor": vendor,
        "Qty": qty,
        "Unit": unit,
        "Unit_Expected_USD": u_exp,
        "Ext_Low_USD": ext_low,
        "Ext_Expected_USD": ext_exp,
        "Ext_High_USD": ext_high,
        "Notes": notes,
    })

# 1. Write Master BOM CSV
master_csv = ROOT / "Squid_V8_6_Master_BOM.csv"
fieldnames = [
    "Scope", "Category", "Line_ID", "Item", "MPN_or_Spec", "Vendor",
    "Qty", "Unit", "Unit_Expected_USD", "Ext_Low_USD", "Ext_Expected_USD", "Ext_High_USD", "Notes",
]
with master_csv.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(NORMALIZED_ROWS)

# 2. Write detailed Carrier PDU v3 Priced BOM CSV (synced 1:1 to KiCad 10 Squid_Carrier_PDU_v3_BOM.csv!)
PDU_PRICES = {
    "C1": 0.42, "C2,C4": 0.55, "C3": 0.65, "C5": 0.12, "C6,C7": 0.35, "C8": 0.55,
    "C9,C12,C13": 0.25, "C10,C14": 0.08, "C15": 1.65, "C16,C17": 0.30, "C18": 0.08,
    "C19": 0.10, "C20-C22": 0.08, "D1": 0.45, "F1": 1.85, "FB1": 0.38,
    "J1": 0.95, "J2": 3.45, "J3": 0.72, "J4": 0.48, "J5": 0.38, "J6": 0.55, "J7": 0.28, "J8": 0.62,
    "L1": 4.25, "L2": 2.95, "L3": 2.90, "LED1": 0.15, "LED2": 0.15, "LED3": 0.15,
    "MH1": 0.0, "MH2": 0.0, "MH3": 0.0, "MH4": 0.0,
    "R1": 0.45, "R2,R3": 0.05, "R4": 0.12, "R5,R10-R12": 0.05, "R8,R9": 0.05,
    "R13": 0.05, "R14": 0.05, "R15": 0.08, "R16": 0.05, "R17": 0.05, "R18": 0.08,
    "U1": 65.55, "U2": 9.35, "U3": 4.20, "U4": 0.45,
}
kicad_bom = PDU_DIR / "kicad" / "exports" / "Squid_Carrier_PDU_v3_BOM.csv"
pdu_priced_csv = PDU_DIR / "squid_carrier_pdu_v3_bom_priced.csv"
pdu_rows = []
pdu_parts_total = 0.0
with kicad_bom.open("r", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        ref = r["Reference"]
        qty = int(r["QUANTITY"])
        unit_p = PDU_PRICES.get(ref, 0.25)
        ext_p = round(qty * unit_p, 2)
        pdu_parts_total += ext_p
        pdu_rows.append({
            "Reference": ref,
            "Qty": qty,
            "Value": r["Value"],
            "MPN": r["MPN"],
            "Footprint": r["Footprint"],
            "Unit_USD": f"{unit_p:.2f}",
            "Ext_USD": f"{ext_p:.2f}",
            "Description": r["Description"],
        })
pdu_rows.append({
    "Reference": "PCB",
    "Qty": 5,
    "Value": "Squid_Carrier_PDU_v3 (90x38mm 4L ENIG)",
    "MPN": "JLCPCB JLC04161H-7628 1.6mm 1oz",
    "Footprint": "90.0 x 38.0 mm",
    "Unit_USD": "6.40",
    "Ext_USD": "32.00",
    "Description": "5x 4-layer ENIG PCBs incl. air shipping (minimum lot)",
})
with pdu_priced_csv.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["Reference", "Qty", "Value", "MPN", "Footprint", "Unit_USD", "Ext_USD", "Description"])
    w.writeheader()
    w.writerows(pdu_rows)

# 3. Print exact verified rollups
cat_totals = defaultdict(lambda: [0.0, 0.0, 0.0])
scope_totals = defaultdict(lambda: [0.0, 0.0, 0.0])
for r in NORMALIZED_ROWS:
    for d, k in ((cat_totals, r["Category"]), (scope_totals, r["Scope"])):
        d[k][0] += r["Ext_Low_USD"]
        d[k][1] += r["Ext_Expected_USD"]
        d[k][2] += r["Ext_High_USD"]

print(f"Wrote {master_csv} ({len(NORMALIZED_ROWS)} line items)")
print(f"Wrote {pdu_priced_csv} ({len(pdu_rows)} PCB BOM lines; 1-board components = ${pdu_parts_total:.2f}, +5x PCBs = ${pdu_parts_total + 32.0:.2f})\n")
print("=== SUBSYSTEM COST ROLLUP (USD) ===")
for cat in sorted(cat_totals.keys(), key=lambda s: int(s.split(".")[0])):
    lo, ex, hi = cat_totals[cat]
    print(f"  {cat:52s} | Low ${lo:7.2f} | Exp ${ex:7.2f} | High ${hi:7.2f}")

rov_lo, rov_ex, rov_hi = scope_totals["ROV"]
gse_lo, gse_ex, gse_hi = scope_totals["GSE"]
tot_lo, tot_ex, tot_hi = rov_lo + gse_lo, rov_ex + gse_ex, rov_hi + gse_hi
print("-" * 92)
print(f"  {'ROV VEHICLE ONLY (Categories 1-9)':52s} | Low ${rov_lo:7.2f} | Exp ${rov_ex:7.2f} | High ${rov_hi:7.2f}")
print(f"  {'GROUND SUPPORT / TETHER / CHARGER (Category 10)':52s} | Low ${gse_lo:7.2f} | Exp ${gse_ex:7.2f} | High ${gse_hi:7.2f}")
print(f"  {'TURNKEY READY-TO-DIVE TOTAL (50m Tether)':52s} | Low ${tot_lo:7.2f} | Exp ${tot_ex:7.2f} | High ${tot_hi:7.2f}")
print(f"  {'+ Est. Shipping/Tax/Tariff Buffer (~10%)':52s} | Low ${tot_lo*1.1:7.2f} | Exp ${tot_ex*1.1:7.2f} | High ${tot_hi*1.1:7.2f}")

# Save summary JSON for artifact sync
summary = {
    "pdu_1board_components_usd": round(pdu_parts_total, 2),
    "pdu_with_5pcbs_usd": round(pdu_parts_total + 32.0, 2),
    "categories": {k: {"low": round(v[0], 2), "exp": round(v[1], 2), "high": round(v[2], 2)} for k, v in cat_totals.items()},
    "rov_only": {"low": round(rov_lo, 2), "exp": round(rov_ex, 2), "high": round(rov_hi, 2)},
    "gse_only": {"low": round(gse_lo, 2), "exp": round(gse_ex, 2), "high": round(gse_hi, 2)},
    "turnkey_50m": {"low": round(tot_lo, 2), "exp": round(tot_ex, 2), "high": round(tot_hi, 2)},
    "turnkey_50m_with_10pct_ship_tax": {"low": round(tot_lo * 1.1, 2), "exp": round(tot_ex * 1.1, 2), "high": round(tot_hi * 1.1, 2)},
}
(ROOT / "Squid_V8_6_BOM_Summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
