"""Build Tier 2 (`03_dorsal_light_cowl.sc`) — V9.5 Rev2 C-Infinity Seamless Spear Nose Bezel Fairing.

Constructed directly from the EXACT shared `FORE_TORP_STATIONS` master spline (`X = -136 .. +218 mm`, sliced cleanly at `X = +176.0 mm`)
joined seamlessly to a smooth dome-rim rollover (`X = +218.0 .. +230.4 mm`, `R = 60.00 -> 49.40 mm`), mathematically eliminating
any neck, bulb, or slope break between `ForeBlend_Nose` and the crystal-clear acrylic hemisphere dome!
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

sys.path.insert(0, str(Path(__file__).parent))
from build_v8_part02_quadrant import FORE_TORP_STATIONS, quarter_circle_0dof

ROOT = Path(__file__).resolve().parent.parent
PARTS_DIR = ROOT / "cad" / "parts"

C_DORSAL_DARK = "#171D25"


def build_part03_dorsal(cots_sc: Path | None = None, quad_sc: Path | None = None, upper_sc: Path | None = None) -> Path:
    out_sc = PARTS_DIR / "03_dorsal_light_cowl.sc"

    cmds: List[SC.Cmd] = [
        SC.add_param("tube_od", "114.3 mm"),
        SC.new_component("Nose_Bezel_Fairing_Comp", parent="root", activate=True, grounded=True),
    ]
    # 1. Exact shared C-infinity master spline (`FORE_TORP_STATIONS` -136..+218), sliced cleanly at X=+176.0 -> ZERO step, ZERO kink!
    sks = []
    for idx, (x_mm, r_mm) in enumerate(FORE_TORP_STATIONS):
        pl = f"Pl_NBF_S{idx}"
        sk = f"NBF_Sec{idx}"
        sks.append({"sketch": sk})
        cmds.append(SC.offset_plane("YZ", f"{x_mm:.2f} mm", name=pl))
        cmds.extend(quarter_circle_0dof(pl, sk, r_mm))
    cmds.extend([
        SC.cmd("solid.loft", sections=sks, operation="new", body_name="Nose_Bezel_Fairing"),
        # Slice cleanly aft of X = +176.0 mm (0.0000 mm exact tangent handoff to ForeBlend_Nose!)
        SC.cmd("solid.box", length=340.0, width=240.0, height=240.0, center=[+6.0, 60.0, 60.0],
               operation="cut", targets=["Nose_Bezel_Fairing"]),
        SC.cmd("solid.mirror", bodies=["Nose_Bezel_Fairing"], plane="XY", combine=True),
        SC.cmd("solid.mirror", bodies=["Nose_Bezel_Fairing"], plane="XZ", combine=True),

        # 2. Smooth tangent dome-rim rollover cap (`X = +216.0 .. +230.4 mm`, matching R=60.0 @ +218 -> R=49.4 @ +230.4 onto acrylic dome!)
        SC.cmd("sketch.create", plane="XY", name="NBF_RimCap_Sk"),
        *SC.rounded_polygon_cmds([
            (215.0, 57.40), (218.0, 60.00), (224.8, 56.20),
            (230.4, 49.40), (229.6, 46.30), (218.5, 57.40),
        ], radii=[0.0, 4.0, 6.0, 1.4, 1.0, 1.0]),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NBF_RimCap_Sk", axis="X", angle="360 deg",
               operation="join", targets=["Nose_Bezel_Fairing"]),

        # 3. Stepped Axisymmetric Slip Bore (Ø121.1 mm over sleek V9.7 bayonet collar X=+175..+189.8 -> 45-deg self-supporting taper -> Ø114.8 mm!)
        SC.cmd("sketch.create", plane="XY", name="NBF_InnerBore_Sk"),
        *SC.rounded_polygon_cmds([
            (175.0,  0.00), (175.0, 60.55), (189.80, 60.55),
            (192.95, 57.40), (218.50, 57.40), (218.50, 0.00),
        ], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("solid.revolve", sketch="NBF_InnerBore_Sk", axis="X", angle="360 deg",
               operation="cut", targets=["Nose_Bezel_Fairing"]),

        # 4. Sleek V9.7 Positive 4-Lug 25-deg Bayonet Twist-Lock Tracks (R=60.55->62.65mm -> >=2.0mm solid outer wall on slim Option B nose!)
        #    BOTH underside lock ramp (X=+181.6->+183.7) AND top track roof (X=+190.0->+195.25) are exact 45.0 deg -> 0.00% overhang!
        SC.cmd("sketch.create", plane="XY", name="NBF_BayTrack_Sk"),
        *SC.rounded_polygon_cmds([
            (181.6, 56.00), (181.6, 60.55), (183.7, 62.65),
            (190.0, 62.65), (195.25, 57.40), (195.25, 56.00),
        ], radii=0.0),
        SC.cmd("sketch.finish"),
        SC.cmd("sketch.create", plane="XY", name="NBF_BayKeyway_Sk"),
        *SC.rounded_polygon_cmds([
            (175.0, 56.00), (175.0, 62.65), (184.5, 62.65), (184.5, 56.00),
        ], radii=0.0),
        SC.cmd("sketch.finish"),
        *[
            cmd
            for k, (trk_a, key_a) in enumerate([(33.0, 58.0), (123.0, 148.0), (213.0, 238.0), (303.0, 328.0)])
            for cmd in (
                SC.cmd("solid.revolve", sketch="NBF_BayTrack_Sk", axis="X", angle="49 deg", operation="new", body_name=f"Tmp_NBF_Trk{k}"),
                SC.cmd("solid.move", bodies=[f"Tmp_NBF_Trk{k}"], axis=[1, 0, 0], angle=f"{trk_a:.1f} deg", origin=[0.0, 0.0, 0.0]),
                SC.cmd("solid.revolve", sketch="NBF_BayKeyway_Sk", axis="X", angle="24 deg", operation="new", body_name=f"Tmp_NBF_Key{k}"),
                SC.cmd("solid.move", bodies=[f"Tmp_NBF_Key{k}"], axis=[1, 0, 0], angle=f"{key_a:.1f} deg", origin=[0.0, 0.0, 0.0]),
            )
        ],
        SC.cmd("solid.combine", target="Nose_Bezel_Fairing",
               tools=[f"Tmp_NBF_Trk{k}" for k in range(4)] + [f"Tmp_NBF_Key{k}" for k in range(4)],
               operation="cut", keep_tools=False),

        # 5. 2x Flush Radial M5 SS316 Ball/Pin-Nose Spring-Plunger Threaded Bores @ X=+179.8 mm (+90° Upper & +195° Lower -> 105° non-collinear!)
        #    Direct-thread Ø4.20 mm M5x0.8 pilot (R=65.8 -> 60.55 = 5.25mm engagement; zero drag, tool-free tactile click!)
        *[
            SC.cmd("solid.cylinder", diameter=4.20, height=9.0,
                   base=[179.8, 67.5 * math.cos(math.radians(a)), 67.5 * math.sin(math.radians(a))],
                   axis=[0.0, -math.cos(math.radians(a)), -math.sin(math.radians(a))],
                   operation="cut", targets=["Nose_Bezel_Fairing"])
            for a in (90.0, 195.0)
        ],
        SC.assign_appearance(color=C_DORSAL_DARK, bodies=["Nose_Bezel_Fairing"]),
        SC.activate_component("root"),
        SC.cmd("browser.toggle_reference"),
    ])

    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=180, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


if __name__ == "__main__":
    build_part03_dorsal()
