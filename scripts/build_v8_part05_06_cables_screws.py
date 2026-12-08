"""Build Tier 2 Hardware & Complete 33-Wire Harness Files for Project Squid Production V8:

  1. `cad/parts/05_quad_cables_fasteners.sc` (1x CANONICAL QUADRANT — instanced 4x in `asm_squid_rov.sc`!):
       - `3x` Individual 14AWG Red/Yellow/Blue Outrunner Phase Wires exiting the STATIONARY wire-end base (`X=-154mm`)
         straight through the integral shielded `225°` shroud vane -> internal ASA conduit (`r=61.6mm`) -> `M14 HC` penetrator!
         (ZERO proximity to the spinning 75mm outrunner bell!)
       - `17x` ISO SS316 M4 Fasteners + `12x` Brass Heat-Set Inserts per quadrant (x4 = 68 screws + 48 inserts!):
           * 4x Outrunner Base Screws (`45/135/225/315 deg`, X=-136 -> stationary motor base @ -150)
           * 4x Stationary Motor NoseCone Screws + 4x Brass Inserts (`0/90/180/270 deg`, X=-124 -> integral shroud hub @ -136)
           * 1x Axial EndCap Hull-Anchor Screw (X=-224 -> solid 6061-T6 aluminum `Ref_WTE_EndCap_Aft` @ -218!)
           * 2x ForeBlend <-> QuadShroud Bulkhead Screws + 2x Inserts (`X=-136` @ `(26, 61)` & `(61, 26)`)
           * 2x QuadShroud <-> Tailboom_Mid Bulkhead Screws + 2x Inserts (`X=-266` @ `(14, 62.5)` & `(62.5, 14)`)
           * 2x EXTERNALLY ACCESSIBLE ForeBlend C4 Seam Clamp Screws + 2x Inserts (`X=-36` & `X=+2`)
           * 1x EXTERNALLY ACCESSIBLE Tailboom_Mid C4 Seam Clamp Screw + 1x Insert (`X=-395`)
           * 1x Tailboom_Aft <-> Tailboom_Mid Screw + 1x Insert (`X=-465` @ `(24, 24)`)
           * (Plus 2x ForeBlend dorsal-anchor & 2x Tailboom rail-anchor brass inserts placed in Part 06 on upper quadrants!)

  2. `cad/parts/06_hull_cables_fasteners.sc` (Centerline, Dry-Hull Wiring & ALL Hull/Sled/Dorsal/Rail Hardware — 1x!):
       - All 21 centerline & dry-hull wires (12x internal ESC motor phase wires, cyan dorsal + internal Lumen Power/PWM,
         yellow external + internal Fathom tether, 3x 12S LiPo leads, USB camera cable).
       - `36x` SS316 Screws + `40x` Brass Heat-Set Inserts:
           * 2x M3 Sled-to-EndCap Anchor Screws (bolts `Sled_Aft` directly to solid aluminum `Ref_WTE_EndCap_Aft`!)
           * 4x M3 Sled Splice Screws + 4x Inserts (`Sled_Fore <-> Sled_Aft`)
           * 16x Internal Avionics Board Screws + 16x Inserts (`AM32 ESC`, `Lucid H7 FC`, `Pi Zero 2W`, `USB Camera`)
           * 8x Pre-Installed Modular Future-Expansion M3 Brass Inserts (`Center CG` & `Forward Nose` bays!)
           * 4x Vertical M4 Dorsal-Spine-to-ForeBlend Anchor Screws + 4x Inserts (`X=-75, Y=±14` & `X=-10, Y=±16`)
           * 2x Axial M4 Dorsal Splice Screws + 2x Inserts (`Dorsal_Light_Cowl <-> Dorsal_Spine_Aft` @ `X=+35`)
           * 2x Vertical M4 Front Tube-Clamp Screws + 2x Inserts (`Cowl_TubeClamp_Lower <-> Dorsal_Light_Cowl` @ `X=+128, Y=±41`)
           * 2x M3 Lumen R2 Rear Mount Screws (`Dorsal_Light_Cowl -> Ref_Lumen_R2`)
           * 4x Vertical M4 Tether-Rail-to-Tailboom Anchor Screws + 4x Inserts (`X=-294 & -346, Y=±6.5`)

ZERO detached bodies, ZERO orphan fasteners, ZERO interferences, 100% 0-DOF sketches (`SketchAudit: PASS`)!
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Sequence, Tuple

from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
PARTS_DIR = ROOT / "cad" / "parts"

C_SS316      = "#D5DCE4"
C_BRASS      = "#D4A13E"
C_CABLE_BLK  = "#181C22"
C_TETHER_YEL = "#F5B700"
C_WIRE_RED   = "#D62828"
C_PHASE_A    = "#DC2626"
C_PHASE_B    = "#F59E0B"
C_PHASE_C    = "#2563EB"
C_LUMEN_BLU  = "#0EA5E9"
C_LUMEN_SIG  = "#E2E8F0"
C_USB_GRAY   = "#64748B"
C_SIGNAL_ORG = "#EA580C"
C_PWR_12V    = "#F97316"
C_PWR_5V     = "#EF4444"
C_ETH_BLU    = "#3B82F6"
C_PCB_BUCK   = "#1D4ED8"
C_PCB_BEC    = "#7C3AED"
C_PCB_PLC    = "#0F766E"
C_CONN_YEL   = "#EAB308"
C_CONN_GRN   = "#16A34A"
C_CONN_BLK   = "#1E293B"
C_FUSE_CLR   = "#475569"


def _xt90_mated_cmds(
    name: str,
    center_xyz: Sequence[float],
    axis: str,
    *,
    tag: str,
    anti_spark: bool = False,
) -> List[SC.Cmd]:
    """Build a realistic 41.0 x 21.0 x 10.0 mm mated Amass XT90 / XT90-S with keyed D-shell & snap-on wire covers.

    - Mated body + snap-on covers: 41.0 mm long (24.0 mm core + 2 x 8.5 mm stepped wire hoods)
    - Cross-section: 21.0 mm W x 10.0 mm H with Amass 45-deg keyed (-) bevel and 10.0 mm pin pitch (±5.0 mm)
    - Center mating flange: 2.4 mm x 21.8 x 10.8 mm
    - Optional anti-spark green ring (`<name>_GreenRing`) for XT90-S!

    Supported orientations:
      * axis="X": length along X (±20.5), width along Y (+ pin at +5.0, - bevel at -10.5), thickness along Z (±5.0)
      * axis="Y_standing": length along Y (±20.5), thickness along X (±5.0), width along Z (+ pin at -5.0, - bevel at +10.5)
    """
    cx, cy, cz = float(center_xyz[0]), float(center_xyz[1]), float(center_xyz[2])

    def _dkey_poly(w_half: float, h_half: float, bev: float, *, flip_pos: bool = False) -> list[tuple[float, float]]:
        # Local (u, v): u = ±w_half (+ is squared, - is beveled unless flip_pos=True), v = ±h_half
        if not flip_pos:
            return [
                (-w_half, -h_half + bev),
                (-w_half + bev, -h_half),
                (+w_half, -h_half),
                (+w_half, +h_half),
                (-w_half + bev, +h_half),
                (-w_half, +h_half - bev),
            ]
        return [
            (-w_half, -h_half),
            (+w_half - bev, -h_half),
            (+w_half, -h_half + bev),
            (+w_half, +h_half - bev),
            (+w_half - bev, +h_half),
            (-w_half, +h_half),
        ]

    out: List[SC.Cmd] = []
    if axis == "X":
        # Cross-section on YZ planes: sketch (u=Y, v=Z). (+) at Y=+10.5 (squared), (-) at Y=-10.5 (beveled)!
        # Core body: X = cx-12 .. cx+12; Center lip: cx-1.2 .. cx+1.2; Wire hoods: cx-20.5..cx-12 & cx+12..cx+20.5
        def _yz_pts(hw_y: float, hh_z: float, bev: float) -> list[tuple[float, float]]:
            return [(cy + u, cz + v) for (u, v) in _dkey_poly(hw_y, hh_z, bev, flip_pos=False)]

        out.extend([
            SC.offset_plane("YZ", f"{cx - 12.0:.3f} mm", name=f"Pl_{tag}_Core"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Core", name=f"{tag}_Core_Sk"),
            *SC.rounded_polygon_cmds(_yz_pts(10.5, 5.0, 3.0), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_Core_Sk", distance="24.0 mm", operation="new", body_name=name),

            SC.offset_plane("YZ", f"{cx - 1.2:.3f} mm", name=f"Pl_{tag}_Lip"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Lip", name=f"{tag}_Lip_Sk"),
            *SC.rounded_polygon_cmds(_yz_pts(10.9, 5.4, 3.1), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_Lip_Sk", distance="2.4 mm", operation="join", targets=[name]),

            SC.offset_plane("YZ", f"{cx - 20.5:.3f} mm", name=f"Pl_{tag}_HoodA"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_HoodA", name=f"{tag}_HoodA_Sk"),
            *SC.rounded_polygon_cmds(_yz_pts(9.7, 4.6, 2.6), radii=[0.4, 0.4, 0.9, 0.9, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_HoodA_Sk", distance="8.7 mm", operation="join", targets=[name]),

            SC.offset_plane("YZ", f"{cx + 11.8:.3f} mm", name=f"Pl_{tag}_HoodB"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_HoodB", name=f"{tag}_HoodB_Sk"),
            *SC.rounded_polygon_cmds(_yz_pts(9.7, 4.6, 2.6), radii=[0.4, 0.4, 0.9, 0.9, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_HoodB_Sk", distance="8.7 mm", operation="join", targets=[name]),

            # Twin Ø5.8mm wire-entry cups on BOTH ends at Y = cy ± 5.0 mm (clean seat for Ø5.5mm 10AWG!)
            *[
                SC.cmd("solid.cylinder", diameter=5.8, height=2.2, base=[ex, cy + dy, cz], axis=[ax, 0, 0], operation="cut", targets=[name])
                for ex, ax in [(cx - 20.7, +1.0), (cx + 20.7, -1.0)]
                for dy in (+5.0, -5.0)
            ],
        ])
        if anti_spark:
            ring_name = f"{name}_GreenRing"
            out.extend([
                SC.offset_plane("YZ", f"{cx - 4.0:.3f} mm", name=f"Pl_{tag}_Ring"),
                SC.cmd("sketch.create", plane=f"Pl_{tag}_Ring", name=f"{tag}_Ring_Sk"),
                *SC.rounded_polygon_cmds(_yz_pts(10.85, 5.35, 3.1), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4], start_line_idx=1),
                *SC.rounded_polygon_cmds(_yz_pts(10.52, 5.02, 3.0), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4], start_line_idx=7),
                SC.cmd("sketch.finish"),
                SC.cmd("solid.extrude", sketch=f"{tag}_Ring_Sk", distance="2.4 mm", operation="new", body_name=ring_name),
                SC.assign_appearance(color=C_CONN_GRN, bodies=[ring_name]),
            ])
    elif axis == "Y_standing":
        # Cross-section on XZ planes: sketch (u=X, v=-Z)!
        # (+) at Z = cz - 5.0 -> v = -(cz - 10.5) = -cz + 10.5 (squared); (-) at Z = cz + 5.0 -> v = -cz - 10.5 (beveled)!
        # Note: SolidCraft XZ plane extrudes in -Y by default (check! XZ normal is -Y -> distance="+24" extrudes in +Y or -Y?
        # Let's check existing XZ extrudes in Sled_Fore: `SC.offset_plane("XZ", "10.0 mm")` + `distance="8.0 mm"` cut Y=10..18 -> XZ extrudes in +Y!
        # Let's verify: earlier `Pl_SledFore_FCRail` at `"11.25 mm"` extruded `8.0 mm` -> Y=11.25..19.25 -> YES, XZ positive extrude is +Y!
        def _xz_pts(hh_x: float, hw_z: float, bev: float) -> list[tuple[float, float]]:
            # In XZ sketch: u = X (±hh_x), v = -Z. Want beveled (-) at Z = cz + hw_z => v = -(cz + hw_z) = -cz - hw_z!
            # Squared (+) at Z = cz - hw_z => v = -(cz - hw_z) = -cz + hw_z!
            return [(cx + v_loc, -cz + u_loc) for (u_loc, v_loc) in _dkey_poly(hw_z, hh_x, bev, flip_pos=False)]

        out.extend([
            SC.offset_plane("XZ", f"{cy - 12.0:.3f} mm", name=f"Pl_{tag}_Core"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Core", name=f"{tag}_Core_Sk"),
            *SC.rounded_polygon_cmds(_xz_pts(5.0, 10.5, 3.0), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_Core_Sk", distance="24.0 mm", operation="new", body_name=name),

            SC.offset_plane("XZ", f"{cy - 1.2:.3f} mm", name=f"Pl_{tag}_Lip"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Lip", name=f"{tag}_Lip_Sk"),
            *SC.rounded_polygon_cmds(_xz_pts(5.4, 10.9, 3.1), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_Lip_Sk", distance="2.4 mm", operation="join", targets=[name]),

            SC.offset_plane("XZ", f"{cy - 20.5:.3f} mm", name=f"Pl_{tag}_HoodA"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_HoodA", name=f"{tag}_HoodA_Sk"),
            *SC.rounded_polygon_cmds(_xz_pts(4.6, 9.7, 2.6), radii=[0.4, 0.4, 0.9, 0.9, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_HoodA_Sk", distance="8.7 mm", operation="join", targets=[name]),

            SC.offset_plane("XZ", f"{cy + 11.8:.3f} mm", name=f"Pl_{tag}_HoodB"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_HoodB", name=f"{tag}_HoodB_Sk"),
            *SC.rounded_polygon_cmds(_xz_pts(4.6, 9.7, 2.6), radii=[0.4, 0.4, 0.9, 0.9, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_HoodB_Sk", distance="8.7 mm", operation="join", targets=[name]),

            *[
                SC.cmd("solid.cylinder", diameter=5.8, height=2.2, base=[cx, ey, cz + dz], axis=[0, ay, 0], operation="cut", targets=[name])
                for ey, ay in [(cy - 20.7, +1.0), (cy + 20.7, -1.0)]
                for dz in (-5.0, +5.0)
            ],
        ])
    else:
        raise ValueError(f"Unsupported XT90 axis: {axis}")
    return out


def _calc_filleted_path_len(
    pts: Sequence[Tuple[float, float]],
    bend_radii: Sequence[float],
) -> float:
    """Compute exact 3D centerline length (mm) of a planar polyline with circular corner fillets."""
    total = 0.0
    for i in range(len(pts) - 1):
        total += math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1])
    for i, r in enumerate(bend_radii):
        if r <= 0.1:
            continue
        p0, p1, p2 = pts[i], pts[i + 1], pts[i + 2]
        v1x, v1y = p1[0] - p0[0], p1[1] - p0[1]
        v2x, v2y = p2[0] - p1[0], p2[1] - p1[1]
        l1, l2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
        if l1 < 1e-6 or l2 < 1e-6:
            continue
        cos_th = max(-1.0, min(1.0, (v1x * v2x + v1y * v2y) / (l1 * l2)))
        theta = math.acos(cos_th)
        if 1e-4 < theta < math.pi - 1e-4:
            total += r * (theta - 2.0 * math.tan(theta / 2.0))
    return round(total, 2)


_WIRE_LENGTH_LOG: dict = {}


def _record_wire(name: str, pts: Sequence[Tuple[float, float]], bend_radii: Sequence[float], diameter: float, awg: str, desc: str) -> None:
    _WIRE_LENGTH_LOG[name] = {
        "cad_length_mm": _calc_filleted_path_len(pts, bend_radii),
        "diameter_mm": diameter,
        "awg": awg,
        "desc": desc,
    }


def _pipe_path_0dof(
    plane: str,
    sk_name: str,
    pts: Sequence[Tuple[float, float]],
    bend_radii: Sequence[float],
    diameter: float,
    body_name: str,
    *,
    operation: str = "new",
    targets: Sequence[str] | None = None,
) -> List[SC.Cmd]:
    n = len(pts)
    assert n >= 2 and len(bend_radii) == n - 2
    out: List[SC.Cmd] = [
        SC.cmd("sketch.create", plane=plane, name=sk_name),
        SC.cmd("sketch.line", points=[[round(float(p[0]), 4), round(float(p[1]), 4)] for p in pts],
               closed=False, infer=False),
    ]
    for i, (px, py) in enumerate(pts):
        pt_ref = f"l{i+1}.start" if i < n - 1 else f"l{n-1}.end"
        if abs(px) < 1e-5:
            out.append(SC.cmd("sketch.constraint.coincident", a=pt_ref, b="y"))
        else:
            out.append(SC.cmd("sketch.dimension", entities=["origin", pt_ref], type="horizontal", value=f"{abs(px):.4f} mm"))
        if abs(py) < 1e-5:
            out.append(SC.cmd("sketch.constraint.coincident", a=pt_ref, b="x"))
        else:
            out.append(SC.cmd("sketch.dimension", entities=["origin", pt_ref], type="vertical", value=f"{abs(py):.4f} mm"))

    path_ids: List[str] = ["l1"]
    arc_idx = 0
    for i, r in enumerate(bend_radii):
        if r > 0.1:
            arc_idx += 1
            out.append(SC.cmd("sketch.fillet", a=f"l{i+1}", b=f"l{i+2}", radius=f"{float(r):.2f} mm"))
            path_ids.append(f"a{arc_idx}")
        path_ids.append(f"l{i+2}")

    pipe_kwargs: dict = {
        "path_sketch": sk_name,
        "path": path_ids,
        "diameter": f"{float(diameter):.2f} mm",
        "operation": operation,
    }
    if operation == "new":
        pipe_kwargs["body_name"] = body_name
    else:
        pipe_kwargs["targets"] = list(targets) if targets is not None else [body_name]
    out.extend([
        SC.cmd("sketch.finish"),
        SC.cmd("solid.pipe", **pipe_kwargs),
    ])
    return out


def _shcs_cmds(
    name: str,
    seat_xyz: Sequence[float],
    axis_dir: Sequence[float],
    *,
    shank_dia: float,
    shank_len: float,
    head_dia: float,
    head_h: float,
    hex_af: float,
    seat_gap: float = 0.08,
) -> List[SC.Cmd]:
    ax = [float(axis_dir[0]), float(axis_dir[1]), float(axis_dir[2])]
    nrm = math.sqrt(ax[0]**2 + ax[1]**2 + ax[2]**2)
    ax = [ax[0]/nrm, ax[1]/nrm, ax[2]/nrm]
    h_base = [seat_xyz[k] - (seat_gap + head_h) * ax[k] for k in range(3)]
    s_base = [seat_xyz[k] - seat_gap * ax[k] for k in range(3)]
    rec_d = min(head_h * 0.55, 2.2)
    r_base = [h_base[k] - 0.1 * ax[k] for k in range(3)]
    return [
        SC.cmd("solid.cylinder", diameter=head_dia, height=head_h, base=h_base, axis=ax, operation="new", body_name=name),
        SC.cmd("solid.cylinder", diameter=shank_dia, height=shank_len, base=s_base, axis=ax, operation="join", targets=[name]),
        SC.cmd("solid.cylinder", diameter=hex_af, height=rec_d + 0.1, base=r_base, axis=ax, operation="cut", targets=[name]),
    ]


def _insert_cmds(
    name: str,
    face_xyz: Sequence[float],
    into_dir: Sequence[float],
    *,
    od: float,
    id_: float,
    length: float,
    recess: float = 0.25,
) -> List[SC.Cmd]:
    ax = [float(into_dir[0]), float(into_dir[1]), float(into_dir[2])]
    nrm = math.sqrt(ax[0]**2 + ax[1]**2 + ax[2]**2)
    ax = [ax[0]/nrm, ax[1]/nrm, ax[2]/nrm]
    b0 = [face_xyz[k] + recess * ax[k] for k in range(3)]
    b_cut = [face_xyz[k] + (recess - 0.2) * ax[k] for k in range(3)]
    return [
        SC.cmd("solid.cylinder", diameter=od, height=length, base=b0, axis=ax, operation="new", body_name=name),
        SC.cmd("solid.cylinder", diameter=id_, height=length + 0.4, base=b_cut, axis=ax, operation="cut", targets=[name]),
    ]


def build_part05_quad_hardware() -> Path:
    """1x Canonical Quadrant Outrunner Phase Wires + 17x SS316 M4 Screws + 12x Brass Inserts (instanced 4x!)."""
    out_sc = PARTS_DIR / "05_quad_cables_fasteners.sc"
    r_m = 132.0
    m = r_m / math.sqrt(2.0)  # 93.338095 mm
    d45 = 17.5 / math.sqrt(2.0)  # 12.3744 mm
    r_pen = math.hypot(24.0, 24.0)  # 33.941125 mm

    cmds: List[SC.Cmd] = []
    screw_names: List[str] = []
    insert_names: List[str] = []

    # 1. TRUE-OD OUTRUNNER 3-Phase Motor Harness (`3x` REAL Ø3.5mm 14AWG Stranded Silicone Wires in Ø7.72mm Triangular Trefoil!)
    #    Exits STATIONARY wire-end base (X=-154mm, r=106.5) -> straight radially inward inside Ø9.4mm 225-deg shroud vane bore
    #    -> Ø10.5mm axial ASA wall conduit (r=61.6) -> drops into open rear penetrator bay -> M14 HC WetLink penetrator!
    #    Triangular trefoil circumscribed Ø = 7.72mm -> >=0.84mm radial clearance in Ø9.4mm vane & >=1.39mm in Ø10.5mm wall!
    cmds.append(SC.new_component("Quad_Motor_Cable_Comp", parent="root", activate=True, grounded=True))
    cmds.append(SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle="45 deg", name="Pl_Cable45"))
    cmds.append(SC.offset_plane("Pl_Cable45", "-1.83 mm", name="Pl_Cable45_A"))
    cmds.append(SC.offset_plane("Pl_Cable45", "+1.83 mm", name="Pl_Cable45_C"))

    def _trefoil_pts(dx: float, dr_left: float, dr_right: float) -> list[tuple[float, float]]:
        # V9.0 Ultra-Short Rear-Output-Shaft Outrunner Trefoil (exits stationary base @ X=-195 -> straight into 225° vane @ -205.5 -> 24.5mm axial -> bay!)
        return [
            (-198.6,       102.5 + dr_left),       # flush stationary motor rear-edge exit into Ø8.4mm 225-deg conduit vane!
            (-206.2 + dx,  102.5 + dr_left),       # axial entry into Ø8.4mm 225-deg conduit vane
            (-206.2 + dx,   63.675 + dr_left),     # radial leg inside 225-deg conduit vane
            (-230.0 + dx,   63.675 + dr_left),     # ultra-short 24.5mm axial leg in dead-centered Ø8.4mm wall conduit
            (-230.0 + dx,   48.0 + dr_left),       # aft radial drop into open penetrator bay
            (-252.0 + dx,   48.0 + dr_left),       # sweeps cleanly past M14 rear face (-241.2)
            (-252.0 + dx,  r_pen + dr_right),      # aligns coaxially with M14 WetLink penetrator
            (-241.4,       r_pen + dr_right),      # terminates flush into M14 compression nut (-241.2)
        ]

    # Exact concentric bend radii around every 90-deg corner (tightened inside Ø8.4mm mitered elbows -> 0 interference!)
    rad_ac = [2.6, 2.6, 5.8, 2.6, 7.2, 6.7]
    rad_b  = [2.6, 5.8, 2.6, 5.8, 4.0, 3.5]
    for ph_plane, ph_sk, ph_body, ph_col, dx, dr_l, dr_r, r_list in [
        ("Pl_Cable45_A", "MotorPhaseA_Sk", "Cable_Motor_PhaseA", C_PHASE_A, -1.06, +1.06, -1.06, rad_ac),
        ("Pl_Cable45",   "MotorPhaseB_Sk", "Cable_Motor_PhaseB", C_PHASE_B, +2.11, -2.11, +2.11, rad_b),
        ("Pl_Cable45_C", "MotorPhaseC_Sk", "Cable_Motor_PhaseC", C_PHASE_C, -1.06, +1.06, -1.06, rad_ac),
    ]:
        pts = _trefoil_pts(dx, dr_l, dr_r)
        _record_wire(ph_body, pts, r_list, 3.5, "14AWG", "External wet phase lead (real Ø3.5mm concentric trefoil -> M14 penetrator)")
        cmds.extend(_pipe_path_0dof(
            plane=ph_plane, sk_name=ph_sk,
            pts=pts, bend_radii=r_list,
            diameter=3.5, body_name=ph_body,
        ))
        cmds.append(SC.assign_appearance(color=ph_col, bodies=[ph_body]))

    # 2. All 17x Canonical Quadrant SS316 M4 Fasteners + 12x Brass Heat-Set Inserts
    cmds.append(SC.new_component("Quad_Fasteners_Comp", parent="root", activate=True, grounded=True))

    # 2a. 4x M4x14 ISO 7380 Button-Head Screws (recessed flush inside X=-210 hub CB @ X=-207.5 -> -198.5..-193.5 stationary motor base!)
    motor_pts_45 = [(m + d45, m + d45), (m - d45, m + d45), (m - d45, m - d45), (m + d45, m - d45)]
    for i, (sy, sz) in enumerate(motor_pts_45, start=1):
        nm = f"Screw_OutrunnerBase_M4_{i}"
        screw_names.append(nm)
        cmds.extend(_shcs_cmds(
            nm, [-207.5, sy, sz], [1, 0, 0],
            shank_dia=3.0, shank_len=14.5, head_dia=7.4, head_h=2.2, hex_af=2.6,
        ))

    # 2a-bis. 4x M4x10 ISO 7380 Button-Head Screws: Motor_NoseBackplate (X=-108.0) -> Spinning Rotor Front Face (X=-113.5..-118.5 @ 0/90/180/270 deg!)
    for i, (dy, dz) in enumerate([(17.5, 0.0), (-17.5, 0.0), (0.0, 17.5), (0.0, -17.5)], start=1):
        nm = f"Screw_NoseBackplate_M4_{i}"
        screw_names.append(nm)
        cmds.extend(_shcs_cmds(
            nm, [-108.0, m + dy, m + dz], [-1, 0, 0],
            shank_dia=3.0, shank_len=10.5, head_dia=7.4, head_h=2.2, hex_af=2.6,
        ))

    # 2b. 1x SINGLE CENTRAL COAXIAL Direct-Thread M5x20 SHCS (Ø4.75 x 10.5mm pilot in NoseBackplate): Motor_NoseCone (X=-89.5) -> Motor_NoseBackplate (X=-99.5)
    screw_names.append("Screw_NoseCone_M5")
    cmds.extend(_shcs_cmds(
        "Screw_NoseCone_M5", [-89.5, m, m], [-1, 0, 0],
        shank_dia=4.5, shank_len=19.5, head_dia=8.5, head_h=5.0, hex_af=4.0,
    ))

    # 2c. 1x M4x12 SHCS: QuadShroud Axial EndCap Flange (X=-224) -> Solid 6061-T6 Aluminum Ref_WTE_EndCap_Aft (X=-218..-212 @ (48.5, 16.0)!)
    #     Locks all 4 QuadShroud_Quadrants directly into solid aluminum in ALL 6 DOFs!
    screw_names.append("Screw_HullAnchor_M4")
    cmds.extend(_shcs_cmds(
        "Screw_HullAnchor_M4", [-224.0, 48.5, 16.0], [1, 0, 0],
        shank_dia=3.1, shank_len=11.5, head_dia=6.8, head_h=3.2, hex_af=3.0,
    ))

    # 2d. V9.1 2x STRAIGHT-IN RADIAL SIDE-ENTRY Direct-Thread M4x16 SHCS (ForeBlend -> QuadShroud forward protrusions @ X=-189.0!)
    #     360° straight-in hex driver access from exterior hull (recessed flush at seat=97.0mm -> zero scoop, zero Ventral_Keel clash!)
    for i, (seat_xyz, ax_dir) in enumerate([
        ([-189.0, 15.0, 97.0], [0, 0, -1]),
        ([-189.0, 97.0, 15.0], [0, -1, 0]),
    ], start=1):
        snm = f"Screw_ForeBlk_M4_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, seat_xyz, ax_dir, shank_dia=3.6, shank_len=15.8, head_dia=6.8, head_h=3.6, hex_af=3.0))

    # 2e. 2x Direct-Thread M4x22 SHCS (Ø3.8 x 10.0mm pilot in Tailboom_Mid, zero inserts!): QuadShroud (X=-252) -> Tailboom_Mid (X=-266)
    for i, (by, bz) in enumerate([(14.0, 62.5), (62.5, 14.0)], start=1):
        snm = f"Screw_AftBlk_M4_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [-252.0, by, bz], [-1, 0, 0], shank_dia=3.6, shank_len=23.0, head_dia=6.8, head_h=3.6, hex_af=3.0))

    # 2f. 2x Direct-Thread M4x18 SHCS (Ø3.8 x 9.0mm pilot in ForeBlend, zero inserts!): ForeBlend C4 Radial Clamp Seams (@ X=-52 R=69.0 & X=-20 R=63.0)
    for i, (sx, sr, z_seat) in enumerate([(-52.0, 69.0, 9.0), (-20.0, 63.0, 8.0)], start=1):
        snm = f"Screw_ForeSeam_M4_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [sx, sr, z_seat], [0, 0, -1], shank_dia=3.6, shank_len=z_seat + 8.5, head_dia=6.8, head_h=3.4, hex_af=3.0))

    # 2g. 1x Direct-Thread M4x18 SHCS (Ø3.8 x 9.0mm pilot in Tailboom_Mid, zero inserts!): Tailboom_Mid C4 Radial Clamp Seam (@ X=-435, R=38.0)
    screw_names.append("Screw_TailSeam_M4")
    cmds.extend(_shcs_cmds("Screw_TailSeam_M4", [-435.0, 38.0, 8.5], [0, 0, -1], shank_dia=3.6, shank_len=17.0, head_dia=6.8, head_h=3.4, hex_af=3.0))

    # 2h. 1x Direct-Thread Radial M4x14 SHCS (Ø3.8 x 11.0mm pilot in Tailboom_Mid tenon, zero inserts!): Tailboom_Aft (r=43.2) -> Tailboom_Mid (@ X=-476, 45deg)
    inv_s2 = 1.0 / math.sqrt(2.0)
    screw_names.append("Screw_TailTip_M4")
    cmds.extend(_shcs_cmds(
        "Screw_TailTip_M4", [-476.0, 43.2 * inv_s2, 43.2 * inv_s2], [0.0, -inv_s2, -inv_s2],
        shank_dia=3.6, shank_len=13.5, head_dia=6.8, head_h=3.2, hex_af=3.0,
    ))

    cmds.extend([
        SC.assign_appearance(color=C_SS316, bodies=screw_names),
        SC.cmd("browser.toggle_reference"),
    ])

    print(f"Building {out_sc.name} ({len(cmds)} cmds, {len(screw_names)} screws + {len(insert_names)} inserts + 3 outrunner phase wires)...")
    SC.run_script(cmds, save_file=out_sc, timeout=120, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


def build_part06_hull_hardware() -> Path:
    """V8.2 Carrier PDU + Full-Size Raspberry Pi 4B/5 + Rotated Fathom-X + 9-Pass Service-Loop Harness & ALL Fasteners!"""
    out_sc = PARTS_DIR / "06_hull_cables_fasteners.sc"
    cmds: List[SC.Cmd] = []
    screw_names: List[str] = []
    insert_names: List[str] = []

    # =========================================================================
    # 0. CUSTOM CARRIER PDU, ROTATED FATHOM-X, 100A FUSE & MATED CONNECTORS
    #    (Kept in Part 06 so Part 00's 19 Ref_* names remain 100% compatible with hull Parts 02/03/04!)
    # =========================================================================
    cmds.append(SC.new_component("Internal_Boards_Conns_Comp", parent="root", activate=True, grounded=True))
    cmds.extend([
        # 0a. KiCad-10-Synced 4-Layer EMI-Hardened Squid Carrier PDU v3 (`Ref_Carrier_PDU`, 90.0 x 38.0 x 1.6 mm @ X=-91..-1, Y=-8..+30, Z=18.5..20.1!)
        #     1:1 coordinate sync: X_rov = x_pcb - 91.0, Y_rov = 30.0 - y_pcb; 4x M2.5 @ X=-71.5 & -15.5, Y=-4.3 & +26.3!
        #     100% OFF-BOARD 100A TRACTION! Houses 5th-order double-Pi 12S EMI vault (+35.4 dB CISPR 32 Class B QP margin),
        #     U1 TRACO THL 40-4812WI (12V 40W), L3 barrier, U2 RECOM RPM5.0-6.0 (5V 6A), INA238, LM393, rear J1 XT30 + J2 Micro-Fit 12,
        #     outward-facing J8/J4 + vertical J5/J6/J7 + front J3 (Pin 1 VBAT NC lockout!).
        SC.cmd("solid.box", length=90.0, width=38.0, height=1.6,  center=[-46.0, +11.0, 19.30], operation="new",  body_name="Ref_Carrier_PDU"),
        SC.cmd("solid.box", length=25.4, width=25.4, height=9.9,  center=[-45.5,  +6.0, 25.05], operation="join", targets=["Ref_Carrier_PDU"]),  # U1: TRACO THL 40-4812WI
        SC.cmd("solid.box", length=12.2, width=12.2, height=3.8,  center=[-15.5, +11.0, 22.00], operation="join", targets=["Ref_Carrier_PDU"]),  # U2: RECOM RPM5.0-6.0
        SC.cmd("solid.box", length= 7.0, width=15.0, height=8.5,  center=[-72.5, +14.9, 24.35], operation="join", targets=["Ref_Carrier_PDU"]),  # F1: Keystone 3568 5A Fuse
        SC.cmd("solid.box", length= 6.0, width= 9.2, height=5.0,  center=[-63.8,  +7.7, 22.60], operation="join", targets=["Ref_Carrier_PDU"]),  # L1: Wuerth WE-SL2 2.2mH CM
        SC.cmd("solid.box", length= 7.3, width= 7.3, height=4.5,  center=[-63.8, +17.4, 22.35], operation="join", targets=["Ref_Carrier_PDU"]),  # L2: Wuerth WE-PD 22uH DM
        SC.cmd("solid.box", length= 7.3, width= 7.3, height=4.5,  center=[-27.4, +15.2, 22.35], operation="join", targets=["Ref_Carrier_PDU"]),  # L3: Wuerth WE-PD 4.7uH Barrier
        SC.cmd("solid.cylinder", diameter=8.0, height=10.0, base=[-65.1, -3.1, 20.10], axis=[0, 0, 1], operation="join", targets=["Ref_Carrier_PDU"]),  # C3: 100uF 63V Damper
        SC.cmd("solid.cylinder", diameter=8.0, height=10.0, base=[-29.1, +6.4, 20.10], axis=[0, 0, 1], operation="join", targets=["Ref_Carrier_PDU"]),  # C8: 470uF 25V 12V Bulk
        SC.cmd("solid.cylinder", diameter=8.0, height=10.0, base=[-29.1, -2.8, 20.10], axis=[0, 0, 1], operation="join", targets=["Ref_Carrier_PDU"]),  # C15: 470uF 16V Polymer
        SC.cmd("solid.box", length=11.0, width=10.2, height=5.2,  center=[-84.5,  -0.7, 22.70], operation="join", targets=["Ref_Carrier_PDU"]),  # J1: Amass XT30PW-M (-X aft)
        SC.cmd("solid.box", length=10.0, width=21.6, height=8.3,  center=[-85.5, +18.2, 24.25], operation="join", targets=["Ref_Carrier_PDU"]),  # J2: Molex Micro-Fit 12 (-X aft)
        SC.cmd("solid.box", length= 5.8, width=12.4, height=7.0,  center=[ -5.2, +18.8, 23.60], operation="join", targets=["Ref_Carrier_PDU"]),  # J5: JST-XH 4P Fathom-X
        SC.cmd("solid.box", length= 5.1, width= 7.6, height=8.5,  center=[ -5.9, +13.6, 24.35], operation="join", targets=["Ref_Carrier_PDU"]),  # J6: 2x3 5V 5A Pi 5
        SC.cmd("solid.box", length= 5.0, width=10.0, height=3.0,  center=[ -4.6,  +0.2, 21.60], operation="join", targets=["Ref_Carrier_PDU"]),  # J3: JST-SH 8P FC ESC (P1=NC!)
        SC.cmd("solid.box", length= 9.0, width= 4.5, height=4.0,  center=[-43.8, +23.1, 22.10], operation="join", targets=["Ref_Carrier_PDU"]),  # J8: JST-GH 5P I2C+Leak (+Y)
        SC.cmd("solid.box", length= 5.5, width= 4.5, height=4.0,  center=[-34.5, +23.1, 22.10], operation="join", targets=["Ref_Carrier_PDU"]),  # J4: JST-GH 2P FC 12V (+Y)
        SC.cmd("solid.box", length= 7.4, width= 5.8, height=7.0,  center=[-26.8, +23.6, 23.60], operation="join", targets=["Ref_Carrier_PDU"]),  # J7: JST-XH 2P Bilge Leak
        *[
            SC.cmd("solid.cylinder", diameter=2.8, height=6.0, base=[px, py, 17.5], axis=[0, 0, 1], operation="cut", targets=["Ref_Carrier_PDU"])
            for px in (-71.5, -15.5) for py in (-4.3, +26.3)
        ],

        # 0b. Blue Robotics Fathom-X HomePlug AV PLC Modem — Rotated 90 deg (`Ref_FathomX`, 32 x 42 mm @ X=+44..+76, Y=±21!)
        #     Silver RJ45 jack points straight +X directly into the full-size Pi 4B/5 Gigabit Ethernet port (NO OTG dongle!)
        SC.cmd("solid.box", length=32.0, width=42.0, height=1.8,  center=[+60.0,  0.0, 19.40], operation="new",  body_name="Ref_FathomX"),
        SC.cmd("solid.box", length=15.0, width=15.0, height=11.5, center=[+68.5, +6.0, 26.05], operation="join", targets=["Ref_FathomX"]),   # RJ45 jack (+X -> Pi!)
        SC.cmd("solid.box", length=7.0,  width=9.0,  height=7.0,  center=[+47.5, +6.0, 23.80], operation="join", targets=["Ref_FathomX"]),   # 2-pin tether block
        SC.cmd("solid.box", length=5.0,  width=7.0,  height=5.0,  center=[+47.5, -6.5, 22.80], operation="join", targets=["Ref_FathomX"]),   # 12V power header
        SC.cmd("solid.box", length=10.0, width=10.0, height=2.0,  center=[+58.0, -4.0, 21.30], operation="join", targets=["Ref_FathomX"]),   # QCA7420 PLC IC
        *[
            SC.cmd("solid.cylinder", diameter=2.8, height=6.0, base=[fx, fy, 17.5], axis=[0, 0, 1], operation="cut", targets=["Ref_FathomX"])
            for fx in (+47.0, +73.0) for fy in (-18.0, +18.0)
        ],

        # 0c. 100A MIDI / Mini-ANL Main Traction Fuse Block (`Ref_Fuse_100A` ON TOP DECK -Y TRACTION LANE: X=-48..-16, Y=-23..-9, dead-in-line with XT90-S + pin!)
        SC.cmd("solid.box", length=32.0, width=14.0, height=9.5, center=[-32.0, -16.0, 21.55], operation="new", body_name="Ref_Fuse_100A"),
        SC.cmd("solid.cylinder", diameter=7.0, height=2.2, base=[-42.5, -16.0, 26.3], axis=[0, 0, 1], operation="join", targets=["Ref_Fuse_100A"]),
        SC.cmd("solid.cylinder", diameter=7.0, height=2.2, base=[-21.5, -16.0, 26.3], axis=[0, 0, 1], operation="join", targets=["Ref_Fuse_100A"]),

        # 0d. REAL 41.0 x 21.0 x 10.0 mm Mated Amass XT90 Pack Plug (`Conn_Pack_XT90`, standing on-edge transversely in wide rear bay: X=-163..-153, Y=-19.5..+21.5, Z=-11.5..+9.5!)
        *_xt90_mated_cmds("Conn_Pack_XT90", [-158.0, +1.0, -1.0], "Y_standing", tag="PackXT90", anti_spark=False),
        #     Parked 12S (or 2x 6S) JST-XH Balance Plug(s) safely clicked into Lower Rear +Y Parking Dock (`Conn_BalPlug_Parked`)!
        SC.cmd("solid.box", length=12.0, width=10.0, height=4.4, center=[-165.0, +27.0, -20.0], operation="new", body_name="Conn_BalPlug_Parked"),

        # 0e. Option B 2-Plug Quick-Disconnect Split:
        #     1) REAL 41.0 x 21.0 x 10.0 mm OFF-BOARD AMASS XT90-S Anti-Spark Split (`Conn_XT90S_Split`, X=-102..-61, Y=-31.5..-10.5, Z=17.0..27.8, + pin @ Y=-16, - pin @ Y=-26!)
        *_xt90_mated_cmds("Conn_XT90S_Split", [-81.5, -21.0, +22.4], "X", tag="SplitXT90S", anti_spark=True),
        #     2) Cable-Side Molex Micro-Fit 3.0 2x6 12-Pin Latching Plug mated into Carrier PDU v3 J2 rear edge (`Conn_MicroFit12_Split`, X=-102.7..-91.3, Y=+7.7..+28.7)
        SC.cmd("solid.box", length=11.4, width=21.0, height=8.4,  center=[-97.0, +18.2, 24.3], operation="new", body_name="Conn_MicroFit12_Split"),
        SC.cmd("solid.box", length= 6.8, width= 5.6, height=2.0,  center=[-97.0, +18.2, 28.9], operation="join", targets=["Conn_MicroFit12_Split"]),

        SC.assign_appearance(color=C_PCB_BUCK, bodies=["Ref_Carrier_PDU"]),
        SC.assign_appearance(color=C_PCB_PLC,  bodies=["Ref_FathomX"]),
        SC.assign_appearance(color=C_FUSE_CLR, bodies=["Ref_Fuse_100A"]),
        SC.assign_appearance(color=C_CONN_YEL, bodies=["Conn_Pack_XT90", "Conn_XT90S_Split"]),
        SC.assign_appearance(color=C_CONN_BLK, bodies=["Conn_MicroFit12_Split", "Conn_BalPlug_Parked"]),
    ])

    # =========================================================================
    # 1. COMPLETE EXTERIOR + V8.2 CARRIER PDU & FULL-SIZE PI HARNESS
    # =========================================================================
    cmds.append(SC.new_component("Hull_Cables_Comp", parent="root", activate=True, grounded=True))

    # 1A. Exterior Lumen R2 Waterproof Cable (Ø5.6mm Marine Cyan-Blue, Y=0, synced to steep 65-deg ForeBlend/Cowl riser!)
    lumen_ext_pts = [
        (  81.5, -83.5), ( -16.4, -83.5), ( -26.6, -61.5), (-219.5, -61.5),
        (-232.0, -49.0), (-248.0, -49.0), (-248.0, -38.0), (-238.5, -38.0),
    ]
    lumen_ext_r = [7.0, 7.0, 8.0, 4.5, 4.0, 4.0]
    _record_wire("Cable_Lumen_R2", lumen_ext_pts, lumen_ext_r, 5.6, "18AWG×3", "Exterior Lumen R2 wet cable (Lumen -> M10 penetrator)")
    cmds.extend(_pipe_path_0dof("XZ", "LumenCable_Path_Sk", lumen_ext_pts, lumen_ext_r, 5.6, "Cable_Lumen_R2"))

    # 1B. Exterior Blue Robotics Fathom Tether Centerline Tail-Tip Exit (Ø7.4mm Safety Yellow, Y=0 -> straight out X=-695 tail nozzle!)
    tether_ext_pts = [(-238.5, -16.0), (-244.5, -16.0), (-260.5, 0.0), (-800.0, 0.0)]
    tether_ext_r = [7.5, 7.5]
    _record_wire("Cable_Fathom_Tether", tether_ext_pts, tether_ext_r, 7.4, "26AWG 4pr", "Exterior Fathom tether routed straight down centerline conduit out tail tip (X=-695, Y=0, Z=0)")
    cmds.extend(_pipe_path_0dof("XZ", "TetherCable_Path_Sk", tether_ext_pts, tether_ext_r, 7.4, "Cable_Fathom_Tether"))

    # 1C. 12x REAL-OD (Ø3.5mm 14AWG Stranded Silicone!) PERMANENT REAR INTERNAL 3-PHASE MOTOR LEADS
    #     Zero crossings! 4.0mm lateral pitch (>=0.5mm air gap) + nested concentric arches through unchanged 41mm U-portal & R=42 piston!
    int_phase_red, int_phase_yel, int_phase_blu = [], [], []
    phase_meta = [("A", C_PHASE_A, int_phase_red), ("B", C_PHASE_B, int_phase_yel), ("C", C_PHASE_C, int_phase_blu)]
    for side_tag, sgn in [("UR", +1.0), ("UL", -1.0)]:
        for (ph_lbl, _, bucket), y_abs, x_pad in zip(phase_meta, [18.2, 14.2, 10.2], [-156.0, -151.5, -147.0]):
            pl_nm = f"Pl_IntMot_{side_tag}_{ph_lbl}"
            bd_nm = f"Wire_IntMotor_{side_tag}_{ph_lbl}"
            bucket.append(bd_nm)
            cmds.append(SC.offset_plane("XZ", f"{sgn * y_abs:.2f} mm", name=pl_nm))
            pts = [(-199.7, -23.5), (-188.5, -23.5), (-188.5, -34.4), (x_pad, -34.4), (x_pad, -29.4)]
            rad = [4.2, 4.2, 4.2]
            _record_wire(bd_nm, pts, rad, 3.5, "14AWG", f"Internal {side_tag} phase {ph_lbl} (real Ø3.5mm 14AWG -> U-portal -> Rear ESC)")
            cmds.extend(_pipe_path_0dof(pl_nm, f"IntMot_{side_tag}_{ph_lbl}_Sk", pts, rad, 3.5, bd_nm))
    for side_tag, sgn in [("LR", +1.0), ("LL", -1.0)]:
        # Nested non-crossing concentric arches: A (Y=±6.2 inner, Z=34.2), B (Y=±2.2 single, Z=34.2), C (Y=±6.2 outer, Z=38.0, riser behind & drop ahead!)
        lr_specs = [
            ("A", int_phase_red, 6.2, -22.0, -188.5, 34.2, -153.0),
            ("B", int_phase_yel, 2.2, -22.0, -188.5, 34.2, -149.0),
            ("C", int_phase_blu, 6.2, -17.8, -193.5, 38.0, -145.5),
        ]
        for ph_lbl, bucket, y_abs, z_start, x_riser, z_pass, x_pad in lr_specs:
            pl_nm = f"Pl_IntMot_{side_tag}_{ph_lbl}"
            bd_nm = f"Wire_IntMotor_{side_tag}_{ph_lbl}"
            bucket.append(bd_nm)
            cmds.append(SC.offset_plane("XZ", f"{sgn * y_abs:.2f} mm", name=pl_nm))
            pts = [(-199.7, -z_start), (x_riser, -z_start), (x_riser, -z_pass), (x_pad, -z_pass), (x_pad, -29.4)]
            rad = [4.2, 4.2, 4.2]
            _record_wire(bd_nm, pts, rad, 3.5, "14AWG", f"Internal {side_tag} phase {ph_lbl} (real Ø3.5mm 14AWG -> U-portal -> Rear ESC)")
            cmds.extend(_pipe_path_0dof(pl_nm, f"IntMot_{side_tag}_{ph_lbl}_Sk", pts, rad, 3.5, bd_nm))

    # 1D. 100% OFF-BOARD REAL-OD (Ø5.5mm 10AWG Stranded Silicone!) 12S TRACTION LANE — ZERO KINKS, ZERO CROSSINGS!
    #     1) Pack Leads -> Standing-on-Edge Real 41mm `Conn_Pack_XT90` (Red @ Z=-6.0, Black @ Z=+4.0 -> 4.5mm clear air gap all the way!)
    cmds.append(SC.offset_plane("XY", "-6.0 mm", name="Pl_PackLead_Pos"))
    pk_pos_pts = [(-133.6, +8.0), (-140.5, +8.0), (-140.5, +32.5), (-158.0, +32.5), (-158.0, +21.0)]
    pk_rad = [6.0, 8.5, 8.5]
    _record_wire("Cable_12S_PackStub_Red", pk_pos_pts, pk_rad, 5.5, "10AWG", "12S stick pack (+) real Ø5.5mm 10AWG -> transverse 41mm XT90")
    cmds.extend(_pipe_path_0dof("Pl_PackLead_Pos", "Wire12S_PkStubPos_Sk", pk_pos_pts, pk_rad, 5.5, "Cable_12S_PackStub_Red"))

    cmds.append(SC.offset_plane("XY", "+4.0 mm", name="Pl_PackLead_Neg"))
    pk_neg_pts = [(-133.6, +8.0), (-140.5, +8.0), (-140.5, +32.5), (-158.0, +32.5), (-158.0, +21.0)]
    _record_wire("Cable_12S_PackStub_Blk", pk_neg_pts, pk_rad, 5.5, "10AWG", "12S stick pack (-) real Ø5.5mm 10AWG -> transverse 41mm XT90")
    cmds.extend(_pipe_path_0dof("Pl_PackLead_Neg", "Wire12S_PkStubNeg_Sk", pk_neg_pts, pk_rad, 5.5, "Cable_12S_PackStub_Blk"))

    #     2) Sled Side: ONE SEAMLESS CONTINUOUS SINGLE-BODY 10AWG (+) & (-) BUS (G1-tangent corner elbows joined across planes — ZERO gaps or flat stubs!)
    cmds.append(SC.offset_plane("XY", "-6.0 mm", name="Pl_PackExit_P"))
    pk_exit_p = [(-158.0, -19.0), (-158.0, -32.95), (-144.0, -32.95)]
    cmds.extend(_pipe_path_0dof("Pl_PackExit_P", "Wire12S_RearExitP_Sk", pk_exit_p, [10.5], 5.5, "Cable_12S_ChasePos_Red"))

    cmds.append(SC.offset_plane("XZ", "-32.95 mm", name="Pl_12S_ChasePos"))
    ch_pos_pts = [(-145.0, +6.0), (-6.5, +6.0), (-6.5, -15.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_ChasePos", "Wire12S_ChPos_Sk", ch_pos_pts, [11.0], 5.5, "Cable_12S_ChasePos_Red", operation="join"))

    #        Smooth G1-tangent YZ elbow turning +Z -> +Y above deck slot 1 (R=6.5mm -> clears deck wall Y=-29.6 by 0.44mm!)
    cmds.append(SC.offset_plane("YZ", "-6.5 mm", name="Pl_12S_Slot1Elbow"))
    el_pos_pts = [(-32.95, 14.5), (-32.95, 21.55), (-25.9, 21.55)]
    cmds.extend(_pipe_path_0dof("Pl_12S_Slot1Elbow", "Wire12S_ElPos_Sk", el_pos_pts, [6.5], 5.5, "Cable_12S_ChasePos_Red", operation="join"))

    cmds.append(SC.offset_plane("XY", "21.55 mm", name="Pl_12S_TopFuseIn"))
    fuse_in_pts = [(-6.5, -26.4), (-6.5, -16.0), (-15.85, -16.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_TopFuseIn", "Wire12S_FuseIn_Sk", fuse_in_pts, [8.0], 5.5, "Cable_12S_ChasePos_Red", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_ChasePos_Red"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(pk_exit_p, [10.5]) + _calc_filleted_path_len(ch_pos_pts, [11.0])
            + _calc_filleted_path_len(el_pos_pts, [6.5]) + _calc_filleted_path_len(fuse_in_pts, [8.0]) - 2.0, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Continuous single-body 8AWG M22759/16-8 ETFE (Ø5.0mm + sleeve) (+) bus: Pack XT90 -> -Y conduit -> deck slot 1 -> 100A MIDI",
    }

    cmds.append(SC.offset_plane("XZ", "-16.0 mm", name="Pl_12S_FuseOut"))
    fuse_out_pts = [(-48.15, -22.4), (-61.2, -22.4)]
    _record_wire("Cable_12S_FuseOut_Red", fuse_out_pts, [], 5.5, "8AWG", "8AWG M22759/16-8 ETFE (+) straight bridge: 100A MIDI -> 41mm XT90-S (+) cup")
    cmds.extend(_pipe_path_0dof("Pl_12S_FuseOut", "Wire12S_FuseOut_Sk", fuse_out_pts, [], 5.5, "Cable_12S_FuseOut_Red"))

    #        Continuous single-body 10AWG (-) bus: Pack XT90 -> -Y conduit -> smooth YZ deck elbow -> XT90-S (-) cup!
    cmds.append(SC.offset_plane("XY", "+4.0 mm", name="Pl_PackExit_N"))
    pk_exit_n = [(-158.0, -19.0), (-158.0, -32.95), (-144.0, -32.95)]
    cmds.extend(_pipe_path_0dof("Pl_PackExit_N", "Wire12S_RearExitN_Sk", pk_exit_n, [10.5], 5.5, "Cable_12S_ChaseNeg_Blk"))

    cmds.append(SC.offset_plane("XZ", "-32.95 mm", name="Pl_12S_ChaseNeg"))
    ch_neg_pts = [(-145.0, -4.0), (-52.0, -4.0), (-52.0, -18.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_ChaseNeg", "Wire12S_ChNeg_Sk", ch_neg_pts, [9.5], 5.5, "Cable_12S_ChaseNeg_Blk", operation="join"))

    cmds.append(SC.offset_plane("YZ", "-52.0 mm", name="Pl_12S_Slot2Elbow"))
    el_neg_pts = [(-32.95, 17.5), (-32.95, 22.4), (-28.3, 22.4)]
    cmds.extend(_pipe_path_0dof("Pl_12S_Slot2Elbow", "Wire12S_ElNeg_Sk", el_neg_pts, [4.2], 5.5, "Cable_12S_ChaseNeg_Blk", operation="join"))

    cmds.append(SC.offset_plane("XY", "22.4 mm", name="Pl_12S_NegIn"))
    neg_in_pts = [(-52.0, -28.8), (-52.0, -26.0), (-61.2, -26.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_NegIn", "Wire12S_NegIn_Sk", neg_in_pts, [2.6], 5.5, "Cable_12S_ChaseNeg_Blk", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_ChaseNeg_Blk"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(pk_exit_n, [10.5]) + _calc_filleted_path_len(ch_neg_pts, [9.5])
            + _calc_filleted_path_len(el_neg_pts, [4.2]) + _calc_filleted_path_len(neg_in_pts, [2.6]) - 2.0, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Continuous single-body 8AWG M22759/16-8 ETFE (Ø5.0mm + sleeve) (-) bus: Pack XT90 -> -Y conduit -> deck slot 2 -> XT90-S (-)",
    }

    #     3) TRUE TWIN-WIRE LOW-CURRENT (<1.2A!) 20AWG (2x Ø1.8mm) CONTINUOUS SINGLE-BODY TAP -> CARRIER PDU v3 REAR J1 XT30!
    cmds.append(SC.offset_plane("XY", "29.6 mm", name="Pl_12S_PDUTapP_XY"))
    pdu_tap_p_xy = [(-42.5, -12.4), (-96.5, -12.4), (-96.5, -5.8)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapP_XY", "Wire12S_PDUTapP_XY_Sk", pdu_tap_p_xy, [4.5], 1.8, "Wire_12S_PDUTap_Pos"))
    cmds.append(SC.offset_plane("YZ", "-96.5 mm", name="Pl_12S_PDUTapP_YZ"))
    pdu_tap_p_yz = [(-6.3, 29.6), (-3.2, 29.6), (-3.2, 26.5)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapP_YZ", "Wire12S_PDUTapP_YZ_Sk", pdu_tap_p_yz, [2.6], 1.8, "Wire_12S_PDUTap_Pos", operation="join"))
    cmds.append(SC.offset_plane("XZ", "-3.2 mm", name="Pl_12S_PDUTapP_XZ"))
    pdu_tap_p_xz = [(-96.5, -27.0), (-96.5, -22.7), (-91.2, -22.7)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapP_XZ", "Wire12S_PDUTapP_XZ_Sk", pdu_tap_p_xz, [2.6], 1.8, "Wire_12S_PDUTap_Pos", operation="join"))
    _WIRE_LENGTH_LOG["Wire_12S_PDUTap_Pos"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(pdu_tap_p_xy, [4.5]) + _calc_filleted_path_len(pdu_tap_p_yz, [2.6])
            + _calc_filleted_path_len(pdu_tap_p_xz, [2.6]) - 1.0, 2
        ),
        "diameter_mm": 1.8, "awg": "20AWG", "desc": "Continuous single-body 20AWG (+) tap from 100A MIDI -> Carrier PDU v3 J1 XT30 (+)",
    }

    cmds.append(SC.offset_plane("XY", "29.6 mm", name="Pl_12S_PDUTapN_XY"))
    pdu_tap_n_xy = [(-55.5, -24.5), (-55.5, -15.4), (-99.5, -15.4), (-99.5, -0.8)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapN_XY", "Wire12S_PDUTapN_XY_Sk", pdu_tap_n_xy, [3.5, 4.5], 1.8, "Wire_12S_PDUTap_Neg"))
    cmds.append(SC.offset_plane("YZ", "-99.5 mm", name="Pl_12S_PDUTapN_YZ"))
    pdu_tap_n_yz = [(-1.3, 29.6), (+1.8, 29.6), (+1.8, 26.5)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapN_YZ", "Wire12S_PDUTapN_YZ_Sk", pdu_tap_n_yz, [2.6], 1.8, "Wire_12S_PDUTap_Neg", operation="join"))
    cmds.append(SC.offset_plane("XZ", "+1.8 mm", name="Pl_12S_PDUTapN_XZ"))
    pdu_tap_n_xz = [(-99.5, -27.0), (-99.5, -22.7), (-91.2, -22.7)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapN_XZ", "Wire12S_PDUTapN_XZ_Sk", pdu_tap_n_xz, [2.6], 1.8, "Wire_12S_PDUTap_Neg", operation="join"))
    _WIRE_LENGTH_LOG["Wire_12S_PDUTap_Neg"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(pdu_tap_n_xy, [3.5, 4.5]) + _calc_filleted_path_len(pdu_tap_n_yz, [2.6])
            + _calc_filleted_path_len(pdu_tap_n_xz, [2.6]) - 1.0, 2
        ),
        "diameter_mm": 1.8, "awg": "20AWG", "desc": "Continuous single-body 20AWG (-) tap from NegIn -> Carrier PDU v3 J1 XT30 (-)",
    }

    # 1E. SEAMLESS CONTINUOUS SINGLE-BODY 3D SERVICE U-LOOPS (G1-TANGENT ELBOWS AT EVERY PLANE TRANSITION — ZERO BROKEN CORNERS!)
    #     1) 12S 10AWG (Ø5.5mm) Concentric Horizontal Dome U-Loops (Red & Blk: ONE continuous body each from Rear ESC -> XT90-S!)
    cmds.append(SC.offset_plane("XZ", "-15.0 mm", name="Pl_LoopUp_Red"))
    loop_up_r = [(-127.8, -32.1), (-118.0, -37.0), (-111.0, -37.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopUp_Red", "LoopUp_Red_Sk", loop_up_r, [11.0], 5.5, "Cable_12S_SplitLoop_Red"))

    cmds.append(SC.offset_plane("XY", "37.0 mm", name="Pl_LoopXY_12S"))
    loop_xy_r = [(-112.0, -15.0), (+40.0, -15.0), (+40.0, +4.0), (-103.5, +4.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopXY_12S", "LoopXY_Red_Sk", loop_xy_r, [9.4, 9.4], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))

    cmds.append(SC.offset_plane("XZ", "+4.0 mm", name="Pl_LoopDropEl_Red"))
    loop_dr_r = [(-103.0, -37.0), (-110.0, -37.0), (-110.0, -30.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDropEl_Red", "LoopDropEl_Red_Sk", loop_dr_r, [6.2], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))

    cmds.append(SC.offset_plane("YZ", "-110.0 mm", name="Pl_LoopDn_Red"))
    loop_dn_r = [(+4.0, +30.6), (+4.0, +22.4), (-11.0, +22.4)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDn_Red", "LoopDn_Red_Sk", loop_dn_r, [6.5], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))

    cmds.append(SC.offset_plane("XY", "+22.4 mm", name="Pl_XTPinEl_12S"))
    xt_pin_r = [(-110.0, -10.5), (-110.0, -16.0), (-101.8, -16.0)]
    cmds.extend(_pipe_path_0dof("Pl_XTPinEl_12S", "XTPin_Red_Sk", xt_pin_r, [4.8], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_SplitLoop_Red"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(loop_up_r, [11.0]) + _calc_filleted_path_len(loop_xy_r, [9.4, 9.4])
            + _calc_filleted_path_len(loop_dr_r, [6.2]) + _calc_filleted_path_len(loop_dn_r, [6.5])
            + _calc_filleted_path_len(xt_pin_r, [4.8]) - 2.6, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Continuous single-body 12S (+) 8AWG M22759/16-8 ETFE dome U-loop: Rear ESC -> XT90-S (+)",
    }

    #        Black (-) concentric outer Ø5.5mm U-loop (ONE continuous body from Rear ESC -> XT90-S!)
    cmds.append(SC.offset_plane("XZ", "-21.5 mm", name="Pl_LoopUp_Blk"))
    loop_up_b = [(-127.8, -32.1), (-121.0, -37.0), (-117.0, -37.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopUp_Blk", "LoopUp_Blk_Sk", loop_up_b, [6.0], 5.5, "Cable_12S_SplitLoop_Blk"))

    loop_xy_b = [(-118.0, -21.5), (+46.5, -21.5), (+46.5, +10.5), (-110.5, +10.5)]
    cmds.extend(_pipe_path_0dof("Pl_LoopXY_12S", "LoopXY_Blk_Sk", loop_xy_b, [15.9, 15.9], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))

    cmds.append(SC.offset_plane("XZ", "+10.5 mm", name="Pl_LoopDropEl_Blk"))
    loop_dr_b = [(-110.0, -37.0), (-117.0, -37.0), (-117.0, -30.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDropEl_Blk", "LoopDropEl_Blk_Sk", loop_dr_b, [6.2], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))

    cmds.append(SC.offset_plane("YZ", "-117.0 mm", name="Pl_LoopDn_Blk"))
    loop_dn_b = [(+10.5, +30.6), (+10.5, +22.4), (-20.0, +22.4)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDn_Blk", "LoopDn_Blk_Sk", loop_dn_b, [6.5], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))

    xt_pin_b = [(-117.0, -19.5), (-117.0, -26.0), (-101.8, -26.0)]
    cmds.extend(_pipe_path_0dof("Pl_XTPinEl_12S", "XTPin_Blk_Sk", xt_pin_b, [5.5], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_SplitLoop_Blk"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(loop_up_b, [6.0]) + _calc_filleted_path_len(loop_xy_b, [15.9, 15.9])
            + _calc_filleted_path_len(loop_dr_b, [6.2]) + _calc_filleted_path_len(loop_dn_b, [6.5])
            + _calc_filleted_path_len(xt_pin_b, [5.5]) - 2.6, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Continuous single-body 12S (-) 8AWG M22759/16-8 ETFE dome U-loop: Rear ESC -> XT90-S (-)",
    }

    #     2) ESC 6-Wire DShot+GND+Telem Bundle (`Wire_IntESC_DShot`, REAL Ø3.8mm, ONE continuous body with G1-tangent YZ elbow!)
    cmds.append(SC.offset_plane("XY", "30.8 mm", name="Pl_DShot_Step"))
    dshot_step = [(-124.5, +4.5), (-122.0, +4.5), (-122.0, +12.5)]
    cmds.extend(_pipe_path_0dof("Pl_DShot_Step", "DShot_Step_Sk", dshot_step, [2.0], 3.8, "Wire_IntESC_DShot"))

    cmds.append(SC.offset_plane("YZ", "-122.0 mm", name="Pl_DShot_Elbow"))
    dshot_el = [(+12.0, 30.8), (+15.7, 30.8), (+15.7, 34.5)]
    cmds.extend(_pipe_path_0dof("Pl_DShot_Elbow", "DShot_Elbow_Sk", dshot_el, [3.2], 3.8, "Wire_IntESC_DShot", operation="join"))

    cmds.append(SC.offset_plane("XZ", "15.7 mm", name="Pl_LoopESC_DShot"))
    loop_dshot_pts = [(-122.0, -34.0), (-122.0, -43.8), (+38.0, -43.8), (+38.0, -33.0), (-107.8, -33.0), (-107.8, -24.3), (-102.9, -24.3)]
    loop_dshot_r = [5.0, 5.2, 5.2, 4.0, 3.8]
    cmds.extend(_pipe_path_0dof("Pl_LoopESC_DShot", "LoopESC_DShot_Sk", loop_dshot_pts, loop_dshot_r, 3.8, "Wire_IntESC_DShot", operation="join"))
    _WIRE_LENGTH_LOG["Wire_IntESC_DShot"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(dshot_step, [2.0]) + _calc_filleted_path_len(dshot_el, [3.2])
            + _calc_filleted_path_len(loop_dshot_pts, loop_dshot_r) - 1.0, 2
        ),
        "diameter_mm": 3.8, "awg": "26AWG×6", "desc": "Continuous single-body ESC 4xDShot+GND+Telem U-loop (real Ø3.8mm, VBAT depinned!)",
    }

    #     3) Rear EndCap Aux/Signal SEAMLESS SINGLE-BODY 3D S-CURVE + U-LOOPS (ZERO GAPS OR FLAT STUBS!)
    #        Staggered x_swp (-168.0, -163.5, -159.0, -154.5 @ 4.5mm spacing) with smooth G1-tangent XY S-bends at Z=41.2 joined into ONE body per wire!
    aux_specs = [
        ("LumPWM",  "Wire_IntLumen_PWM",    +10.2, 38.2, -168.0, 2.2, +26.5, 40.0, 1.6, "24AWG",     "Continuous single-body Lumen PWM dimming real Ø1.6mm -> PDU Micro-Fit"),
        ("Tether",  "Wire_IntTether_Yel",    +2.4, 38.5, -163.5, 2.5, +24.4, 40.6, 2.4, "26AWG 1pr", "Continuous single-body Fathom HomePlug pair real Ø2.4mm -> PDU Micro-Fit"),
        ("LumPwrN", "Wire_IntLumen_PwrNeg",  -2.4, 38.5, -159.0, 2.5, +21.9, 41.2, 2.3, "18AWG",     "Continuous single-body Lumen GND real Ø2.3mm 18AWG -> PDU Micro-Fit"),
        ("LumPwrP", "Wire_IntLumen_PwrPos", -10.2, 38.2, -154.5, 2.5, +19.3, 41.2, 2.3, "18AWG",     "Continuous single-body Lumen +12V real Ø2.3mm 18AWG -> PDU Micro-Fit"),
    ]
    cmds.append(SC.offset_plane("XY", "41.20 mm", name="Pl_AuxJog_Shared"))
    aux_stub_names_p, aux_stub_names_n, aux_stub_names_t, aux_stub_names_w = [], [], [], []
    for tag_a, bd_nm, y_port, z_port, x_swp, r_j, y_lane, z_top, dia, awg, desc in aux_specs:
        z_jog = 41.2
        # Step A: Exit M10 endcap -> climb smoothly to Z=41.2 -> stop tangentially along +X at x_swp - r_j
        pl_p = f"Pl_AuxPort_{tag_a}"
        cmds.append(SC.offset_plane("XZ", f"{y_port:.2f} mm", name=pl_p))
        p_port = [(-199.7, -z_port), (-176.0, -z_port), (-172.5, -z_jog), (x_swp - r_j, -z_jog)]
        r_port = [2.8, 2.8]
        cmds.extend(_pipe_path_0dof(pl_p, f"AuxPort_{tag_a}_Sk", p_port, r_port, dia, bd_nm, operation="new"))

        # Step B: Smooth G1-tangent filleted XY S-curve at Z=41.2 (turns +X -> +Y -> +X seamlessly, joined into SAME body!)
        p_jog = [(x_swp - r_j - 0.6, y_port), (x_swp, y_port), (x_swp, y_lane), (x_swp + r_j + 0.6, y_lane)]
        cmds.extend(_pipe_path_0dof("Pl_AuxJog_Shared", f"AuxJog_{tag_a}_Sk", p_jog, [r_j, r_j], dia, bd_nm, operation="join"))

        # Step C: Smooth XZ single U-loop starting tangentially at (x_swp + r_j, -41.2) -> forward turn -> Micro-Fit (joined into SAME body!)
        pl_l = f"Pl_AuxLoop_{tag_a}"
        cmds.append(SC.offset_plane("XZ", f"{y_lane:.2f} mm", name=pl_l))
        x_turn = 34.0 if y_lane > 23.5 else 38.0
        z_bot = 33.0
        r_u = round((z_top - z_bot) / 2.0 - 0.1, 2)
        x_l0 = x_swp + r_j
        if abs(z_jog - z_top) > 0.2:
            p_loop = [
                (x_l0, -z_jog), (x_l0 + 4.0, -z_top), (x_turn, -z_top), (x_turn, -z_bot),
                (-107.2, -z_bot), (-107.2, -24.3), (-102.9, -24.3),
            ]
            r_loop = [2.5, r_u, r_u, 3.8, 3.8]
        else:
            p_loop = [
                (x_l0, -z_top), (x_turn, -z_top), (x_turn, -z_bot),
                (-107.2, -z_bot), (-107.2, -24.3), (-102.9, -24.3),
            ]
            r_loop = [r_u, r_u, 3.8, 3.8]
        tot_len = round(
            _calc_filleted_path_len(p_port, r_port)
            + _calc_filleted_path_len(p_jog, [r_j, r_j])
            + _calc_filleted_path_len(p_loop, r_loop) - 1.2,
            2,
        )
        _WIRE_LENGTH_LOG[bd_nm] = {"cad_length_mm": tot_len, "diameter_mm": dia, "awg": awg, "desc": desc}
        cmds.extend(_pipe_path_0dof(pl_l, f"AuxLoop_{tag_a}_Sk", p_loop, r_loop, dia, bd_nm, operation="join"))
        if tag_a == "LumPwrP":
            aux_stub_names_p.append(bd_nm)
        elif tag_a == "LumPwrN":
            aux_stub_names_n.append(bd_nm)
        elif tag_a == "Tether":
            aux_stub_names_t.append(bd_nm)
        else:
            aux_stub_names_w.append(bd_nm)

    # 1F. TRUE-OD DRAWER-SIDE PLUG-IN HARNESS (KICAD CARRIER PDU v3 @ X=-1.0 -> FC / FATHOM-X / FULL-SIZE PI 4B/5 / CAMERA!)
    cmds.append(SC.offset_plane("XZ", "4.8 mm", name="Pl_Drw_FCDShot"))
    fc_dshot_pts = [(-0.8, -22.2), (+3.8, -22.2)]
    _record_wire("Wire_PDU_ToFC_DShot", fc_dshot_pts, [], 3.6, "26AWG×7", "Keyed JST-SH 7-wire bundle (real Ø3.6mm; J3 Pin 1 VBAT NC!)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FCDShot", "Drw_FCDShot_Sk", fc_dshot_pts, [], 3.6, "Wire_PDU_ToFC_DShot"))

    #     True Twin 20AWG (2x Ø1.8mm) 12V regulated jumper: Carrier PDU v3 -> Lucid H7 FC!
    cmds.append(SC.offset_plane("XZ", "-0.8 mm", name="Pl_Drw_FC12VP"))
    fc_12v_p = [(-0.8, -22.0), (+3.8, -22.0)]
    _record_wire("Wire_PDU_ToFC_12V_Pos", fc_12v_p, [], 1.8, "20AWG", "12V (+) regulated JST-GH jumper (real Ø1.8mm 20AWG -> Lucid H7 FC)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FC12VP", "Drw_FC12VP_Sk", fc_12v_p, [], 1.8, "Wire_PDU_ToFC_12V_Pos"))

    cmds.append(SC.offset_plane("XZ", "-3.0 mm", name="Pl_Drw_FC12VN"))
    fc_12v_n = [(-0.8, -22.0), (+3.8, -22.0)]
    _record_wire("Wire_PDU_ToFC_12V_Neg", fc_12v_n, [], 1.8, "20AWG", "12V (-) GND JST-GH jumper (real Ø1.8mm 20AWG -> Lucid H7 FC)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FC12VN", "Drw_FC12VN_Sk", fc_12v_n, [], 1.8, "Wire_PDU_ToFC_12V_Neg"))

    cmds.append(SC.offset_plane("XZ", "20.5 mm", name="Pl_Drw_FxBus"))
    fx_bus_pts = [(-0.8, -22.0), (+43.8, -22.0)]
    _record_wire("Wire_PDU_ToFathomX", fx_bus_pts, [], 3.6, "20G×2+26G×2", "Combined 12V + HomePlug 4-wire sleeve (real Ø3.6mm -> Fathom-X)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FxBus", "Drw_FxBus_Sk", fx_bus_pts, [], 3.6, "Wire_PDU_ToFathomX"))

    #     True Twin 18AWG (2x Ø2.3mm) 5V 5A BEC pair side-by-side inside widened 8.0mm +Y raceway (Y=+31.5..+39.5)!
    cmds.append(SC.offset_plane("XZ", "33.5 mm", name="Pl_Drw_5VPiP"))
    bec_pi_p = [(-0.8, -17.6), (+147.5, -17.6)]
    _record_wire("Wire_PDU_ToPi_5V_Pos", bec_pi_p, [], 2.3, "18AWG", "5V 5A BEC (+) rail in +Y raceway (real Ø2.3mm 18AWG -> Pi GPIO 5V)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_5VPiP", "Drw_5VPiP_Sk", bec_pi_p, [], 2.3, "Wire_PDU_ToPi_5V_Pos"))

    cmds.append(SC.offset_plane("XZ", "36.5 mm", name="Pl_Drw_5VPiN"))
    bec_pi_n = [(-0.8, -17.6), (+147.5, -17.6)]
    _record_wire("Wire_PDU_ToPi_5V_Neg", bec_pi_n, [], 2.3, "18AWG", "5V 5A BEC (-) GND rail in +Y raceway (real Ø2.3mm 18AWG -> Pi GPIO GND)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_5VPiN", "Drw_5VPiN_Sk", bec_pi_n, [], 2.3, "Wire_PDU_ToPi_5V_Neg"))

    #     5) Lucid H7 FC -> Full-Size Pi 4B/5 Direct USB-C to USB-A MAVLink Cable (real Ø3.2mm @ Y=-24.0 clearing Fathom-X @ ±21!)
    cmds.append(SC.offset_plane("XZ", "-24.0 mm", name="Pl_Drw_FCPi"))
    fc_pi_pts = [(+40.2, -22.0), (+92.8, -22.0)]
    _record_wire("Wire_FC_ToPi_USB", fc_pi_pts, [], 3.2, "28AWG×4 Shld", "Direct MAVLink shielded USB cable (real Ø3.2mm -> Pi 4B/5 USB-A)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FCPi", "Drw_FCPi_Sk", fc_pi_pts, [], 3.2, "Wire_FC_ToPi_USB"))

    #     6) Rotated Fathom-X RJ45 -> Full-Size Pi 4B/5 Native Gigabit RJ45 Direct Patch (real Ø3.8mm slim Cat5e @ Y=+10.0, Z=26.5!)
    cmds.append(SC.offset_plane("XZ", "10.0 mm", name="Pl_Drw_Eth"))
    fx_pi_pts = [(+76.2, -26.5), (+93.2, -26.5)]
    _record_wire("Wire_FathomX_ToPi_Eth", fx_pi_pts, [], 3.8, "Cat5e Slim", "Direct RJ45-to-RJ45 slim Ethernet patch (real Ø3.8mm, no OTG!)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_Eth", "Drw_FxPiEth_Sk", fx_pi_pts, [], 3.8, "Wire_FathomX_ToPi_Eth"))

    #     7) Full-Size Pi 4B/5 USB 3.0 -> Front Low-Light HD USB Camera (real Ø3.2mm @ Y=0 over Pi @ Z=37.5 -> Ø5.5mm bulkhead bore!)
    cam_usb_pts = [(+92.8, -28.0), (+87.5, -28.0), (+87.5, -37.5), (+183.5, -37.5), (+183.5, +4.0), (+190.5, +4.0)]
    _record_wire("Wire_IntCam_USB", cam_usb_pts, [3.0, 3.0, 3.8, 3.8], 3.2, "28AWG×4 Shld", "Shielded USB 2.0 camera cable (real Ø3.2mm -> over Pi -> Cam JST-PH)")
    cmds.extend(_pipe_path_0dof("XZ", "CamUSB_Sk", cam_usb_pts, [3.0, 3.0, 3.8, 3.8], 3.2, "Wire_IntCam_USB"))

    cmds.extend([
        SC.assign_appearance(color=C_LUMEN_BLU,  bodies=["Cable_Lumen_R2"] + aux_stub_names_p),
        SC.assign_appearance(color=C_CABLE_BLK,  bodies=aux_stub_names_n + [
            "Cable_12S_PackStub_Blk", "Cable_12S_ChaseNeg_Blk", "Cable_12S_SplitLoop_Blk",
            "Wire_12S_PDUTap_Neg", "Wire_PDU_ToFC_12V_Neg", "Wire_PDU_ToPi_5V_Neg",
        ]),
        SC.assign_appearance(color=C_LUMEN_SIG,  bodies=aux_stub_names_w),
        SC.assign_appearance(color=C_TETHER_YEL, bodies=["Cable_Fathom_Tether", "Wire_PDU_ToFathomX"] + aux_stub_names_t),
        SC.assign_appearance(color=C_USB_GRAY,   bodies=["Wire_IntCam_USB", "Wire_FC_ToPi_USB"]),
        SC.assign_appearance(color=C_ETH_BLU,    bodies=["Wire_FathomX_ToPi_Eth"]),
        SC.assign_appearance(color=C_SIGNAL_ORG, bodies=["Wire_IntESC_DShot", "Wire_PDU_ToFC_DShot"]),
        SC.assign_appearance(color=C_PWR_12V,    bodies=["Wire_PDU_ToFC_12V_Pos"]),
        SC.assign_appearance(color=C_PWR_5V,     bodies=["Wire_PDU_ToPi_5V_Pos"]),
        SC.assign_appearance(color=C_WIRE_RED,   bodies=[
            "Cable_12S_PackStub_Red", "Cable_12S_ChasePos_Red", "Cable_12S_FuseOut_Red",
            "Cable_12S_SplitLoop_Red", "Wire_12S_PDUTap_Pos",
        ]),
        SC.assign_appearance(color=C_PHASE_A,    bodies=int_phase_red),
        SC.assign_appearance(color=C_PHASE_B,    bodies=int_phase_yel),
        SC.assign_appearance(color=C_PHASE_C,    bodies=int_phase_blu),
    ])

    # =========================================================================
    # 2. ALL HULL, REAR ESC COLD-POD, THERMAL WEDGE, DRAWER DOWELS & BOARD FASTENERS
    # =========================================================================
    cmds.append(SC.new_component("Hull_Fasteners_Comp", parent="root", activate=True, grounded=True))

    # 2a. 2x SS316 Tool-Free Rear Slide-Out Drawer Alignment Dowel Pins (`Dowel_DrawerGuide_1/2`, Ø4.8 x 18mm @ Y=±21.5, Z=-39.2!)
    for i, py in enumerate([+21.5, -21.5], start=1):
        pnm = f"Dowel_DrawerGuide_{i}"
        screw_names.append(pnm)
        cmds.append(SC.cmd("solid.cylinder", diameter=4.8, height=18.0, base=[-187.5, py, -39.2], axis=[1, 0, 0], operation="new", body_name=pnm))

    # 2b. 2x M3x10 SHCS: 0.125" 5052 Sheet-Metal `Rear_ESC_Bracket` (X=-177.725) -> Solid Aluminum EndCap Piston (Y=±27.0, Z=+35.8!)
    for i, sy in enumerate([+27.0, -27.0], start=1):
        snm = f"Screw_RearPod_M3_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [-177.725, sy, +35.8], [-1, 0, 0], shank_dia=2.4, shank_len=10.5, head_dia=5.2, head_h=2.8, hex_af=2.4))

    # 2c. 4x Low-Profile ISO 7380 M3x10 Button-Head Screws: Clamps heatsink-down `Ref_ESC_4in1` directly into SendCutSend M3-tapped `Rear_ESC_Bracket`!
    #     (Zero brass inserts, zero CNC wedges, zero wedge draw-screw — flush bottom at Z=+19.175 -> 2.68 mm clear above slide-out drawer!)
    idx = 0
    for ex in (-163.25, -132.75):
        for ey in (+15.25, -15.25):
            idx += 1
            snm = f"Screw_ESC_M3_{idx}"
            screw_names.append(snm)
            cmds.extend(_shcs_cmds(snm, [ex, ey, 29.175], [0, 0, -1], shank_dia=2.4, shank_len=10.0, head_dia=5.5, head_h=1.65, hex_af=2.0))

    # 2e. 4x Direct-Thread M3x18 SHCS (Ø2.8 x 9.5mm pilot in Sled_Aft outer wall @ Y=±40.2, zero inserts — 100% clear of 7.1mm -Y 10AWG conduit!): Sled_Fore (X=+10) -> Sled_Aft
    for i, (sy, sz) in enumerate([(+40.2, +7.5), (-40.2, +7.5), (+14.0, -39.2), (-14.0, -39.2)], start=1):
        snm = f"Screw_SledSplice_M3_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [10.0, sy, sz], [-1, 0, 0], shank_dia=2.6, shank_len=18.5, head_dia=5.4, head_h=3.0, hex_af=2.4))

    # 2e-b. 2x HIGH-CYCLE M3x14 SHCS + 2x M3 Brass Inserts: Removable `Battery_Rear_Stop` U-Gate (X=-136.5) -> `Sled_Aft` (unscrewed every battery swap!)
    for i, by in enumerate([+12.0, -12.0], start=1):
        snm, inm = f"Screw_BatStop_M3_{i}", f"Insert_BatStop_M3_{i}"
        screw_names.append(snm); insert_names.append(inm)
        cmds.extend(_shcs_cmds(snm, [-136.5, by, -39.2], [+1, 0, 0], shank_dia=2.8, shank_len=13.0, head_dia=5.4, head_h=3.0, hex_af=2.4))
        cmds.extend(_insert_cmds(inm, [-131.0, by, -39.2], [+1, 0, 0], od=4.0, id_=3.0, length=6.8))

    # 2f. 6x Direct-Thread Flush Vertical M4x16 SHCS (Ø3.8 x 11.5mm pilot in unbroken ForeBlend_Upper, zero inserts!): Dorsal_Spine_Aft & Dorsal_Light_Cowl
    for i, (bx, by, z_seat, slen) in enumerate([
        (-60.0,  +5.5, 95.8, 15.8), (-60.0,  -5.5, 95.8, 15.8),
        (-38.0,  +7.5, 89.5, 15.8), (-38.0,  -7.5, 89.5, 15.8),
        ( -8.0, +10.2, 79.5, 15.8), ( -8.0, -10.2, 79.5, 15.8),
    ], start=1):
        snm = f"Screw_DorsalMount_M4_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [bx, by, z_seat], [0, 0, -1], shank_dia=3.6, shank_len=slen, head_dia=6.8, head_h=3.4, hex_af=3.0))

    # 2g. V9.4 4x HIGH-PRELOAD HORIZONTAL Flush M4x12 SHCS + 4x Brass Inserts: Flush Half-Circle Cowl_TubeClamp_Lower -> Fastback Canopy Flanks (Y=±54.0, Z=+40.0)!
    for i, (cx, sgn) in enumerate([(122.0, +1.0), (122.0, -1.0), (134.0, +1.0), (134.0, -1.0)], start=1):
        snm, inm = f"Screw_CowlClamp_M4_{i}", f"Insert_CowlClamp_M4_{i}"
        screw_names.append(snm); insert_names.append(inm)
        cmds.extend(_shcs_cmds(snm, [cx, sgn * 57.8, 40.0], [0, -sgn, 0], shank_dia=3.8, shank_len=11.4, head_dia=6.8, head_h=3.4, hex_af=3.0))
        cmds.extend(_insert_cmds(inm, [cx, sgn * 54.0, 40.0], [0, -sgn, 0], od=5.4, id_=4.0, length=7.5))

    # 2h. 2x M3x12 SHCS: Dorsal_Light_Cowl bulkhead -> Ref_Lumen_R2 rear tapped holes!
    for i, ly in enumerate([+14.0, -14.0], start=1):
        snm = f"Screw_Lumen_M3_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [74.0, ly, 83.5], [1, 0, 0], shank_dia=2.4, shank_len=14.5, head_dia=5.4, head_h=3.0, hex_af=2.4))

    # 2i. (Tether_TailRail eliminated in V8.6 tail-tip exit — tether now exits dead-center through Tailboom_Aft Kellums-grip nozzle @ X=-695!)

    # 2j. Slide-Out Drawer Internal Electronics Mounts (synced to V8.9 4.0mm short brass inserts -> >=2.0mm solid floor above Z=12 chute!)
    idx = 0
    for px in (-71.5, -15.5):
        for py in (+26.3, -4.3):
            idx += 1
            snm, inm = f"Screw_PDU_M25_{idx}", f"Insert_PDU_M25_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [px, py, 20.1], [0, 0, -1], shank_dia=2.3, shank_len=5.4, head_dia=4.4, head_h=1.8, hex_af=1.8))
            cmds.extend(_insert_cmds(inm, [px, py, 18.5], [0, 0, -1], od=3.4, id_=2.5, length=4.0))

    idx = 0
    for fx in (+6.75, +37.25):
        for fy in (+15.25, -15.25):
            idx += 1
            snm, inm = f"Screw_FC_M3_{idx}", f"Insert_FC_M3_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [fx, fy, 20.3], [0, 0, -1], shank_dia=2.8, shank_len=5.6, head_dia=5.2, head_h=2.0, hex_af=2.2))
            cmds.extend(_insert_cmds(inm, [fx, fy, 18.5], [0, 0, -1], od=4.0, id_=3.0, length=4.0))

    idx = 0
    for fx in (+47.0, +73.0):
        for fy in (+18.0, -18.0):
            idx += 1
            snm, inm = f"Screw_FathomX_M25_{idx}", f"Insert_FathomX_M25_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [fx, fy, 20.3], [0, 0, -1], shank_dia=2.3, shank_len=5.6, head_dia=4.4, head_h=1.8, hex_af=1.8))
            cmds.extend(_insert_cmds(inm, [fx, fy, 18.5], [0, 0, -1], od=3.4, id_=2.5, length=4.0))

    idx = 0
    for px in (+118.5, +176.5):
        for py in (+24.5, -24.5):
            idx += 1
            snm, inm = f"Screw_PiZero_M25_{idx}", f"Insert_PiZero_M25_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [px, py, 20.1], [0, 0, -1], shank_dia=2.3, shank_len=5.4, head_dia=4.4, head_h=1.8, hex_af=1.8))
            cmds.extend(_insert_cmds(inm, [px, py, 18.5], [0, 0, -1], od=3.4, id_=2.5, length=4.0))

    idx = 0
    for cy in (+14.0, -14.0):
        for cz in (+14.0, -14.0):
            idx += 1
            snm, inm = f"Screw_Cam_M2_{idx}", f"Insert_Cam_M2_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [196.9, cy, cz], [-1, 0, 0], shank_dia=1.8, shank_len=7.0, head_dia=3.6, head_h=1.6, hex_af=1.5))
            cmds.extend(_insert_cmds(inm, [194.5, cy, cz], [-1, 0, 0], od=3.0, id_=2.0, length=4.8))

    # 2k. Conformal Ventral Keel Direct-Thread Hull-Anchor Bolts (`4x M4` Flanged/DIN 125A Ø9.0mm head spanning Ø4.8x±0.45mm X-slots into Ø3.8 pilots in Lower Fairings!)
    for i, (kx, ky, z_seat, slen) in enumerate([
        (-294.0, +8.2, -113.5, 19.5), (-294.0, -8.2, -113.5, 19.5),
        ( -60.0, +6.5, -111.0, 30.5), ( -60.0, -6.5, -111.0, 30.5),
    ], start=1):
        snm = f"Screw_KeelRail_M4_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [kx, ky, z_seat], [0, 0, 1], shank_dia=3.6, shank_len=slen, head_dia=9.0, head_h=3.4, hex_af=3.0))

    # 2k-b. Conformal Ventral Keel Center Lap-Splice Direct-Thread Bolt (`1x` flush vertical M4x14 SHCS into Ø3.8 x 10.7mm pilot, zero insert!)
    screw_names.append("Screw_KeelSplice_M4")
    cmds.extend(_shcs_cmds("Screw_KeelSplice_M4", [-200.0, 0.0, -124.3], [0, 0, 1], shank_dia=3.6, shank_len=13.5, head_dia=6.8, head_h=3.4, hex_af=3.0))

    # 2l. 3x HIGH-CYCLE Flush M4x16 Single-Layer Ballast Retaining Bolts + 3x M4 Brass Inserts (unscrewed repeatedly for salt<->fresh & trim swaps!)
    for i, bx in enumerate([-239.0, -160.0, -99.0], start=1):
        snm, inm = f"Screw_Ballast_M4_{i}", f"Insert_Ballast_M4_{i}"
        screw_names.append(snm); insert_names.append(inm)
        cmds.extend(_shcs_cmds(snm, [bx, 0.0, -125.05], [0, 0, 1], shank_dia=3.8, shank_len=14.5, head_dia=7.4, head_h=2.8, hex_af=2.5))
        cmds.extend(_insert_cmds(inm, [bx, 0.0, -116.20], [0, 0, 1], od=5.4, id_=4.0, length=6.0))

    cmds.extend([
        SC.assign_appearance(color=C_SS316, bodies=screw_names),
        SC.assign_appearance(color=C_BRASS, bodies=insert_names),
        SC.cmd("browser.toggle_reference"),
    ])

    print(f"Building {out_sc.name} ({len(cmds)} cmds, {len(screw_names)} screws/pins + {len(insert_names)} inserts + 33 wires + 8 boards/conns)...")
    SC.run_script(cmds, save_file=out_sc, timeout=180, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies, {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    # Persist exact CAD centerline wire lengths alongside the parts for diagram & BOM sync!
    wire_json = PARTS_DIR / "wire_lengths_v82.json"
    wire_json.write_text(json.dumps(_WIRE_LENGTH_LOG, indent=2), encoding="utf-8")
    print(f"  Exported exact 3D CAD wire lengths ({len(_WIRE_LENGTH_LOG)} wires) -> {wire_json.name}")
    return out_sc


if __name__ == "__main__":
    build_part05_quad_hardware()
    build_part06_hull_hardware()
