"""
Generate Project Squid V9.9 Audited Master BOM CSV & Carrier PDU v3.1 Priced BOM CSV.
All quantities are audited 1:1 directly against:
  - asm_squid_rov.sc (313 bodies: 123 fasteners/pins, 40 brass heat-set inserts, 2 factory-flange standoffs, 0 custom machined endcap holes!)
  - wire_lengths_v82.json (exact continuous 3D wire centerline lengths across all 54 CAD wires)
  - Squid_Carrier_PDU_v3_BOM.csv (exact 65-component KiCad 10 Rev 3.1 schematic BOM w/ J9 Reed Reset)
  - Verified 2026 vendor pricing (Blue Robotics, DigiKey, Mouser, MAD, GetFPV, SendCutSend, Form Now / JLC3DP, JLCPCB, U.S. Composites).
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MFG_DIR = ROOT / "manufacturing"
PDU_DIR = ROOT / "electronics" / "carrier_pdu"

# Columns: Scope, Gate, Category, LineID, Item, MPN_Spec, Vendor, Qty, Unit, Unit_USD, Low_USD, High_USD, Notes
MASTER_ROWS = [
    # =========================================================================
    # 1. WATERTIGHT ENCLOSURE, SEALING & SUBSEA PAYLOAD (BLUE ROBOTICS — 0 MACHINING!)
    # =========================================================================
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-01",
     '4" x 400mm Anodized 6061-T6 Aluminum Tube', "BR-100195-400 (ID 104.16mm / OD 112.03mm, 400m rated)", "Blue Robotics",
     1, "ea", 160.00, 145.00, 175.00, "Directly bathed by V9.9 lower-hull passive seawater cooling jacket & conducts avionics heat to water"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-02",
     '4" O-Ring Locking Flange Assembly (Fore + Aft)', "BR-100665 / WTE4-M-FLANGE-LOCKING-R2 (w/ O-rings)", "Blue Robotics",
     2, "ea", 52.00, 48.00, 60.00, "1x Fore dome flange + 1x Aft flange (factory Ø94mm M3 holes at (±47,0) & (0,+47) mount BOTH ESC cooling plates!)"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-03",
     '4" Optically Clear Dome End Cap', "WTE4-DOME-ACRYLIC / PC (R_i=52.4mm, center @ X=+218.0mm)", "Blue Robotics",
     1, "ea", 55.00, 48.00, 62.00, "Optical dome paired with V9.9 dome-centered BR-100126 camera (0.0% radial distortion) & starboard reed reset"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-04",
     '4" Stock Aft Aluminum End Cap (8x M14 + 7x M10 — ZERO Machining!)', "BR-102993-007 (formerly BR-100151, 1000m rated)", "Blue Robotics",
     1, "ea", 76.00, 68.00, 88.00, "100% OFF-THE-SHELF! 0 drilling, 0 tapping! Uses 4x M14 (motors) + 4x M10 (Lumen, Tether, Bar30, Vent); 7 blanks"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-05",
     "WetLink Penetrator M14-9.5mm High-Compression (Motor 3-Phase)", "WLP-M14-9.5MM-HC (8.7-9.3mm cable, 1000m rated)", "Blue Robotics",
     4, "ea", 18.00, 15.00, 20.00, "4x M14 glands sealing single round Ø9.0mm 12/3 PUR subsea whips at BR-102993-007 diagonals (UR/UL/LL/LR)"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-05b",
     "Blue Robotics Bulk Subsea Power Cable (3x 12 AWG PUR/FEP, Ø9.0mm OD) + Scotchcast/Marine Potting Epoxy", "BR-CABLE-T500-BULK (2.0 m) + 3M Scotchcast 2131 / West Epoxy", "Blue Robotics / 3M",
     1, "set", 38.00, 28.00, 48.00, "4x ~250mm Ø9.0mm round PUR whips spliced & epoxy-potted (water-blocked) to Flipsky 14AWG silicone motor leads inside 113mm aft bay"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-06",
     "WetLink Penetrator M10 (Lumen R2 + Fathom Slim Tether)", "1x WLP-M10-5.5MM-LC (Lumen Ø5.6mm) + 1x WLP-M10-4.5MM-HC (Slim Ø4.0mm)", "Blue Robotics",
     2, "ea", 16.00, 13.00, 20.00, "1x Lumen R2 (+9.72,+37.03) + 1x Fathom Slim 1-pair tether (0,+20.18)"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-07",
     "M10 Pressure Relief / Vacuum Test Vent Plug", "VENT-M10-R2", "Blue Robotics",
     1, "ea", 14.00, 14.00, 15.00, "Pre-dive -10 inHg vacuum leak testing & pressure equalization (port -9.72,-12.58)"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-08",
     "Lumen R2 Subsea LED Light (1500 lm, Single)", "LUMEN-R2-SINGLE", "Blue Robotics",
     1, "ea", 200.00, 195.00, 210.00, "Recessed low-drag chin beam-scoop mount in ForeBlend_Nose_Lower (open-top U-slot passes M10 WLP without unpotting!)"),
    ("ROV", "Gate-2", "1. Watertight Enclosure & Subsea Hardware", "WTE-09",
     "Low-Light HD USB Camera (1080p Sony IMX322)", "BR-100126 / CAM-USB-LOWLIGHT-R1 (32x32mm, M12 lens)", "Blue Robotics",
     1, "ea", 125.00, 120.00, 135.00, "Bolted to dome-centered Battery_Front_Gate (X=+196.8mm -> entrance pupil dead-center at X=+218.0mm dome CoC = 0.0% distortion!)"),
    ("ROV", "Gate-2", "1. Watertight Enclosure & Subsea Hardware", "WTE-10",
     "Fathom-X Tether Interface Board (ROV Side)", "FATHOM-X-R2 (HomePlug AV PLC)", "Blue Robotics",
     1, "ea", 145.00, 140.00, 155.00, "Mounted 90-deg rotated on Sled_Fore (+3..+35); direct 12mm Cat5e hop to Pi 5 Gigabit RJ45"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-11",
     "200g 316 Stainless Steel Ballast Weight", "BR-101039 / BALLAST-200G (191g act.)", "Blue Robotics",
     2, "ea", 14.00, 14.00, 15.00, "V9.8/V9.9 flush belly pockets in ForeBlend_Aft_Lower (-140 & -76): install 2x for SW (+0.211kg, BG_z 12.5mm); 1x for FW (+0.034kg)"),
    ("ROV", "Gate-2", "1. Watertight Enclosure & Subsea Hardware", "WTE-12",
     "Bar30 High-Resolution 300m Depth/Pressure Sensor (M10)", "BAR30-SENSOR-R2-RP (MS5837-30BA, I2C 0x76)", "Blue Robotics",
     1, "ea", 84.00, 78.00, 92.00, "External wet depth sensor in M10 port (+9.72,-12.58); shares Lucid H7 I2C1 bus (0x76; INA238=0x40; IST8310=0x0E)"),
    ("ROV", "Gate-3", "1. Watertight Enclosure & Subsea Hardware", "WTE-13",
     "WetLink Penetrator Blank Plugs (4x M14 + 3x M10 Spare Ports)", "4x WLP-M14-BLANK ($10 ea) + 3x WLP-M10-BLANK ($7 ea)", "Blue Robotics",
     1, "set", 61.00, 54.00, 68.00, "Seals all 7 unused ports on stock BR-102993-007 end cap (keeps 7 ports ready for future sonar/DVL/gripper)"),

    # =========================================================================
    # 2. PROPULSION SYSTEM (4x 12S OUTRUNNERS + CUSTOM V2 316L PROPS + 4-IN-1 ESC)
    # =========================================================================
    ("ROV", "Gate-3", "2. Propulsion System (4x 12S Thrusters + ESC)", "PRP-01",
     "Flipsky 5085 IP68 Waterproof Brushless Motor (12S 140KV — FRONT OUTPUT SHAFT!)", "Flipsky 5085 Waterproof 140KV — FRONT OUTPUT SHAFT (shaft on wire side, Ø8->M6x8 + Ø2 pin)", "Flipsky / Xsteady",
     4, "ea", 95.00, 70.00, 125.00, "CRITICAL: ORDER FLIPSKY 'FRONT OUTPUT SHAFT' SKU (shaft & 3x 14AWG wires exit SAME face)! Includes Ø8mm spacer sleeve & Ø2x13.4mm pin"),
    ("ROV", "Gate-3", "2. Propulsion System (4x 12S Thrusters + ESC)", "PRP-02",
     "Custom V2 Weight-Reduced 316L SLM Ø96mm 4-Blade Kaplan Propellers (2x CW, 2x CCW)", "Squid_V96_Prop_Ka4_55_PD95_316L_LW_V2_{CW,CCW}.step (316L Stainless SLM, R=2.0mm fillets, 181.5g ea)", "Form Now / JLC3DP",
     4, "ea", 38.00, 26.00, 55.00, "Order 2x V2_CW (UR & LL) + 2x V2_CCW (UL & LR) in 316L SLM w/ bead-blast/tumble finish; CalculiX C3D10 FEA SF=11.7x blade peak / 4.47x M6 web, Ø96mm curved tips"),
    ("ROV", "Gate-3", "2. Propulsion System (4x 12S Thrusters + ESC)", "PRP-03",
     "MAD AM32 70A 3-12S 4-in-1 Brushless ESC", "MAD 70A 12S 4in1 (40x43mm double-sided, AM32 Firmware)", "MAD Components",
     1, "ea", 143.00, 133.00, 185.00, "Sandwiched between V9.9 Dual SendCutSend 5052 Al plates + 12 W/m·K pads (53.1°C cruise / 109.2°C cont sprint); incl. 63V 1000uF cap"),

    # =========================================================================
    # 3. AVIONICS & ONBOARD COMPUTE (GATE-2 BENCH HITL CORE!)
    # =========================================================================
    ("ROV", "Gate-2", "3. Avionics & Onboard Compute", "AVI-01",
     "TBS Lucid H7 Flight Controller (ArduSub 4.7.3)", "TBS Lucid H7 (STM32H743, Dual ICM42688, front-accessible USB-C/SD)", "GetFPV / PyroDrone",
     1, "ea", 79.99, 75.00, 85.00, "Mounted at FRONT of Sled_Fore (+138..+174); powered at 12.0V via PDU J4 (J3 Pin 1 VBAT DEPINNED to protect 8S-max FC!)"),
    ("ROV", "Gate-2", "3. Avionics & Onboard Compute", "AVI-02",
     "Raspberry Pi 5 (4GB) Companion Computer", "SC1111 (4GB RAM, BlueOS)", "PiShop / DigiKey",
     1, "ea", 80.00, 60.00, 110.00, "Mounted at +49..+134 on Sled_Fore; runs BlueOS + H.264/MJPG video stream"),
    ("ROV", "Gate-2", "3. Avionics & Onboard Compute", "AVI-03",
     "Official Raspberry Pi 5 Active Cooler (SC1148) + 64GB High-Endurance microSD", "SC1148 (63.5x42.5x13.7mm blower heatsink w/ push-pins + pads) + SanDisk Max Endurance 64GB", "PiShop / DigiKey",
     1, "set", 20.00, 17.00, 26.00, "V9.9 Upgrade: actively stirs dry-tube air (h_int=18 W/m²K -> Pi 5 CPU 43.7°C, internal air 29.7°C); 13.6mm clear intake plenum"),
    ("ROV", "Gate-2", "3. Avionics & Onboard Compute", "AVI-04",
     "External I2C IST8310 Magnetometer / Compass + Shielded MAVLink UART & Slim Cat5e", "IST8310 I2C (0x0E) + USB-to-UART JST-GH (TELEM1) + 15cm Slim Cat5e", "DigiKey / Amazon",
     1, "set", 30.00, 22.00, 40.00, "IST8310 VHB-mounted forward of battery on Sled_Fore; Pi->FC MAVLink uses TELEM1 so FC USB-C stays open at front dome!"),

    # =========================================================================
    # 4. CUSTOM 4-LAYER EMI-HARDENED CARRIER PDU v3.1 (JLCPCB + DIGIKEY/MOUSER — GATE-2!)
    # =========================================================================
    ("ROV", "Gate-2", "4. Custom 4-Layer Carrier PDU v3.1 (PCBA + Parts)", "PDU-01",
     "4-Layer EMI-Hardened PCB Fabrication (5 pcs min)", "Squid_Carrier_PDU_v3.1 (90x38mm, JLC04161H, ENIG)", "JLCPCB",
     1, "lot(5)", 32.00, 25.00, 45.00, "Upload electronics/carrier_pdu/kicad/exports/gerbers/ zip (4-layer 1.6mm FR4, 1oz, ENIG, 0 ERC / 0 DRC)"),
    ("ROV", "Gate-2", "4. Custom 4-Layer Carrier PDU v3.1 (PCBA + Parts)", "PDU-02",
     "U1: 12S->12V 40W 6-Sided Shielded Isolated DC-DC", "TRACO Power THL 40-4812WI (18-75Vin->12V 3.35A)", "DigiKey / Mouser",
     1, "ea", 65.55, 62.00, 70.00, "EN 55032 Class B 6-sided shielded case; 100V/1s surge rated; Pin 6 CTRL wired to J9 Magnetic Reed Hard-Reset"),
    ("ROV", "Gate-2", "4. Custom 4-Layer Carrier PDU v3.1 (PCBA + Parts)", "PDU-03",
     "U2: 12V->5V 6A 6-Sided Shielded PoL Buck Module", "RECOM RPM5.0-6.0 (4-15Vin->5.0V 6.0A)", "DigiKey / Mouser",
     1, "ea", 9.35, 9.00, 10.50, "Powers Raspberry Pi 5 + Active Cooler at 5.0V 5A with remote sense downstream of FB1"),
    ("ROV", "Gate-2", "4. Custom 4-Layer Carrier PDU v3.1 (PCBA + Parts)", "PDU-04",
     "U3 & U4: 85V I2C Power Monitor + Bilge Leak Comparator", "TI INA238AIDGSR (MSOP-10, 0x40) + TI LM393DR (SOIC-8)", "DigiKey / Mouser",
     1, "set", 4.65, 4.20, 5.50, "16-bit 12S voltage/aux current telemetry + hardware bilge leak failsafe trigger"),
    ("ROV", "Gate-2", "4. Custom 4-Layer Carrier PDU v3.1 (PCBA + Parts)", "PDU-05",
     "5th-Order Double-Pi EMI Filter Magnetics (L1, L2, L3, FB1)", "Wuerth 744227 (2.2mH) + 744777122 (22uH) + 744777004 (4.7uH) + 742792112", "DigiKey / Mouser",
     1, "set", 10.50, 9.00, 13.00, "Delivers +35.4 dB CISPR 32 Class B QP margin & -76.1 dB @ 10MHz HomePlug band"),
    ("ROV", "Gate-2", "4. Custom 4-Layer Carrier PDU v3.1 (PCBA + Parts)", "PDU-06",
     "PDU Protection, Bulk Polymer/Low-ESR Caps, MLCCs, Y-Caps, Shunt & LEDs", "F1 Keystone 3568+5A, D1 SMBJ58A, C1-C23 (incl. 16SEPF470M, 2kV Y-caps, C23 U1_CTRL), R1-R19, LED1-3", "DigiKey / Mouser",
     1, "set", 16.50, 13.00, 22.00, "All 45 passive/protection parts per Squid_Carrier_PDU_v3_BOM.csv (+ spares incl. R19/C23 reed filter)"),
    ("ROV", "Gate-2", "4. Custom 4-Layer Carrier PDU v3.1 (PCBA + Parts)", "PDU-07",
     "PDU Board Connectors (J1-J9) + Mating Cable Plugs & Crimps", "Amass XT30PW-M + Molex 43045-1200/43025-1200 + JST-SH/GH/XH headers & pigtails (incl. J9 Reed)", "DigiKey / Mouser",
     1, "set", 19.00, 15.00, 25.00, "Includes PCB headers AND mating cable housings/crimps for split-sled harness & J9 magnetic reset"),

    # =========================================================================
    # 5. 12S BATTERY & OFF-BOARD 100A TRACTION HARNESS
    # =========================================================================
    ("ROV", "Gate-3", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-01",
     "Native 12S 6000mAh 60C Heli Stick LiPo Pack", "ManiaX MX6000-12-60 (310x54x44mm, 1635g, 266.4Wh)", "RC Heli Dist / Direct",
     1, "ea", 240.00, 200.00, 275.00, "Single stick pack; slides into 6-DOF captive Sled_Aft/Fore chute; unplugs in 2 sec via front clamped XT90-S"),
    ("ROV", "Gate-3", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-02",
     "Amass XT90-S Anti-Spark + XT90 Mated Pairs (w/ Snap Hoods)", "1x Front XT90-S Anti-Spark Pack Plug + 1x Compact Aft Service XT90", "GetFPV / Amazon",
     1, "set", 14.00, 10.00, 18.00, "Front -Y XT90-S rigidly clamped in Sled_Fore 6-DOF vise + orange XT90_Keeper_Clamp (>150N one-hand plug/unplug!)"),
    ("ROV", "Gate-3", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-03",
     "100A 58V MIDI / AMI Main Traction Fuse + Bolt-Down Holder", "Littelfuse 0498100.M (100A 58V) + Inline Holder + 2x Spare Fuses", "DigiKey / Amazon",
     1, "set", 16.00, 12.00, 22.00, "Mounted on -Y top deck traction lane (X=-56..-26); isolates 100A traction bus off-board from PDU"),
    ("ROV", "Gate-3", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-04",
     "8AWG ETFE Traction Trunk + Stranded Silicone Wire Assortment (14/18/20/24/26 AWG)", "2.5m 8AWG M22759/16-8 ETFE (Ø5.0mm), 5m 14AWG (Red/Yel/Blu), 5m 18AWG, 3m 20AWG, 3m 24/26AWG", "DigiKey / BNTECHGO",
     1, "set", 48.00, 38.00, 62.00, "Covers ALL 54 CAD-audited wire runs in wire_lengths_v82.json + 25% build margin"),
    ("ROV", "Gate-3", "5. 12S Battery & Off-Board 100A Wiring Harness", "BAT-05",
     "Adhesive-Lined Marine Heatshrink, M5 Ring Lugs, 6mm Braided Sleeve & Zip Ties", "4x M5 8AWG copper lugs + 3:1 adhesive marine heatshrink (incl. 18mm splice boots) + 6mm PET sleeve", "Amazon / DigiKey",
     1, "set", 18.00, 12.00, 25.00, "Clean MIDI fuse terminations, potted 3-to-1 motor splice boots, and sled loom bundling"),

    # =========================================================================
    # 6. CUSTOM METAL FABRICATION (SAME-LOT SENDCUTSEND 0.125" 5052-H32 — 3 PARTS, 0 DIY MACHINING!)
    # =========================================================================
    ("ROV", "Gate-3", "6. Custom Metal Fabrication (SendCutSend Same-Lot)", "FAB-01",
     'SendCutSend 0.125" 5052-H32 Al LOWER ESC Cooling Bracket (Bent, 0 Taps)', "Rear_ESC_Bracket_V99_5052_0125in.step (90-deg downward bend, 0 taps, 6x Ø3.25mm M3 thru)", "SendCutSend",
     1, "ea", 24.00, 18.00, 34.00, "V9.9 Updated: phase-pad keepout + bottom JST-SH notch; 10/10 SendCutSend S1-S9 PASS! Clamped w/ 4x M3 thin locknuts"),
    ("ROV", "Gate-3", "6. Custom Metal Fabrication (SendCutSend Same-Lot)", "FAB-02",
     'SendCutSend 0.125" 5052-H32 Al UPPER ESC Cooling Bracket (Bent, 0 Taps)', "Rear_ESC_Bracket_Upper_V99_5052_0125in.step (90-deg upward bend, 0 taps)", "SendCutSend",
     1, "ea", 22.00, 16.00, 32.00, "NEW V9.9: splits ESC cooling 49%/51% (R_par=1.88 K/W), bolts to factory BR-100665 top-center (0,+47) M3 hole!"),
    ("ROV", "Gate-3", "6. Custom Metal Fabrication (SendCutSend Same-Lot)", "FAB-03",
     'SendCutSend 0.125" 5052-H32 Al EndCap Anchor Ring (Flat Laser + 4x M4 Tap)', "EndCap_Anchor_Ring_V99_5052_0125in.step (6x Ø3.6 M3 thru + 4x M4x0.7 tap)", "SendCutSend",
     1, "ea", 18.00, 12.00, 28.00, "Same 0.125\" 5052-H32 SendCutSend cart! Clamps metal-to-metal on stock Ø108mm endcap bolts -> $0 endcap machining"),

    # =========================================================================
    # 7. 3D-PRINTED ASA HULL/SLED FILAMENT & MARINE BUOYANCY POUR FOAM
    # =========================================================================
    ("ROV", "Gate-3", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-01",
     "UV-Resistant ASA Filament — Structural Hull & Sled (1kg Spools, Bambu Lab H2D)", "Polymaker / Bambu ASA Matte Black/Slate (4.57kg V9.9 dry solid exterior + 15% waste)", "Bambu / Polymaker",
     5, "kg", 26.00, 22.00, 32.00, "V9.9 slimmed hull uses 4.57kg dry ASA (down from 5.10kg! 5x 1kg spools = 9.4% margin; all exterior parts print 100% solid!)"),
    ("ROV", "Gate-3", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-02",
     "UV-Resistant ASA Filament — High-Vis Safety Orange Accent (1kg Spool)", "Polymaker / Bambu ASA Orange (Battery_Front_Gate, XT90_Keeper_Clamp, Tailboom_Aft, nose/spinner accents)", "Bambu / Polymaker",
     1, "kg", 26.00, 22.00, 32.00, "High-vis recovery accents, Battery_Front_Gate, XT90_Keeper_Clamp, FW ballast blank & spare nose cones"),
    ("ROV", "Gate-3", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-03",
     "Closed-Cell Marine Polyurethane Pour Foam Kit (8 lb/ft³ Structural)", "U.S. Composites 8 lb/ft³ 4-lb Kit (1.724 MPa / 171m crush; yields ~14.2L; 3.53L needed)", "U.S. Composites",
     1, "kit", 36.00, 30.00, 55.00, "SF=4.28x crush @ 40m; V9.9 pours 3.53 L across 6 voxel-verified watertight bays (0 leaks around top Ø8mm bleed chimney!)"),
    ("ROV", "Gate-3", "7. 3D Printing Filament & Buoyancy Pour Foam", "MAT-04",
     "Marine 2-Part Epoxy Sealer (for trimmed foam bulkhead faces)", "West System 105/205 small pack or TotalBoat Penetrating Epoxy", "Amazon / West Marine",
     1, "kit", 24.00, 18.00, 35.00, "Seals trimmed open-bulkhead pour-foam faces waterproof prior to final hull bolting"),

    # =========================================================================
    # 8. SS316 MARINE FASTENERS, 40x BRASS INSERTS & HARDWARE (100% CAD-AUDITED!)
    # =========================================================================
    ("ROV", "Gate-3", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-01",
     "SS316 M4, M5 & M6 SHCS + 4x M6x20 Hex Coupling Nuts (48 req across 9 sizes)", "M6x20 Coupling Nut(4), M6x16(4 AftSpinners), M5x20(4 NoseCones), M4x8(4 AnchorRing), M4x14(4 TailTip + 2 Ballast), M4x16(8 ForeBlk), M4x18(10 Equator), M4x22(8 AftBlk)", "McMaster-Carr / BoltDepot",
     1, "kit", 38.00, 28.00, 52.00, "Marine A4-316 stainless; Loctite 243 on metal-to-metal ONLY (M6 coupling nuts, M4 AnchorRing, M3 flange screws — NEVER on ASA!)"),
    ("ROV", "Gate-3", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-02",
     "SS316 M4x14 & M4x12 ISO 7380 Button-Head Screws (32 req — Motor Bases + Nose Backplates)", "16x M4x14 BH (Flipsky shaft-end bases @ 0/90/180/270°) + 16x M4x12 BH (Spinner_NoseBackplate @ 45°) A4-316", "McMaster-Carr / BoltDepot",
     1, "pack", 12.00, 9.00, 18.00, "Exact lengths for 9.0mm QuadShroud clamp + 5.0mm Flipsky tapped depth (do NOT substitute longer screws!)"),
    ("ROV", "Gate-3", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-03",
     "SS316 M3, M2.5 & M2 Screws + 4x M3 Thin Nuts + 2x DIN 464 M3x28 Thumbscrews + 2x M5 Spring Plungers + 8x Nylon Washers", "M3x14(6 AnchorRing), M3x16 BH(4 Dual-Plate ESC) + 4x M3 DIN 439 SS316 Thin Hex Nuts + 8x Ø6x2.5mm Nylon Washers, M3x10(1 Upper ESC Flange), 2x DIN 464 M3x28/30 Ø12mm Thumbscrews (+2 O-rings), 2x M5x8 SS316 Spring Plungers (McMaster 84985A72), M3x18(4 Splice), M3x12(2 Lumen), M3x8(4 FC + 2 Reed), M2.5x8(2 XT90 clamp), M2.5x6(12 PDU/FX/Pi), M2x8(4 Cam)", "McMaster / Accu / BelMetric",
     1, "kit", 42.00, 30.00, 56.00, "V9.9 Updated: M3x16 BH + 4x M3 thin SS316 nuts (1.8mm tall, Loctite 243) + 8x 2.5mm nylon compression-stop washers for dual-plate ESC sandwich, 1x M3x10 top flange screw, and M3x28/30 DIN 464 thumbscrews!"),
    ("ROV", "Gate-3", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-04",
     "High-Cycle Brass Heat-Set Threaded Inserts (40 req — 100% CAD Audited!)", "16x M4x8.0 (OD 5.4: 8x QuadShroud ForeBlk + 8x Top-Entry Equator), 2x M4x6.0 (Belly Ballast), 2x M3x6.8 (BatGate), 4x M3x4.0 (FC), 12x M2.5x4.0 (PDU/FX/Pi), 4x M2x4.8 (Cam)", "CNC Kitchen / Ruthex",
     1, "kit", 24.00, 18.00, 32.00, "Exact count = 40 brass inserts installed across all high-cycle service & avionics joints (order 20% extra spares)"),
    ("ROV", "Gate-3", "8. SS316 Marine Fasteners, Inserts & Hardware", "HDW-05",
     "Dual-Function M3 Drawer-Guide Standoffs (2x) + M3x14 Studs + 4mm Tether Kellums Grip + Spare Ø2x13.4mm Pins", "2x Ø5.0x15mm M3 Round Al FPV Standoffs + 2x M3x14 SS316 Set-Screw Studs + 4mm Dyneema/Kellums Grip + 4x Ø2x13.4 SS316 Dowel Pins", "PyroDrone / McMaster",
     1, "set", 18.00, 12.00, 26.00, "Bolts Rear_ESC_Bracket straight into BR-100665 factory (±47,0) M3 holes & guides Sled_Aft; spare Ø2x13.4mm prop shear pins"),

    # =========================================================================
    # 9. ASSEMBLY CONSUMABLES, HIGH-K THERMAL PADS, REED HARD-RESET & SEALANTS
    # =========================================================================
    ("ROV", "Gate-3", "9. Assembly Consumables, Thermal Pads & Sealants", "CON-01",
     "High-k Soft Silicone Thermal Pad (12-15 W/m·K, 2.0mm thick -> compresses to 1.50mm) + Thermal Paste", "Gelid GP-Ultimate 15 W/m·K (90x50x2.0mm x2 or 120x120x2.0mm) + Noctua NT-H1 paste (bracket-to-flange)", "Amazon / DigiKey",
     1, "set", 22.00, 16.00, 30.00, "V9.9 Upgrade: cut 4x strips (36x11.3mm w/ 2x Ø3mm holes) for top & bottom ESC MOSFET banks; compresses 25% to exact 1.50mm!"),
    ("ROV", "Gate-3", "9. Assembly Consumables, Thermal Pads & Sealants", "CON-02",
     "1.5mm & 3.0mm Closed-Cell EPDM Grip/Preload Foam Strip + Battery Velcro Straps", "1.5mm EPDM sheet (WTE tube clamshell friction grip) + 3.0mm EPDM strip (battery ceiling & drawer bumper)", "McMaster / Amazon",
     1, "set", 16.00, 12.00, 24.00, "1.5mm EPDM wraps 4in tube under ForeBlend clamps (0.60mm preload gap); 3.0mm cushions LiPo stick & front bumper"),
    ("ROV", "Gate-3", "9. Assembly Consumables, Thermal Pads & Sealants", "CON-03",
     "Molykote 111 O-Ring Grease + Silicone Conformal Coat + Loctite 243 Blue", "Molykote 111 tube + MG Chemicals 422C + Loctite 243 (METAL THREADS ONLY!)", "Amazon / DigiKey",
     1, "set", 38.00, 28.00, 48.00, "CRITICAL: Never let Loctite 243 touch ASA plastic or acrylic dome (causes instant stress crazing!)"),
    ("ROV", "Gate-2", "9. Assembly Consumables, Thermal Pads & Sealants", "CON-04",
     "Starboard-Side Clear-Dome Magnetic Reed Hard-Reset Sensor + N52 Magnet", "Littelfuse 59140-1-S-02-A (SPST-NO potted w/ 300mm leads) + Ø12x5mm N52 Magnet", "DigiKey / Amazon",
     1, "set", 8.00, 6.00, 12.00, "Bolts (2x M3x8) to Sled_Fore starboard (~2:30) dome arm -> reaches PDU J9 (~270mm path, 0 splice!); touch magnet to dome to hard-reboot"),

    # =========================================================================
    # 10. TOPSIDE CONTROL, FATHOM SLIM 1-PAIR TETHER & 12S CHARGING (GSE)
    # =========================================================================
    ("GSE", "Gate-3", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-01",
     "Blue Robotics Fathom Slim ROV Tether (1-Pair Ø4.0mm; 50m Default / 100m Alt)", "FATHOM-SLIM-TETHER (1x 26AWG UTP, 300 lb Kevlar, Ø4.0mm, $5/m)", "Blue Robotics",
     50, "m", 5.00, 4.50, 6.00, "-47% tether drag vs 4-pair; 1.4kg/100m; max 200m; add +$250 for 100m"),
    ("GSE", "Gate-2", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-02",
     "Fathom-X Tether Interface Box (FXTI — Topside USB/Eth)", "FXTI-R2 (complete topside box w/ Binder connector)", "Blue Robotics",
     1, "ea", 260.00, 155.00, 270.00, "Low col reflects DIY 2nd Fathom-X board ($145) in a $10 project enclosure"),
    ("GSE", "Gate-3", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-03",
     "12S LiPo Balance Charger + DC Power Supply", "iCharger DX12 ($300) + 24V/48V PSU ($80) [or Dual-6S HOTA D6 Pro ~$120]", "BuddyRC / Amazon",
     1, "set", 380.00, 130.00, 420.00, "Low col = budget dual-6S charger charging split 6S balance taps; Expected = native 12S"),
    ("GSE", "Gate-3", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-04",
     "Blue Robotics Vacuum Leak-Test Hand Pump + Gauge Kit", "WTE-VACUUM-PUMP-KIT (mates to M10 vent plug)", "Blue Robotics",
     1, "ea", 35.00, 30.00, 45.00, "Mandatory pre-dive -10 inHg vacuum leak verification before every wet launch"),
    ("GSE", "Gate-2", "10. Topside Tether, Control & 12S Charging (GSE)", "GSE-05",
     "USB Pilot Controller (Xbox / Logitech F310) + Tether Reel", "QGroundControl / Cockpit gamepad + hand cord reel", "Amazon",
     1, "set", 55.00, 35.00, 120.00, "Assumes you already own a laptop for BlueOS Cockpit / QGroundControl"),
]

NORMALIZED_ROWS = []
for row in MASTER_ROWS:
    scope, gate, cat, lid, item, mpn, vendor, qty, unit, u_exp, u_low, u_high, notes = row
    ext_exp = round(qty * u_exp, 2)
    ext_low = round(qty * u_low, 2)
    ext_high = round(qty * u_high, 2)
    NORMALIZED_ROWS.append({
        "Scope": scope,
        "Gate": gate,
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

MFG_DIR.mkdir(parents=True, exist_ok=True)
fieldnames = [
    "Scope", "Gate", "Category", "Line_ID", "Item", "MPN_or_Spec", "Vendor",
    "Qty", "Unit", "Unit_Expected_USD", "Ext_Low_USD", "Ext_Expected_USD", "Ext_High_USD", "Notes",
]
for csv_out in (MFG_DIR / "Squid_V9_9_Master_BOM.csv", ROOT / "Squid_V9_9_Master_BOM.csv"):
    with csv_out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(NORMALIZED_ROWS)

# 2. Write detailed Carrier PDU v3.1 Priced BOM CSV (synced 1:1 to KiCad 10 Squid_Carrier_PDU_v3_BOM.csv!)
PDU_PRICES = {
    "C1": 0.42, "C2": 0.55, "C4": 0.55, "C3": 0.65, "C5": 0.12, "C6": 0.35, "C7": 0.35, "C8": 0.55,
    "C9": 0.25, "C12": 0.25, "C13": 0.25, "C10": 0.08, "C14": 0.08, "C15": 1.65, "C16": 0.30, "C17": 0.30,
    "C18": 0.08, "C19": 0.10, "C20": 0.08, "C21": 0.08, "C22": 0.08, "C23": 0.08,
    "D1": 0.45, "F1": 1.85, "FB1": 0.38,
    "J1": 0.95, "J2": 3.45, "J3": 0.72, "J4": 0.48, "J5": 0.38, "J6": 0.55, "J7": 0.28, "J8": 0.62, "J9": 0.48,
    "L1": 4.25, "L2": 2.95, "L3": 2.90, "LED1": 0.15, "LED2": 0.15, "LED3": 0.15,
    "MH1": 0.0, "MH2": 0.0, "MH3": 0.0, "MH4": 0.0,
    "R1": 0.45, "R2": 0.05, "R3": 0.05, "R4": 0.12, "R5": 0.05, "R8": 0.05, "R9": 0.05,
    "R10": 0.05, "R11": 0.05, "R12": 0.05, "R13": 0.05, "R14": 0.05, "R15": 0.08,
    "R16": 0.05, "R17": 0.05, "R18": 0.08, "R19": 0.05,
    "U1": 65.55, "U2": 9.35, "U3": 4.20, "U4": 0.45,
}
kicad_bom = PDU_DIR / "kicad" / "exports" / "Squid_Carrier_PDU_v3_BOM.csv"
pdu_priced_csv = PDU_DIR / "squid_carrier_pdu_v3_bom_priced.csv"
pdu_rows = []
pdu_parts_total = 0.0
with kicad_bom.open("r", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        ref = r.get("Refs") or r.get("Reference") or ""
        qty = int(r.get("Qty") or r.get("QUANTITY") or 1)
        unit_p = PDU_PRICES.get(ref, 0.25)
        ext_p = round(qty * unit_p, 2)
        pdu_parts_total += ext_p
        pdu_rows.append({
            "Reference": ref,
            "Qty": qty,
            "Value": r.get("Value", ""),
            "MPN": r.get("MPN", ""),
            "Footprint": r.get("Footprint", ""),
            "Unit_USD": f"{unit_p:.2f}",
            "Ext_USD": f"{ext_p:.2f}",
            "Description": r.get("Description", ""),
        })
pdu_rows.append({
    "Reference": "PCB",
    "Qty": 5,
    "Value": "Squid_Carrier_PDU_v3.1 (90x38mm 4L ENIG)",
    "MPN": "JLCPCB JLC04161H-7628 1.6mm 1oz",
    "Footprint": "90.0 x 38.0 mm",
    "Unit_USD": "6.40",
    "Ext_USD": "32.00",
    "Description": "5x 4-layer ENIG PCBs incl. air shipping (minimum lot, Rev 3.1 w/ J9 Reed Reset)",
})
with pdu_priced_csv.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["Reference", "Qty", "Value", "MPN", "Footprint", "Unit_USD", "Ext_USD", "Description"])
    w.writeheader()
    w.writerows(pdu_rows)

# 3. Print exact verified rollups
cat_totals = defaultdict(lambda: [0.0, 0.0, 0.0])
scope_totals = defaultdict(lambda: [0.0, 0.0, 0.0])
gate_totals = defaultdict(lambda: [0.0, 0.0, 0.0])
for r in NORMALIZED_ROWS:
    for d, k in ((cat_totals, r["Category"]), (scope_totals, r["Scope"]), (gate_totals, r["Gate"])):
        d[k][0] += r["Ext_Low_USD"]
        d[k][1] += r["Ext_Expected_USD"]
        d[k][2] += r["Ext_High_USD"]

print(f"Wrote Squid_V9_9_Master_BOM.csv ({len(NORMALIZED_ROWS)} line items)")
print(f"Wrote {pdu_priced_csv.name} ({len(pdu_rows)} PCB BOM lines; 1-board components = ${pdu_parts_total:.2f}, +5x PCBs = ${pdu_parts_total + 32.0:.2f})\n")
print("=== SUBSYSTEM COST ROLLUP (USD) ===")
for cat in sorted(cat_totals.keys(), key=lambda s: int(s.split(".")[0])):
    lo, ex, hi = cat_totals[cat]
    print(f"  {cat:54s} | Low ${lo:7.2f} | Exp ${ex:7.2f} | High ${hi:7.2f}")

rov_lo, rov_ex, rov_hi = scope_totals["ROV"]
gse_lo, gse_ex, gse_hi = scope_totals["GSE"]
g2_lo, g2_ex, g2_hi = gate_totals["Gate-2"]
g3_lo, g3_ex, g3_hi = gate_totals["Gate-3"]
tot_lo, tot_ex, tot_hi = rov_lo + gse_lo, rov_ex + gse_ex, rov_hi + gse_hi
print("-" * 94)
print(f"  {'GATE-2 BENCH HITL AVIONICS + FXTI + PDU v3.1':54s} | Low ${g2_lo:7.2f} | Exp ${g2_ex:7.2f} | High ${g2_hi:7.2f}")
print(f"  {'GATE-3 FULL BUILD (Hull + Props + Motors + LiPo + GSE)':54s} | Low ${g3_lo:7.2f} | Exp ${g3_ex:7.2f} | High ${g3_hi:7.2f}")
print(f"  {'ROV VEHICLE ONLY (Categories 1-9)':54s} | Low ${rov_lo:7.2f} | Exp ${rov_ex:7.2f} | High ${rov_hi:7.2f}")
print(f"  {'GROUND SUPPORT / TETHER / CHARGER (Category 10)':54s} | Low ${gse_lo:7.2f} | Exp ${gse_ex:7.2f} | High ${gse_hi:7.2f}")
print(f"  {'TURNKEY READY-TO-DIVE TOTAL (50m Tether)':54s} | Low ${tot_lo:7.2f} | Exp ${tot_ex:7.2f} | High ${tot_hi:7.2f}")
print(f"  {'+ Est. Shipping/Tax/Tariff Buffer (~10%)':54s} | Low ${tot_lo*1.1:7.2f} | Exp ${tot_ex*1.1:7.2f} | High ${tot_hi*1.1:7.2f}")

summary = {
    "version": "V9.9",
    "pdu_1board_components_usd": round(pdu_parts_total, 2),
    "pdu_with_5pcbs_usd": round(pdu_parts_total + 32.0, 2),
    "categories": {k: {"low": round(v[0], 2), "exp": round(v[1], 2), "high": round(v[2], 2)} for k, v in cat_totals.items()},
    "gate2_hitl": {"low": round(g2_lo, 2), "exp": round(g2_ex, 2), "high": round(g2_hi, 2)},
    "gate3_full_build": {"low": round(g3_lo, 2), "exp": round(g3_ex, 2), "high": round(g3_hi, 2)},
    "rov_only": {"low": round(rov_lo, 2), "exp": round(rov_ex, 2), "high": round(rov_hi, 2)},
    "gse_only": {"low": round(gse_lo, 2), "exp": round(gse_ex, 2), "high": round(gse_hi, 2)},
    "turnkey_50m": {"low": round(tot_lo, 2), "exp": round(tot_ex, 2), "high": round(tot_hi, 2)},
    "turnkey_50m_with_10pct_ship_tax": {"low": round(tot_lo * 1.1, 2), "exp": round(tot_ex * 1.1, 2), "high": round(tot_hi * 1.1, 2)},
}
(MFG_DIR / "Squid_V9_9_BOM_Summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
