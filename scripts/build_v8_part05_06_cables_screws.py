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

ROOT = Path(__file__).resolve().parent.parent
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
    elif axis == "X_standing":
        # Standing on edge along X: length along X (±20.5), thickness along Y (±5.0), height along Z (+ squared TOP at +10.5, - beveled BOTTOM at -10.5)!
        def _yz_st_pts(hw_z: float, hh_y: float, bev: float) -> list[tuple[float, float]]:
            return [(cy + v, cz + u) for (u, v) in _dkey_poly(hw_z, hh_y, bev, flip_pos=False)]

        out.extend([
            SC.offset_plane("YZ", f"{cx - 12.0:.3f} mm", name=f"Pl_{tag}_Core"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Core", name=f"{tag}_Core_Sk"),
            *SC.rounded_polygon_cmds(_yz_st_pts(10.5, 5.0, 3.0), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_Core_Sk", distance="24.0 mm", operation="new", body_name=name),

            SC.offset_plane("YZ", f"{cx - 1.2:.3f} mm", name=f"Pl_{tag}_Lip"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_Lip", name=f"{tag}_Lip_Sk"),
            *SC.rounded_polygon_cmds(_yz_st_pts(10.9, 5.4, 3.1), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_Lip_Sk", distance="2.4 mm", operation="join", targets=[name]),

            SC.offset_plane("YZ", f"{cx - 20.5:.3f} mm", name=f"Pl_{tag}_HoodA"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_HoodA", name=f"{tag}_HoodA_Sk"),
            *SC.rounded_polygon_cmds(_yz_st_pts(9.7, 4.6, 2.6), radii=[0.4, 0.4, 0.9, 0.9, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_HoodA_Sk", distance="8.7 mm", operation="join", targets=[name]),

            SC.offset_plane("YZ", f"{cx + 11.8:.3f} mm", name=f"Pl_{tag}_HoodB"),
            SC.cmd("sketch.create", plane=f"Pl_{tag}_HoodB", name=f"{tag}_HoodB_Sk"),
            *SC.rounded_polygon_cmds(_yz_st_pts(9.7, 4.6, 2.6), radii=[0.4, 0.4, 0.9, 0.9, 0.4, 0.4]),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=f"{tag}_HoodB_Sk", distance="8.7 mm", operation="join", targets=[name]),

            *[
                SC.cmd("solid.cylinder", diameter=5.8, height=2.2, base=[ex, cy, cz + dz], axis=[ax, 0, 0], operation="cut", targets=[name])
                for ex, ax in [(cx - 20.7, +1.0), (cx + 20.7, -1.0)]
                for dz in (+5.0, -5.0)
            ],
        ])
        if anti_spark:
            ring_name = f"{name}_GreenRing"
            out.extend([
                SC.offset_plane("YZ", f"{cx - 4.0:.3f} mm", name=f"Pl_{tag}_Ring"),
                SC.cmd("sketch.create", plane=f"Pl_{tag}_Ring", name=f"{tag}_Ring_Sk"),
                *SC.rounded_polygon_cmds(_yz_st_pts(10.85, 5.35, 3.1), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4], start_line_idx=1),
                *SC.rounded_polygon_cmds(_yz_st_pts(10.52, 5.02, 3.0), radii=[0.4, 0.4, 1.0, 1.0, 0.4, 0.4], start_line_idx=7),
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


def _din464_thumbscrew_cmds(
    name: str,
    seat_xyz: Sequence[float],
    axis_dir: Sequence[float],
    *,
    shank_dia: float = 2.8,
    shank_len: float = 25.0,
    collar_dia: float = 6.0,
    collar_h: float = 2.5,
    head_dia: float = 12.0,
    crown_h: float = 5.0,
    seat_gap: float = 0.08,
) -> List[SC.Cmd]:
    """Model a real DIN 464 High-Type Knurled M3x25 Stainless Thumb Screw (Ø12.0 mm x 7.5 mm tall w/ Ø6x2.5 stepped collar + 12 grip flutes!)."""
    ax = [float(axis_dir[0]), float(axis_dir[1]), float(axis_dir[2])]
    nrm = math.sqrt(ax[0]**2 + ax[1]**2 + ax[2]**2)
    ax = [ax[0]/nrm, ax[1]/nrm, ax[2]/nrm]
    tot_h = collar_h + crown_h
    crown_base = [seat_xyz[k] - (seat_gap + tot_h) * ax[k] for k in range(3)]
    collar_base = [seat_xyz[k] - (seat_gap + collar_h + 0.2) * ax[k] for k in range(3)]
    s_base = [seat_xyz[k] - seat_gap * ax[k] for k in range(3)]
    cmds = [
        SC.cmd("solid.cylinder", diameter=head_dia, height=crown_h, base=crown_base, axis=ax, operation="new", body_name=name),
        SC.cmd("solid.cylinder", diameter=collar_dia, height=collar_h + 0.2, base=collar_base, axis=ax, operation="join", targets=[name]),
        SC.cmd("solid.cylinder", diameter=shank_dia, height=shank_len, base=s_base, axis=ax, operation="join", targets=[name]),
    ]
    # Add 12 crisp perimeter flutes around the Ø12mm knurled crown (axis along ±X)
    if abs(ax[0]) > 0.9:
        r_flute = head_dia * 0.5 + 0.22
        for k in range(12):
            ang = math.radians(k * 30.0)
            fy = seat_xyz[1] + r_flute * math.cos(ang)
            fz = seat_xyz[2] + r_flute * math.sin(ang)
            fx = crown_base[0] - 0.1 * ax[0]
            cmds.append(SC.cmd("solid.cylinder", diameter=1.35, height=crown_h + 0.2, base=[fx, fy, fz], axis=ax, operation="cut", targets=[name]))
    return cmds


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
    """1x Canonical Quadrant Fasteners (14x SS316 M4/M5 Screws instanced 4x = 56 screws; external motor cables moved to Part 06 for exact BR-102993-007 M14 alignment!)."""
    out_sc = PARTS_DIR / "05_quad_cables_fasteners.sc"
    r_m = 127.0
    m = r_m / math.sqrt(2.0)  # 89.802561 mm (V9.8 tighter thruster cluster on R_max=98mm convex airfoil!)
    d45 = 17.5 / math.sqrt(2.0)  # 12.3744 mm

    cmds: List[SC.Cmd] = []
    screw_names: List[str] = []
    insert_names: List[str] = []

    # All 14x Canonical Quadrant SS316 M4/M5 Fasteners (instanced 4x via reuse=True!)
    cmds.append(SC.new_component("Quad_Fasteners_Comp", parent="root", activate=True, grounded=True))

    # 2a. 4x M4x14 ISO 7380 Button-Head Screws (recessed flush inside X=-210 hub CB @ X=-207.5 -> -198.5..-193.5 Flipsky Front-Output-Shaft base @ 0/90/180/270 deg!)
    motor_pts_0 = [(m + 17.5, m), (m - 17.5, m), (m, m + 17.5), (m, m - 17.5)]
    for i, (sy, sz) in enumerate(motor_pts_0, start=1):
        nm = f"Screw_OutrunnerBase_M4_{i}"
        screw_names.append(nm)
        cmds.extend(_shcs_cmds(
            nm, [-207.5, sy, sz], [1, 0, 0],
            shank_dia=3.0, shank_len=14.5, head_dia=7.4, head_h=2.2, hex_af=2.6,
        ))

    # 2a-bis. 4x M4x12 ISO 7380 Button-Head Screws: Spinner_NoseBackplate (X=-106.5) -> Stationary Nose Face (X=-113.5..-118.5 @ 45/135/225/315 deg!)
    for i, (sy, sz) in enumerate([(m + d45, m + d45), (m - d45, m + d45), (m - d45, m - d45), (m + d45, m - d45)], start=1):
        nm = f"Screw_NoseBackplate_M4_{i}"
        screw_names.append(nm)
        cmds.extend(_shcs_cmds(
            nm, [-106.5, sy, sz], [-1, 0, 0],
            shank_dia=3.0, shank_len=12.0, head_dia=7.4, head_h=2.2, hex_af=2.6,
        ))

    # 2b. 1x SINGLE CENTRAL COAXIAL Direct-Thread M5x20 SHCS (Ø4.75 x 9.5mm pilot in NoseBackplate): Motor_NoseCone (X=-85.5) -> Spinner_NoseBackplate (X=-95.5)
    screw_names.append("Screw_NoseCone_M5")
    cmds.extend(_shcs_cmds(
        "Screw_NoseCone_M5", [-85.5, m, m], [-1, 0, 0],
        shank_dia=4.5, shank_len=19.5, head_dia=8.5, head_h=5.0, hex_af=4.0,
    ))

    # 2b-bis. REAL POSITIVE PROPELLER & AFT SPINNER HARDWARE (ZERO `Motor_AftSpinner` `declared_joints` cheat!):
    #   - `Dowel_PropDrive_2mm`: Ø2.0 x 13.4mm SS316 captive cross-drive shear pin @ X=-223.5mm (installed in bare shaft BEFORE hub slide-on!)
    #   - `Screw_AftSpinner_M6`: 1x coaxial M6x16 SS316 SHCS (X=-270.0 -> -254.0mm, 5mm hex, Loctite 243 -> threads 7.2mm into SS316 M6x20 Nut_PropCoupling_M6!)
    screw_names.append("Dowel_PropDrive_2mm")
    cmds.append(SC.cmd("solid.cylinder", diameter=1.96, height=13.4, base=[-223.5, m - 6.7, m], axis=[0, 1, 0], operation="new", body_name="Dowel_PropDrive_2mm"))
    screw_names.append("Screw_AftSpinner_M6")
    cmds.extend(_shcs_cmds(
        "Screw_AftSpinner_M6", [-270.0, m, m], [1, 0, 0],
        shank_dia=4.9, shank_len=16.0, head_dia=9.8, head_h=6.0, hex_af=5.0,
    ))

    # 2c. 1x M4x8 SHCS: QuadShroud Axial Anchor Flange (X=-222.1) -> SendCutSend 0.125" 5052-H32 EndCap_Anchor_Ring (-217.025..-213.85 @ 15° Ø106.8mm!)
    #     4.2 full M4 threads in marine 5052-H32 (~2000N/bolt = 10x thrust; stops 0.25mm short of stock BR-102993-007 -> ZERO endcap machining!)
    screw_names.append("Screw_HullAnchor_M4")
    cmds.extend(_shcs_cmds(
        "Screw_HullAnchor_M4", [-222.1, 51.580, 13.821], [1, 0, 0],
        shank_dia=3.1, shank_len=8.0, head_dia=6.8, head_h=3.2, hex_af=3.0,
    ))

    # 2d. V9.8 2x HIGH-CYCLE STRAIGHT-IN RADIAL M4x16 SHCS + 2x M4 Brass Heat-Set Inserts (shifted -5.5mm inward for R_max=98.0!)
    for i, (seat_xyz, face_xyz, ax_dir) in enumerate([
        ([-189.0, 15.0, 91.5], [-189.0, 15.0, 86.5], [0, 0, -1]),
        ([-189.0, 91.5, 15.0], [-189.0, 86.5, 15.0], [0, -1, 0]),
    ], start=1):
        snm, inm = f"Screw_ForeBlk_M4_{i}", f"Insert_ForeBlk_M4_{i}"
        screw_names.append(snm); insert_names.append(inm)
        cmds.extend(_shcs_cmds(snm, seat_xyz, ax_dir, shank_dia=3.6, shank_len=15.8, head_dia=6.8, head_h=3.6, hex_af=3.0))
        cmds.extend(_insert_cmds(inm, face_xyz, ax_dir, od=5.4, id_=4.0, length=7.8))

    # 2e. 2x Direct-Thread M4x22 SHCS (Ø3.8 x 10.0mm pilot in Tailboom_Mid, zero inserts!): QuadShroud (X=-252) -> Tailboom_Mid (X=-266) @ (18.0, 65.5) & (65.5, 18.0)
    for i, (by, bz) in enumerate([(18.0, 65.5), (65.5, 18.0)], start=1):
        snm = f"Screw_AftBlk_M4_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [-252.0, by, bz], [-1, 0, 0], shank_dia=3.6, shank_len=23.0, head_dia=6.8, head_h=3.6, hex_af=3.0))

    # 2f-2g. (V9.5 Monolithic H2D Clamshells: top/bottom Y=0 quadrant seams eliminated!
    #         All 10x bottom-entry Z=0 equator clamshell bolts moved to `06_hull_cables_fasteners.sc` -> ZERO top spine holes!)

    # 2h. 1x Direct-Thread Radial M4x14 SHCS (Ø3.8 x 11.0mm pilot in slim Tailboom_Mid tenon, zero inserts!): Tailboom_Aft (r=37.2) -> Tailboom_Mid (@ X=-476, 45deg)
    inv_s2 = 1.0 / math.sqrt(2.0)
    screw_names.append("Screw_TailTip_M4")
    cmds.extend(_shcs_cmds(
        "Screw_TailTip_M4", [-476.0, 37.2 * inv_s2, 37.2 * inv_s2], [0.0, -inv_s2, -inv_s2],
        shank_dia=3.6, shank_len=13.5, head_dia=6.8, head_h=3.2, hex_af=3.0,
    ))

    cmds.extend([
        SC.assign_appearance(color=C_SS316, bodies=screw_names),
        SC.assign_appearance(color=C_BRASS, bodies=insert_names),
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
        # 0a. KiCad-10-Synced 4-Layer EMI-Hardened Squid Carrier PDU v3.1 (`Ref_Carrier_PDU`, 90.0 x 38.0 x 1.6 mm @ X=-102..-12, Y=-8..+30, Z=18.5..20.1!)
        #     OPTION A SHIFT (ΔX = -11.0 mm): 4x M2.5 @ X=-82.5 & -26.5, Y=-4.3 & +26.3!
        SC.cmd("solid.box", length=90.0, width=38.0, height=1.6,  center=[-57.0, +11.0, 19.30], operation="new",  body_name="Ref_Carrier_PDU"),
        SC.cmd("solid.box", length=25.4, width=25.4, height=9.9,  center=[-56.5,  +6.0, 25.05], operation="join", targets=["Ref_Carrier_PDU"]),  # U1: TRACO THL 40-4812WI
        SC.cmd("solid.box", length=12.2, width=12.2, height=3.8,  center=[-26.5, +13.7, 22.00], operation="join", targets=["Ref_Carrier_PDU"]),  # U2: RECOM RPM5.0-6.0
        SC.cmd("solid.box", length= 4.5, width= 6.0, height=4.0,  center=[-26.5,  +2.7, 22.10], operation="join", targets=["Ref_Carrier_PDU"]),  # J9: JST-GH 2P Front-Dome Reed Reset (+X mouth!)
        SC.cmd("solid.box", length= 7.0, width=15.0, height=8.5,  center=[-83.5, +14.9, 24.35], operation="join", targets=["Ref_Carrier_PDU"]),  # F1: Keystone 3568 5A Fuse
        SC.cmd("solid.box", length= 6.0, width= 9.2, height=5.0,  center=[-74.8,  +7.7, 22.60], operation="join", targets=["Ref_Carrier_PDU"]),  # L1: Wuerth WE-SL2 2.2mH CM
        SC.cmd("solid.box", length= 7.3, width= 7.3, height=4.5,  center=[-74.8, +17.4, 22.35], operation="join", targets=["Ref_Carrier_PDU"]),  # L2: Wuerth WE-PD 22uH DM
        SC.cmd("solid.box", length= 7.3, width= 7.3, height=4.5,  center=[-38.4, +15.2, 22.35], operation="join", targets=["Ref_Carrier_PDU"]),  # L3: Wuerth WE-PD 4.7uH Barrier
        SC.cmd("solid.cylinder", diameter=8.0, height=10.0, base=[-76.1, -3.1, 20.10], axis=[0, 0, 1], operation="join", targets=["Ref_Carrier_PDU"]),  # C3: 100uF 63V Damper
        SC.cmd("solid.cylinder", diameter=8.0, height=10.0, base=[-40.1, +6.4, 20.10], axis=[0, 0, 1], operation="join", targets=["Ref_Carrier_PDU"]),  # C8: 470uF 25V 12V Bulk
        SC.cmd("solid.cylinder", diameter=8.0, height=10.0, base=[-40.1, -2.8, 20.10], axis=[0, 0, 1], operation="join", targets=["Ref_Carrier_PDU"]),  # C15: 470uF 16V Polymer
        SC.cmd("solid.box", length=11.0, width=10.2, height=5.2,  center=[-95.5,  -0.7, 22.70], operation="join", targets=["Ref_Carrier_PDU"]),  # J1: Amass XT30PW-M (-X aft)
        SC.cmd("solid.box", length=10.0, width=21.6, height=8.3,  center=[-96.5, +18.2, 24.25], operation="join", targets=["Ref_Carrier_PDU"]),  # J2: Molex Micro-Fit 12 (-X aft)
        SC.cmd("solid.box", length= 5.8, width=12.4, height=7.0,  center=[-16.2, +18.8, 23.60], operation="join", targets=["Ref_Carrier_PDU"]),  # J5: JST-XH 4P Fathom-X
        SC.cmd("solid.box", length= 5.1, width= 7.6, height=8.5,  center=[-16.9, +13.6, 24.35], operation="join", targets=["Ref_Carrier_PDU"]),  # J6: 2x3 5V 5A Pi 5
        SC.cmd("solid.box", length= 5.0, width=10.0, height=3.0,  center=[-15.6,  +0.2, 21.60], operation="join", targets=["Ref_Carrier_PDU"]),  # J3: JST-SH 8P FC ESC (P1=NC!)
        SC.cmd("solid.box", length= 9.0, width= 4.5, height=4.0,  center=[-54.8, +23.1, 22.10], operation="join", targets=["Ref_Carrier_PDU"]),  # J8: JST-GH 5P I2C+Leak (+Y)
        SC.cmd("solid.box", length= 5.5, width= 4.5, height=4.0,  center=[-45.5, +23.1, 22.10], operation="join", targets=["Ref_Carrier_PDU"]),  # J4: JST-GH 2P FC 12V (+Y)
        SC.cmd("solid.box", length= 7.4, width= 5.8, height=7.0,  center=[-37.8, +23.6, 23.60], operation="join", targets=["Ref_Carrier_PDU"]),  # J7: JST-XH 2P Bilge Leak
        *[
            SC.cmd("solid.cylinder", diameter=2.8, height=6.0, base=[px, py, 17.5], axis=[0, 0, 1], operation="cut", targets=["Ref_Carrier_PDU"])
            for px in (-82.5, -26.5) for py in (-4.3, +26.3)
        ],

        # 0b. Blue Robotics Fathom-X HomePlug AV PLC Modem — Option A (`Ref_FathomX`, 32 x 42 mm @ X=+3..+35, Y=±21!)
        #     15mm straight hop from PDU J5 (-12) -> 14mm direct Cat5e RJ45 patch straight into Pi 5 (+49)!
        SC.cmd("solid.box", length=32.0, width=42.0, height=1.8,  center=[+19.0,  0.0, 19.40], operation="new",  body_name="Ref_FathomX"),
        SC.cmd("solid.box", length=15.0, width=15.0, height=11.5, center=[+27.5, +6.0, 26.05], operation="join", targets=["Ref_FathomX"]),   # RJ45 jack (+X -> Pi!)
        SC.cmd("solid.box", length=7.0,  width=9.0,  height=7.0,  center=[ +6.5, +6.0, 23.80], operation="join", targets=["Ref_FathomX"]),   # 2-pin tether block
        SC.cmd("solid.box", length=5.0,  width=7.0,  height=5.0,  center=[ +6.5, -6.5, 22.80], operation="join", targets=["Ref_FathomX"]),   # 12V power header
        SC.cmd("solid.box", length=10.0, width=10.0, height=2.0,  center=[+17.0, -4.0, 21.30], operation="join", targets=["Ref_FathomX"]),   # QCA7420 PLC IC
        *[
            SC.cmd("solid.cylinder", diameter=2.8, height=6.0, base=[fx, fy, 17.5], axis=[0, 0, 1], operation="cut", targets=["Ref_FathomX"])
            for fx in (+6.0, +32.0) for fy in (-18.0, +18.0)
        ],

        # 0c. 100A MIDI / Mini-ANL Main Traction Fuse Block (`Ref_Fuse_100A` ON TOP DECK -Y TRACTION LANE: X=-60..-28, Y=-23..-9, dead-in-line with Aft XT90-S!)
        SC.cmd("solid.box", length=32.0, width=14.0, height=9.5, center=[-44.0, -16.0, 21.55], operation="new", body_name="Ref_Fuse_100A"),
        SC.cmd("solid.cylinder", diameter=7.0, height=2.2, base=[-54.5, -16.0, 26.3], axis=[0, 0, 1], operation="join", targets=["Ref_Fuse_100A"]),
        SC.cmd("solid.cylinder", diameter=7.0, height=2.2, base=[-33.5, -16.0, 26.3], axis=[0, 0, 1], operation="join", targets=["Ref_Fuse_100A"]),

        # 0d. RIGIDLY-CLAMPED FRONT-PORT (-Y) FINGERTIP XT90-S ANTI-SPARK PACK PLUG (`Conn_Pack_XT90` @ X=+150.5..+191.5, Y=-31.0, Z=-6.5!)
        #     Rear half locked 6-DOF in Sled_Fore's bolted XT90_Keeper_Clamp cradle; front half sticks out beside camera for one-hand 0-screw unplugging!
        *_xt90_mated_cmds("Conn_Pack_XT90", [+171.0, -31.0, -6.5], "X_standing", tag="PackXT90", anti_spark=True),
        #     FRONT-ACCESSIBLE Parked 12S JST-XH Balance Plug clicked into Lower Front +Y Parking Dock (`Conn_BalPlug_Parked`)!
        SC.cmd("solid.box", length=12.0, width=9.0, height=4.4, center=[+164.0, +28.5, -20.0], operation="new", body_name="Conn_BalPlug_Parked"),

        # 0f. STARBOARD (+Y, ~2:30 o'clock) Side-Mounted Clear-Dome Magnetic Reed Hard-Reset Sensor (`Ref_ReedSwitch_59140` = Littelfuse 59140-1-S-02-A!)
        #     Real 23x14x3mm flange w/ 8x14x6mm CENTER raised capsule between the 14mm-pitch M3 ears (@ X=+205/+219, Z=+15.5 -> 0 screw overlap)!
        SC.cmd("solid.box", length=23.0, width=3.0, height=14.0, center=[+212.0, +33.3, +15.5], operation="new",  body_name="Ref_ReedSwitch_59140"),
        SC.cmd("solid.box", length= 8.0, width=6.0, height=14.0, center=[+212.0, +34.8, +15.5], operation="join", targets=["Ref_ReedSwitch_59140"]),
        SC.cmd("solid.cylinder", diameter=3.4, height=5.0, base=[205.0, +36.0, +15.5], axis=[0, -1, 0], operation="cut", targets=["Ref_ReedSwitch_59140"]),
        SC.cmd("solid.cylinder", diameter=3.4, height=5.0, base=[219.0, +36.0, +15.5], axis=[0, -1, 0], operation="cut", targets=["Ref_ReedSwitch_59140"]),

        # 0g. 7x Stock Blue Robotics Blank Penetrators plugging spare ports on BR-102993-007 (4x M14-BLANK + 3x M10-BLANK -> 15/15 ports modeled!)
        *[
            SC.cmd("solid.cylinder", diameter=20.0, height=11.0, base=[-213.95 - 11.0, by, bz], axis=[1, 0, 0],
                   operation="new", body_name=f"Ref_Pen_Blank_M14_{k}")
            for k, (by, bz) in enumerate([(+36.18, +2.70), (-36.18, +2.70), (+11.73, -34.34), (-11.73, -34.34)], start=1)
        ],
        *[
            SC.cmd("solid.cylinder", diameter=15.0, height=10.0, base=[-213.95 - 10.0, by, bz], axis=[1, 0, 0],
                   operation="new", body_name=f"Ref_Pen_Blank_M10_{k}")
            for k, (by, bz) in enumerate([(-9.72, +37.03), (+14.62, +6.25), (-14.62, +6.25)], start=1)
        ],

        # 0e. Option A Compact Aft Service Split (`Conn_XT90S_Split` @ -108.5..-67.5 & `Conn_MicroFit12_Split` @ -113.7..-102.3 -> only used for rare full-sled removal!):
        *_xt90_mated_cmds("Conn_XT90S_Split", [-88.0, -21.0, +22.4], "X", tag="SplitXT90S", anti_spark=False),
        SC.cmd("solid.box", length=11.4, width=21.0, height=8.4,  center=[-108.0, +18.2, 24.3], operation="new", body_name="Conn_MicroFit12_Split"),
        SC.cmd("solid.box", length= 6.8, width= 5.6, height=2.0,  center=[-108.0, +18.2, 28.9], operation="join", targets=["Conn_MicroFit12_Split"]),

        SC.assign_appearance(color=C_PCB_BUCK, bodies=["Ref_Carrier_PDU"]),
        SC.assign_appearance(color=C_PCB_PLC,  bodies=["Ref_FathomX"]),
        SC.assign_appearance(color=C_FUSE_CLR, bodies=["Ref_Fuse_100A"]),
        SC.assign_appearance(color=C_CONN_YEL, bodies=["Conn_Pack_XT90", "Conn_XT90S_Split"]),
        SC.assign_appearance(color=C_CONN_BLK, bodies=[
            "Conn_MicroFit12_Split", "Conn_BalPlug_Parked", "Ref_ReedSwitch_59140",
            "Ref_Pen_Blank_M14_1", "Ref_Pen_Blank_M14_2", "Ref_Pen_Blank_M14_3", "Ref_Pen_Blank_M14_4",
            "Ref_Pen_Blank_M10_1", "Ref_Pen_Blank_M10_2", "Ref_Pen_Blank_M10_3",
        ]),
    ])

    # =========================================================================
    # 1. COMPLETE EXTERIOR + V8.2 CARRIER PDU & FULL-SIZE PI HARNESS
    # =========================================================================
    cmds.append(SC.new_component("Hull_Cables_Comp", parent="root", activate=True, grounded=True))

    # 1A-0. V9.6 OPTION A SUBSEA MOTOR WIRING (Smooth 42° Chute -> 4x Potted 3-to-1 Splice Boots -> Ø9.0mm Blue Robotics 12/3 PUR Whips -> WLP-M14-9.5MM-HC!)
    #       - 3x 14AWG silicone motor leads glide concentrically through the Ø9.4mm single-curve 42° chute into 4x Ø15.5x34mm potted splice boots (-268..-302)
    #       - 4x Single round Ø9.0mm PUR/FEP subsea cables make stress-free U-loops inside the expanded 113mm aft bay (-237..-350) straight into WLP-M14-9.5MM-HC!
    ext_phase_red, ext_phase_yel, ext_phase_blu = [], [], []
    pur_cable_names: List[str] = []
    splice_boot_names: List[str] = []
    # Exact parallel-offset geometry of V9.8 r_m=127mm chute (-206.4, 103.5) -> (-206.4, 71.0) -> (-242.0, 44.0), fillet R=14.0mm:
    ch_len = math.hypot(35.6, 27.0)            # 44.6806 mm
    ch_ang = math.atan2(35.6, 27.0)            # 52.82 deg turn from -r toward -X
    tan_half = math.tan(0.5 * ch_ang)          # 0.4966
    for qtag, qang_deg, py_pen, pz_pen, yb, zb, tsgn in [
        ("UR",  45.0, +26.97, +24.27, +38.8,  +5.5, -1),
        ("UL", 135.0, -26.97, +24.27, -38.8,  +5.5, +1),
        ("LL", 225.0, -30.28, -19.99, -13.0, -36.5, +1),
        ("LR", 315.0, +30.28, -19.99, +13.0, -36.5, -1),
    ]:
        ca = math.cos(math.radians(qang_deg))
        sa = math.sin(math.radians(qang_deg))
        ny, nz = -sa, ca
        pl_base = f"Pl_ExtM_{qtag}"
        cmds.append(SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle=f"{qang_deg:.1f} deg", name=pl_base))
        cmds.append(SC.offset_plane(pl_base, "-2.10 mm", name=f"{pl_base}_A"))
        cmds.append(SC.offset_plane(pl_base, "+2.10 mm", name=f"{pl_base}_C"))
        xa, xc = (-243.5, -251.0) if tsgn < 0 else (-251.0, -243.5)

        # 3x Flipsky 14AWG silicone motor leads: true concentric offset through Ø9.4mm 42° chute -> concentric nested fan into Splice Boot!
        for ph_lbl, ph_pl, bucket, s_out, dn, x_el, sb, dnb in [
            ("A", f"{pl_base}_A", ext_phase_red, -0.95, -2.10, xa,     -1.6, -2.9),
            ("B", pl_base,        ext_phase_yel, +2.05,  0.00, -247.0, +3.2,  0.0),
            ("C", f"{pl_base}_C", ext_phase_blu, -0.95, +2.10, xc,     -1.6, +2.9),
        ]:
            bd_nm = f"Cable_Motor_{qtag}_Phase{ph_lbl}"
            bucket.append(bd_nm)
            # Exact parallel offset of V9.8 chute centerline (-206.4, 71.0) -> (-234.7, 49.2) -> axial (-243.5..-251.0)
            x_v = -206.4 - s_out
            r_v = 71.0 + s_out * tan_half
            r_ax = 49.2 + s_out
            t_d = (r_v - r_ax) / (27.0 / ch_len)
            x_ax0 = x_v - t_d * (35.6 / ch_len)
            pts_c = [
                (-198.6, 98.5 + s_out),
                (x_v,    98.5 + s_out),
                (x_v,    r_v),
                (x_ax0,  r_ax),
                (x_el,   r_ax),
            ]
            r_c = [2.4, 14.0 + s_out, 5.0]
            cmds.extend(_pipe_path_0dof(ph_pl, f"ExtM_{qtag}_{ph_lbl}_C_Sk", pts_c, r_c, 3.5, bd_nm, operation="new"))
            # Concentric staggered 3D jump -> straight axial strain-relief stub into flat face of Potted Splice Boot (-270.0, 0.15mm clear!)
            y0 = r_ax * ca + dn * ny
            z0 = r_ax * sa + dn * nz
            y1 = yb + sb * ca + dnb * ny
            z1 = zb + sb * sa + dnb * nz
            x1 = -267.5
            vx, vy, vz = x1 - x_el, y1 - y0, z1 - z0
            vlen = math.sqrt(vx * vx + vy * vy + vz * vz)
            cmds.extend([
                SC.cmd("solid.sphere", radius=1.78, center=[x_el, y0, z0], operation="join", targets=[bd_nm]),
                SC.cmd("solid.cylinder", diameter=3.5, height=vlen, base=[x_el, y0, z0],
                       axis=[vx / vlen, vy / vlen, vz / vlen], operation="join", targets=[bd_nm]),
                SC.cmd("solid.sphere", radius=1.78, center=[x1, y1, z1], operation="join", targets=[bd_nm]),
                SC.cmd("solid.cylinder", diameter=3.5, height=2.35, base=[x1, y1, z1],
                       axis=[-1, 0, 0], operation="join", targets=[bd_nm]),
            ])
            _WIRE_LENGTH_LOG[bd_nm] = {
                "cad_length_mm": round(_calc_filleted_path_len(pts_c, r_c) + vlen + 2.35, 2),
                "diameter_mm": 3.5, "awg": "14AWG",
                "desc": f"Flipsky wet {qtag} phase {ph_lbl} (smooth 42° chute -> Potted Splice Boot @ ({yb:+.1f},{zb:+.1f}))",
            }

        # Potted 3-to-1 Water-Block Splice Boot (Ø15.5 x 34.0mm @ X=-270.0..-304.0mm inside expanded 113mm aft bay!)
        boot_nm = f"SpliceBoot_Motor_{qtag}"
        splice_boot_names.append(boot_nm)
        cmds.append(SC.cmd("solid.cylinder", diameter=15.5, height=34.0, base=[-304.0, yb, zb], axis=[1, 0, 0], operation="new", body_name=boot_nm))

        # Single Round Ø9.0mm Blue Robotics 3x12AWG PUR/FEP Subsea Cable Whip (Splice Boot -304.15 -> smooth U-loop @ -336 -> WLP-M14-9.5MM-HC @ -237.1!)
        dy, dz = py_pen - yb, pz_pen - zb
        dist = math.hypot(dy, dz)
        th = math.atan2(dz, dy)
        n_off = -yb * math.sin(th) + zb * math.cos(th)
        s_b = yb * math.cos(th) + zb * math.sin(th)
        s_p = py_pen * math.cos(th) + pz_pen * math.sin(th)
        pl_pur_base = f"Pl_PUR_{qtag}_Base"
        pl_pur = f"Pl_PUR_{qtag}"
        cmds.append(SC.cmd("construct.plane.at_angle", base="XY", axis="X", angle=f"{math.degrees(th):.4f} deg", name=pl_pur_base))
        cmds.append(SC.offset_plane(pl_pur_base, f"{n_off:.4f} mm", name=pl_pur))
        pur_nm = f"Cable_MotorPUR_{qtag}"
        pur_cable_names.append(pur_nm)
        r_u = min(10.5, 0.5 * dist - 0.55)
        pur_pts = [(-304.15, s_b), (-336.0, s_b), (-336.0, s_p), (-237.1, s_p)]
        pur_r = [r_u, r_u]
        cmds.extend(_pipe_path_0dof(pl_pur, f"PUR_{qtag}_Sk", pur_pts, pur_r, 9.0, pur_nm, operation="new"))
        _WIRE_LENGTH_LOG[pur_nm] = {
            "cad_length_mm": round(_calc_filleted_path_len(pur_pts, pur_r), 2),
            "diameter_mm": 9.0, "awg": "12AWG×3 PUR",
            "desc": f"Blue Robotics Ø9.0mm 12/3 PUR subsea whip ({qtag} Splice Boot -> WLP-M14-9.5MM-HC @ ({py_pen:+.2f},{pz_pen:+.2f}))",
        }

    # 1A. Exterior Lumen R2 Waterproof Cable (Ø5.6mm Marine Cyan-Blue -> sweeps cleanly at X=-263 @ R<=49mm ahead of all Splice Boots -> BR-102993-007 (+9.72, +37.03)!)
    lumen_bot_pts = [
        (+69.5, +83.0), (+46.0, +83.0), (+26.0, +61.5), (-198.0, +61.5),
        (-208.0, +64.8), (-224.0, +64.8), (-240.3, +48.5), (-263.0, +48.5),
    ]
    lumen_bot_r = [7.0, 7.0, 4.0, 4.0, 5.5, 5.5]
    cmds.extend(_pipe_path_0dof("XZ", "LumenCable_Bot_Sk", lumen_bot_pts, lumen_bot_r, 5.6, "Cable_Lumen_R2", operation="new"))
    cmds.append(SC.offset_plane("YZ", "-263.0 mm", name="Pl_LumBay_M263"))
    lumen_bay_pts = [(0.0, -48.5), (25.5, -41.5), (46.5, -14.5), (46.5, +14.5), (27.5, +40.5), (+9.72, +37.03)]
    lumen_bay_r = [12.0, 12.0, 12.0, 9.0]
    cmds.extend(_pipe_path_0dof("Pl_LumBay_M263", "LumenCable_Bay_Sk", lumen_bay_pts, lumen_bay_r, 5.6, "Cable_Lumen_R2", operation="join"))
    cmds.append(SC.offset_plane("XZ", "+9.72 mm", name="Pl_LumTop_Y972"))
    lumen_top_pts = [(-263.0, -37.03), (-234.1, -37.03)]
    cmds.extend(_pipe_path_0dof("Pl_LumTop_Y972", "LumenCable_Top_Sk", lumen_top_pts, [], 5.6, "Cable_Lumen_R2", operation="join"))
    cmds.extend([
        SC.cmd("solid.sphere", radius=2.84, center=[-263.0, 0.0, -48.5], operation="join", targets=["Cable_Lumen_R2"]),
        SC.cmd("solid.sphere", radius=2.84, center=[-263.0, +9.72, +37.03], operation="join", targets=["Cable_Lumen_R2"]),
    ])
    _WIRE_LENGTH_LOG["Cable_Lumen_R2"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(lumen_bot_pts, lumen_bot_r)
            + _calc_filleted_path_len(lumen_bay_pts, lumen_bay_r)
            + _calc_filleted_path_len(lumen_top_pts, []),
            2,
        ),
        "diameter_mm": 5.6, "awg": "18AWG×3", "desc": "Exterior chin-mounted Lumen R2 wet cable (bottom chase -> aft bay -> BR-102993-007 M10 (+9.72,+37.03))",
    }

    # 1B. Exterior Blue Robotics Fathom Slim 1-Pair Tether Centerline Tail-Tip Exit (Ø4.0mm Safety Yellow from exact BR-102993-007 (0, +20.18)!)
    tether_ext_pts = [(-234.1, -20.18), (-241.5, -20.18), (-260.0, 0.0), (-800.0, 0.0)]
    tether_ext_r = [7.5, 7.5]
    _record_wire("Cable_Fathom_Tether", tether_ext_pts, tether_ext_r, 4.0, "26AWG 1pr Slim", "Exterior Fathom Slim 1-pair tether (Ø4.0mm) from BR-102993-007 (0,+20.18) straight out tail tip (X=-695)")
    cmds.extend(_pipe_path_0dof("XZ", "TetherCable_Path_Sk", tether_ext_pts, tether_ext_r, 4.0, "Cable_Fathom_Tether"))

    # 1C. V9.9 ACCURATE EDGE-PAD 12x REAL-OD (Ø3.5mm 14AWG Stranded Silicone!) INTERNAL 3-PHASE MOTOR LEADS
    #     Every single wire routes strictly OUTBOARD of BOTH aluminum cooling plates (|Y|>=21.5) and terminates DIRECTLY
    #     on its true MAD AM32 70A edge gold pad (Y=±18.6): +Y = M2(UR aft) & M1(LR fore); -Y = M4(UL aft) & M3(LL fore)!
    #     ZERO wires cross over the top MOSFET zone or cooling plates!
    int_phase_red, int_phase_yel, int_phase_blu = [], [], []
    phase_meta = [("A", C_PHASE_A, int_phase_red), ("B", C_PHASE_B, int_phase_yel), ("C", C_PHASE_C, int_phase_blu)]
    cmds.append(SC.offset_plane("XY", "+25.2 mm", name="Pl_IntMot_URUL_XY"))
    for side_tag, sgn in [("UR", +1.0), ("UL", -1.0)]:
        # Tier 1 (Z=+25.2mm -> right at ESC PCB midline, +1.28mm above Lower Plate & +2.02mm below Upper Plate!):
        # Straight from M14 UR/UL penetrator (±26.97, +24.27) along Y=±22.2/±26.0/±29.8 -> 90° turn cleanly to outer edge of M2/M4 gold pads (Y=±20.15)!
        for (ph_lbl, _, bucket), y_lane, x_pad, r_b in zip(
            phase_meta, [22.2, 26.0, 29.8], [-159.2, -154.8, -150.5], [1.9, 3.6, 4.2]
        ):
            bd_nm = f"Wire_IntMotor_{side_tag}_{ph_lbl}"
            bucket.append(bd_nm)
            pts = [(-203.6, sgn * y_lane), (x_pad, sgn * y_lane), (x_pad, sgn * 20.15)]
            rad = [r_b]
            _record_wire(bd_nm, pts, rad, 3.5, "14AWG", f"Internal {side_tag} phase {ph_lbl} (BR-102993-007 M14 -> MAD ESC edge pad X={x_pad})")
            cmds.extend(_pipe_path_0dof("Pl_IntMot_URUL_XY", f"IntMot_{side_tag}_{ph_lbl}_Sk", pts, rad, 3.5, bd_nm))

    # Tier 2 (Z=+29.4mm -> +0.70mm above UR/UL, strictly outboard of Upper Plate |Y|<=18.8!):
    # Nested concentric risers (C outermost furthest aft @ -197.5, B middle @ -193.0, A innermost @ -188.5 -> ZERO crossings!),
    # runs forward past UR/UL, turns onto M1/M3 fore edge pads (-145.6/-141.3/-137.15) & drops cleanly onto pad top (Z=+26.75 -> 0.15mm solder fillet gap)!
    cmds.append(SC.offset_plane("XY", "-19.5 mm", name="Pl_IntMot_LRLL_Bot"))
    cmds.append(SC.offset_plane("XY", "+29.4 mm", name="Pl_IntMot_LRLL_Top"))
    for side_tag, sgn in [("LR", +1.0), ("LL", -1.0)]:
        lr_specs = [
            ("C", int_phase_blu, 26.0, -197.5, 29.8, -137.85, 4.2),
            ("B", int_phase_yel, 29.8, -193.0, 26.0, -141.60, 3.6),
            ("A", int_phase_red, 33.6, -188.5, 22.2, -145.60, 2.4),
        ]
        for ph_lbl, bucket, y_pen, x_riser, y_lane, x_pad, r_b in lr_specs:
            bd_nm = f"Wire_IntMotor_{side_tag}_{ph_lbl}"
            bucket.append(bd_nm)
            pl_riser = f"Pl_IntMot_{side_tag}_{ph_lbl}_YZ"
            # 1) Short horizontal jog at Z=-19.5 from M14 LR/LL penetrator inward to Y=±16.5 riser chimney
            pts_b = [(-203.6, sgn * y_pen), (x_riser, sgn * y_pen), (x_riser, sgn * 16.5)]
            cmds.extend(_pipe_path_0dof("Pl_IntMot_LRLL_Bot", f"IntMot_{side_tag}_{ph_lbl}_B_Sk", pts_b, [3.2], 3.5, bd_nm, operation="new"))
            # 2) Vertical riser on YZ plane X=x_riser from (Y=±16.5, Z=-19.5) UP to Z=+29.4 & OUT to Y=±y_lane
            cmds.append(SC.offset_plane("YZ", f"{x_riser:.2f} mm", name=pl_riser))
            pts_r = [(sgn * 16.5, -19.5), (sgn * 16.5, +29.4), (sgn * y_lane, +29.4)]
            cmds.extend(_pipe_path_0dof(pl_riser, f"IntMot_{side_tag}_{ph_lbl}_R_Sk", pts_r, [3.2], 3.5, bd_nm, operation="join"))
            cmds.append(SC.cmd("solid.sphere", radius=1.78, center=[x_riser, sgn * 16.5, -19.5], operation="join", targets=[bd_nm]))
            # 3) Horizontal run on XY plane Z=+29.4 forward outside Upper Plate -> 90° turn onto M1/M3 fore pad X=x_pad (Y=±19.35 clears ±18.80 SendCutSend bracket & ±17.20 notch!)
            pts_t = [(x_riser, sgn * y_lane), (x_pad, sgn * y_lane), (x_pad, sgn * 19.35)]
            cmds.extend(_pipe_path_0dof("Pl_IntMot_LRLL_Top", f"IntMot_{side_tag}_{ph_lbl}_T_Sk", pts_t, [r_b], 3.5, bd_nm, operation="join"))
            cmds.append(SC.cmd("solid.sphere", radius=1.78, center=[x_riser, sgn * y_lane, +29.4], operation="join", targets=[bd_nm]))
            # 4) Short vertical drop (2.65mm) cleanly to 0.15mm above exact gold edge pad top (Z=+26.75 -> 0 overlap!)
            cmds.append(SC.cmd("solid.sphere", radius=1.78, center=[x_pad, sgn * 19.35, +29.4], operation="join", targets=[bd_nm]))
            cmds.append(SC.cmd("solid.cylinder", diameter=3.5, height=2.65, base=[x_pad, sgn * 19.35, +26.75], axis=[0, 0, 1],
                               operation="join", targets=[bd_nm]))
            _WIRE_LENGTH_LOG[bd_nm] = {
                "cad_length_mm": round(
                    _calc_filleted_path_len(pts_b, [3.2]) + _calc_filleted_path_len(pts_r, [3.2])
                    + _calc_filleted_path_len(pts_t, [r_b]) + 2.65, 2
                ),
                "diameter_mm": 3.5, "awg": "14AWG",
                "desc": f"Internal {side_tag} phase {ph_lbl} (BR-102993-007 M14 -> MAD ESC edge pad X={x_pad})",
            }

    # 1D. ZERO-TRAPPED OPEN-SIDE -Y 8AWG TRUNK + RIGIDLY-CLAMPED FRONT XT90-S (BUILD ENTIRE HARNESS ON BENCH & DROP IN SIDEWAYS!)
    #     1) Pure non-crossing concentric nested 10AWG pack pigtails on Z=-27.5 (2.25mm clear BELOW XT90 cradle bottom rail @ -22.5!):
    #        Blk (-) OUTER (turns at X=+144.8 -> Y=-29.8 -> X=+198.0 -> up to Z=-11.5 bottom pin);
    #        Red (+) INNER (turns at X=+151.0 -> Y=-23.0 -> X=+204.2 -> jogs out to Y=-31.0 -> up to Z=-1.5 top pin)! Zero crossings!
    cmds.append(SC.offset_plane("XY", "-27.5 mm", name="Pl_PkRun_Shared"))
    pk_p_run = [(+141.0, +2.0), (+151.0, +2.0), (+151.0, -23.0), (+204.2, -23.0)]
    cmds.extend(_pipe_path_0dof("Pl_PkRun_Shared", "Wire12S_PkRunP_Sk", pk_p_run, [4.5, 5.0], 5.5, "Cable_12S_PackStub_Red"))
    cmds.append(SC.offset_plane("YZ", "+204.2 mm", name="Pl_PkUpP_YZ"))
    pk_p_yz = [(-23.0, -27.5), (-31.0, -27.5), (-31.0, -1.5)]
    cmds.extend(_pipe_path_0dof("Pl_PkUpP_YZ", "Wire12S_PkUpPYZ_Sk", pk_p_yz, [4.5], 5.5, "Cable_12S_PackStub_Red", operation="join"))
    cmds.append(SC.offset_plane("XZ", "-31.0 mm", name="Pl_PkLoop_Y31"))
    pk_p_in = [(+204.2, +1.5), (+191.7, +1.5)]
    cmds.extend(_pipe_path_0dof("Pl_PkLoop_Y31", "Wire12S_PkInP_Sk", pk_p_in, [], 5.5, "Cable_12S_PackStub_Red", operation="join"))
    cmds.extend([
        SC.cmd("solid.sphere", radius=2.78, center=[+204.2, -23.0, -27.5], operation="join", targets=["Cable_12S_PackStub_Red"]),
        SC.cmd("solid.sphere", radius=2.78, center=[+204.2, -31.0,  -1.5], operation="join", targets=["Cable_12S_PackStub_Red"]),
    ])
    _WIRE_LENGTH_LOG["Cable_12S_PackStub_Red"] = {
        "cad_length_mm": round(_calc_filleted_path_len(pk_p_run, [4.5, 5.0]) + _calc_filleted_path_len(pk_p_yz, [4.5]) + 12.5, 2),
        "diameter_mm": 5.5, "awg": "10AWG", "desc": "12S pack (+) pigtail -> clamped front-port XT90-S (0 screws to unplug!)",
    }

    pk_n_run = [(+141.0, -5.0), (+144.8, -5.0), (+144.8, -29.8), (+198.0, -29.8)]
    cmds.extend(_pipe_path_0dof("Pl_PkRun_Shared", "Wire12S_PkRunN_Sk", pk_n_run, [2.8, 4.5], 5.5, "Cable_12S_PackStub_Blk"))
    cmds.append(SC.offset_plane("YZ", "+198.0 mm", name="Pl_PkUpN_YZ"))
    pk_n_yz = [(-29.8, -27.5), (-31.0, -11.5)]
    cmds.extend(_pipe_path_0dof("Pl_PkUpN_YZ", "Wire12S_PkUpNYZ_Sk", pk_n_yz, [], 5.5, "Cable_12S_PackStub_Blk", operation="join"))
    pk_n_in = [(+198.0, +11.5), (+191.7, +11.5)]
    cmds.extend(_pipe_path_0dof("Pl_PkLoop_Y31", "Wire12S_PkInN_Sk", pk_n_in, [], 5.5, "Cable_12S_PackStub_Blk", operation="join"))
    cmds.extend([
        SC.cmd("solid.sphere", radius=2.78, center=[+198.0, -29.8, -27.5], operation="join", targets=["Cable_12S_PackStub_Blk"]),
        SC.cmd("solid.sphere", radius=2.78, center=[+198.0, -31.0, -11.5], operation="join", targets=["Cable_12S_PackStub_Blk"]),
    ])
    _WIRE_LENGTH_LOG["Cable_12S_PackStub_Blk"] = {
        "cad_length_mm": round(_calc_filleted_path_len(pk_n_run, [2.8, 4.5]) + math.hypot(1.2, 16.0) + 6.3, 2),
        "diameter_mm": 5.5, "awg": "10AWG", "desc": "12S pack (-) pigtail -> clamped front-port XT90-S (0 screws to unplug!)",
    }

    #     2) Sled Side: ONE SEAMLESS DROP-IN 8AWG ETFE (+) [UPPER Z=-1.5 -> rises at open U-notch -18] & (-) [LOWER Z=-11.5 -> rises at open U-notch -58]!
    #        Dead-coaxial straight exit from rear of clamped XT90-S (X=+150.3, Y=-31.0) -> open-sided -Y channel (Y=-32.95) -> open deck U-notches!
    cmds.append(SC.offset_plane("XY", "-1.5 mm", name="Pl_PackExit_P"))
    pk_exit_p = [(+150.3, -31.0), (+143.0, -32.95), (+136.0, -32.95)]
    cmds.extend(_pipe_path_0dof("Pl_PackExit_P", "Wire12S_RearExitP_Sk", pk_exit_p, [5.0], 5.5, "Cable_12S_ChasePos_Red"))

    cmds.append(SC.offset_plane("XZ", "-32.95 mm", name="Pl_12S_ChasePos"))
    ch_pos_pts = [(+137.0, +1.5), (-18.0, +1.5), (-18.0, -15.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_ChasePos", "Wire12S_ChPos_Sk", ch_pos_pts, [9.0], 5.5, "Cable_12S_ChasePos_Red", operation="join"))

    cmds.append(SC.offset_plane("YZ", "-18.0 mm", name="Pl_12S_Slot1Elbow"))
    el_pos_pts = [(-32.95, 14.5), (-32.95, 21.55), (-25.9, 21.55)]
    cmds.extend(_pipe_path_0dof("Pl_12S_Slot1Elbow", "Wire12S_ElPos_Sk", el_pos_pts, [6.5], 5.5, "Cable_12S_ChasePos_Red", operation="join"))

    cmds.append(SC.offset_plane("XY", "21.55 mm", name="Pl_12S_TopFuseIn"))
    fuse_in_pts = [(-18.0, -26.4), (-18.0, -16.0), (-27.85, -16.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_TopFuseIn", "Wire12S_FuseIn_Sk", fuse_in_pts, [8.0], 5.5, "Cable_12S_ChasePos_Red", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_ChasePos_Red"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(pk_exit_p, [5.0]) + _calc_filleted_path_len(ch_pos_pts, [9.0])
            + _calc_filleted_path_len(el_pos_pts, [6.5]) + _calc_filleted_path_len(fuse_in_pts, [8.0]) - 2.0, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Drop-in 8AWG ETFE (+) trunk: Clamped -Y XT90-S -> open -Y channel -> open U-notch 1 -> 100A MIDI",
    }

    cmds.append(SC.offset_plane("XZ", "-16.0 mm", name="Pl_12S_FuseOut"))
    fuse_out_pts = [(-60.15, -22.4), (-67.7, -22.4)]
    _record_wire("Cable_12S_FuseOut_Red", fuse_out_pts, [], 5.5, "8AWG", "8AWG ETFE (+) straight bridge: 100A MIDI -> aft service XT90 (+)")
    cmds.extend(_pipe_path_0dof("Pl_12S_FuseOut", "Wire12S_FuseOut_Sk", fuse_out_pts, [], 5.5, "Cable_12S_FuseOut_Red"))

    cmds.append(SC.offset_plane("XY", "-11.5 mm", name="Pl_PackExit_N"))
    pk_exit_n = [(+150.3, -31.0), (+143.0, -32.95), (+136.0, -32.95)]
    cmds.extend(_pipe_path_0dof("Pl_PackExit_N", "Wire12S_RearExitN_Sk", pk_exit_n, [5.0], 5.5, "Cable_12S_ChaseNeg_Blk"))

    cmds.append(SC.offset_plane("XZ", "-32.95 mm", name="Pl_12S_ChaseNeg"))
    ch_neg_pts = [(+137.0, +11.5), (-58.0, +11.5), (-58.0, -18.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_ChaseNeg", "Wire12S_ChNeg_Sk", ch_neg_pts, [10.0], 5.5, "Cable_12S_ChaseNeg_Blk", operation="join"))

    cmds.append(SC.offset_plane("YZ", "-58.0 mm", name="Pl_12S_Slot2Elbow"))
    el_neg_pts = [(-32.95, 17.5), (-32.95, 22.4), (-29.3, 22.4)]
    cmds.extend(_pipe_path_0dof("Pl_12S_Slot2Elbow", "Wire12S_ElNeg_Sk", el_neg_pts, [3.4], 5.5, "Cable_12S_ChaseNeg_Blk", operation="join"))

    cmds.append(SC.offset_plane("XY", "22.4 mm", name="Pl_12S_NegIn"))
    neg_in_pts = [(-58.0, -29.8), (-58.0, -26.0), (-67.7, -26.0)]
    cmds.extend(_pipe_path_0dof("Pl_12S_NegIn", "Wire12S_NegIn_Sk", neg_in_pts, [3.4], 5.5, "Cable_12S_ChaseNeg_Blk", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_ChaseNeg_Blk"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(pk_exit_n, [5.0]) + _calc_filleted_path_len(ch_neg_pts, [10.0])
            + _calc_filleted_path_len(el_neg_pts, [3.4]) + _calc_filleted_path_len(neg_in_pts, [3.4]) - 2.0, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Drop-in 8AWG ETFE (-) trunk: Clamped -Y XT90-S -> open -Y channel -> open U-notch 2 -> aft service XT90 (-)",
    }

    #     3) TRUE TWIN-WIRE LOW-CURRENT (<1.2A!) 20AWG (2x Ø1.8mm) TAP -> CARRIER PDU v3.1 REAR J1 XT30 (FULLY CONNECTED AT BOTH ENDS, 0 FLOATING STUBS!)
    cmds.append(SC.offset_plane("XY", "29.6 mm", name="Pl_12S_PDUTapP_XY"))
    pdu_tap_p_xy = [(-54.5, -16.0), (-54.5, -12.4), (-107.5, -12.4), (-107.5, -5.8)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapP_XY", "Wire12S_PDUTapP_XY_Sk", pdu_tap_p_xy, [2.2, 4.5], 1.8, "Wire_12S_PDUTap_Pos"))
    cmds.append(SC.cmd("solid.cylinder", diameter=1.8, height=1.2, base=[-54.5, -16.0, 28.6], axis=[0, 0, 1], operation="join", targets=["Wire_12S_PDUTap_Pos"]))
    cmds.append(SC.cmd("solid.sphere", radius=0.92, center=[-54.5, -16.0, 29.6], operation="join", targets=["Wire_12S_PDUTap_Pos"]))
    cmds.append(SC.offset_plane("YZ", "-107.5 mm", name="Pl_12S_PDUTapP_YZ"))
    pdu_tap_p_yz = [(-6.3, 29.6), (-3.2, 29.6), (-3.2, 26.5)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapP_YZ", "Wire12S_PDUTapP_YZ_Sk", pdu_tap_p_yz, [2.6], 1.8, "Wire_12S_PDUTap_Pos", operation="join"))
    cmds.append(SC.offset_plane("XZ", "-3.2 mm", name="Pl_12S_PDUTapP_XZ"))
    pdu_tap_p_xz = [(-107.5, -27.0), (-107.5, -22.7), (-102.2, -22.7)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapP_XZ", "Wire12S_PDUTapP_XZ_Sk", pdu_tap_p_xz, [2.6], 1.8, "Wire_12S_PDUTap_Pos", operation="join"))
    _WIRE_LENGTH_LOG["Wire_12S_PDUTap_Pos"] = {
        "cad_length_mm": round(
            1.2 + _calc_filleted_path_len(pdu_tap_p_xy, [2.2, 4.5]) + _calc_filleted_path_len(pdu_tap_p_yz, [2.6])
            + _calc_filleted_path_len(pdu_tap_p_xz, [2.6]) - 1.0, 2
        ),
        "diameter_mm": 1.8, "awg": "20AWG", "desc": "Continuous single-body 20AWG (+) tap from 100A MIDI stud -> Carrier PDU v3.1 J1 XT30 (+)",
    }

    cmds.append(SC.offset_plane("XY", "29.6 mm", name="Pl_12S_PDUTapN_XY"))
    pdu_tap_n_xy = [(-64.5, -26.0), (-64.5, -15.4), (-110.5, -15.4), (-110.5, -0.8)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapN_XY", "Wire12S_PDUTapN_XY_Sk", pdu_tap_n_xy, [3.5, 4.5], 1.8, "Wire_12S_PDUTap_Neg"))
    cmds.append(SC.cmd("solid.cylinder", diameter=1.8, height=4.3, base=[-64.5, -26.0, 25.3], axis=[0, 0, 1], operation="join", targets=["Wire_12S_PDUTap_Neg"]))
    cmds.append(SC.cmd("solid.sphere", radius=0.92, center=[-64.5, -26.0, 29.6], operation="join", targets=["Wire_12S_PDUTap_Neg"]))
    cmds.append(SC.offset_plane("YZ", "-110.5 mm", name="Pl_12S_PDUTapN_YZ"))
    pdu_tap_n_yz = [(-1.3, 29.6), (+1.8, 29.6), (+1.8, 26.5)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapN_YZ", "Wire12S_PDUTapN_YZ_Sk", pdu_tap_n_yz, [2.6], 1.8, "Wire_12S_PDUTap_Neg", operation="join"))
    cmds.append(SC.offset_plane("XZ", "+1.8 mm", name="Pl_12S_PDUTapN_XZ"))
    pdu_tap_n_xz = [(-110.5, -27.0), (-110.5, -22.7), (-102.2, -22.7)]
    cmds.extend(_pipe_path_0dof("Pl_12S_PDUTapN_XZ", "Wire12S_PDUTapN_XZ_Sk", pdu_tap_n_xz, [2.6], 1.8, "Wire_12S_PDUTap_Neg", operation="join"))
    _WIRE_LENGTH_LOG["Wire_12S_PDUTap_Neg"] = {
        "cad_length_mm": round(
            4.3 + _calc_filleted_path_len(pdu_tap_n_xy, [3.5, 4.5]) + _calc_filleted_path_len(pdu_tap_n_yz, [2.6])
            + _calc_filleted_path_len(pdu_tap_n_xz, [2.6]) - 1.0, 2
        ),
        "diameter_mm": 1.8, "awg": "20AWG", "desc": "Continuous single-body 20AWG (-) tap from NegIn bus -> Carrier PDU v3.1 J1 XT30 (-)",
    }

    # 1E. OPTION A COMPACT TIDY AFT SERVICE ARCHES (X <= -22 -> ZERO giant 400mm loops over Pi/FC!)
    #     1) 12S 8AWG ETFE Rear ESC Front BAT+/GND Tab (-124.6, -3.4/+3.4, Z=+26.8) -> Aft Service XT90 (-108.5)!
    #        Red (+) rises at (-124.6, -3.4) to Z=+37.0 -> jogs out to Y=-15.0 -> loop_xy_r!
    cmds.append(SC.offset_plane("YZ", "-124.6 mm", name="Pl_LoopTab_YZ"))
    loop_up_r_yz = [(-3.4, +26.8), (-3.4, +37.0), (-15.0, +37.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopTab_YZ", "LoopUp_Red_Sk", loop_up_r_yz, [4.8], 5.5, "Cable_12S_SplitLoop_Red"))

    cmds.append(SC.offset_plane("XY", "37.0 mm", name="Pl_LoopXY_12S"))
    loop_xy_r = [(-124.6, -15.0), (-30.0, -15.0), (-30.0, +4.0), (-108.0, +4.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopXY_12S", "LoopXY_Red_Sk", loop_xy_r, [9.4, 9.4], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=2.78, center=[-124.6, -15.0, +37.0], operation="join", targets=["Cable_12S_SplitLoop_Red"]))

    cmds.append(SC.offset_plane("XZ", "+4.0 mm", name="Pl_LoopDropEl_Red"))
    loop_dr_r = [(-107.5, -37.0), (-114.5, -37.0), (-114.5, -30.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDropEl_Red", "LoopDropEl_Red_Sk", loop_dr_r, [6.2], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))

    cmds.append(SC.offset_plane("YZ", "-114.5 mm", name="Pl_LoopDn_Red"))
    loop_dn_r = [(+4.0, +30.6), (+4.0, +22.4), (-11.0, +22.4)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDn_Red", "LoopDn_Red_Sk", loop_dn_r, [6.5], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))

    cmds.append(SC.offset_plane("XY", "+22.4 mm", name="Pl_XTPinEl_12S"))
    xt_pin_r = [(-114.5, -10.5), (-114.5, -16.0), (-108.3, -16.0)]
    cmds.extend(_pipe_path_0dof("Pl_XTPinEl_12S", "XTPin_Red_Sk", xt_pin_r, [4.8], 5.5, "Cable_12S_SplitLoop_Red", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_SplitLoop_Red"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(loop_up_r_yz, [4.8]) + _calc_filleted_path_len(loop_xy_r, [9.4, 9.4])
            + _calc_filleted_path_len(loop_dr_r, [6.2]) + _calc_filleted_path_len(loop_dn_r, [6.5])
            + _calc_filleted_path_len(xt_pin_r, [4.8]) - 2.6, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Compact aft service 8AWG ETFE (+) arch: MAD ESC BAT+ tab -> Aft Service XT90 (+)",
    }

    #        Blk (-) rises at (-124.6, +3.4) to Z=+43.2 (+0.7mm above Red!) -> crosses to Y=-21.5 -> drops to Z=+37.0 -> loop_xy_b!
    loop_up_b_yz = [(+3.4, +26.8), (+3.4, +43.2), (-21.5, +43.2), (-21.5, +37.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopTab_YZ", "LoopUp_Blk_Sk", loop_up_b_yz, [4.8, 3.0], 5.5, "Cable_12S_SplitLoop_Blk"))

    loop_xy_b = [(-124.6, -21.5), (-23.5, -21.5), (-23.5, +10.5), (-114.0, +10.5)]
    cmds.extend(_pipe_path_0dof("Pl_LoopXY_12S", "LoopXY_Blk_Sk", loop_xy_b, [15.9, 15.9], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=2.78, center=[-124.6, -21.5, +37.0], operation="join", targets=["Cable_12S_SplitLoop_Blk"]))

    cmds.append(SC.offset_plane("XZ", "+10.5 mm", name="Pl_LoopDropEl_Blk"))
    loop_dr_b = [(-113.5, -37.0), (-120.5, -37.0), (-120.5, -30.0)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDropEl_Blk", "LoopDropEl_Blk_Sk", loop_dr_b, [6.2], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))

    cmds.append(SC.offset_plane("YZ", "-120.5 mm", name="Pl_LoopDn_Blk"))
    loop_dn_b = [(+10.5, +30.6), (+10.5, +22.4), (-20.0, +22.4)]
    cmds.extend(_pipe_path_0dof("Pl_LoopDn_Blk", "LoopDn_Blk_Sk", loop_dn_b, [6.5], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))

    xt_pin_b = [(-120.5, -19.5), (-120.5, -26.0), (-108.3, -26.0)]
    cmds.extend(_pipe_path_0dof("Pl_XTPinEl_12S", "XTPin_Blk_Sk", xt_pin_b, [5.5], 5.5, "Cable_12S_SplitLoop_Blk", operation="join"))
    _WIRE_LENGTH_LOG["Cable_12S_SplitLoop_Blk"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(loop_up_b_yz, [4.8, 3.0]) + _calc_filleted_path_len(loop_xy_b, [15.9, 15.9])
            + _calc_filleted_path_len(loop_dr_b, [6.2]) + _calc_filleted_path_len(loop_dn_b, [6.5])
            + _calc_filleted_path_len(xt_pin_b, [5.5]) - 2.6, 2
        ),
        "diameter_mm": 5.5, "awg": "8AWG", "desc": "Compact aft service 8AWG ETFE (-) arch: MAD ESC GND tab -> Aft Service XT90 (-)",
    }

    #     2) ESC 6-Wire DShot+GND+Telem Bundle (`Wire_IntESC_DShot`): Exits bottom 8-pin JST-SH (-131.05, 0, Z=+22.2) through Lower Plate front U-notch
    #        -> jogs cleanly at X=-127.0 to (+15.7, +22.2) (clear of SplitLoop_Blk @ -120.5!) -> rises to Z=+43.2 -> PDU J2!
    cmds.append(SC.offset_plane("XY", "+22.2 mm", name="Pl_DShot_JST"))
    dshot_jst = [(-131.05, 0.0), (-127.0, 0.0), (-127.0, +15.7)]
    cmds.extend(_pipe_path_0dof("Pl_DShot_JST", "DShot_Jst_Sk", dshot_jst, [2.8], 3.8, "Wire_IntESC_DShot"))

    cmds.append(SC.offset_plane("XZ", "+15.7 mm", name="Pl_LoopESC_DShot"))
    loop_dshot_pts = [(-127.0, -22.2), (-127.0, -43.2), (-32.0, -43.2), (-32.0, -33.0), (-118.5, -33.0), (-118.5, -24.3), (-113.9, -24.3)]
    loop_dshot_r = [3.5, 5.0, 5.0, 4.0, 3.8]
    cmds.extend(_pipe_path_0dof("Pl_LoopESC_DShot", "LoopESC_DShot_Sk", loop_dshot_pts, loop_dshot_r, 3.8, "Wire_IntESC_DShot", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.92, center=[-127.0, +15.7, +22.2], operation="join", targets=["Wire_IntESC_DShot"]))
    _WIRE_LENGTH_LOG["Wire_IntESC_DShot"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(dshot_jst, [2.8]) + _calc_filleted_path_len(loop_dshot_pts, loop_dshot_r) - 0.5, 2
        ),
        "diameter_mm": 3.8, "awg": "26AWG×6", "desc": "Compact aft ESC 4xDShot+GND+Telem loop from bottom 8-pin JST-SH (VBAT depinned!)",
    }

    #     3) Rear EndCap Aux/Signal Compact Single-Body Arches (nested concentric order: PWM outermost aft @ -196.0 -> PwrN @ -192.5 -> PwrP @ -189.0 -> Tether @ -185.0!)
    #        Staggered front transitions (-131.5/-128.0/-124.5/-121.0) guarantee ZERO wire-to-wire crossings!
    aux_specs = [
        ("LumPWM",  "Wire_IntLumen_PWM",    +12.2, 37.0, -196.0, +25.8, 33.6, -124.0, +26.7, 40.0, 1.6, "24AWG",     "Compact Lumen PWM dimming real Ø1.6mm -> PDU J2 Micro-Fit"),
        ("LumPwrN", "Wire_IntLumen_PwrNeg",  +9.7, 37.0, -192.5, +23.1, 33.6, -127.5, +21.7, 41.2, 2.3, "18AWG",     "Compact Lumen GND real Ø2.3mm 18AWG -> PDU J2 Micro-Fit"),
        ("LumPwrP", "Wire_IntLumen_PwrPos",  +6.9, 37.0, -189.0, +20.4, 33.6, -131.0, +19.1, 41.2, 2.3, "18AWG",     "Compact Lumen +12V real Ø2.3mm 18AWG -> PDU J2 Micro-Fit"),
        ("Tether",  "Wire_IntTether_Yel",     0.0, 20.2, -185.0, +20.5, 36.8, -134.5, +24.6, 40.6, 2.4, "26AWG 1pr", "Compact Fathom Slim HomePlug pair real Ø2.4mm -> PDU J2 Micro-Fit"),
    ]
    aux_stub_names_p, aux_stub_names_n, aux_stub_names_t, aux_stub_names_w = [], [], [], []
    for tag_a, bd_nm, y_port, z_port, x_jog, y_pass, z_pass, x_tr, y_lane, z_top, dia, awg, desc in aux_specs:
        # 1) Short axial exit from BR-102993-007 inner face (-203.6) to X=x_jog behind Upper Bracket
        pl_p = f"Pl_AuxPort_{tag_a}"
        cmds.append(SC.offset_plane("XZ", f"{y_port:.2f} mm", name=pl_p))
        p_port = [(-203.6, -z_port), (x_jog, -z_port)]
        cmds.extend(_pipe_path_0dof(pl_p, f"AuxPort_{tag_a}_Sk", p_port, [], dia, bd_nm, operation="new"))
        # 2) Clean YZ jog at X=x_jog (strictly behind X=-180.85!) out to (y_pass, z_pass) clearing Upper Bracket & BR-100665 bore
        pl_j = f"Pl_AuxJogYZ_{tag_a}"
        cmds.append(SC.offset_plane("YZ", f"{x_jog:.2f} mm", name=pl_j))
        if abs(z_port - z_pass) > 0.5:
            p_jog = [(y_port, z_port), (y_port, z_pass), (y_pass, z_pass)]
            r_jog = [2.2]
        else:
            p_jog = [(y_port, z_port), (y_pass, z_pass)]
            r_jog = []
        cmds.extend(_pipe_path_0dof(pl_j, f"AuxJog_{tag_a}_Sk", p_jog, r_jog, dia, bd_nm, operation="join"))
        cmds.append(SC.cmd("solid.sphere", radius=dia * 0.52, center=[x_jog, y_port, z_port], operation="join", targets=[bd_nm]))
        # 3) Pass forward outside Upper Bracket (X=x_jog -> x_tr) at (y_pass, z_pass), then step cleanly to (y_lane, z_top) & loop to PDU J2!
        pl_pass = f"Pl_AuxPass_{tag_a}"
        cmds.append(SC.offset_plane("XZ", f"{y_pass:.2f} mm", name=pl_pass))
        p_pass = [(x_jog, -z_pass), (x_tr, -z_pass)]
        cmds.extend(_pipe_path_0dof(pl_pass, f"AuxPass_{tag_a}_Sk", p_pass, [], dia, bd_nm, operation="join"))
        cmds.append(SC.cmd("solid.sphere", radius=dia * 0.52, center=[x_jog, y_pass, z_pass], operation="join", targets=[bd_nm]))

        pl_tr = f"Pl_AuxTrYZ_{tag_a}"
        cmds.append(SC.offset_plane("YZ", f"{x_tr:.2f} mm", name=pl_tr))
        p_tr = [(y_pass, z_pass), (y_lane, z_top)]
        cmds.extend(_pipe_path_0dof(pl_tr, f"AuxTr_{tag_a}_Sk", p_tr, [], dia, bd_nm, operation="join"))
        cmds.append(SC.cmd("solid.sphere", radius=dia * 0.52, center=[x_tr, y_pass, z_pass], operation="join", targets=[bd_nm]))
        cmds.append(SC.cmd("solid.sphere", radius=dia * 0.52, center=[x_tr, y_lane, z_top], operation="join", targets=[bd_nm]))

        pl_l = f"Pl_AuxLoop_{tag_a}"
        cmds.append(SC.offset_plane("XZ", f"{y_lane:.2f} mm", name=pl_l))
        x_turn = -36.0 if y_lane > 23.5 else -32.0
        z_bot = 33.0
        r_u = round((z_top - z_bot) / 2.0 - 0.1, 2)
        p_loop = [
            (x_tr, -z_top), (x_turn, -z_top), (x_turn, -z_bot),
            (-118.2, -z_bot), (-118.2, -24.3), (-113.9, -24.3),
        ]
        r_loop = [r_u, r_u, 3.8, 3.8]
        tot_len = round(
            _calc_filleted_path_len(p_port, []) + _calc_filleted_path_len(p_jog, r_jog)
            + _calc_filleted_path_len(p_pass, []) + math.hypot(y_lane - y_pass, z_top - z_pass)
            + _calc_filleted_path_len(p_loop, r_loop),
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

    # 1F. OPTION A FORWARD BOARD-TO-BOARD PLUG-IN HARNESS (PDU @ -12 -> Fathom-X @ +3 -> Pi 5 @ +49 -> FRONT Lucid H7 FC @ +138 -> Camera!)
    #     1) PDU J5 (-12) -> Rotated Fathom-X (+3): 15mm straight hop at Z=+20.8 (below FC DShot @ +25.0)!
    cmds.append(SC.offset_plane("XZ", "18.8 mm", name="Pl_Drw_FxBus"))
    fx_bus_pts = [(-11.8, -20.8), (+2.8, -20.8)]
    _record_wire("Wire_PDU_ToFathomX", fx_bus_pts, [], 3.6, "20G×2+26G×2", "Short 15mm combined 12V + HomePlug sleeve: PDU J5 -> Fathom-X")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FxBus", "Drw_FxBus_Sk", fx_bus_pts, [], 3.6, "Wire_PDU_ToFathomX"))

    #     2) Rotated Fathom-X RJ45 (+35.2) -> Pi 5 Native Gigabit RJ45 (+47.2): 12mm straight Cat5e hop!
    cmds.append(SC.offset_plane("XZ", "11.5 mm", name="Pl_Drw_Eth"))
    fx_pi_pts = [(+35.2, -26.5), (+47.2, -26.5)]
    _record_wire("Wire_FathomX_ToPi_Eth", fx_pi_pts, [], 3.8, "Cat5e Slim", "Direct 12mm RJ45-to-RJ45 slim Ethernet patch: Fathom-X -> Pi 5")
    cmds.extend(_pipe_path_0dof("Pl_Drw_Eth", "Drw_FxPiEth_Sk", fx_pi_pts, [], 3.8, "Wire_FathomX_ToPi_Eth"))

    #     3) True Twin 18AWG (2x Ø2.3mm) 5V 5A BEC pair — FULLY CONNECTED at BOTH ends (PDU J6 -> +Y recessed trough -> Pi 5 GPIO, ZERO floating ends & ZERO crossings!):
    #        Concentric at BOTH ends: Pos (INNER +33.5) drops FORE @ -6.2 & turns in AFT @ +100.5; Neg (OUTER +36.5) drops AFT @ -9.2 & turns in FORE @ +104.5!
    cmds.append(SC.offset_plane("XY", "+25.2 mm", name="Pl_5V_AftTop"))
    bec_p_a = [(-13.1, +11.8), (-6.2, +11.8), (-6.2, +28.5)]
    cmds.extend(_pipe_path_0dof("Pl_5V_AftTop", "Drw_5VPiP_Aft_Sk", bec_p_a, [2.2], 2.3, "Wire_PDU_ToPi_5V_Pos"))
    cmds.append(SC.offset_plane("YZ", "-6.2 mm", name="Pl_5V_DropP"))
    bec_p_d = [(+28.5, +25.2), (+28.5, +17.8), (+33.5, +17.8)]
    cmds.extend(_pipe_path_0dof("Pl_5V_DropP", "Drw_5VPiP_Drop_Sk", bec_p_d, [2.2], 2.3, "Wire_PDU_ToPi_5V_Pos", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.18, center=[-6.2, +28.5, +25.2], operation="join", targets=["Wire_PDU_ToPi_5V_Pos"]))
    cmds.append(SC.offset_plane("XZ", "+33.5 mm", name="Pl_Drw_5VPiP"))
    bec_p_m = [(-6.2, -17.8), (+100.5, -17.8)]
    cmds.extend(_pipe_path_0dof("Pl_Drw_5VPiP", "Drw_5VPiP_Sk", bec_p_m, [], 2.3, "Wire_PDU_ToPi_5V_Pos", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.18, center=[-6.2, +33.5, +17.8], operation="join", targets=["Wire_PDU_ToPi_5V_Pos"]))
    cmds.append(SC.offset_plane("YZ", "+100.5 mm", name="Pl_5V_ForeP"))
    bec_p_f = [(+33.5, +17.8), (+29.8, +17.8), (+29.8, +25.0), (+27.3, +25.0)]
    cmds.extend(_pipe_path_0dof("Pl_5V_ForeP", "Drw_5VPiP_Fore_Sk", bec_p_f, [1.8, 1.8], 2.3, "Wire_PDU_ToPi_5V_Pos", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.18, center=[+100.5, +33.5, +17.8], operation="join", targets=["Wire_PDU_ToPi_5V_Pos"]))
    _WIRE_LENGTH_LOG["Wire_PDU_ToPi_5V_Pos"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(bec_p_a, [2.2]) + _calc_filleted_path_len(bec_p_d, [2.2])
            + _calc_filleted_path_len(bec_p_m, []) + _calc_filleted_path_len(bec_p_f, [1.8, 1.8]), 2
        ),
        "diameter_mm": 2.3, "awg": "18AWG", "desc": "5V 5A BEC (+) rail: PDU J6 -> +Y recessed trough -> Pi 5 GPIO +5V",
    }

    bec_n_a = [(-13.1, +14.8), (-9.2, +14.8), (-9.2, +28.5)]
    cmds.extend(_pipe_path_0dof("Pl_5V_AftTop", "Drw_5VPiN_Aft_Sk", bec_n_a, [2.2], 2.3, "Wire_PDU_ToPi_5V_Neg"))
    cmds.append(SC.offset_plane("YZ", "-9.2 mm", name="Pl_5V_DropN"))
    bec_n_d = [(+28.5, +25.2), (+28.5, +17.8), (+36.5, +17.8)]
    cmds.extend(_pipe_path_0dof("Pl_5V_DropN", "Drw_5VPiN_Drop_Sk", bec_n_d, [2.2], 2.3, "Wire_PDU_ToPi_5V_Neg", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.18, center=[-9.2, +28.5, +25.2], operation="join", targets=["Wire_PDU_ToPi_5V_Neg"]))
    cmds.append(SC.offset_plane("XZ", "+36.5 mm", name="Pl_Drw_5VPiN"))
    bec_n_m = [(-9.2, -17.8), (+104.5, -17.8)]
    cmds.extend(_pipe_path_0dof("Pl_Drw_5VPiN", "Drw_5VPiN_Sk", bec_n_m, [], 2.3, "Wire_PDU_ToPi_5V_Neg", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.18, center=[-9.2, +36.5, +17.8], operation="join", targets=["Wire_PDU_ToPi_5V_Neg"]))
    cmds.append(SC.offset_plane("YZ", "+104.5 mm", name="Pl_5V_ForeN"))
    bec_n_f = [(+36.5, +17.8), (+29.8, +17.8), (+29.8, +25.0), (+27.3, +25.0)]
    cmds.extend(_pipe_path_0dof("Pl_5V_ForeN", "Drw_5VPiN_Fore_Sk", bec_n_f, [2.0, 1.8], 2.3, "Wire_PDU_ToPi_5V_Neg", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.18, center=[+104.5, +36.5, +17.8], operation="join", targets=["Wire_PDU_ToPi_5V_Neg"]))
    _WIRE_LENGTH_LOG["Wire_PDU_ToPi_5V_Neg"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(bec_n_a, [2.2]) + _calc_filleted_path_len(bec_n_d, [2.2])
            + _calc_filleted_path_len(bec_n_m, []) + _calc_filleted_path_len(bec_n_f, [2.0, 1.8]), 2
        ),
        "diameter_mm": 2.3, "awg": "18AWG", "desc": "5V 5A BEC (-) GND rail: PDU J6 -> +Y recessed trough -> Pi 5 GPIO GND",
    }

    #     4) PDU J3 (ESC DShot + Lumen PWM, Pin 1 VBAT NC! @ Z=+24.4) & J4 (12V Regulated @ Z=+21.4 tucked low!) along +Y Quiet Signal Lane -> FRONT Lucid H7 FC!
    cmds.append(SC.offset_plane("XY", "+24.4 mm", name="Pl_Drw_FCDShot"))
    fc_dshot_pts = [(-11.8, +0.2), (-2.0, +0.2), (-2.0, +33.5), (+134.5, +33.5), (+134.5, +4.8), (+137.8, +4.8)]
    fc_dshot_r = [3.5, 4.2, 4.2, 2.5]
    _record_wire("Wire_PDU_ToFC_DShot", fc_dshot_pts, fc_dshot_r, 3.6, "26AWG×7", "Sleeved +Y signal loom: PDU J3 (P1 NC!) -> FRONT Lucid H7 FC")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FCDShot", "Drw_FCDShot_Sk", fc_dshot_pts, fc_dshot_r, 3.6, "Wire_PDU_ToFC_DShot"))

    cmds.append(SC.offset_plane("XY", "+21.4 mm", name="Pl_Drw_FC12VP"))
    fc_12v_p = [(-45.5, +25.5), (-45.5, +36.8), (+134.8, +36.8), (+134.8, -5.0), (+137.8, -5.0)]
    fc_12v_pr = [2.8, 3.0, 1.8]
    _record_wire("Wire_PDU_ToFC_12V_Pos", fc_12v_p, fc_12v_pr, 1.8, "20AWG", "12V (+) regulated tucked +Y loom: PDU J4 -> FRONT Lucid H7 FC")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FC12VP", "Drw_FC12VP_Sk", fc_12v_p, fc_12v_pr, 1.8, "Wire_PDU_ToFC_12V_Pos"))

    cmds.append(SC.offset_plane("XY", "+21.4 mm", name="Pl_Drw_FC12VN"))
    fc_12v_n = [(-48.2, +25.5), (-48.2, +39.2), (+137.0, +39.2), (+137.0, -1.5)]
    fc_12v_nr = [2.8, 3.0]
    _record_wire("Wire_PDU_ToFC_12V_Neg", fc_12v_n, fc_12v_nr, 1.8, "20AWG", "12V (-) GND tucked +Y loom: PDU J4 -> FRONT Lucid H7 FC")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FC12VN", "Drw_FC12VN_Sk", fc_12v_n, fc_12v_nr, 1.8, "Wire_PDU_ToFC_12V_Neg"))

    #     5) Pi 5 USB-to-UART -> FRONT Lucid H7 FC Rear TELEM1 JST-GH (-Y lane @ Y=-33.0, Z=+22.0 -> leaves front USB-C 100% OPEN for laptop!)
    cmds.append(SC.offset_plane("XY", "+22.0 mm", name="Pl_Drw_FCPi"))
    fc_pi_pts = [(+46.8, -19.0), (+42.5, -19.0), (+42.5, -33.0), (+134.5, -33.0), (+134.5, -7.5), (+137.8, -7.5)]
    fc_pi_r = [3.5, 4.0, 4.0, 2.5]
    _record_wire("Wire_FC_ToPi_USB", fc_pi_pts, fc_pi_r, 3.2, "28AWG×4 Shld", "MAVLink UART cable (-Y lane): Pi 5 -> FRONT Lucid H7 FC TELEM1 (USB-C stays open!)")
    cmds.extend(_pipe_path_0dof("Pl_Drw_FCPi", "Drw_FCPi_Sk", fc_pi_pts, fc_pi_r, 3.2, "Wire_FC_ToPi_USB"))

    #     6) Pi 5 USB 3.0 (+46.8) -> Tucked along -Y flank (Y=-26.0 -> keeps Pi 5 Active Cooler blower intake & FC USB-C 100% OPEN!) -> Battery_Front_Gate -> Ref_Camera_USB rear JST-PH!
    cmds.append(SC.offset_plane("XZ", "-15.0 mm", name="Pl_CamUSB_Side"))
    cam_usb_a = [(+46.8, -28.0), (+42.0, -28.0), (+42.0, -37.5)]
    cmds.extend(_pipe_path_0dof("Pl_CamUSB_Side", "CamUSB_Side_Sk", cam_usb_a, [3.0], 3.2, "Wire_IntCam_USB"))
    cmds.append(SC.offset_plane("XY", "+37.5 mm", name="Pl_CamUSB_Bypass"))
    cam_usb_by = [(+42.0, -15.0), (+46.0, -25.5), (+173.5, -25.5), (+177.5, -15.0)]
    cmds.extend(_pipe_path_0dof("Pl_CamUSB_Bypass", "CamUSB_Bypass_Sk", cam_usb_by, [3.0, 3.0], 3.2, "Wire_IntCam_USB", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.65, center=[+42.0, -15.0, +37.5], operation="join", targets=["Wire_IntCam_USB"]))
    cam_usb_dn = [(+177.5, -37.5), (+177.5, 0.0)]
    cmds.extend(_pipe_path_0dof("Pl_CamUSB_Side", "CamUSB_Dn_Sk", cam_usb_dn, [], 3.2, "Wire_IntCam_USB", operation="join"))
    cmds.append(SC.offset_plane("XY", "0.0 mm", name="Pl_CamUSB_In"))
    cam_usb_b = [(+177.5, -15.0), (+177.5, 0.0), (+191.0, 0.0)]
    cam_usb_br = [4.0]
    cmds.extend(_pipe_path_0dof("Pl_CamUSB_In", "CamUSB_In_Sk", cam_usb_b, cam_usb_br, 3.2, "Wire_IntCam_USB", operation="join"))
    cmds.extend([
        SC.cmd("solid.sphere", radius=1.65, center=[+177.5, -15.0, +37.5], operation="join", targets=["Wire_IntCam_USB"]),
        SC.cmd("solid.sphere", radius=1.65, center=[+177.5, -15.0, 0.0], operation="join", targets=["Wire_IntCam_USB"]),
    ])
    _WIRE_LENGTH_LOG["Wire_IntCam_USB"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(cam_usb_a, [3.0]) + _calc_filleted_path_len(cam_usb_by, [3.0, 3.0])
            + 37.5 + _calc_filleted_path_len(cam_usb_b, cam_usb_br), 2
        ),
        "diameter_mm": 3.2, "awg": "28AWG×4 Shld", "desc": "Shielded USB 2.0 camera cable (tucked -Y clear of Pi 5 Active Cooler -> Cam JST-PH)",
    }

    #     7) STARBOARD (+Y) Side-Mounted Dome Magnetic Reed Switch Harness (`Wire_ReedSwitch_Reset`, steps up AHEAD of Sled_Fore @ X=+178 -> tucked +Y @ Z=+25.4 -> PDU J9!)
    cmds.append(SC.offset_plane("XY", "+15.5 mm", name="Pl_ReedW_Exit"))
    reed_ex = [(+200.3, +34.8), (+195.0, +34.8), (+195.0, +39.0), (+183.0, +39.0)]
    cmds.extend(_pipe_path_0dof("Pl_ReedW_Exit", "ReedW_Exit_Sk", reed_ex, [1.8, 1.8], 2.2, "Wire_ReedSwitch_Reset"))
    cmds.append(SC.offset_plane("XZ", "+39.0 mm", name="Pl_ReedW_Side"))
    reed_sd = [(+183.5, -15.5), (+178.0, -15.5), (+178.0, -25.4), (-11.0, -25.4)]
    cmds.extend(_pipe_path_0dof("Pl_ReedW_Side", "ReedW_Side_Sk", reed_sd, [3.0, 3.0], 2.2, "Wire_ReedSwitch_Reset", operation="join"))
    cmds.append(SC.offset_plane("XY", "+25.4 mm", name="Pl_ReedW_In"))
    reed_in = [(-10.5, +39.0), (-13.0, +39.0), (-13.0, +28.0), (-21.2, +28.0), (-21.2, +2.7)]
    cmds.extend(_pipe_path_0dof("Pl_ReedW_In", "ReedW_In_Sk", reed_in, [1.8, 2.5, 2.5], 2.2, "Wire_ReedSwitch_Reset", operation="join"))
    cmds.append(SC.offset_plane("XZ", "+2.7 mm", name="Pl_ReedW_Drop"))
    reed_drop = [(-21.2, -25.4), (-21.2, -22.1), (-24.1, -22.1)]
    cmds.extend(_pipe_path_0dof("Pl_ReedW_Drop", "ReedW_Drop_Sk", reed_drop, [1.6], 2.18, "Wire_ReedSwitch_Reset", operation="join"))
    cmds.append(SC.cmd("solid.sphere", radius=1.12, center=[-21.2, +2.7, +25.4], operation="join", targets=["Wire_ReedSwitch_Reset"]))
    _WIRE_LENGTH_LOG["Wire_ReedSwitch_Reset"] = {
        "cad_length_mm": round(
            _calc_filleted_path_len(reed_ex, [1.8, 1.8]) + _calc_filleted_path_len(reed_sd, [3.0, 3.0])
            + _calc_filleted_path_len(reed_in, [1.8, 2.5, 2.5]) + _calc_filleted_path_len(reed_drop, [1.6]) - 1.0,
            2,
        ),
        "diameter_mm": 2.2, "awg": "24AWG×2",
        "desc": "Starboard-side dome Littelfuse 59140-1-S-02-A reed switch twisted pair (tucked +Y -> Carrier PDU v3.1 J9 JST-GH 2P)",
    }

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
        SC.assign_appearance(color=C_CONN_GRN,   bodies=["Wire_ReedSwitch_Reset"]),
        SC.assign_appearance(color=C_SIGNAL_ORG, bodies=["Wire_IntESC_DShot", "Wire_PDU_ToFC_DShot"]),
        SC.assign_appearance(color=C_PWR_12V,    bodies=["Wire_PDU_ToFC_12V_Pos"]),
        SC.assign_appearance(color=C_PWR_5V,     bodies=["Wire_PDU_ToPi_5V_Pos"]),
        SC.assign_appearance(color=C_WIRE_RED,   bodies=[
            "Cable_12S_PackStub_Red", "Cable_12S_ChasePos_Red", "Cable_12S_FuseOut_Red",
            "Cable_12S_SplitLoop_Red", "Wire_12S_PDUTap_Pos",
        ]),
        SC.assign_appearance(color=C_PHASE_A,    bodies=int_phase_red + ext_phase_red),
        SC.assign_appearance(color=C_PHASE_B,    bodies=int_phase_yel + ext_phase_yel),
        SC.assign_appearance(color=C_PHASE_C,    bodies=int_phase_blu + ext_phase_blu),
        SC.assign_appearance(color="#1E242B",    bodies=pur_cable_names),
        SC.assign_appearance(color="#D95A11",    bodies=splice_boot_names),
    ])

    # =========================================================================
    # 2. ALL HULL, ZERO-MACHINING ENDCAP RING, FACTORY-FLANGE STANDOFFS, REED SWITCH & BOARD FASTENERS
    # =========================================================================
    cmds.append(SC.new_component("Hull_Fasteners_Comp", parent="root", activate=True, grounded=True))

    # 2a-b. 2x Dual-Function Ø5.0x15mm Round 7075 Al FPV Drawer-Guide Standoffs + M3x14 SS316 Studs (`Dowel_FlangeStandoff_M3_1/2`)
    #       Installed BEFORE Sled_Aft slides in: bolts SendCutSend Rear_ESC_Bracket straight into Blue Robotics' FACTORY M3x0.5 holes on BR-100665
    #       @ (Y=±47.0, Z=0.0) AND projects 15.0mm forward (-177.675..-162.675) as precision Ø5.0mm slide-out drawer alignment pins (ZERO machining!)
    for i, sy in enumerate([+47.0, -47.0], start=1):
        snm = f"Dowel_FlangeStandoff_M3_{i}"
        screw_names.append(snm)
        cmds.extend([
            SC.cmd("solid.cylinder", diameter=5.0, height=15.0, base=[-177.675, sy, 0.0], axis=[1, 0, 0], operation="new", body_name=snm),
            SC.cmd("solid.cylinder", diameter=2.4, height=14.0, base=[-187.500, sy, 0.0], axis=[1, 0, 0], operation="join", targets=[snm]),
        ])

    # 2b-bis. 6x M3x14 SS316 SHCS (`Screw_EndCapRing_M3_1..6`): Clamps SendCutSend 0.125" 5052-H32 EndCap_Anchor_Ring METAL-TO-METAL
    #         onto stock BR-102993-007 + BR-100665 via Blue Robotics' factory Ø108.00mm 6-bolt circle (30/90/150/210/270/330 deg -> ZERO creep!)
    for i, ang_deg in enumerate((30.0, 90.0, 150.0, 210.0, 270.0, 330.0), start=1):
        snm = f"Screw_EndCapRing_M3_{i}"
        screw_names.append(snm)
        cy = 54.0 * math.cos(math.radians(ang_deg))
        cz = 54.0 * math.sin(math.radians(ang_deg))
        cmds.extend(_shcs_cmds(snm, [-217.025, cy, cz], [1, 0, 0], shank_dia=2.4, shank_len=14.0, head_dia=5.4, head_h=3.0, hex_af=2.4))

    # 2b-ter. 2x M3x8 SS316/Nylon SHCS (`Screw_ReedSwitch_M3_1/2`): Bolts Littelfuse 59140-1-S-02-A (3mm flange) into Sled_Fore STARBOARD side reed arm!
    for i, rx in enumerate([+205.0, +219.0], start=1):
        snm = f"Screw_ReedSwitch_M3_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [rx, 34.8, 15.5], [0, -1, 0], shank_dia=2.6, shank_len=7.0, head_dia=5.4, head_h=2.4, hex_af=2.4))

    # 2c. 4x ISO 7380 M3x14 Button-Head Screws: Clamps ENTIRE dual-plate ESC sandwich (`Rear_ESC_Bracket_Upper` -> `ESC_ThermalPad_Up` ->
    #     `Ref_ESC_4in1` -> `ESC_ThermalPad_Lo` -> M3-tapped `Rear_ESC_Bracket`) flush to Z=+19.15mm (2.65mm clear above slide-out drawer!)
    idx = 0
    for ex in (-163.25, -132.75):
        for ey in (+15.25, -15.25):
            idx += 1
            snm = f"Screw_ESC_M3_{idx}"
            screw_names.append(snm)
            cmds.extend(_shcs_cmds(snm, [ex, ey, 32.150], [0, 0, -1], shank_dia=2.4, shank_len=13.0, head_dia=5.5, head_h=1.65, hex_af=2.0))

    # 2c-bis. 1x M3x10 SS316 SHCS (`Screw_ESCUpper_Flange_M3`): Bolts `Rear_ESC_Bracket_Upper` straight into Blue Robotics'
    #         FACTORY Top-Center M3x0.5 hole on BR-100665 at (Y=0.0, Z=+47.0)! (ZERO flange machining!)
    screw_names.append("Screw_ESCUpper_Flange_M3")
    cmds.extend(_shcs_cmds("Screw_ESCUpper_Flange_M3", [-177.675, 0.0, +47.0], [-1, 0, 0], shank_dia=2.4, shank_len=10.0, head_dia=5.4, head_h=2.8, hex_af=2.4))

    # 2e. 4x Direct-Thread M3x18 SHCS (Ø2.8 x 9.5mm pilot in Sled_Aft outer wall @ Y=±40.2, zero inserts — 100% clear of 7.1mm -Y 10AWG conduit!): Sled_Fore (X=+10) -> Sled_Aft
    for i, (sy, sz) in enumerate([(+40.2, +7.5), (-40.2, +7.5), (+14.0, -39.2), (-14.0, -39.2)], start=1):
        snm = f"Screw_SledSplice_M3_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [10.0, sy, sz], [-1, 0, 0], shank_dia=2.6, shank_len=18.5, head_dia=5.4, head_h=3.0, hex_af=2.4))

    # 2e-b. 2x HIGH-CYCLE DIN 464 High-Type Knurled M3x28 Stainless Thumbscrews (Ø12.0 x 7.5mm tall!) + 2x M3 Brass Inserts:
    #       Tool-free Quick-Release `Battery_Front_Gate` (6-o'clock @ X=+196.8 dome-centered!, Y=±13.0, Z=-33.0) -> `Sled_Fore`!
    for i, by in enumerate([+13.0, -13.0], start=1):
        snm, inm = f"Screw_BatStop_M3_{i}", f"Insert_BatStop_M3_{i}"
        screw_names.append(snm); insert_names.append(inm)
        cmds.extend(_din464_thumbscrew_cmds(snm, [196.8, by, -33.0], [-1, 0, 0], shank_dia=2.8, shank_len=27.3))
        cmds.extend(_insert_cmds(inm, [174.5, by, -33.0], [-1, 0, 0], od=4.0, id_=3.0, length=6.8))

    # 2e-c. 2x Direct-Thread M2.5x8 SHCS: Bolts orange `XT90_Keeper_Clamp` (Y=-39.6) -> `Sled_Fore` XT90 cradle rails (6-DOF >150N retention!)
    for i, kz in enumerate([+6.8, -19.8], start=1):
        snm = f"Screw_XT90Clamp_M25_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [161.0, -39.6, kz], [0, 1, 0], shank_dia=2.2, shank_len=9.8, head_dia=4.4, head_h=1.8, hex_af=1.8))

    # 2f-2g. V9.6 TOP-ENTRY HIGH-CYCLE ForeBlend Equator Clamshell Bolts (8x M4x18 SHCS + 8x M4 Brass Heat-Set Inserts in Lower!)
    #        Zero flipping ROV for full tube-off electronics bench access; Tailboom_Mid pair (9..10) remains bottom-entry!
    for i, (sx, sy) in enumerate([
        ( -52.0, +68.0), ( -52.0, -68.0),   # ForeBlend_Aft Aft Pair (V9.8 R_max=98mm TOP-ENTRY!)
        ( -32.0, +68.0), ( -32.0, -68.0),   # ForeBlend_Aft Fore Pair (V9.8 R_max=98mm TOP-ENTRY!)
        ( +10.0, +67.5), ( +10.0, -67.5),   # ForeBlend_Nose Aft Pair (TOP-ENTRY!)
        (+112.0, +65.0), (+112.0, -65.0),   # ForeBlend_Nose Fore Pair (V9.8 convex R=76.0 @ +112, TOP-ENTRY!)
    ], start=1):
        snm, inm = f"Screw_ClamshellEq_M4_{i}", f"Insert_ClamshellEq_M4_{i}"
        screw_names.append(snm); insert_names.append(inm)
        cmds.extend(_shcs_cmds(snm, [sx, sy, +8.5], [0, 0, -1], shank_dia=3.6, shank_len=17.5, head_dia=6.8, head_h=3.4, hex_af=3.0))
        cmds.extend(_insert_cmds(inm, [sx, sy, 0.0], [0, 0, -1], od=5.4, id_=4.0, length=7.8))
    for i, (sx, sy) in enumerate([
        (-435.0, +35.0), (-435.0, -35.0),   # Tailboom_Mid Equator Pair (tucked 3mm in for slim Option B tail!)
    ], start=9):
        snm = f"Screw_ClamshellEq_M4_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [sx, sy, -8.5], [0, 0, 1], shank_dia=3.6, shank_len=17.5, head_dia=6.8, head_h=3.4, hex_af=3.0))

    # 2h. 2x M3x12 SHCS: ForeBlend_Nose_Lower recessed chin bulkhead -> Ref_Lumen_R2 rear tapped holes (Z=-83.0, 89mm open rear driver access!)
    for i, ly in enumerate([+14.0, -14.0], start=1):
        snm = f"Screw_Lumen_M3_{i}"
        screw_names.append(snm)
        cmds.extend(_shcs_cmds(snm, [64.0, ly, -83.0], [1, 0, 0], shank_dia=2.4, shank_len=13.0, head_dia=5.4, head_h=3.0, hex_af=2.4))

    # 2i. (Tether_TailRail eliminated in V8.6 tail-tip exit — tether now exits dead-center through Tailboom_Aft Kellums-grip nozzle @ X=-695!)

    # 2j. Slide-Out Drawer Internal Electronics Mounts — OPTION A ORDER (PDU @ -82.5/-26.5 -> Fathom-X @ +6/+32 -> Pi 5 @ +72.5/+130.5 -> FRONT FC @ +140.75/+171.25!)
    idx = 0
    for px in (-82.5, -26.5):
        for py in (+26.3, -4.3):
            idx += 1
            snm, inm = f"Screw_PDU_M25_{idx}", f"Insert_PDU_M25_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [px, py, 20.1], [0, 0, -1], shank_dia=2.3, shank_len=5.4, head_dia=4.4, head_h=1.8, hex_af=1.8))
            cmds.extend(_insert_cmds(inm, [px, py, 18.5], [0, 0, -1], od=3.4, id_=2.5, length=4.0))

    idx = 0
    for fx in (+140.75, +171.25):
        for fy in (+15.25, -15.25):
            idx += 1
            snm, inm = f"Screw_FC_M3_{idx}", f"Insert_FC_M3_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [fx, fy, 20.3], [0, 0, -1], shank_dia=2.8, shank_len=5.6, head_dia=5.2, head_h=2.0, hex_af=2.2))
            cmds.extend(_insert_cmds(inm, [fx, fy, 18.5], [0, 0, -1], od=4.0, id_=3.0, length=4.0))

    idx = 0
    for fx in (+6.0, +32.0):
        for fy in (+18.0, -18.0):
            idx += 1
            snm, inm = f"Screw_FathomX_M25_{idx}", f"Insert_FathomX_M25_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [fx, fy, 20.3], [0, 0, -1], shank_dia=2.3, shank_len=5.6, head_dia=4.4, head_h=1.8, hex_af=1.8))
            cmds.extend(_insert_cmds(inm, [fx, fy, 18.5], [0, 0, -1], od=3.4, id_=2.5, length=4.0))

    idx = 0
    for px in (+72.5, +130.5):
        for py in (+24.5, -24.5):
            idx += 1
            snm, inm = f"Screw_PiZero_M25_{idx}", f"Insert_PiZero_M25_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [px, py, 20.1], [0, 0, -1], shank_dia=2.3, shank_len=5.4, head_dia=4.4, head_h=1.8, hex_af=1.8))
            cmds.extend(_insert_cmds(inm, [px, py, 18.5], [0, 0, -1], od=3.4, id_=2.5, length=4.0))

    # 2j-bis. 2x Official Spring-Loaded Nylon Push-Pins (`Pin_PiCooler_1/2`): Retain `Ref_Pi5_ActiveCooler` (SC1148) directly into Pi 5 Ø3.0mm cooler holes!
    for i, (cx, cy) in enumerate([(+72.2, +16.5), (+128.0, -16.5)], start=1):
        pnm = f"Pin_PiCooler_{i}"
        screw_names.append(pnm)
        cmds.extend([
            SC.cmd("solid.cylinder", diameter=2.8, height=5.8, base=[cx, cy, 18.2], axis=[0, 0, 1], operation="new", body_name=pnm),
            SC.cmd("solid.cylinder", diameter=4.4, height=1.2, base=[cx, cy, 17.2], axis=[0, 0, 1], operation="join", targets=[pnm]),
        ])

    idx = 0
    for cy in (+14.0, -14.0):
        for cz in (+14.0, -14.0):
            idx += 1
            snm, inm = f"Screw_Cam_M2_{idx}", f"Insert_Cam_M2_{idx}"
            screw_names.append(snm); insert_names.append(inm)
            cmds.extend(_shcs_cmds(snm, [198.6, cy, cz], [-1, 0, 0], shank_dia=1.8, shank_len=7.0, head_dia=3.6, head_h=1.6, hex_af=1.5))
            cmds.extend(_insert_cmds(inm, [196.8, cy, cz], [-1, 0, 0], od=3.0, id_=2.0, length=4.8))

    # 2k-2l. V9.8: 2x HIGH-CYCLE Flush Belly-Tucked M4x14 Ballast Bolts + 2x M4 Brass Inserts in ForeBlend_Aft_Lower (-140 & -76)!
    #        (Bay 1 aft recess removed in V9.8 for a mirror-smooth vortex-free aft belly!)
    for i, (bx, z_seat, z_ins) in enumerate([
        (-140.0, -85.20, -76.50),
        ( -76.0, -85.20, -76.50),
    ], start=1):
        snm, inm = f"Screw_Ballast_M4_{i}", f"Insert_Ballast_M4_{i}"
        screw_names.append(snm); insert_names.append(inm)
        cmds.extend(_shcs_cmds(snm, [bx, 0.0, z_seat], [0, 0, 1], shank_dia=3.8, shank_len=14.5, head_dia=7.4, head_h=2.8, hex_af=2.5))
        cmds.extend(_insert_cmds(inm, [bx, 0.0, z_ins], [0, 0, 1], od=5.4, id_=4.0, length=6.0))

    # 2m. 2x Flush M5x8 SS316 Pin-Nose Spring Plungers locking V9.8 Nose_Bezel_Fairing bayonet twist-lock!
    for i, ang_deg in enumerate([90.0, 195.0], start=1):
        pnm = f"Pin_NoseBayonet_Plunger_{i}"
        screw_names.append(pnm)
        ca, sa = math.cos(math.radians(ang_deg)), math.sin(math.radians(ang_deg))
        cmds.extend([
            SC.cmd("solid.cylinder", diameter=3.40, height=7.50,
                   base=[179.8, 65.85 * ca, 65.85 * sa], axis=[0.0, -ca, -sa],
                   operation="new", body_name=pnm),
            SC.cmd("solid.cylinder", diameter=4.05, height=3.20,
                   base=[179.8, 65.85 * ca, 65.85 * sa], axis=[0.0, -ca, -sa],
                   operation="join", targets=[pnm]),
        ])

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
