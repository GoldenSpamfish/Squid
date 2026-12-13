"""Build Part 07: Flush Belly-Tucked Internal Ballast Weights (`07_keel_ballast.sc`) — V9.5 Rev4.

Zero external Ventral Keel fin! All 3x Blue Robotics `BR-101039` 316 SS ballast bars (58 x 42 x 12 mm, 191 g each)
tuck 100% FLUSH INSIDE recessed internal pockets in the free-flooded lower fairings (`Tailboom_Mid_Lower` @ X=-315, Z=-86.5..-74.5
and `ForeBlend_Aft_Lower` @ X=-140 & X=-76, Z=-96.5..-84.5), bolted straight up from underneath for 15-second salt<->fresh swaps!
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from antigravity_cad import sc_client as SC

ROOT = Path(__file__).resolve().parent.parent
PARTS_DIR = ROOT / "cad" / "parts"

C_BALLAST_SS = [196, 202, 210]


def build_part07_keel_ballast() -> Path:
    out_sc = PARTS_DIR / "07_keel_ballast.sc"
    cmds: List[SC.Cmd] = [
        SC.new_component("Ref_Ballast_Weights_Comp", parent="root", activate=True, grounded=True),
    ]
    # 2x Flush Belly-Tucked Blue Robotics BR-101039 316 SS Weights (58 x 42 x 12 mm, 100% inside V9.8 R_max=98mm convex hull!)
    # Unused Bay 1 Aft eliminated in V9.8 -> mirror-smooth continuous convex aft belly with ZERO recirculation vortex!
    block_specs = [
        ("Ref_Ballast_Mid_Bot",  -140.0, -88.50),  # Inside ForeBlend_Aft_Lower Aft Bay (Z=-88.5..-76.5)
        ("Ref_Ballast_Fore_Bot",  -76.0, -88.50),  # Inside ForeBlend_Aft_Lower Fore Bay (Z=-88.5..-76.5)
    ]
    ss_names = []
    for idx, (bnm, wx, wz_bot) in enumerate(block_specs, start=1):
        ss_names.append(bnm)
        pl_nm = f"Pl_BalW_{idx}"
        sk_nm = f"BalW_{idx}_Sk"
        cmds.extend([
            SC.offset_plane("XY", f"{wz_bot:.2f} mm", name=pl_nm),
            SC.cmd("sketch.create", plane=pl_nm, name=sk_nm),
            *SC.rounded_polygon_cmds([(wx - 29.0, -21.0), (wx + 29.0, -21.0), (wx + 29.0, 21.0), (wx - 29.0, 21.0)], radii=3.0),
            SC.cmd("sketch.finish"),
            SC.cmd("solid.extrude", sketch=sk_nm, distance="12.0 mm", operation="new", body_name=bnm),
            SC.cmd("solid.cylinder", diameter=4.5, height=13.0, base=[wx, 0.0, wz_bot - 0.5], axis=[0, 0, 1], operation="cut", targets=[bnm]),
            SC.cmd("solid.cylinder", diameter=8.4, height=3.8,  base=[wx, 0.0, wz_bot - 0.5], axis=[0, 0, 1], operation="cut", targets=[bnm]),
        ])
    cmds.extend([
        SC.assign_appearance(color=C_BALLAST_SS, bodies=ss_names),
        SC.activate_component("root"),
        SC.cmd("browser.toggle_reference"),
    ])

    print(f"Building {out_sc.name} ({len(cmds)} cmds)...")
    SC.run_script(cmds, save_file=out_sc, timeout=120, force_overwrite=True)
    ev = SC.eval_design(out_sc)
    print(f"  {out_sc.name}: {len(ev['bodies'])} bodies ({[b['name'] for b in ev['bodies']]}), {len(ev.get('errors', []))} errors")
    if ev.get("errors"):
        print("  ERRORS:", json.dumps(ev["errors"], indent=2))
    return out_sc


if __name__ == "__main__":
    build_part07_keel_ballast()
