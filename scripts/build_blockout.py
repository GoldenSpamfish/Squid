"""Step 3: Mandatory 2-Minute Visual Blockout Gate for Project Squid Interceptor ROV.

Builds all BOM COTS reference hardware (Blue Robotics 4"x400mm WTE + Polycarbonate Dome +
O-ring flanges + Rear Al End Cap + Penetrators, 4x Flipsky F5085 motors + 140mm pusher props,
2x Lumen R2 lights, Low-Light HD USB Camera, Zeee 6S 8000mAh LiPo, AM32 ESC, Lucid H7 FC,
Pi Zero) plus the macro interceptor airframe blockout (clamps, 4x X-pylons, 4x torpedo nacelles,
blended dorsal buoyancy spine, CG tether rail, recessed light pods, and tapered tailcone).

Runs native SolidCraft Vulkan GPU renders so we visually verify interceptor proportions,
camera FOV clearance, propeller clearances, and zero collisions BEFORE full detailing!
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

ROOT = Path(__file__).resolve().parent.parent
CAD_DIR = ROOT / "cad"
RENDERS_DIR = ROOT / "renders" / "blockout"
BLOCKOUT_SC = CAD_DIR / "squid_rov_blockout.sc"

# Color palette matching the matte stealth black Quantum Systems N3XT interceptor reference
COLOR_STEALTH_CARBON = [36, 40, 46]
COLOR_STEALTH_DARK = [28, 31, 36]
COLOR_STEALTH_ACCENT = [58, 66, 76]
COLOR_ACRYLIC_TUBE = [180, 218, 240]
COLOR_DOME_GLASS = [195, 228, 250]
COLOR_ALU_ANODIZED = [165, 172, 180]
COLOR_PROP_CARBON = [42, 46, 52]
COLOR_SPINNER_SILVER = [212, 218, 226]
COLOR_MOTOR_BLACK = [46, 50, 56]
COLOR_MOTOR_COPPER = [192, 112, 54]
COLOR_LUMEN_BODY = [44, 96, 152]
COLOR_LUMEN_LENS = [245, 236, 175]
COLOR_LIPO_BLUE = [42, 86, 168]
COLOR_PCB_GREEN = [38, 122, 68]
COLOR_FOAM_YELLOW = [232, 198, 72]
COLOR_TETHER_ORANGE = [228, 118, 32]


def _revolve_profile_x(
    sketch_name: str,
    pts_xr: List[tuple[float, float]],
    body_name: str,
    feat_name: str,
    *,
    plane: str = "XY",
    axis: str = "X",
    operation: str = "new",
    targets: List[str] | None = None,
) -> List[SC.Cmd]:
    """Revolve a closed (X, R) profile around the X axis (in XY plane where sketch x=X, y=R)."""
    cmds: List[SC.Cmd] = [
        SC.cmd("sketch.create", plane=plane, name=sketch_name),
        SC.cmd(
            "sketch.line",
            points=[[round(float(x), 4), round(float(r), 4)] for x, r in pts_xr],
            closed=True,
            infer=False,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd(
            "solid.revolve",
            sketch=sketch_name,
            axis=axis,
            angle="360 deg",
            operation=operation,
            targets=targets,
            body_name=body_name if operation == "new" else None,
            name=feat_name,
        ),
    ]
    return cmds


def build_blockout() -> Path:
    cmds: List[SC.Cmd] = [
        # --- Master Parametric Dimensions ---
        SC.add_param("tube_od", "114.3 mm", comment="Blue Robotics 4in acrylic tube OD"),
        SC.add_param("tube_id", "101.6 mm", comment="Blue Robotics 4in acrylic tube ID"),
        SC.add_param("tube_len", "400.0 mm", comment="Blue Robotics 4in acrylic tube length"),
        SC.add_param("clamp_gap", "2.4 mm", comment="Split clamp preload gap (>= 2.0 mm)"),
        SC.add_param("motor_r", "175.0 mm", comment="Radial offset of 4x X-motors from centerline"),
        SC.add_param("motor_x", "-45.0 mm", comment="Axial center of Flipsky F5085 motors"),
        SC.add_param("prop_dia", "140.0 mm", comment="Nominal open pusher propeller diameter"),
        SC.add_param("motor_od", "49.5 mm", comment="Flipsky F5085 motor OD"),
        SC.add_param("motor_len", "85.0 mm", comment="Flipsky F5085 motor length"),
        SC.add_param("motor_pcd", "30.0 mm", comment="Flipsky F5085 4xM4 faceplate bolt circle"),

        # ======================================================================
        # 1. COTS REFERENCE: Blue Robotics 4" x 400mm Watertight Enclosure
        # ======================================================================
        SC.new_component("Ref_WTE_Enclosure", parent="root", activate=True, grounded=True),
        # Acrylic Tube (X = -200 to +200, OD = 114.3, ID = 101.6)
        SC.cmd("solid.cylinder", diameter="tube_od", height="tube_len", base=[-200.0, 0.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Ref_WTE_Tube", name="WTE_Tube_Outer"),
        SC.cmd("solid.cylinder", diameter="tube_id", height="402 mm", base=[-201.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_Tube"], name="WTE_Tube_Bore"),
        # Front O-Ring Flange + Dome Retaining Ring (X = +200 to +218)
        SC.cmd("solid.cylinder", diameter="tube_od", height="18 mm", base=[200.0, 0.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Ref_WTE_Flange_Fore", name="WTE_Flange_Fore"),
        SC.cmd("solid.cylinder", diameter="87 mm", height="20 mm", base=[199.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Ref_WTE_Flange_Fore"], name="WTE_Flange_Fore_Bore"),
        # Optically Clear Polycarbonate Dome (hemisphere centered at X = +218, R_out = 47.25, R_in = 43.5)
        SC.cmd("sketch.create", plane="XY", name="Ref_Dome_Sk"),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[265.25, 0.0], end=[218.0, 47.25], connect=True),
        SC.cmd("sketch.line", points=[[218.0, 47.25], [218.0, 43.5]], closed=False, infer=False),
        SC.cmd("sketch.arc.center_point", center=[218.0, 0.0], start=[218.0, 43.5], end=[261.5, 0.0], clockwise=True, connect=True),
        SC.cmd("sketch.line", points=[[261.5, 0.0], [265.25, 0.0]], closed=False, infer=False),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="Ref_Dome_Sk", axis="X", angle="360 deg", operation="new", body_name="Ref_WTE_Dome", name="WTE_Dome_Rev"),
        # Rear O-Ring Flange + Aluminum Penetrator End Cap (X = -218 to -200)
        SC.cmd("solid.cylinder", diameter="tube_od", height="18 mm", base=[-218.0, 0.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Ref_WTE_EndCap_Aft", name="WTE_EndCap_Aft"),
        # Representative Rear WetLink Penetrators (4x M14 @ +-45 deg on R=34mm, 2x M10 @ +-Y, 1x M10 @ +Z, 1x Vent @ -Z)
        SC.cmd("solid.cylinder", diameter=20.0, height=23.0, base=[-241.0, 24.0, 24.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_M14_UR", name="Pen_M14_UR"),
        SC.cmd("solid.cylinder", diameter=20.0, height=23.0, base=[-241.0, -24.0, 24.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_M14_UL", name="Pen_M14_UL"),
        SC.cmd("solid.cylinder", diameter=20.0, height=23.0, base=[-241.0, -24.0, -24.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_M14_LL", name="Pen_M14_LL"),
        SC.cmd("solid.cylinder", diameter=20.0, height=23.0, base=[-241.0, 24.0, -24.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_M14_LR", name="Pen_M14_LR"),
        SC.cmd("solid.cylinder", diameter=15.0, height=20.0, base=[-238.0, 0.0, 34.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_Tether", name="Pen_Tether"),
        SC.cmd("solid.cylinder", diameter=15.0, height=20.0, base=[-238.0, 34.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_LumenP", name="Pen_LumenP"),
        SC.cmd("solid.cylinder", diameter=15.0, height=20.0, base=[-238.0, -34.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_LumenS", name="Pen_LumenS"),
        SC.cmd("solid.cylinder", diameter=15.0, height=18.0, base=[-236.0, 0.0, -34.0], axis=[1, 0, 0], operation="new", body_name="Ref_Pen_Vent", name="Pen_Vent"),

        SC.assign_appearance(color=COLOR_ACRYLIC_TUBE, opacity=0.35, bodies=["Ref_WTE_Tube"]),
        SC.assign_appearance(color=COLOR_DOME_GLASS, opacity=0.30, bodies=["Ref_WTE_Dome"]),
        SC.assign_appearance(color=COLOR_ALU_ANODIZED, bodies=["Ref_WTE_Flange_Fore", "Ref_WTE_EndCap_Aft"]),
        SC.assign_appearance(color=SC.COLOR_DARK_CHARCOAL, bodies=[
            "Ref_Pen_M14_UR", "Ref_Pen_M14_UL", "Ref_Pen_M14_LL", "Ref_Pen_M14_LR",
            "Ref_Pen_Tether", "Ref_Pen_LumenP", "Ref_Pen_LumenS", "Ref_Pen_Vent",
        ]),

        # ======================================================================
        # 2. COTS REFERENCE: Internal Electronics (Camera, 6S LiPo, ESC, FC, Pi)
        # ======================================================================
        SC.new_component("Ref_Electronics", parent="root", activate=True, grounded=True),
        # Low-Light HD USB Camera (32x32mm PCB at X=+198, M12 lens protruding to X=+220 inside dome!)
        SC.cmd("solid.box", length=8.0, width=32.0, height=32.0, center=[198.0, 0.0, 0.0], operation="new", body_name="Ref_Camera_USB", name="Cam_PCB"),
        SC.cmd("solid.cylinder", diameter=16.0, height=20.0, base=[202.0, 0.0, 0.0], axis=[1, 0, 0], operation="join", targets=["Ref_Camera_USB"], name="Cam_Lens"),
        # Zeee 6S 8000mAh LiPo Soft Pack (166 x 62.2 x 43.8 mm, Z_bot = -38.5 -> Z_ctr = -16.6, X_ctr = +62)
        SC.cmd("solid.box", length=166.0, width=62.2, height=43.8, center=[62.0, 0.0, -16.6], operation="new", body_name="Ref_LiPo_6S", name="LiPo_6S"),
        # Raspberry Pi Zero (65 x 30 x 10 mm) on upper front deck
        SC.cmd("solid.box", length=65.0, width=30.0, height=10.0, center=[55.0, 0.0, 24.0], operation="new", body_name="Ref_PiZero", name="PiZero"),
        # TBS Lucid H7 FC (36 x 36 x 8 mm)
        SC.cmd("solid.box", length=36.0, width=36.0, height=8.0, center=[-55.0, 0.0, 14.0], operation="new", body_name="Ref_FC_LucidH7", name="FC_LucidH7"),
        # AM32 70A 3-12S 4in1 ESC (45 x 45 x 10 mm)
        SC.cmd("solid.box", length=45.0, width=45.0, height=10.0, center=[-120.0, 0.0, 10.0], operation="new", body_name="Ref_ESC_4in1", name="ESC_4in1"),
        SC.assign_appearance(color=COLOR_LIPO_BLUE, bodies=["Ref_LiPo_6S"]),
        SC.assign_appearance(color=COLOR_PCB_GREEN, bodies=["Ref_PiZero", "Ref_FC_LucidH7", "Ref_ESC_4in1"]),
        SC.assign_appearance(color=SC.COLOR_MATTE_BLACK, bodies=["Ref_Camera_USB"]),

        # ======================================================================
        # 3. COTS REFERENCE: 2x Blue Robotics Lumen R2 Subsea Lights
        # ======================================================================
        SC.new_component("Ref_Lights", parent="root", activate=True, grounded=True),
        # Port (+Y=+82, Z=-24) & Starboard (Y=-82, Z=-24), front face at X=+185 (35mm BEHIND camera pupil!), L=78.4mm
        SC.cmd("solid.cylinder", diameter=37.0, height=78.4, base=[106.6, 82.0, -24.0], axis=[1, 0, 0], operation="new", body_name="Ref_Lumen_Port", name="Lumen_Port"),
        SC.cmd("solid.cylinder", diameter=37.0, height=78.4, base=[106.6, -82.0, -24.0], axis=[1, 0, 0], operation="new", body_name="Ref_Lumen_Stbd", name="Lumen_Stbd"),
        SC.assign_appearance(color=COLOR_LUMEN_BODY, bodies=["Ref_Lumen_Port", "Ref_Lumen_Stbd"]),

        # ======================================================================
        # 4. COTS REFERENCE: 4x Flipsky F5085 140KV Motors + 140mm Pusher Props
        # ======================================================================
        SC.new_component("Ref_Propulsion", parent="root", activate=True, grounded=True),
    ]

    # Build 4x motors + props at +-45 deg around X axis (R = 175 mm -> Y,Z = +-123.7437 mm)
    r_m = 175.0
    quads = [
        ("UR", +r_m / math.sqrt(2.0), +r_m / math.sqrt(2.0)),
        ("UL", -r_m / math.sqrt(2.0), +r_m / math.sqrt(2.0)),
        ("LL", -r_m / math.sqrt(2.0), -r_m / math.sqrt(2.0)),
        ("LR", +r_m / math.sqrt(2.0), -r_m / math.sqrt(2.0)),
    ]
    motor_bodies = []
    prop_bodies = []
    spinner_bodies = []
    for tag, my, mz in quads:
        mb = f"Ref_Motor_{tag}"
        pb = f"Ref_Prop_{tag}"
        sb = f"Ref_Spinner_{tag}"
        motor_bodies.append(mb)
        prop_bodies.append(pb)
        spinner_bodies.append(sb)
        # Motor can: Ø49.5 x 85mm (X = -87.5 to -2.5) + Ø8mm rear shaft to X=-128
        cmds.extend([
            SC.cmd("solid.cylinder", diameter=49.5, height=85.0, base=[-87.5, my, mz], axis=[1, 0, 0], operation="new", body_name=mb, name=f"F5085_{tag}"),
            SC.cmd("solid.cylinder", diameter=8.0, height=32.0, base=[-119.5, my, mz], axis=[1, 0, 0], operation="join", targets=[mb], name=f"Shaft_{tag}"),
            # Conical silver pusher prop spinner (like Quantum Systems N3XT!) X=-146 to -90
            SC.cmd("solid.cone", radius=24.0, top_radius=3.0, height=52.0, base=[-90.0, my, mz], axis=[-1, 0, 0], operation="new", body_name=sb, name=f"Spinner_{tag}"),
            # 140mm pusher prop swept disc + 3 representative blades at X=-108
            SC.cmd("solid.cylinder", diameter=32.0, height=18.0, base=[-117.0, my, mz], axis=[1, 0, 0], operation="new", body_name=pb, name=f"PropHub_{tag}"),
        ])
        for bi in range(3):
            ang = math.radians(bi * 120.0 + 15.0)
            by = my + 42.0 * math.cos(ang)
            bz = mz + 42.0 * math.sin(ang)
            # Blade block rotated roughly around X
            cmds.append(
                SC.cmd(
                    "solid.box",
                    length=6.0,
                    width=56.0,
                    height=16.0,
                    center=[-108.0, my + 42.0, mz],
                    operation="join",
                    targets=[pb],
                    name=f"BladeRaw_{tag}_{bi}",
                ) if bi == 0 else SC.cmd(
                    "solid.box",
                    length=6.0,
                    width=16.0,
                    height=56.0,
                    center=[-108.0, my, mz + (42.0 if bi == 1 else -42.0)],
                    operation="join",
                    targets=[pb],
                    name=f"BladeRaw_{tag}_{bi}",
                )
            )
        # Add 4th blade on -Y for clean 4-blade visual envelope check (Ø140mm)
        cmds.append(
            SC.cmd("solid.box", length=6.0, width=56.0, height=16.0, center=[-108.0, my - 42.0, mz], operation="join", targets=[pb], name=f"BladeRaw_{tag}_3")
        )

    cmds.extend([
        SC.assign_appearance(color=COLOR_MOTOR_BLACK, bodies=motor_bodies),
        SC.assign_appearance(color=COLOR_PROP_CARBON, bodies=prop_bodies),
        SC.assign_appearance(color=COLOR_SPINNER_SILVER, bodies=spinner_bodies),
    ])

    # ======================================================================
    # 5. MACRO STRUCTURAL BLOCKOUT: Interceptor Airframe
    # ======================================================================
    cmds.append(SC.new_component("Blockout_Airframe", parent="root", activate=True, grounded=True))

    # 5A. Fore Clamp Collar (X = +110 to +194, wraps tube OD 114.3 -> outer ~134, with split gap 2.4mm)
    cmds.extend([
        SC.cmd("solid.cylinder", diameter=134.0, height=84.0, base=[110.0, 0.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Blk_ForeClamp", name="Blk_ForeClamp_Cyl"),
        SC.cmd("solid.cylinder", diameter=114.5, height=86.0, base=[109.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_ForeClamp"], name="Blk_ForeClamp_Bore"),
        # Recessed side Lumen light pods
        SC.cmd("solid.cylinder", diameter=48.0, height=86.0, base=[102.0, 82.0, -24.0], axis=[1, 0, 0], operation="new", body_name="Blk_LumenPod_P", name="Blk_LumenPod_P"),
        SC.cmd("solid.cylinder", diameter=37.6, height=80.0, base=[106.0, 82.0, -24.0], axis=[1, 0, 0], operation="cut", targets=["Blk_LumenPod_P"], name="Blk_LumenPod_P_Cut"),
        SC.cmd("solid.cylinder", diameter=48.0, height=86.0, base=[102.0, -82.0, -24.0], axis=[1, 0, 0], operation="new", body_name="Blk_LumenPod_S", name="Blk_LumenPod_S"),
        SC.cmd("solid.cylinder", diameter=37.6, height=80.0, base=[106.0, -82.0, -24.0], axis=[1, 0, 0], operation="cut", targets=["Blk_LumenPod_S"], name="Blk_LumenPod_S_Cut"),
    ])

    # 5B. Wing Hub Central Structural Clamp (X = -98 to +12, L=110mm, OD=142mm octagonal/flat 45-deg wing pads)
    cmds.extend([
        SC.cmd("solid.cylinder", diameter=142.0, height=110.0, base=[-98.0, 0.0, 0.0], axis=[1, 0, 0], operation="new", body_name="Blk_WingHub", name="Blk_WingHub_Cyl"),
        SC.cmd("solid.cylinder", diameter=114.5, height=112.0, base=[-99.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_WingHub"], name="Blk_WingHub_Bore"),
    ])

    # 5C. 4x Swept Hydrofoil X-Pylons + Streamlined Torpedo Motor Nacelles + Nose Cones
    # Build UR pylon on a 45-deg plane around X using construct.plane.at_angle, then circular-pattern 4x!
    cmds.extend([
        SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pylon_Plane_45"),
        # Root profile at r = 70 mm, Tip profile at r = 148 mm — swept hydrofoil!
        SC.cmd("construct.plane.offset", base="Pylon_Plane_45", offset="0 mm", name="Pylon_Mid_Plane"),
    ])
    # In Pylon_Plane_45, let's build a sleek extruded+swept airfoil blockout for UR, then pattern 4x around X!
    # Wait: Pylon_Plane_45 has normal at 135 deg in YZ, so its in-plane axes are X and radial R (+45 deg)!
    # Extruding symmetrically +/-10mm gives a 20mm thick swept X-wing!
    cmds.extend([
        SC.cmd("sketch.create", plane="Pylon_Plane_45", name="Blk_Pylon_Sk"),
        SC.cmd(
            "sketch.line",
            points=[
                [-90.0, 68.0],   # Root trailing edge
                [+8.0,  68.0],   # Root leading edge (wide chord for stiffness!)
                [-4.0, 148.0],   # Tip leading edge (swept aft!)
                [-82.0, 148.0],  # Tip trailing edge
            ],
            closed=True,
            infer=False,
        ),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.extrude", sketch="Blk_Pylon_Sk", distance="10 mm", direction="symmetric", operation="new", body_name="Blk_XPylon_UR", name="Blk_XPylon_Ext"),
        SC.cmd("solid.pattern.circular", bodies=["Blk_XPylon_UR"], axis="X", count=4, name="Blk_XPylons_4x"),
    ])

    # Build 4x sleek torpedo motor nacelles (bullet nose cone + barrel around F5085)
    nacelle_bodies = []
    for tag, my, mz in quads:
        nb = f"Blk_Nacelle_{tag}"
        nacelle_bodies.append(nb)
        # Motor barrel OD=60mm (X=-90 to -2) + ogive nose cone (X=-2 to +68)
        cmds.extend([
            SC.cmd("solid.cylinder", diameter=60.0, height=88.0, base=[-90.0, my, mz], axis=[1, 0, 0], operation="new", body_name=nb, name=f"Blk_NacBarrel_{tag}"),
            SC.cmd("solid.cone", radius=30.0, top_radius=6.0, height=66.0, base=[-2.0, my, mz], axis=[1, 0, 0], operation="join", targets=[nb], name=f"Blk_NacCone_{tag}"),
            SC.cmd("solid.cylinder", diameter=50.5, height=86.0, base=[-91.0, my, mz], axis=[1, 0, 0], operation="cut", targets=[nb], name=f"Blk_NacBore_{tag}"),
        ])

    # 5D. Sleek Blended Dorsal Buoyancy Spine (lofted along X from nose behind dome -> full fore foam bay -> narrow prop-clear aft spine -> tail blend!)
    # Cross-section planes at X = +194, +140, +10, -45, -110, -195
    spine_sections = [
        ("Sp_Sec0", +194.0, [(-38.0, 48.0), (38.0, 48.0), (24.0, 74.0), (-24.0, 74.0)]),
        ("Sp_Sec1", +135.0, [(-54.0, 46.0), (54.0, 46.0), (34.0, 118.0), (-34.0, 118.0)]),
        ("Sp_Sec2",  +10.0, [(-54.0, 46.0), (54.0, 46.0), (32.0, 120.0), (-32.0, 120.0)]),
        ("Sp_Sec3",  -55.0, [(-50.0, 48.0), (50.0, 48.0), (26.0, 114.0), (-26.0, 114.0)]),
        ("Sp_Sec4", -125.0, [(-46.0, 48.0), (46.0, 48.0), (24.0, 110.0), (-24.0, 110.0)]),
        ("Sp_Sec5", -195.0, [(-48.0, 46.0), (48.0, 46.0), (26.0, 96.0), (-26.0, 96.0)]),
    ]
    for sname, sx, pts_yz in spine_sections:
        pname = f"{sname}_Pl"
        cmds.extend([
            SC.offset_plane("YZ", f"{sx:.1f} mm", name=pname),
            SC.cmd("sketch.create", plane=pname, name=sname),
            SC.cmd("sketch.line", points=[[y, z] for y, z in pts_yz], closed=True, infer=False),
            SC.cmd("sketch.finish"),
        ])
    cmds.extend([
        SC.cmd("solid.loft", sections=[{"sketch": s[0]} for s in spine_sections], operation="new", body_name="Blk_DorsalSpine", name="Blk_DorsalSpine_Loft"),
        # Subtract tube clearance from underside of dorsal spine so it seats cleanly on the 4" tube!
        SC.cmd("solid.cylinder", diameter=115.0, height=404.0, base=[-202.0, 0.0, 0.0], axis=[1, 0, 0], operation="cut", targets=["Blk_DorsalSpine"], name="Blk_Spine_TubeCut"),
    ])

    # 5E. CG-Aligned Dorsal Tether Tow Rail (X = -75 to +15 mm, atop Dorsal Spine at Z = 114..136)
    cmds.extend([
        SC.cmd("solid.box", length=92.0, width=22.0, height=22.0, center=[-30.0, 0.0, 124.0], operation="new", body_name="Blk_TetherRail", name="Blk_TetherRail"),
    ])

    # 5F. Sleek Tapered Interceptor Tailcone (X = -195 to -370, tapering cleanly like N3XT!)
    cmds.extend(
        _revolve_profile_x(
            "Blk_Tailcone_Sk",
            [
                (-195.0, 57.5),
                (-195.0, 67.0),
                (-235.0, 64.0),
                (-310.0, 40.0),
                (-370.0, 16.0),
                (-370.0, 10.0),
                (-310.0, 34.0),
                (-242.0, 56.0),
                (-218.0, 57.5),
            ],
            body_name="Blk_Tailcone",
            feat_name="Blk_Tailcone_Rev",
        )
    )

    cmds.extend([
        SC.assign_appearance(color=COLOR_STEALTH_CARBON, bodies=[
            "Blk_ForeClamp", "Blk_WingHub", "Blk_XPylon_UR", "Blk_XPylon_UR (2)", "Blk_XPylon_UR (3)", "Blk_XPylon_UR (4)",
            "Blk_DorsalSpine", "Blk_Tailcone", "Blk_LumenPod_P", "Blk_LumenPod_S",
        ] + nacelle_bodies),
        SC.assign_appearance(color=COLOR_TETHER_ORANGE, bodies=["Blk_TetherRail"]),
    ])

    print(f"Building blockout -> {BLOCKOUT_SC}")
    SC.run_script(cmds, save_file=BLOCKOUT_SC, param_check="strict", timeout=240, force_overwrite=True)

    # Evaluate and check interference!
    ev = SC.eval_design(BLOCKOUT_SC)
    print(f"Blockout bodies: {len(ev.get('bodies', []))}, errors: {ev.get('errors', [])}")

    # Render 4 native GPU studio views for the Mandatory 2-Minute Visual Blockout Gate!
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    views = [
        ("iso_front", {"eye": [520, -460, 290], "target": [-40, 0, 10]}),
        ("iso_rear",  {"eye": [-560, -440, 260], "target": [-50, 0, 10]}),
        ("side",      {"eye": [-40, -760, 20], "target": [-40, 0, 20]}),
        ("front",     {"eye": [720, 0, 20], "target": [0, 0, 20]}),
    ]
    for vname, cam in views:
        out_png = RENDERS_DIR / f"blockout_{vname}.png"
        SC.snapshot_cad(BLOCKOUT_SC, out_png, camera=cam, width=1280, height=840, quality="ultra")
        print(f"Rendered: {out_png}")

    return BLOCKOUT_SC


if __name__ == "__main__":
    build_blockout()
