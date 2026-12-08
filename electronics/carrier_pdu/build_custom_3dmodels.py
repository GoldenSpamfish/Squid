"""
Generate exact datasheet-dimensioned, multi-material VRML 2.0 (.wrl) 3D models
for the 7 Squid Carrier PDU v3 components missing official KiCad 10 .step models:
  - U1: TRACO THL 40-4812WI (25.4 x 25.4 x 9.9 mm 6-sided shielded copper-nickel EMI brick)
  - U2: RECOM RPM5.0-6.0 (12.19 x 12.19 x 3.75 mm 6-sided shielded nickel EMI buck)
  - J1: Amass XT30PW-M (golden-yellow nylon shrouded right-angle 12S aux plug + gold pins)
  - J2: Molex Micro-Fit 3.0 43045-1200 (matte-black 2x6 right-angle shrouded + locking latch)
  - L1: Wuerth WE-SL2 744227 (2.2 mH bifurcated CM choke: ceramic base + ferrite core + pins)
  - L2/L3: Wuerth WE-PD Typ 7345 (22 uH / 4.7 uH shielded drum ferrite power inductor)

KiCad VRML 2.0 coordinate convention:
  1 VRML unit = 2.54 mm (0.1 inch)
  VRML_X = +FP_X_mm / 2.54
  VRML_Y = -FP_Y_mm / 2.54   (KiCad PCB Y points down; VRML Y points up!)
  VRML_Z = +Z_mm / 2.54      (above PCB top copper surface)
"""
from __future__ import annotations

import pathlib
import pcbnew

FP_ROOT = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")
OUT_DIR = pathlib.Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid\electronics\carrier_pdu\kicad\3dmodels")
OUT_DIR.mkdir(parents=True, exist_ok=True)
S = 1.0 / 2.54


def box_wrl(
    cx_mm: float, cy_fp_mm: float, cz_mm: float,
    sx_mm: float, sy_mm: float, sz_mm: float,
    rgb: tuple[float, float, float],
    spec: tuple[float, float, float] = (0.35, 0.35, 0.35),
    shine: float = 0.45,
) -> str:
    tx, ty, tz = cx_mm * S, -cy_fp_mm * S, cz_mm * S
    dx, dy, dz = sx_mm * S, sy_mm * S, sz_mm * S
    return (
        f"Transform {{\n"
        f"  translation {tx:.5f} {ty:.5f} {tz:.5f}\n"
        f"  children [ Shape {{\n"
        f"    appearance Appearance {{ material Material {{\n"
        f"      diffuseColor {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f}\n"
        f"      specularColor {spec[0]:.3f} {spec[1]:.3f} {spec[2]:.3f}\n"
        f"      shininess {shine:.2f}\n"
        f"    }} }}\n"
        f"    geometry Box {{ size {dx:.5f} {dy:.5f} {dz:.5f} }}\n"
        f"  }} ]\n"
        f"}}\n"
    )


def cyl_wrl(
    cx_mm: float, cy_fp_mm: float, cz_mm: float,
    r_mm: float, h_mm: float,
    axis: str,
    rgb: tuple[float, float, float],
    spec: tuple[float, float, float] = (0.6, 0.6, 0.6),
    shine: float = 0.7,
) -> str:
    # VRML Cylinder axis is along local +Y by default
    rot_str = ""
    if axis == "Z":
        rot_str = "  rotation 1 0 0 1.5707963\n"
    elif axis == "X":
        rot_str = "  rotation 0 0 1 1.5707963\n"
    tx, ty, tz = cx_mm * S, -cy_fp_mm * S, cz_mm * S
    return (
        f"Transform {{\n"
        f"  translation {tx:.5f} {ty:.5f} {tz:.5f}\n"
        f"{rot_str}"
        f"  children [ Shape {{\n"
        f"    appearance Appearance {{ material Material {{\n"
        f"      diffuseColor {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f}\n"
        f"      specularColor {spec[0]:.3f} {spec[1]:.3f} {spec[2]:.3f}\n"
        f"      shininess {shine:.2f}\n"
        f"    }} }}\n"
        f"    geometry Cylinder {{ radius {r_mm * S:.5f} height {h_mm * S:.5f} }}\n"
        f"  }} ]\n"
        f"}}\n"
    )


def get_fab_bbox(lib: str, name: str) -> tuple[float, float, float, float, list[tuple[str, float, float]]]:
    fp = pcbnew.FootprintLoad(str(FP_ROOT / f"{lib}.pretty"), name)
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_Fab:
            bb = g.GetBoundingBox()
            xs += [pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight())]
            ys += [pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())]
    pads = [(p.GetNumber(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in fp.Pads()]
    return min(xs), min(ys), max(xs), max(ys), pads


def write_wrl(filename: str, parts: list[str]) -> None:
    hdr = "#VRML V2.0 utf8\n# Project Squid Carrier PDU v3 - Datasheet-accurate 3D model\n"
    (OUT_DIR / filename).write_text(hdr + "\n".join(parts), encoding="utf-8")
    print(f"Wrote {OUT_DIR / filename}")


def main() -> None:
    # 1. U1: TRACO THL 40-4812WI (25.4 x 25.4 x 9.9 mm shielded copper-nickel dark gunmetal brick)
    x1, y1, x2, y2, pads = get_fab_bbox("Converter_DCDC", "Converter_DCDC_TRACO_THL40-xxxxWI_THT")
    cx, cy, sx, sy = 0.5 * (x1 + x2), 0.5 * (y1 + y2), (x2 - x1), (y2 - y1)
    u1_parts = [
        # Epoxy standoff baseplate
        box_wrl(cx, cy, 0.35, sx - 0.3, sy - 0.3, 0.70, (0.10, 0.10, 0.12), (0.15, 0.15, 0.15), 0.2),
        # 6-sided shielded copper-nickel matte dark-gunmetal EMI enclosure
        box_wrl(cx, cy, 5.15, sx, sy, 9.10, (0.14, 0.16, 0.20), (0.45, 0.48, 0.55), 0.65),
        # Top anodized metallic bevel cap + silver TRACO branding strip
        box_wrl(cx, cy, 9.80, sx - 0.8, sy - 0.8, 0.22, (0.20, 0.23, 0.28), (0.55, 0.58, 0.65), 0.75),
        box_wrl(cx, cy - 3.0, 9.93, sx - 5.0, 3.2, 0.05, (0.82, 0.84, 0.88), (0.7, 0.7, 0.7), 0.6),
    ]
    for _, px, py in pads:
        u1_parts.append(cyl_wrl(px, py, -0.8, 0.50, 3.2, "Z", (0.85, 0.72, 0.30)))
    write_wrl("U1_TRACO_THL40_4812WI.wrl", u1_parts)

    # 2. U2: RECOM RPM5.0-6.0 (12.19 x 12.19 x 3.75 mm 6-sided brushed nickel-silver EMI shield)
    x1, y1, x2, y2, _ = get_fab_bbox("Converter_DCDC", "Converter_DCDC_RECOM_RPMx.x-x.0")
    cx, cy, sx, sy = 0.5 * (x1 + x2), 0.5 * (y1 + y2), (x2 - x1), (y2 - y1)
    u2_parts = [
        # LGA dark-green organic substrate base
        box_wrl(cx, cy, 0.35, sx, sy, 0.70, (0.06, 0.22, 0.12), (0.15, 0.2, 0.15), 0.25),
        # Brushed nickel-silver 6-sided EMI metal shield can
        box_wrl(cx, cy, 2.22, sx - 0.15, sy - 0.15, 3.05, (0.76, 0.78, 0.81), (0.88, 0.88, 0.90), 0.82),
        # Laser-etched dark RECOM top label band
        box_wrl(cx, cy, 3.77, sx - 3.0, 2.4, 0.04, (0.28, 0.30, 0.34), (0.35, 0.35, 0.35), 0.35),
    ]
    write_wrl("U2_RECOM_RPM50_60.wrl", u2_parts)

    # 3. J1: Amass XT30PW-M (golden-yellow shrouded right-angle connector + brass bullets, mouth at -Y = y1)
    x1, y1, x2, y2, pads = get_fab_bbox("Connector_AMASS", "AMASS_XT30PW-M_1x02_P2.50mm_Horizontal")
    cx, cy, sx, sy = -2.5, 0.5 * (y1 + y2), 10.2, (y2 - y1)
    j1_yellow = (0.94, 0.74, 0.08)
    j1_dark = (0.28, 0.22, 0.04)
    j1_gold = (0.92, 0.76, 0.22)
    j1_parts = [
        # Main golden-yellow Amass nylon body + side board-lock ears
        box_wrl(cx, cy, 2.65, sx, sy, 5.20, j1_yellow, (0.35, 0.32, 0.18), 0.35),
        box_wrl(-2.5, -10.0, 1.0, 13.0, 2.6, 2.0, j1_yellow, (0.35, 0.32, 0.18), 0.35),
        # Mating mouth dark cavity recess at -Y face (y1)
        box_wrl(cx, y1 + 0.18, 2.65, sx - 1.8, 0.45, 3.40, j1_dark, (0.1, 0.1, 0.1), 0.1),
        # Twin 2mm gold-plated brass split-bullet male contacts inside cavity
        cyl_wrl(-5.0, y1 + 1.8, 2.65, 0.95, 3.4, "Y", j1_gold),
        cyl_wrl( 0.0, y1 + 1.8, 2.65, 0.95, 3.4, "Y", j1_gold),
        # Rear right-angle gold PCB terminal legs going into pads (0,0) and (-5,0)
        box_wrl(-5.0, -1.1, 1.35, 1.4, 2.6, 2.4, j1_gold, (0.7, 0.6, 0.25), 0.7),
        box_wrl( 0.0, -1.1, 1.35, 1.4, 2.6, 2.4, j1_gold, (0.7, 0.6, 0.25), 0.7),
    ]
    for pnum, px, py in pads:
        if pnum in ("1", "2"):
            j1_parts.append(cyl_wrl(px, py, -0.5, 0.65, 3.2, "Z", j1_gold))
    write_wrl("J1_AMASS_XT30PW_M.wrl", j1_parts)

    # 4. J2: Molex Micro-Fit 3.0 43045-1200 (matte-black 2x6 shrouded RA header + locking latch, mouth at -Y = y1)
    x1, y1, x2, y2, pads = get_fab_bbox("Connector_Molex", "Molex_Micro-Fit_3.0_43045-1200_2x06_P3.00mm_Horizontal")
    cx, cy, sx, sy = 0.5 * (x1 + x2), 0.5 * (y1 + y2), (x2 - x1), (y2 - y1)
    j2_blk = (0.12, 0.13, 0.15)
    j2_cav = (0.04, 0.04, 0.05)
    j2_tin = (0.80, 0.82, 0.85)
    j2_parts = [
        # Shrouded matte-black LCP high-temp body (height 8.28mm)
        box_wrl(cx, cy, 4.14, sx, sy, 8.28, j2_blk, (0.25, 0.25, 0.28), 0.30),
        # Recessed mating cavity face at -Y (y1 = -9.07, facing aft -X on PCB!)
        box_wrl(cx, y1 + 0.18, 4.14, sx - 2.2, 0.45, 6.20, j2_cav, (0.05, 0.05, 0.05), 0.1),
        # Top positive-locking latch ramp
        box_wrl(cx, cy - 1.5, 8.55, 4.8, 4.4, 0.70, (0.18, 0.19, 0.22), (0.3, 0.3, 0.3), 0.35),
    ]
    for pnum, px, py in pads:
        if pnum:
            j2_parts.append(box_wrl(px, py, 2.0, 0.64, 0.64, 4.8, j2_tin, (0.7, 0.7, 0.72), 0.7))
            j2_parts.append(box_wrl(px, 0.5 * (py + y2), 3.6 if py > 1.5 else 1.8, 0.64, abs(py - y2) + 1.0, 0.64, j2_tin))
    write_wrl("J2_MOLEX_MICROFIT_2x06.wrl", j2_parts)

    # 5. L1: Wuerth WE-SL2 744227 (2.2 mH CM choke: white base + charcoal ferrite core + copper windings)
    x1, y1, x2, y2, pads = get_fab_bbox("Inductor_SMD", "L_CommonMode_Wuerth_WE-SL2")
    cx, cy, sx, sy = 0.5 * (x1 + x2), 0.5 * (y1 + y2), (x2 - x1), (y2 - y1)
    l1_parts = [
        # White LCP insulated carrier base
        box_wrl(cx, cy, 0.65, sx, sy, 1.30, (0.86, 0.86, 0.84), (0.3, 0.3, 0.3), 0.25),
        # Dark charcoal MnZn toroidal/bifurcated ferrite core
        box_wrl(cx, cy, 3.05, sx - 0.6, sy - 0.8, 3.55, (0.18, 0.19, 0.21), (0.32, 0.32, 0.35), 0.40),
        # Dual enameled copper winding bands visible on sides
        box_wrl(cx - sx * 0.22, cy, 2.90, sx * 0.28, sy - 0.3, 2.60, (0.72, 0.36, 0.14), (0.65, 0.45, 0.25), 0.65),
        box_wrl(cx + sx * 0.22, cy, 2.90, sx * 0.28, sy - 0.3, 2.60, (0.72, 0.36, 0.14), (0.65, 0.45, 0.25), 0.65),
        # Top dark ferrite cap plate
        box_wrl(cx, cy, 4.90, sx - 0.8, sy - 1.0, 0.35, (0.16, 0.17, 0.19), (0.35, 0.35, 0.38), 0.45),
    ]
    for _, px, py in pads:
        l1_parts.append(box_wrl(px, py, 0.35, 1.1, 1.3, 0.70, (0.80, 0.82, 0.85), (0.7, 0.7, 0.75), 0.7))
    write_wrl("L1_WUERTH_WE_SL2.wrl", l1_parts)

    # 6. L2 / L3: Wuerth WE-PD Typ 7345 (7.3 x 7.3 x 4.5 mm shielded drum ferrite power inductor)
    x1, y1, x2, y2, pads = get_fab_bbox("Inductor_SMD", "L_Wuerth_WE-PD-Typ-7345")
    cx, cy, sx, sy = 0.5 * (x1 + x2), 0.5 * (y1 + y2), (x2 - x1), (y2 - y1)
    l2_parts = [
        # Outer square shielded ferrite housing
        box_wrl(cx, cy, 2.25, sx, sy, 4.50, (0.20, 0.21, 0.23), (0.30, 0.30, 0.33), 0.38),
        # Center cylindrical drum core flush on top
        cyl_wrl(cx, cy, 2.30, min(sx, sy) * 0.36, 4.52, "Z", (0.24, 0.25, 0.27), (0.35, 0.35, 0.38), 0.45),
        # Subtle white laser polarity / inductance marking bar on top
        box_wrl(cx, cy, 4.58, 3.6, 1.2, 0.04, (0.82, 0.83, 0.85), (0.4, 0.4, 0.4), 0.3),
    ]
    for _, px, py in pads:
        l2_parts.append(box_wrl(px, py, 0.25, 1.6, 2.4, 0.50, (0.80, 0.82, 0.85), (0.7, 0.7, 0.75), 0.7))
    write_wrl("L2_WUERTH_WE_PD_7345.wrl", l2_parts)


if __name__ == "__main__":
    main()
