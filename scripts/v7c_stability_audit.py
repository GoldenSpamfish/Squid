"""V7 vs V7-Clean Hydrostatics, Pour-Foam Sizing Audit, and Crisp Comparison Sheet Stitch."""

import math
import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
SC_V7 = ROOT / "cad" / "squid_rov_blockout_v7.sc"
SC_V7C = ROOT / "cad" / "squid_rov_blockout_v7_ringlight.sc"
V7_DIR = ROOT / "renders" / "blockout_v7"
V7C_DIR = ROOT / "renders" / "blockout_v7_ringlight"
ART_DIR = Path(
    r"C:\Users\RYAN-PERSONAL\.gemini\antigravity\brain\d8cb98bf-68fd-408d-b04f-47de2a117c4d\blockout_v7_ringlight"
)


def stitch_comparison() -> Path:
    pairs = [
        ("FRONT 3/4 HERO", V7_DIR / "v7_blockout_hero_front.png", V7C_DIR / "v7c_hero_front.png"),
        ("SIDE PROFILE",   V7_DIR / "v7_blockout_side.png",       V7C_DIR / "v7c_side.png"),
        ("NOSE-ON FRONT",  V7_DIR / "v7_blockout_nose.png",       V7C_DIR / "v7c_nose.png"),
    ]
    tw, th = 900, 576
    hdr = 64
    pad = 16
    sheet = Image.new("RGB", (tw * 2 + pad * 3, th * 3 + hdr + pad * 4), (242, 245, 249))
    draw = ImageDraw.Draw(sheet)
    try:
        font_h = ImageFont.truetype("arialbd.ttf", 25)
        font_s = ImageFont.truetype("arialbd.ttf", 18)
    except Exception:
        font_h = ImageFont.load_default()
        font_s = font_h

    draw.rectangle([0, 0, sheet.width, hdr], fill=(22, 26, 33))
    draw.text(
        (pad + 10, 18),
        "LEFT: Exterior Flush Lumen R2 (V7)   |   RIGHT: Internal Ring Light + Optical Baffle (V7-Clean, Zero Exterior Light)",
        fill=(255, 255, 255),
        font=font_h,
    )

    for row, (label, p_left, p_right) in enumerate(pairs):
        y = hdr + pad + row * (th + pad)
        im_l = Image.open(p_left).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        im_r = Image.open(p_right).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im_l, (pad, y))
        sheet.paste(im_r, (tw + pad * 2, y))

        txt_l = f"{label}  —  EXTERIOR LUMEN R2 (V7)"
        txt_r = f"{label}  —  INTERNAL RING LIGHT (V7-CLEAN)"
        bb_l = draw.textbbox((0, 0), txt_l, font=font_s)
        bb_r = draw.textbbox((0, 0), txt_r, font=font_s)
        wl = (bb_l[2] - bb_l[0]) + 28
        wr = (bb_r[2] - bb_r[0]) + 28
        draw.rectangle([pad, y, pad + wl, y + 34], fill=(22, 26, 33))
        draw.text((pad + 14, y + 7), txt_l, fill=(255, 255, 255), font=font_s)
        draw.rectangle([tw + pad * 2, y, tw + pad * 2 + wr, y + 34], fill=(22, 26, 33))
        draw.text((tw + pad * 2 + 14, y + 7), txt_r, fill=(115, 215, 255), font=font_s)

    comp_path = V7C_DIR / "v7_light_side_by_side.png"
    sheet.save(comp_path, quality=95)
    ART_DIR.mkdir(parents=True, exist_ok=True)
    for fn in ["v7_light_side_by_side.png", "v7c_hero_front.png", "v7c_hero_rear.png", "v7c_side.png", "v7c_nose.png", "v7c_cutaway_y0.png"]:
        shutil.copy2(V7C_DIR / fn, ART_DIR / fn)
    print(f"Re-stitched crisp comparison sheet & staged to artifacts -> {ART_DIR}")
    return comp_path


def analyze_v7c() -> None:
    ev = SC.eval_design(SC_V7C)
    bmap = {b["name"]: b for b in ev["bodies"]}

    def binfo(name):
        b = bmap[name]
        vol_L = b.get("volume_mm3", b.get("volume", 0.0)) / 1e6
        bb = b["bbox"]
        cx = 0.5 * (bb["min"][0] + bb["max"][0])
        cz = 0.5 * (bb["min"][2] + bb["max"][2])
        return vol_L, cx, cz, bb

    print("\n=== V7-CLEAN MEASURED B-REP VOLUMES ===")
    shell_v = 0.0
    for b in ev["bodies"]:
        nm = b["name"]
        v = b.get("volume_mm3", b.get("volume", 0.0)) / 1e6
        if any(k in nm for k in ["Monocoque", "Dorsal", "Foam", "Fairing", "Nose", "Tail", "Stator"]):
            bb = b["bbox"]
            print(f"  {nm:28s}: {v:6.3f} L  X=[{bb['min'][0]:6.1f}, {bb['max'][0]:6.1f}] Z=[{bb['min'][2]:6.1f}, {bb['max'][2]:6.1f}]")
        if nm in ("Blk_Monocoque_Hull", "Blk_Clean_Dorsal"):
            shell_v += v

    vf_d, xfd, zfd, _ = binfo("Foam_Clean_Dorsal")
    vf_top, xftop, zftop, _ = binfo("Foam_Monocoque_Top")
    vf_s1, xfs, zfs, _ = binfo("Foam_Monocoque_Sides")
    vf_s2, _, _, _ = binfo("Foam_Monocoque_Sides (2)")
    vf_side = vf_s1 + vf_s2
    vf_t, xft, zft, _ = binfo("Foam_Tailboom_Upper")
    tot_f_blockout = vf_d + vf_top + vf_side + vf_t
    tot_outer_env = shell_v + tot_f_blockout
    max_pour_total = tot_outer_env - 2.30   # subtracting ~2.30 L of 3.5-4.0mm ASA walls + ducts + bulkheads
    max_pour_upper = max_pour_total * 0.60  # upper-half / above-CG high-stability pour pockets
    print(f"\n  Remaining Solid Hull after Blockout Cutouts: {shell_v:.3f} L")
    print(f"  Blockout Foam Inserts (conservative straight-wall): {tot_f_blockout:.3f} L")
    print(f"  TOTAL OUTER MOLDED HULL VOLUME (excl. ducts/tube): {tot_outer_env:.3f} L")
    print(f"  TOTAL HOLLOW POUR-FOAM CAPACITY (4mm ASA skin/ribs): ~{max_pour_total:.2f} L (~{max_pour_upper:.2f} L strictly upper-hull)")

    # Hydrostatics comparison across pour foam options for V7-Clean (with 3.5-4mm hollow ASA shell ~2.45 kg dry)
    r_out = 0.05715
    v_wte = math.pi * r_out ** 2 * 0.436 * 1000.0 + (2.0 / 3.0) * math.pi * (0.04725 ** 3) * 1000.0

    base_v7c = [
        ("4in Tube+Flanges+Dome (incl 3.24L air)", 1.535, v_wte, +4.0, 0.0),
        ("Rear Penetrators (6x)",                  0.143, 0.028, -228.0, 0.0),
        ("2x Zeee 6S LiPos (12S tandem)",          1.936, 0.000, 0.0, -13.9),
        ("Internal Sled+Pi/FC/ESC/Cam+RingLight",  0.525, 0.000, -4.0, +5.5),
        ("4x Waterproof Motors (exact F5085)+Wire",3.500, 0.726, -175.0, 0.0),
        ("4x 120mm Props + Bullet Nose Cones",     0.290, 0.230, -210.0, 0.0),
        ("Printed Hollow ASA Shell + Stators",     2.450, 2.290, -195.0, +3.0),
        ("SS316 Fasteners + Inserts",              0.170, 0.021, -120.0, 0.0),
    ]
    m_base = sum(x[1] for x in base_v7c)
    v_base = sum(x[2] for x in base_v7c)
    deficit = m_base - v_base
    target_pos = 0.22
    print(f"\n=== V7-CLEAN BASELINE (NO FOAM, HOLLOW 4mm ASA SHELL) ===")
    print(f"  Dry={m_base:.2f} kg | Disp={v_base:.2f} L | Net Buoyancy={v_base - m_base:+.2f} kg FW")
    print(f"  Net Lift Needed for +0.22 kg Positive Buoyancy: {deficit + target_pos:.2f} kg")

    print("\n=== POUR-IN-PLACE FOAM OPTIONS FOR V7-CLEAN (SOLVED FOR 0.0 DEG LEVEL TRIM & +0.22 kg FW) ===")
    foams = [
        ("8 lb/ft3 Marine Structural Pour Foam",  0.128, "~15-20 m (25 psi)", +48.0),
        ("12 lb/ft3 Marine Structural Pour Foam", 0.192, "~30-40 m (50 psi)", +46.0),
        ("16 lb/ft3 HD Structural Pour Foam",     0.256, "~50-70 m (90 psi)", +44.0),
        ("DIY Syntactic (Epoxy + 3M K15/S22)",    0.560, "300+ m (450+ psi)", +28.0),
    ]
    mx_b = sum(x[1] * x[3] for x in base_v7c)
    vx_b = sum(x[2] * x[3] for x in base_v7c)
    for name, rho, depth, zf in foams:
        net_lift_per_L = 1.0 - rho
        v_req = (deficit + target_pos) / net_lift_per_L
        mt = m_base + v_req * rho
        vt = v_base + v_req
        # Solve exact xf so CB_x == CG_x -> (vx_b + v_req*xf)/vt == (mx_b + v_req*rho*xf)/mt
        # xf * v_req * (mt - rho*vt) == mx_b*vt - vx_b*mt
        xf_level = (mx_b * vt - vx_b * mt) / (v_req * (mt - rho * vt))
        items = base_v7c + [("Pour Foam", v_req * rho, v_req, xf_level, zf)]
        cgx = sum(x[1] * x[3] for x in items) / mt
        cgz = sum(x[1] * x[4] for x in items) / mt
        cbx = sum(x[2] * x[3] for x in items) / vt
        cbz = sum(x[2] * x[4] for x in items) / vt
        fit_note = (
            "FITS UPPER HULL EASILY" if v_req <= max_pour_upper * 0.85
            else ("FITS UPPER HULL" if v_req <= max_pour_upper
                  else ("FITS FULL HULL (upper+lower)" if v_req <= max_pour_total * 0.90 else "NEEDS BIGGER SHELL"))
        )
        print(f"  {name:38s} | rho={rho:.3f} | lift={net_lift_per_L:.3f} kg/L | Req={v_req:.2f} L | {depth:17s} | {fit_note}")
        print(f"      -> Dry={mt:.2f} kg | Target Foam X_c={xf_level:+.1f} mm | BG_z={cbz-cgz:+.1f} mm | Roll Righting={mt*9.81*(cbz-cgz)/1000:.2f} N-m | Trim=0.0 deg")


if __name__ == "__main__":
    stitch_comparison()
    analyze_v7c()
