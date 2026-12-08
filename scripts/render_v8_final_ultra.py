"""Render Final Ultra-Quality Native Vulkan GPU Views & In-Memory Exploded Print-Split View for Project Squid V8."""

from __future__ import annotations

import shutil
from pathlib import Path
from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
ASM = ROOT / "cad" / "asm_squid_rov.sc"
P02 = ROOT / "cad" / "parts" / "02_quad_shroud_module.sc"
OUT_DIR = ROOT / "renders" / "v8_final_ultra"
ART_DIR = Path(
    r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\v8_final"
)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Ultra-Quality Assembled Showcase Views (1600x1050, quality="ultra")
    views = [
        ("squid_v8_hero_front.png",      {"target": [-210, 0, 12], "yaw": -0.78, "pitch": 0.28, "distance": 1200}, None),
        ("squid_v8_hero_rear.png",       {"target": [-225, 0, 10], "yaw": +0.78, "pitch": 0.28, "distance": 1200}, None),
        ("squid_v8_side.png",            {"target": [-215, 0, 12], "yaw":  0.0,  "pitch": 0.0,  "distance": 1230}, None),
        ("squid_v8_nose.png",            {"target": [   0, 0, 10], "yaw": -1.5708, "pitch": 0.0, "distance": 650}, None),
        ("squid_v8_top.png",             {"target": [-215, 0,  0], "yaw":  0.0,  "pitch": 1.56, "distance": 1230}, None),
        ("squid_v8_cutaway_y0.png",      {"target": [-215, 0, 16], "yaw":  0.0,  "pitch": 0.04, "distance": 1200}, "y=0,flip"),
        ("squid_v8_cutaway_pour.png",    {"target": [-215, 0, 16], "yaw":  0.0,  "pitch": 0.04, "distance": 1200}, "y=18,flip"),
        ("squid_v8_harness_closeup.png", {"target": [-225, 10, 15], "yaw": +0.62, "pitch": 0.28, "distance": 520}, "y=0,flip"),
    ]
    for fname, cam, sec in views:
        out = OUT_DIR / fname
        print(f"Rendering {fname} (1600x1050 ultra)...")
        SC.snapshot_cad(ASM, out, camera=cam, section=sec, width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True)
        shutil.copy2(out, ART_DIR / fname)

    ev_asm = SC.eval_design(ASM)
    all_asm_names = [b["name"] for b in ev_asm["bodies"]]

    # 2. In-Memory Exploded Modular 256mm Print-Split View of Canonical Upper-Right Outrunner Quadrant Pod
    #    Shows stationary Motor_NoseCone, sleek zero-hoop ForeBlend_Upper_R, monolithic QuadShroud_Quadrant (full rounded Kort duct
    #    + integral 3-vane stator hub!), aft-sliding outrunner Ref_F5085_Motor, transparent Ref_PropExclusionZone, and Tailboom_Mid_Upper_R!
    keep_ur_pod = {
        "QuadShroud_Quadrant", "ForeBlend_Upper_R", "Tailboom_Mid_Upper_R",
        "Motor_NoseCone", "Ref_F5085_Motor", "Ref_PropExclusionZone",
    }
    hide_non_ur = [n for n in all_asm_names if n not in keep_ur_pod]
    explode_cmds = [
        SC.cmd("browser.visibility", items=hide_non_ur, visible=False),
        SC.cmd("solid.move", bodies=["Motor_NoseCone"],        translate=[+210.0, 0.0, 0.0]),
        SC.cmd("solid.move", bodies=["ForeBlend_Upper_R"],     translate=[+125.0, 0.0, 0.0]),
        SC.cmd("solid.move", bodies=["Ref_F5085_Motor"],       translate=[ -95.0, 0.0, 0.0]),
        SC.cmd("solid.move", bodies=["Ref_PropExclusionZone"], translate=[-165.0, 0.0, 0.0]),
        SC.cmd("solid.move", bodies=["Tailboom_Mid_Upper_R"],  translate=[-225.0, 0.0, 0.0]),
    ]
    exp_out = OUT_DIR / "squid_v8_quadrant_exploded.png"
    print(f"Rendering {exp_out.name} (exploded canonical monolithic outrunner quadrant)...")
    SC.snapshot_cad(
        ASM, exp_out, commands=explode_cmds,
        camera={"target": [-215, 82, 82], "yaw": -0.68, "pitch": 0.34, "distance": 1060},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(exp_out, ART_DIR / exp_out.name)

    # 2B. Dedicated X-Ray Motor & Light Wiring Showcase (all 33 exterior + interior wires 100% visible!)
    hide_hull = [
        n for n in all_asm_names
        if n.startswith((
            "QuadShroud_Quadrant", "ForeBlend_", "Tailboom_Mid_",
            "Motor_NoseCone", "Ref_PropExclusionZone", "Dorsal_Spine_Aft",
            "Dorsal_Light_Cowl", "Cowl_TubeClamp_Lower", "Tailboom_Aft",
            "Keel_", "Ventral_Keel_", "Ballast_Spacer_", "Ref_Ballast_",
        ))
    ]
    wire_cmds = [SC.cmd("browser.visibility", items=hide_hull, visible=False)]
    wire_out = OUT_DIR / "squid_v8_motor_light_wiring.png"
    print(f"Rendering {wire_out.name} (1600x1050 ultra X-ray of all 33 wires)...")
    SC.snapshot_cad(
        ASM, wire_out, commands=wire_cmds,
        camera={"target": [-105, 0, 18], "yaw": -0.62, "pitch": 0.30, "distance": 760},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(wire_out, ART_DIR / wire_out.name)

    wire_rear_out = OUT_DIR / "squid_v8_motor_light_wiring_rear.png"
    print(f"Rendering {wire_rear_out.name} (1600x1050 ultra rear 3/4 X-ray of penetrator & ESC wiring)...")
    SC.snapshot_cad(
        ASM, wire_rear_out, commands=wire_cmds,
        camera={"target": [-145, 0, 18], "yaw": +0.68, "pitch": 0.32, "distance": 660},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(wire_rear_out, ART_DIR / wire_rear_out.name)

    # 2C. Dedicated Internal Tube Avionics, Sheet-Metal ESC Bracket, 2-Plug Quick-Disconnect & Slide-Out Drawer Close-Up!
    keep_sled_prefixes = (
        "Sled_", "Rear_ESC_", "Battery_Rear_Stop",
        "Ref_LiPo_", "Ref_PiZero", "Ref_FC_", "Ref_ESC_", "Ref_Camera_",
        "Ref_Carrier_PDU", "Ref_FathomX", "Ref_Fuse_", "Conn_", "Dowel_",
        "Ref_WTE_EndCap_Aft", "Ref_WTE_Tube", "Ref_WTE_Flange_Fore", "Ref_WTE_Dome",
        "Screw_RearPod_", "Screw_SledSplice_", "Insert_SledSplice_",
        "Screw_BatStop_", "Insert_BatStop_",
        "Screw_ESC_", "Screw_FC_", "Insert_FC_",
        "Screw_PDU_", "Insert_PDU_", "Screw_FathomX_", "Insert_FathomX_",
        "Screw_PiZero_", "Insert_PiZero_", "Screw_Cam_", "Insert_Cam_",
        "Cable_12S_", "Wire_12S_", "Wire_Int", "Wire_PDU_", "Wire_FC_", "Wire_FathomX_",
    )
    hide_for_sled = [n for n in all_asm_names if not n.startswith(keep_sled_prefixes)]
    sled_out = OUT_DIR / "squid_v8_internal_sled_avionics.png"
    print(f"Rendering {sled_out.name} (1600x1050 ultra close-up of Option B slide-out drawer, seawater ESC wedge & harness)...")
    SC.snapshot_cad(
        ASM, sled_out,
        commands=[SC.cmd("browser.visibility", items=hide_for_sled, visible=False)],
        camera={"target": [-10, 0, 12], "yaw": -0.58, "pitch": 0.42, "distance": 510},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(sled_out, ART_DIR / sled_out.name)

    # 2C-b. Dedicated Close-Up of Fixed Rear Seawater-Cooled ESC Thermal Wedge + Stowed Service S-Loops + 2-Plug Split!
    wedge_out = OUT_DIR / "squid_v8_esc_wedge_closeup.png"
    print(f"Rendering {wedge_out.name} (1600x1050 ultra close-up of seawater ESC wedge, S-loops & XT90-S/Micro-Fit split)...")
    SC.snapshot_cad(
        ASM, wedge_out,
        commands=[SC.cmd("browser.visibility", items=hide_for_sled, visible=False)],
        camera={"target": [-92, 0, 20], "yaw": -0.62, "pitch": 0.34, "distance": 300},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(wedge_out, ART_DIR / wedge_out.name)

    # 2C-c. Dedicated Close-Up of Positive 6-DOF Battery Retention (Orange Bolted U-Gate + Standing 41mm XT90 + Walled 7.1mm -Y 10AWG Conduit + Balance Dock!)
    keep_batret_prefixes = (
        "Sled_Aft", "Sled_Fore", "Battery_Rear_Stop", "Ref_LiPo_12S_Stick",
        "Screw_BatStop_", "Insert_BatStop_", "Screw_SledSplice_",
        "Conn_Pack_XT90", "Conn_BalPlug_", "Conn_XT90S_", "Conn_MicroFit",
        "Ref_Fuse_100A", "Ref_Carrier_PDU", "Cable_12S_", "Wire_12S_",
    )
    hide_for_batret = [n for n in all_asm_names if not n.startswith(keep_batret_prefixes)]
    batret_out = OUT_DIR / "squid_v8_battery_retention_closeup.png"
    print(f"Rendering {batret_out.name} (1600x1050 ultra rear 3/4 close-up of 6-DOF battery retention, standing 41mm XT90 & true-OD 10AWG conduit)...")
    SC.snapshot_cad(
        ASM, batret_out,
        commands=[SC.cmd("browser.visibility", items=hide_for_batret, visible=False)],
        camera={"target": [-105, -6, 4], "yaw": +0.70, "pitch": 0.36, "distance": 310},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(batret_out, ART_DIR / batret_out.name)

    # 2D. Dedicated Monolithic Outrunner Stator Hub Close-Up (Canonical UR Pod: Integral 3-Vane Hub + R=3mm Rolling Fillets +
    #     Stationary Outrunner Wire-End Base Bolts + Compact PCD Ø21mm NoseCone Inserts + Shielded 3-Phase Wire Conduit!)
    keep_stator = {
        "QuadShroud_Quadrant", "Ref_F5085_Motor",
        "Cable_Motor_PhaseA", "Cable_Motor_PhaseB", "Cable_Motor_PhaseC",
        "Screw_OutrunnerBase_M4_1", "Screw_OutrunnerBase_M4_2", "Screw_OutrunnerBase_M4_3", "Screw_OutrunnerBase_M4_4",
        "Insert_NoseCone_M4_1", "Insert_NoseCone_M4_2", "Insert_NoseCone_M4_3", "Insert_NoseCone_M4_4",
        "Screw_HullAnchor_M4",
    }
    hide_for_stator = [n for n in all_asm_names if n not in keep_stator]
    stator_out = OUT_DIR / "squid_v8_outrunner_monolithic_mount.png"
    print(f"Rendering {stator_out.name} (1600x1050 ultra close-up of monolithic 3-vane outrunner stator mount & R=3mm fillets)...")
    SC.snapshot_cad(
        ASM, stator_out,
        commands=[SC.cmd("browser.visibility", items=hide_for_stator, visible=False)],
        camera={"target": [-165, 93, 93], "yaw": -0.82, "pitch": 0.30, "distance": 300},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(stator_out, ART_DIR / stator_out.name)
    # Also refresh legacy filename so any cached link never shows stale V7 geometry
    shutil.copy2(stator_out, ART_DIR / "squid_v8_bolted_stator_mount.png")

    # 2E. Dedicated Front Collar & Side-Bolted Wrap-Strap + Torpedo Tail Close-Ups!
    cowl_out = OUT_DIR / "squid_v8_cowl_clamp_closeup.png"
    print(f"Rendering {cowl_out.name} (1600x1050 ultra close-up of sleek front collar & 4-bolt contour wrap-strap)...")
    SC.snapshot_cad(
        ASM, cowl_out,
        camera={"target": [35, 10, 42], "yaw": -0.82, "pitch": 0.24, "distance": 340},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(cowl_out, ART_DIR / cowl_out.name)

    tail_out = OUT_DIR / "squid_v8_torpedo_tail_closeup.png"
    print(f"Rendering {tail_out.name} (1600x1050 ultra close-up of bump-free spherical torpedo tail & 4-bolt tether rail)...")
    SC.snapshot_cad(
        ASM, tail_out,
        camera={"target": [-460, 0, 15], "yaw": +1.18, "pitch": 0.26, "distance": 540},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(tail_out, ART_DIR / tail_out.name)

    # 2F. Dedicated Integral Conformal Ventral Keel Ballast System Underside 3/4 Close-Up!
    keel_out = OUT_DIR / "squid_v8_keel_ballast_closeup.png"
    print(f"Rendering {keel_out.name} (1600x1050 ultra underside 3/4 close-up of conformal teardrop ventral keel & flush BR-101039 weights)...")
    SC.snapshot_cad(
        ASM, keel_out,
        camera={"target": [-185, 0, -112], "yaw": -0.68, "pitch": -0.34, "distance": 510},
        width=1600, height=1050, quality="ultra", no_grid=True, no_axes=True,
    )
    shutil.copy2(keel_out, ART_DIR / keel_out.name)

    # 3. Copy FEA heatmap & bright false-color diagnostic hero to artifacts folder
    fea_png = ROOT / "reports" / "fea_stator.png"
    if fea_png.exists():
        shutil.copy2(fea_png, ART_DIR / "fea_stator.png")
    fc_hero = Path(
        r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\scratch\fc_audit\fc_01_overall_front.png"
    )
    if fc_hero.exists():
        shutil.copy2(fc_hero, ART_DIR / "squid_v8_falsecolor_audit.png")

    print(f"\nAll ultra-quality renders staged -> {ART_DIR}")


if __name__ == "__main__":
    main()
