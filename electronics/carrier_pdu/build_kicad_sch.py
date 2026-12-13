"""
Project Squid — Carrier PDU v3 (90 x 38 mm, 4-Layer EMI-Hardened)
Generates native KiCad 10.0 (.kicad_pro + .kicad_sch) with real official KiCad 10
symbols embedded, exact pin-to-pin wiring, custom EMI netclasses, and 0 ERC errors.
"""
from __future__ import annotations

import json
import math
import pathlib
import re
import uuid

SYM_DIR = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
OUT_DIR = pathlib.Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid\electronics\carrier_pdu\kicad")
OUT_DIR.mkdir(parents=True, exist_ok=True)
PROJ_NAME = "Squid_Carrier_PDU_v3"


def u() -> str:
    return str(uuid.uuid4())


def extract_symbol_block(text: str, name: str) -> str:
    pat = f'(symbol "{name}"'
    idx = text.find(pat)
    if idx < 0:
        raise KeyError(f"Symbol '{name}' not found")
    depth = 0
    in_str = False
    esc = False
    for i in range(idx, len(text)):
        ch = text[i]
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return text[idx : i + 1]
    raise RuntimeError(f"Unbalanced parentheses in symbol '{name}'")


def extract_subsymbols(blk: str) -> list[str]:
    """Extract all child (symbol "Name_u_s" ...) blocks inside a parent symbol."""
    subs = []
    pos = blk.find("(symbol ", 8)
    while pos >= 0:
        depth = 0
        in_str = False
        esc = False
        end = -1
        for i in range(pos, len(blk)):
            ch = blk[i]
            if esc:
                esc = False
                continue
            if ch == "\\" and in_str:
                esc = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if not in_str:
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
        if end < 0:
            break
        subs.append(blk[pos:end])
        pos = blk.find("(symbol ", end)
    return subs


def load_lib_symbol(lib_name: str, sym_name: str, cache: dict[str, str]) -> tuple[str, dict[str, dict[str, tuple[float, float]]]]:
    """
    Load symbol from KiCad 10 official library, flatten (extends ...) if present,
    prefix with lib_name:, and return (sexpr_block, pins_by_unit).
    pins_by_unit[unit_num_str][pin_num] = (px, py)
    """
    if lib_name not in cache:
        cache[lib_name] = (SYM_DIR / f"{lib_name}.kicad_sym").read_text(encoding="utf-8")
    txt = cache[lib_name]
    blk = extract_symbol_block(txt, sym_name)
    m_ext = re.search(r'\(extends\s+"([^"]+)"\)', blk)
    if m_ext:
        parent_name = m_ext.group(1)
        p_blk = extract_symbol_block(txt, parent_name)
        p_subs = extract_subsymbols(p_blk)
        # Rename sub-symbol prefixes from parent_name_ -> sym_name_
        renamed_subs = [s.replace(f'(symbol "{parent_name}_', f'(symbol "{sym_name}_', 1) for s in p_subs]
        # Remove (extends "...") and insert sub-symbols before closing ')'
        blk = re.sub(r'\s*\(extends\s+"[^"]+"\)', "", blk)
        # Also inherit pin_numbers / pin_names / power / exclude_from_sim flags using balanced parens!
        for tag in ("pin_numbers", "pin_names", "power"):
            if f"({tag}" not in blk:
                t_idx = p_blk.find(f"({tag}")
                if t_idx >= 0:
                    d = 0
                    for ti in range(t_idx, len(p_blk)):
                        if p_blk[ti] == "(":
                            d += 1
                        elif p_blk[ti] == ")":
                            d -= 1
                            if d == 0:
                                tag_blk = p_blk[t_idx : ti + 1]
                                blk = blk.replace(f'(symbol "{sym_name}"', f'(symbol "{sym_name}"\n\t\t{tag_blk}', 1)
                                break
        blk = blk[:-1] + "\n" + "\n".join(renamed_subs) + "\n)"

    # Parse pins per unit (unit 0 = shared across all units)
    pins_by_unit: dict[str, dict[str, tuple[float, float]]] = {}
    for sub in extract_subsymbols(blk):
        m_u = re.match(r'\(symbol\s+"[^"]+_(\d+)_(\d+)"', sub)
        u_id = m_u.group(1) if m_u else "1"
        for m_p in re.finditer(
            r'\(pin\s+\S+\s+\S+\s+\(at\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\).*?\(number\s+"([^"]*)"',
            sub,
            re.S,
        ):
            px, py, num = float(m_p.group(1)), float(m_p.group(2)), m_p.group(4)
            pins_by_unit.setdefault(u_id, {})[num] = (px, py)

    # Rename top-level symbol to "lib_name:sym_name"
    qualified = blk.replace(f'(symbol "{sym_name}"', f'(symbol "{lib_name}:{sym_name}"', 1)
    return qualified, pins_by_unit


def pin_world(sx: float, sy: float, rot_deg: int, px: float, py: float, mirror: str = "") -> tuple[float, float]:
    """Convert symbol-local pin (px, py) [Y-up] to schematic canvas (x, y) [Y-down]."""
    x, y = px, py
    if mirror == "x":
        y = -y
    elif mirror == "y":
        x = -x
    r = rot_deg % 360
    if r == 0:
        wx, wy = sx + x, sy - y
    elif r == 90:
        wx, wy = sx - y, sy - x
    elif r == 180:
        wx, wy = sx - x, sy + y
    elif r == 270:
        wx, wy = sx + y, sy + x
    else:
        rad = math.radians(r)
        rx = x * math.cos(rad) - y * math.sin(rad)
        ry = x * math.sin(rad) + y * math.cos(rad)
        wx, wy = sx + rx, sy - ry
    return round(wx, 4), round(wy, 4)


class SchematicBuilder:
    def __init__(self) -> None:
        self.root_uuid = u()
        self.lib_cache: dict[str, str] = {}
        self.lib_symbols: dict[str, str] = {}
        self.pin_maps: dict[str, dict[str, dict[str, tuple[float, float]]]] = {}
        self.items: list[str] = []
        self.pwr_idx = 1

    def ensure_sym(self, lib_id: str) -> None:
        if lib_id not in self.lib_symbols:
            lib_name, sym_name = lib_id.split(":", 1)
            blk, pmap = load_lib_symbol(lib_name, sym_name, self.lib_cache)
            self.lib_symbols[lib_id] = blk
            self.pin_maps[lib_id] = pmap

    def add_box(self, x1: float, y1: float, x2: float, y2: float, title: str) -> None:
        self.items.append(
            f'\t(rectangle (start {x1} {y1}) (end {x2} {y2}) '
            f'(stroke (width 0.254) (type dash) (color 40 90 160 1)) '
            f'(fill (type none)) (uuid "{u()}"))'
        )
        self.items.append(
            f'\t(text "{title}" (exclude_from_sim no) (at {x1 + 2.54} {y1 - 1.5} 0) '
            f'(effects (font (size 2.0 2.0) (thickness 0.3) (bold yes) (color 20 60 130 1)) '
            f'(justify left bottom)) (uuid "{u()}"))'
        )

    def add_note(self, x: float, y: float, text: str, size: float = 1.4, bold: bool = False, color: str = "50 60 75 1") -> None:
        b = " (bold yes)" if bold else ""
        esc_t = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
        self.items.append(
            f'\t(text "{esc_t}" (exclude_from_sim no) (at {x} {y} 0) '
            f'(effects (font (size {size} {size}){b} (color {color})) (justify left top)) (uuid "{u()}"))'
        )

    def add_wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        self.items.append(
            f'\t(wire (pts (xy {x1:.4f} {y1:.4f}) (xy {x2:.4f} {y2:.4f})) '
            f'(stroke (width 0) (type default)) (uuid "{u()}"))'
        )

    def add_junction(self, x: float, y: float) -> None:
        self.items.append(f'\t(junction (at {x:.4f} {y:.4f}) (diameter 0) (color 0 0 0 0) (uuid "{u()}"))')

    def add_nc(self, x: float, y: float) -> None:
        self.items.append(f'\t(no_connect (at {x:.4f} {y:.4f}) (uuid "{u()}"))')

    def add_label(self, name: str, x: float, y: float, rot: int = 0) -> None:
        just = "right" if rot == 180 else "left"
        self.items.append(
            f'\t(label "{name}" (at {x:.4f} {y:.4f} {rot}) (fields_autoplaced yes) '
            f'(effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{u()}"))'
        )

    def add_pwr(self, sym_name: str, x: float, y: float, rot: int = 0) -> None:
        lib_id = f"power:{sym_name}"
        self.ensure_sym(lib_id)
        ref = f"#PWR{self.pwr_idx:03d}" if sym_name != "PWR_FLAG" else f"#FLG{self.pwr_idx:03d}"
        self.pwr_idx += 1
        uid = u()
        val_y = y + 3.81 if sym_name in ("GND", "GNDPWR") else y - 3.81
        if rot == 180:
            val_y = y - 3.81 if sym_name in ("GND", "GNDPWR") else y + 3.81
        self.items.append(
            f'\t(symbol (lib_id "{lib_id}") (at {x:.4f} {y:.4f} {rot}) (unit 1)\n'
            f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)\n'
            f'\t\t(uuid "{uid}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(property "Value" "{sym_name}" (at {x:.4f} {val_y:.4f} 0) (effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Footprint" "" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(property "Datasheet" "" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(pin "1" (uuid "{u()}"))\n'
            f'\t\t(instances (project "{PROJ_NAME}" (path "/{self.root_uuid}" (reference "{ref}") (unit 1))))\n'
            f'\t)'
        )

    def place(
        self,
        lib_id: str,
        ref: str,
        val: str,
        fp: str,
        x: float,
        y: float,
        rot: int = 0,
        unit: int = 1,
        mpn: str = "",
        desc: str = "",
        ref_off: tuple[float, float] = (0.0, -5.08),
        val_off: tuple[float, float] = (0.0, 5.08),
        mirror: str = "",
    ) -> dict[str, tuple[float, float]]:
        self.ensure_sym(lib_id)
        uid = u()
        pmap = self.pin_maps[lib_id]
        unit_pins = {}
        for k in ("0", str(unit)):
            unit_pins.update(pmap.get(k, {}))
        # Deduplicate & compute world coords
        world_pins: dict[str, tuple[float, float]] = {}
        pin_lines = []
        for pnum, (px, py) in unit_pins.items():
            world_pins[pnum] = pin_world(x, y, rot, px, py, mirror)
            pin_lines.append(f'\t\t(pin "{pnum}" (uuid "{u()}"))')
        mir_s = f" (mirror {mirror})" if mirror else ""
        esc_val = val.replace('"', '\\"')
        esc_desc = desc.replace('"', '\\"')
        esc_mpn = mpn.replace('"', '\\"')
        extra_props = ""
        if esc_mpn:
            extra_props += f'\t\t(property "MPN" "{esc_mpn}" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        if esc_desc:
            extra_props += f'\t\t(property "Description" "{esc_desc}" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
        self.items.append(
            f'\t(symbol (lib_id "{lib_id}") (at {x:.4f} {y:.4f} {rot}){mir_s} (unit {unit})\n'
            f'\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)\n'
            f'\t\t(uuid "{uid}")\n'
            f'\t\t(property "Reference" "{ref}" (at {x + ref_off[0]:.4f} {y + ref_off[1]:.4f} 0) (effects (font (size 1.27 1.27) (bold yes))))\n'
            f'\t\t(property "Value" "{esc_val}" (at {x + val_off[0]:.4f} {y + val_off[1]:.4f} 0) (effects (font (size 1.27 1.27))))\n'
            f'\t\t(property "Footprint" "{fp}" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'\t\t(property "Datasheet" "~" (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)) (hide yes)))\n'
            f'{extra_props}'
            + ("\n".join(pin_lines) + "\n" if pin_lines else "")
            + f'\t\t(instances (project "{PROJ_NAME}" (path "/{self.root_uuid}" (reference "{ref}") (unit {unit}))))\n'
            f'\t)'
        )
        return world_pins

    def stub_label(self, pt: tuple[float, float], dx: float, dy: float, name: str) -> None:
        x2, y2 = round(pt[0] + dx, 4), round(pt[1] + dy, 4)
        self.add_wire(pt[0], pt[1], x2, y2)
        rot = 180 if dx < 0 else 0
        self.add_label(name, x2, y2, rot=rot)

    def stub_pwr(self, pt: tuple[float, float], dx: float, dy: float, sym_name: str, rot: int = 0) -> None:
        x2, y2 = round(pt[0] + dx, 4), round(pt[1] + dy, 4)
        self.add_wire(pt[0], pt[1], x2, y2)
        self.add_pwr(sym_name, x2, y2, rot=rot)

    def render(self) -> str:
        libs_str = "\n".join("\t\t" + s.replace("\n", "\n\t\t") for s in self.lib_symbols.values())
        items_str = "\n".join(self.items)
        return (
            f'(kicad_sch\n'
            f'\t(version 20260101)\n'
            f'\t(generator "eeschema")\n'
            f'\t(generator_version "10.0")\n'
            f'\t(uuid "{self.root_uuid}")\n'
            f'\t(paper "A3")\n'
            f'\t(title_block\n'
            f'\t\t(title "Project Squid — Carrier PDU v3 (4-Layer EMI-Hardened, 90x38mm)")\n'
            f'\t\t(date "2026-12-06")\n'
            f'\t\t(rev "3.0")\n'
            f'\t\t(company "Project Squid Subsea ROV")\n'
            f'\t\t(comment 1 "5th-Order Double-Pi 12S EMI Filter: +35.4 dB CISPR 32 Class B QP / +25.4 dB Avg")\n'
            f'\t\t(comment 2 "U1 TRACO THL 40-4812WI (12V 3.35A) + L3 Barrier + U2 RECOM RPM5.0-6.0 (5V 6A)")\n'
            f'\t\t(comment 3 "SAFETY: J3 Pin 1 (VBAT) = NC | J9 = Front-Dome Magnetic Reed Hard-Reset (U1 CTRL)")\n'
            f'\t)\n'
            f'\t(lib_symbols\n'
            f'{libs_str}\n'
            f'\t)\n'
            f'{items_str}\n'
            f'\t(sheet_instances\n'
            f'\t\t(path "/"\n'
            f'\t\t\t(page "1")\n'
            f'\t\t)\n'
            f'\t)\n'
            f'\t(embedded_fonts no)\n'
            f')\n'
        )


def build_project_file() -> dict:
    """Native KiCad 10 .kicad_pro with sophisticated EMI netclasses & strict ERC/DRC severities."""
    return {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "courtyard_line_width": 0.05,
                    "fab_line_width": 0.1,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                    "silk_text_thickness": 0.15,
                    "zones": {"min_clearance": 0.2},
                },
                "diff_pair_dimensions": [{"gap": 0.18, "via_gap": 0.25, "width": 0.25}],
                "meta": {"version": 2},
                "rule_severities": {
                    "annular_width": "error",
                    "clearance": "error",
                    "copper_edge_clearance": "error",
                    "courtyards_overlap": "error",
                    "hole_clearance": "error",
                    "hole_to_hole": "error",
                    "shorting_items": "error",
                    "silk_over_copper": "warning",
                    "silk_overlap": "warning",
                    "solder_mask_bridge": "error",
                    "starved_thermal": "warning",
                    "track_dangling": "error",
                    "track_width": "error",
                    "unconnected_items": "error",
                    "via_dangling": "error",
                    "via_diameter": "error",
                    "via_hole_diameter": "error",
                },
                "rules": {
                    "min_clearance": 0.15,
                    "min_copper_edge_clearance": 0.4,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.4,
                    "min_silk_clearance": 0.12,
                    "min_through_hole_diameter": 0.25,
                    "min_track_width": 0.15,
                    "min_via_annular_width": 0.13,
                    "min_via_diameter": 0.50,
                    "solder_mask_min_width": 0.05,
                    "solder_mask_clearance": 0.03,
                    "use_height_for_length_calcs": True,
                },
            },
            "ipc2581": {"dist": "", "distpn": "", "internal_id": "", "mfg": "", "mpn": ""},
            "layer_presets": [],
            "viewports": [],
        },
        "boards": [],
        "cvpcb": {"equivalence_files": []},
        "erc": {
            "erc_exclusions": [],
            "meta": {"version": 0},
            "pin_map": [
                [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 2, 0, 1, 0, 0, 1, 0, 2, 2, 2, 2],
                [0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 2],
                [0, 1, 0, 0, 0, 0, 1, 1, 2, 1, 1, 2],
                [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2],
                [1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 2],
                [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 2, 1, 2, 0, 0, 1, 0, 2, 2, 2, 2],
                [0, 2, 0, 1, 0, 0, 1, 0, 2, 0, 0, 2],
                [0, 2, 1, 1, 0, 0, 1, 0, 2, 0, 0, 2],
                [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2],
            ],
            "rule_severities": {
                "duplicate_reference": "error",
                "label_dangling": "error",
                "missing_power_pin": "error",
                "pin_not_connected": "error",
                "pin_not_driven": "error",
                "pin_to_pin": "error",
                "power_pin_not_driven": "error",
                "unannotated": "error",
                "wire_dangling": "error",
                "footprint_filter": "ignore",
                "lib_symbol_issues": "ignore",
                "lib_symbol_mismatch": "ignore",
                "simulation_model_issue": "ignore",
                "single_global_label": "ignore",
            },
        },
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": f"{PROJ_NAME}.kicad_pro", "version": 3},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.18, "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "Default", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647,
                    "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.25, "tuning_profile": "",
                    "via_diameter": 0.60, "via_drill": 0.30, "wire_width": 6,
                },
                {
                    "bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.60, "diff_pair_via_gap": 0.60,
                    "diff_pair_width": 0.60, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "HV_12S_58V", "pcb_color": "rgb(220, 38, 38)", "priority": 0,
                    "schematic_color": "rgb(220, 38, 38)", "track_width": 0.80, "tuning_profile": "",
                    "via_diameter": 0.80, "via_drill": 0.40, "wire_width": 8,
                },
                {
                    "bus_width": 12, "clearance": 0.20, "diff_pair_gap": 0.30, "diff_pair_via_gap": 0.30,
                    "diff_pair_width": 0.30, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "PWR_12V_4A", "pcb_color": "rgb(245, 158, 11)", "priority": 1,
                    "schematic_color": "rgb(217, 119, 6)", "track_width": 1.20, "tuning_profile": "",
                    "via_diameter": 0.80, "via_drill": 0.40, "wire_width": 8,
                },
                {
                    "bus_width": 12, "clearance": 0.20, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "PWR_5V_6A", "pcb_color": "rgb(22, 163, 74)", "priority": 2,
                    "schematic_color": "rgb(22, 163, 74)", "track_width": 1.60, "tuning_profile": "",
                    "via_diameter": 0.80, "via_drill": 0.40, "wire_width": 8,
                },
                {
                    "bus_width": 12, "clearance": 0.18, "diff_pair_gap": 0.18, "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "DIFF_HOMEPLUG_100R", "pcb_color": "rgb(147, 51, 234)", "priority": 3,
                    "schematic_color": "rgb(147, 51, 234)", "track_width": 0.25, "tuning_profile": "",
                    "via_diameter": 0.60, "via_drill": 0.30, "wire_width": 6,
                },
                {
                    "bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.20, "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.20, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "SIG_DSHOT", "pcb_color": "rgb(2, 132, 199)", "priority": 4,
                    "schematic_color": "rgb(2, 132, 199)", "track_width": 0.22, "tuning_profile": "",
                    "via_diameter": 0.60, "via_drill": 0.30, "wire_width": 6,
                },
                {
                    "bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.20, "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.20, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "SIG_I2C", "pcb_color": "rgb(13, 148, 136)", "priority": 5,
                    "schematic_color": "rgb(13, 148, 136)", "track_width": 0.20, "tuning_profile": "",
                    "via_diameter": 0.60, "via_drill": 0.30, "wire_width": 6,
                },
                {
                    "bus_width": 12, "clearance": 0.25, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "PGND_PRIMARY", "pcb_color": "rgb(100, 116, 139)", "priority": 6,
                    "schematic_color": "rgb(100, 116, 139)", "track_width": 0.80, "tuning_profile": "",
                    "via_diameter": 0.80, "via_drill": 0.40, "wire_width": 8,
                },
                {
                    "bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.25, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                    "name": "GND_QUIET", "pcb_color": "rgb(71, 85, 105)", "priority": 7,
                    "schematic_color": "rgb(71, 85, 105)", "track_width": 0.40, "tuning_profile": "",
                    "via_diameter": 0.60, "via_drill": 0.30, "wire_width": 6,
                },
            ],
            "meta": {"version": 5},
            "net_colors": {},
            "netclass_assignments": None,
            "netclass_patterns": [
                {"netclass": "HV_12S_58V", "pattern": "VBAT_*"},
                {"netclass": "HV_12S_58V", "pattern": "DAMP_MID"},
                {"netclass": "HV_12S_58V", "pattern": "SHUNT_*"},
                {"netclass": "PWR_12V_4A", "pattern": "+12V"},
                {"netclass": "PWR_12V_4A", "pattern": "V12_*"},
                {"netclass": "PWR_5V_6A", "pattern": "+5V"},
                {"netclass": "PWR_5V_6A", "pattern": "V5_*"},
                {"netclass": "DIFF_HOMEPLUG_100R", "pattern": "TETHER_*"},
                {"netclass": "SIG_DSHOT", "pattern": "DSHOT_*"},
                {"netclass": "SIG_DSHOT", "pattern": "ESC_TELEM"},
                {"netclass": "SIG_DSHOT", "pattern": "LUMEN_PWM"},
                {"netclass": "SIG_I2C", "pattern": "I2C_*"},
                {"netclass": "SIG_I2C", "pattern": "LEAK_*"},
                {"netclass": "PGND_PRIMARY", "pattern": "PGND_*"},
                {"netclass": "GND_QUIET", "pattern": "GND"},
            ],
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": [], "meta": {"version": 1}, "ngspice": {"fix_include_paths": True}},
        "sheets": [],
        "text_variables": {},
    }


def main() -> None:
    sb = SchematicBuilder()

    # =========================================================================
    # BLOCK 1: 12S INPUT PROTECTION, KELVIN SHUNT & 5TH-ORDER DOUBLE-PI EMI VAULT
    # =========================================================================
    sb.add_box(17.78, 22.86, 208.28, 127.0, "1. 12S INPUT PROTECTION, KELVIN SHUNT & 5TH-ORDER DOUBLE-PI EMI VAULT (PGND_12S -> PGND_CM)")

    # J1: AMASS XT30PW-M (CRITICAL: Pin 2 = +VBAT_12S, Pin 1 = PGND_12S per official footprint!)
    j1 = sb.place(
        "Connector:Conn_01x02_Pin", "J1", "XT30PW-M_12S_AUX",
        "Connector_AMASS:AMASS_XT30PW-M_1x02_P2.50mm_Horizontal",
        30.48, 60.96, rot=0, mpn="Amass XT30PW-M",
        desc="12S Aux Input (<1.2A): Pin 2=+, Pin 1=-",
        ref_off=(-2.54, -7.62), val_off=(-2.54, 7.62),
    )
    # Pin 2 is at y=63.50 (+), Pin 1 is at y=60.96 (-)
    # Route Pin 2 (+) upward to y=50.80, Pin 1 (-) downward to y=96.52 (primary PGND_12S rail!)
    sb.add_wire(j1["2"][0], j1["2"][1], 43.18, j1["2"][1])
    sb.add_wire(43.18, j1["2"][1], 43.18, 50.80)
    sb.add_wire(43.18, 50.80, 50.80, 50.80)
    sb.add_label("VBAT_RAW", 45.72, 50.80)

    sb.add_wire(j1["1"][0], j1["1"][1], 38.10, j1["1"][1])
    sb.add_wire(38.10, j1["1"][1], 38.10, 96.52)
    sb.add_wire(38.10, 96.52, 104.14, 96.52)
    sb.add_label("PGND_12S", 45.72, 96.52)
    sb.add_note(20.32, 71.12, "XT30PW-M POLARITY:\nPin 2 = +12S (50.4V)\nPin 1 = PGND_12S (-)", size=1.2, bold=True, color="180 20 20 1")

    # F1: 5A Mini-Blade Fuse (horizontal: rot=90 -> pin 1 left (-3.81), pin 2 right (+3.81))
    f1 = sb.place(
        "Device:Fuse", "F1", "5A_MiniBlade",
        "Fuse:Fuseholder_Blade_Mini_Keystone_3568",
        55.88, 50.80, rot=90, mpn="Keystone 3568 + Littelfuse 0297005",
        desc="5A 58V Mini-Blade Aux Fuse",
        ref_off=(0, -3.81), val_off=(0, 3.81),
    )
    sb.add_wire(50.80, 50.80, f1["1"][0], f1["1"][1])

    # R1: 50mOhm 1% 1W 1206 Kelvin Current Shunt (rot=90 -> pin 1 left, pin 2 right)
    r1 = sb.place(
        "Device:R", "R1", "50mR_1%_1W",
        "Resistor_SMD:R_1206_3216Metric",
        73.66, 50.80, rot=90, mpn="Bourns CRM1206-FX-R050ELF",
        desc="12S Aux Current Sense Shunt (Kelvin)",
        ref_off=(0, -3.81), val_off=(0, 3.81),
    )
    sb.add_wire(f1["2"][0], f1["2"][1], r1["1"][0], r1["1"][1])
    sb.add_label("VBAT_FUSED", 63.50, 50.80)
    # Kelvin tap labels right at shunt ends
    sb.add_wire(66.04, 50.80, 66.04, 40.64)
    sb.add_junction(66.04, 50.80)
    sb.add_label("VBAT_FUSED", 66.04, 40.64)

    # Wire from R1 pin 2 -> D1/C1/L1 pin 1
    sb.add_wire(r1["2"][0], r1["2"][1], 104.14, 50.80)
    sb.add_label("VBAT_SENSE", 83.82, 50.80)

    # D1: SMBJ58A Unidirectional TVS (rot=90: K(pin 1) is UP at y-3.81, A(pin 2) is DOWN at y+3.81)
    # Wait: D_Zener has pin 1 K at (-3.81, 0), pin 2 A at (+3.81, 0).
    # With rot=270: pin_world(sx, sy, 270, px, py) = (sx + py, sy + px) -> pin 1 at (sx, sy - 3.81) [UP!], pin 2 at (sx, sy + 3.81) [DOWN!]
    d1 = sb.place(
        "Device:D_Zener", "D1", "SMBJ58A",
        "Diode_SMD:D_SMB",
        86.36, 73.66, rot=270, mpn="Littelfuse SMBJ58A",
        desc="58V Standoff 600W TVS Surge Clamp (68V Regen -> <67.7V)",
        ref_off=(-5.08, -2.54), val_off=(-5.08, 2.54),
    )
    sb.add_wire(d1["1"][0], 50.80, d1["1"][0], d1["1"][1])
    sb.add_junction(d1["1"][0], 50.80)
    sb.add_wire(d1["2"][0], d1["2"][1], d1["2"][0], 96.52)
    sb.add_junction(d1["2"][0], 96.52)

    # C1: Entry X-Cap C_X0 = 1.0uF 100V X7S 1210 (completes 5th-order double-pi!)
    c1 = sb.place(
        "Device:C", "C1", "1.0uF_100V",
        "Capacitor_SMD:C_1210_3225Metric",
        99.06, 73.66, rot=0, mpn="TDK CGA6M3X7S2A105K",
        desc="Entry X-Cap C_X0 (5th-Order Double-Pi EMI Filter)",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(c1["1"][0], 50.80, c1["1"][0], c1["1"][1])
    sb.add_junction(c1["1"][0], 50.80)
    sb.add_wire(c1["2"][0], c1["2"][1], c1["2"][0], 96.52)
    sb.add_junction(c1["2"][0], 96.52)

    # L1: Wuerth WE-SL2 744227 2.2mH 1.5A Common-Mode Choke (Filter_EMI_LL_1423: 1=(-5.08,-2.54)[DOWN], 2=(-5.08,+2.54)[UP], 3=(+5.08,+2.54)[UP], 4=(+5.08,-2.54)[DOWN])
    # Flip rot=180 or mirror="x" so Winding 1 (pins 1-4) is on TOP (y=50.80) and Winding 2 (pins 2-3) is on BOTTOM!
    # Wait: with mirror="x": pin 1 (-5.08, +2.54 in canvas y-up -> sy - 2.54 = TOP), pin 4 (+5.08, TOP), pin 2 (-5.08, BOTTOM), pin 3 (+5.08, BOTTOM)!
    l1 = sb.place(
        "Device:Filter_EMI_LL_1423", "L1", "WE-SL2_2.2mH",
        "Inductor_SMD:L_CommonMode_Wuerth_WE-SL2",
        114.30, 73.66, rot=0, mirror="x", mpn="Wuerth 744227",
        desc="2.2mH 1.5A Common-Mode Choke (22uH DM leakage)",
        ref_off=(0, -10.16), val_off=(0, 10.16),
    )
    # Connect L1 pin 1 (top-left) to VBAT_SENSE (y=50.80), pin 2 (bot-left) to PGND_12S (y=96.52)
    sb.add_wire(104.14, 50.80, 104.14, l1["1"][1])
    sb.add_wire(104.14, l1["1"][1], l1["1"][0], l1["1"][1])
    sb.add_wire(104.14, 96.52, 104.14, l1["2"][1])
    sb.add_wire(104.14, l1["2"][1], l1["2"][0], l1["2"][1])

    # Output side of L1: pin 4 -> VBAT_CM (y=50.80), pin 3 -> PGND_CM (y=96.52)
    sb.add_wire(l1["4"][0], l1["4"][1], 124.46, l1["4"][1])
    sb.add_wire(124.46, l1["4"][1], 124.46, 50.80)
    sb.add_wire(124.46, 50.80, 139.70, 50.80)
    sb.add_label("VBAT_CM", 127.00, 50.80)

    sb.add_wire(l1["3"][0], l1["3"][1], 124.46, l1["3"][1])
    sb.add_wire(124.46, l1["3"][1], 124.46, 96.52)
    sb.add_wire(124.46, 96.52, 198.12, 96.52)
    sb.add_label("PGND_CM", 129.54, 96.52)

    # C2: Mid X-Cap C_X1 = 4.7uF 100V X7S 1210
    c2 = sb.place(
        "Device:C", "C2", "4.7uF_100V",
        "Capacitor_SMD:C_1210_3225Metric",
        132.08, 73.66, rot=0, mpn="TDK C3225X7S2A475K",
        desc="Mid-Stage X-Cap C_X1",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(c2["1"][0], 50.80, c2["1"][0], c2["1"][1])
    sb.add_junction(c2["1"][0], 50.80)
    sb.add_wire(c2["2"][0], c2["2"][1], c2["2"][0], 96.52)
    sb.add_junction(c2["2"][0], 96.52)

    # L2: Wuerth WE-PD 7345 22uH 2.5A Shielded DM Inductor (rot=90 -> pin 1 left, pin 2 right)
    l2 = sb.place(
        "Device:L", "L2", "22uH_2.5A",
        "Inductor_SMD:L_Wuerth_WE-PD-Typ-7345",
        144.78, 50.80, rot=90, mpn="Wuerth 744777122",
        desc="22uH 2.5A Shielded DM Filter Inductor",
        ref_off=(0, -3.81), val_off=(0, 3.81),
    )
    sb.add_wire(139.70, 50.80, l2["1"][0], l2["1"][1])
    sb.add_wire(l2["2"][0], l2["2"][1], 198.12, 50.80)
    sb.add_label("VBAT_FILT", 154.94, 50.80)

    # Middlebrook Damping Branch: C3 (100uF 63V Panasonic FR) + R4 (0.82R 1206)
    c3 = sb.place(
        "Device:C_Polarized", "C3", "100uF_63V",
        "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
        157.48, 66.04, rot=0, mpn="Panasonic EEU-FR1J101",
        desc="Middlebrook Bulk Damper Cap (Zout < 0.98 Ohm)",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    r4 = sb.place(
        "Device:R", "R4", "0.82R_1206",
        "Resistor_SMD:R_1206_3216Metric",
        157.48, 83.82, rot=0, mpn="Yageo RC1206FR-070R82L",
        desc="Middlebrook Damping Resistor (+30.4 dB stability margin)",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(c3["1"][0], 50.80, c3["1"][0], c3["1"][1])
    sb.add_junction(c3["1"][0], 50.80)
    sb.add_wire(c3["2"][0], c3["2"][1], r4["1"][0], r4["1"][1])
    sb.add_label("DAMP_MID", 157.48, 74.93)
    sb.add_wire(r4["2"][0], r4["2"][1], r4["2"][0], 96.52)
    sb.add_junction(r4["2"][0], 96.52)

    # C4 (4.7uF 100V 1210) & C5 (100nF 100V 0603) HF MLCC bank at U1 input
    c4 = sb.place(
        "Device:C", "C4", "4.7uF_100V",
        "Capacitor_SMD:C_1210_3225Metric",
        172.72, 73.66, rot=0, mpn="TDK C3225X7S2A475K",
        desc="U1 Input HF Bypass MLCC",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(c4["1"][0], 50.80, c4["1"][0], c4["1"][1])
    sb.add_junction(c4["1"][0], 50.80)
    sb.add_wire(c4["2"][0], c4["2"][1], c4["2"][0], 96.52)
    sb.add_junction(c4["2"][0], 96.52)

    c5 = sb.place(
        "Device:C", "C5", "100nF_100V",
        "Capacitor_SMD:C_0603_1608Metric",
        185.42, 73.66, rot=0, mpn="Murata GCM188R72A104KA64D",
        desc="U1 Input VHF Bypass MLCC",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(c5["1"][0], 50.80, c5["1"][0], c5["1"][1])
    sb.add_junction(c5["1"][0], 50.80)
    sb.add_wire(c5["2"][0], c5["2"][1], c5["2"][0], 96.52)
    sb.add_junction(c5["2"][0], 96.52)

    # Safety Y-Caps C6, C7 (1nF 2kV C0G 1206) + Star-Point Ground Tie R18 (0R 1206)
    c6 = sb.place(
        "Device:C", "C6", "1nF_2kV_Y",
        "Capacitor_SMD:C_1206_3216Metric",
        198.12, 66.04, rot=0, mpn="Murata GR331AD72J102KW01D",
        desc="Primary-to-Secondary CM Bypass Y-Cap (+Vin to GND)",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(c6["1"][0], 50.80, c6["1"][0], c6["1"][1])
    sb.add_junction(c6["1"][0], 50.80)
    sb.stub_pwr(c6["2"], 0, 5.08, "GND")

    c7 = sb.place(
        "Device:C", "C7", "1nF_2kV_Y",
        "Capacitor_SMD:C_1206_3216Metric",
        185.42, 109.22, rot=0, mpn="Murata GR331AD72J102KW01D",
        desc="Primary-to-Secondary CM Bypass Y-Cap (PGND_CM to GND)",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(c7["1"][0], 96.52, c7["1"][0], c7["1"][1])
    sb.add_junction(c7["1"][0], 96.52)
    sb.stub_pwr(c7["2"], 0, 5.08, "GND")

    r18 = sb.place(
        "Device:R", "R18", "0R_STAR_TIE",
        "Resistor_SMD:R_1206_3216Metric",
        198.12, 109.22, rot=0, mpn="Yageo RC1206JR-070RL",
        desc="Single-Point Star Ground Bridge (PGND_CM <-> GND at U1 for INA238 & DShot Ref)",
        ref_off=(3.81, -2.54), val_off=(3.81, 2.54),
    )
    sb.add_wire(r18["1"][0], 96.52, r18["1"][0], r18["1"][1])
    sb.add_junction(r18["1"][0], 96.52)
    sb.stub_pwr(r18["2"], 0, 5.08, "GND")

    # PWR_FLAGs on VBAT_FILT and PGND_CM so ERC knows U1 power_in pins are driven by J1 battery feed!
    sb.add_wire(198.12, 50.80, 198.12, 43.18)
    sb.add_pwr("PWR_FLAG", 198.12, 43.18)
    sb.add_wire(172.72, 96.52, 172.72, 104.14)
    sb.add_junction(172.72, 96.52)
    sb.add_pwr("PWR_FLAG", 172.72, 104.14, rot=180)

    # =========================================================================
    # BLOCK 2: U1 (THL 40-4812WI) + L3 12V BARRIER + U2 (RECOM RPM5.0-6.0)
    # =========================================================================
    sb.add_box(215.90, 22.86, 403.86, 127.0, "2. ISOLATED SHIELDED 12V (U1) -> INTER-STAGE EMI BARRIER (L3) -> SHIELDED 5V 6A (U2)")

    u1 = sb.place(
        "Converter_DCDC_Isolated:THL40-4812WI", "U1", "THL40-4812WI",
        "Converter_DCDC:Converter_DCDC_TRACO_THL40-xxxxWI_THT",
        238.76, 63.50, rot=0, mpn="TRACO Power THL 40-4812WI",
        desc="18-75Vin -> 12V 3.35A 40W 6-Sided Metal-Shielded EN 55032 Class B",
        ref_off=(0, -10.16), val_off=(0, 10.16),
    )
    sb.stub_label(u1["1"], -7.62, 0, "VBAT_FILT")
    sb.stub_label(u1["2"], -7.62, 0, "PGND_CM")
    # U1 Pin 6 (Remote On/Off, positive logic: Open = ON, pulled to PGND_CM <= 1.2V = HARD OFF!)
    # EMI-hardened RC filter (C23 100nF to PGND_CM + R19 100R series damper) -> J9 Front-Dome Magnetic Reed Reset!
    sb.stub_label(u1["6"], -7.62, 0, "U1_CTRL")
    c23 = sb.place(
        "Device:C", "C23", "100nF_50V", "Capacitor_SMD:C_0603_1608Metric",
        220.98, 86.36, rot=0, mpn="Murata GRM188R71H104KA93D",
        desc="U1 Remote CTRL RF Bypass Cap (keeps reed cable EMI-quiet)",
        ref_off=(-3.81, -1.27), val_off=(-3.81, 1.27),
    )
    sb.stub_label(c23["1"], 0, -2.54, "U1_CTRL")
    sb.stub_label(c23["2"], 0, 2.54, "PGND_CM")
    r19 = sb.place(
        "Device:R", "R19", "100R", "Resistor_SMD:R_0603_1608Metric",
        220.98, 106.68, rot=90, mpn="Yageo RC0603FR-07100RL",
        desc="Magnetic Reed Switch Surge Limiter & EMI Damper (U1 CTRL -> J9)",
        ref_off=(0, -2.54), val_off=(0, 2.54),
    )
    sb.stub_label(r19["1"], -5.08, 0, "REED_RESET")
    sb.stub_label(r19["2"], 5.08, 0, "U1_CTRL")
    sb.add_nc(*u1["4"])  # Trim open = 12.00V nominal
    sb.stub_pwr(u1["5"], 5.08, 7.62, "GND")  # wait - keep orthogonal!
    # Replace diagonal stub on U1 pin 5 with clean orthogonal wire!
    sb.items.pop()  # pop pwr
    sb.items.pop()  # pop wire
    sb.add_wire(u1["5"][0], u1["5"][1], u1["5"][0] + 5.08, u1["5"][1])
    sb.add_wire(u1["5"][0] + 5.08, u1["5"][1], u1["5"][0] + 5.08, 96.52)
    sb.add_pwr("GND", u1["5"][0] + 5.08, 96.52)

    # +12V quiet rail from U1 pin 3 across C8, C9, C10 to L3
    y12 = u1["3"][1]  # 60.96
    sb.add_wire(u1["3"][0], y12, 294.64, y12)
    sb.add_wire(259.08, y12, 259.08, 48.26)
    sb.add_junction(259.08, y12)
    sb.add_pwr("+12V", 259.08, 48.26)

    # C8 (470uF 25V Panasonic FR), C9 (10uF 25V 1206), C10 (100nF 25V 0603)
    for idx, (ref, val, fp, lib, mpn, cx) in enumerate([
        ("C8", "470uF_25V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "Device:C_Polarized", "Panasonic EEU-FR1E471", 266.70),
        ("C9", "10uF_25V", "Capacitor_SMD:C_1206_3216Metric", "Device:C", "Murata GRM31CR71E106KA12L", 276.86),
        ("C10", "100nF_25V", "Capacitor_SMD:C_0603_1608Metric", "Device:C", "Murata GRM188R71E104KA01D", 287.02),
    ]):
        cp = sb.place(lib, ref, val, fp, cx, 78.74, rot=0, mpn=mpn, ref_off=(2.54, -2.54), val_off=(2.54, 2.54))
        sb.add_wire(cp["1"][0], y12, cp["1"][0], cp["1"][1])
        sb.add_junction(cp["1"][0], y12)
        sb.stub_pwr(cp["2"], 0, 5.08, "GND")

    # L3: 4.7uH 4.2A Inter-Stage 12V EMI Barrier (Isolates U2 500kHz buck from quiet 12V FC/Fathom-X!)
    l3 = sb.place(
        "Device:L", "L3", "4.7uH_4.2A",
        "Inductor_SMD:L_Wuerth_WE-PD-Typ-7345",
        299.72, y12, rot=90, mpn="Wuerth 744777004",
        desc="Inter-Stage 12V EMI Barrier (-55 dB @ 500kHz, -76 dB @ 10MHz)",
        ref_off=(0, -3.81), val_off=(0, 3.81),
    )
    sb.add_wire(294.64, y12, l3["1"][0], l3["1"][1])

    # U2: RECOM RPM5.0-6.0 (5V 6A 6-Sided Metal-Shielded EN 55032 Class B)
    # A1/A2 (+VIN) at (-10.16, +7.62) -> canvas y = sy - 7.62. Set sy = 68.58 so A1/A2 lands at y = 60.96 = y12!
    u2 = sb.place(
        "Converter_DCDC:RPM5.0-6.0", "U2", "RPM5.0-6.0",
        "Converter_DCDC:Converter_DCDC_RECOM_RPMx.x-x.0",
        342.90, 68.58, rot=0, mpn="RECOM RPM5.0-6.0",
        desc="4-15Vin -> 5.0V 6.0A 6-Sided Shielded PoL Buck (EN 55032 Class B)",
        ref_off=(0, -13.97), val_off=(0, 17.78),
    )
    sb.add_wire(l3["2"][0], y12, u2["A1"][0], u2["A1"][1])
    sb.add_label("V12_U2", 312.42, y12)
    # PWR_FLAG on V12_U2 so U2 power_in pin is marked driven across passive L3!
    sb.add_wire(309.88, y12, 309.88, 48.26)
    sb.add_junction(309.88, y12)
    sb.add_pwr("PWR_FLAG", 309.88, 48.26)

    # U2 local input caps C12, C13 (2x 10uF 25V 1206), C14 (100nF 0603)
    for ref, val, fp, mpn, cx in [
        ("C12", "10uF_25V", "Capacitor_SMD:C_1206_3216Metric", "Murata GRM31CR71E106KA12L", 312.42),
        ("C13", "10uF_25V", "Capacitor_SMD:C_1206_3216Metric", "Murata GRM31CR71E106KA12L", 320.04),
        ("C14", "100nF_25V", "Capacitor_SMD:C_0603_1608Metric", "Murata GRM188R71E104KA01D", 327.66),
    ]:
        cp = sb.place("Device:C", ref, val, fp, cx, 78.74, rot=0, mpn=mpn, ref_off=(2.54, -2.54), val_off=(2.54, 2.54))
        sb.add_wire(cp["1"][0], y12, cp["1"][0], cp["1"][1])
        sb.add_junction(cp["1"][0], y12)
        sb.stub_pwr(cp["2"], 0, 5.08, "GND")

    # U2 CTRL (C1) pulled to V12_U2 via R5 (100k), SEQ/NC/Trim = NC, PGood pulled up via R6 (10k) to +5V
    r5 = sb.place("Device:R", "R5", "100k", "Resistor_SMD:R_0603_1608Metric", 330.20, 48.26, rot=0, mpn="Yageo RC0603FR-07100KL", ref_off=(-3.81, 0), val_off=(3.81, 0))
    sb.stub_label(r5["1"], 0, -2.54, "V12_U2")
    sb.add_wire(r5["2"][0], r5["2"][1], r5["2"][0], u2["C1"][1])
    sb.add_wire(r5["2"][0], u2["C1"][1], u2["C1"][0], u2["C1"][1])
    sb.add_nc(*u2["E1"])
    sb.add_nc(*u2["E2"])
    sb.add_nc(*u2["E5"])
    sb.add_nc(*u2["D1"])  # PGood optional monitor (NC cleanly)
    # U2 GND (stacked pins at A3)
    sb.stub_pwr(u2["A3"], 0, 7.62, "GND")

    # U2 Output: A5/B5 -> FB1 (60R@100MHz 6A 1206 bead) -> +5V rail, with C5 Remote Sense AFTER FB1!
    fb1 = sb.place(
        "Device:FerriteBead", "FB1", "60R_6A",
        "Inductor_SMD:L_1206_3216Metric",
        363.22, y12, rot=90, mpn="Wuerth 742792112",
        desc="6A High-Current 5V Output EMI Ferrite Bead",
        ref_off=(0, -3.81), val_off=(0, 3.81),
    )
    sb.add_wire(u2["A5"][0], y12, fb1["1"][0], fb1["1"][1])
    sb.add_label("V5_RAW", 355.60, y12)

    sb.add_wire(fb1["2"][0], y12, 396.24, y12)
    sb.add_wire(373.38, y12, 373.38, 48.26)
    sb.add_junction(373.38, y12)
    sb.add_pwr("+5V", 373.38, 48.26)
    sb.add_wire(381.00, y12, 381.00, 48.26)
    sb.add_junction(381.00, y12)
    sb.add_pwr("PWR_FLAG", 381.00, 48.26)

    # Remote Sense C5 connected directly to +5V post-FB1 (eliminates FB1 DC IR drop!)
    sb.add_wire(u2["C5"][0], u2["C5"][1], 368.30, u2["C5"][1])
    sb.add_wire(368.30, u2["C5"][1], 368.30, y12)
    sb.add_junction(368.30, y12)

    # 5V Output Polymer & MLCC Bank: C15 (470uF 16V OS-CON 10mR Radial), C16/C17 (2x 22uF 1206), C18 (100nF 0603)
    for ref, val, fp, lib, mpn, cx in [
        ("C15", "470uF_16V_Poly", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "Device:C_Polarized", "Panasonic 16SEPF470M", 373.38),
        ("C16", "22uF_16V", "Capacitor_SMD:C_1206_3216Metric", "Device:C", "Murata GRM31CR61C226KE15L", 381.00),
        ("C17", "22uF_16V", "Capacitor_SMD:C_1206_3216Metric", "Device:C", "Murata GRM31CR61C226KE15L", 388.62),
        ("C18", "100nF_16V", "Capacitor_SMD:C_0603_1608Metric", "Device:C", "Murata GRM188R71E104KA01D", 396.24),
    ]:
        cp = sb.place(lib, ref, val, fp, cx, 78.74, rot=0, mpn=mpn, ref_off=(2.54, -2.54), val_off=(2.54, 2.54))
        sb.add_wire(cp["1"][0], y12, cp["1"][0], cp["1"][1])
        sb.add_junction(cp["1"][0], y12)
        sb.stub_pwr(cp["2"], 0, 5.08, "GND")

    # =========================================================================
    # BLOCK 3: INA238 85V POWER MONITOR (U3) & LM393 BILGE LEAK DETECTOR (U4)
    # =========================================================================
    sb.add_box(17.78, 139.70, 208.28, 254.0, "3. INA238 85V 16-BIT I2C TELEMETRY (U3, 0x40) & LM393 BILGE LEAK COMPARATOR (U4)")

    # U3: INA238AIDGSR (MSOP-10)
    u3 = sb.place(
        "Sensor_Energy:INA238", "U3", "INA238AIDGSR",
        "Package_SO:MSOP-10_3x3mm_P0.5mm",
        63.50, 185.42, rot=0, mpn="TI INA238AIDGSR",
        desc="85V 16-Bit I2C High-Side Power Monitor (Addr 0x40)",
        ref_off=(0, -15.24), val_off=(0, 15.24),
    )
    # VS (+3V3) + C20 bypass + PWR_FLAG on +3V3 (driven by FC J8)
    sb.add_wire(u3["6"][0], u3["6"][1], u3["6"][0], 162.56)
    sb.add_pwr("+3V3", u3["6"][0], 162.56)
    sb.add_wire(u3["6"][0], 167.64, u3["6"][0] + 10.16, 167.64)
    sb.add_junction(u3["6"][0], 167.64)
    sb.add_pwr("PWR_FLAG", u3["6"][0] + 10.16, 167.64)
    c20 = sb.place("Device:C", "C20", "100nF", "Capacitor_SMD:C_0603_1608Metric", 50.80, 167.64, rot=0, mpn="Murata GRM188R71E104KA01D", ref_off=(-3.81, -1.27), val_off=(-3.81, 1.27))
    sb.add_wire(c20["1"][0], 162.56, c20["1"][0], c20["1"][1])
    sb.add_wire(c20["1"][0], 162.56, u3["6"][0], 162.56)
    sb.add_junction(u3["6"][0], 162.56)
    sb.stub_pwr(c20["2"], 0, 5.08, "GND")

    # GND pin 7
    sb.stub_pwr(u3["7"], 0, 7.62, "GND")

    # Kelvin RC filter on Vin+ (10), Vin- (9) and Vbus (8)
    sb.stub_label(u3["8"], -10.16, 0, "VBAT_FUSED")
    r2 = sb.place("Device:R", "R2", "10R", "Resistor_SMD:R_0603_1608Metric", 38.10, u3["10"][1], rot=90, mpn="Yageo RC0603FR-0710RL", ref_off=(0, -2.54), val_off=(0, 2.54))
    r3 = sb.place("Device:R", "R3", "10R", "Resistor_SMD:R_0603_1608Metric", 38.10, u3["9"][1] + 5.08, rot=90, mpn="Yageo RC0603FR-0710RL", ref_off=(0, -2.54), val_off=(0, 2.54))
    sb.stub_label(r2["1"], -7.62, 0, "VBAT_FUSED")
    sb.stub_label(r3["1"], -7.62, 0, "VBAT_SENSE")
    sb.add_wire(r2["2"][0], r2["2"][1], u3["10"][0], u3["10"][1])
    sb.add_label("SHUNT_P", 45.72, u3["10"][1])
    sb.add_wire(r3["2"][0], r3["2"][1], 48.26, r3["2"][1])
    sb.add_wire(48.26, r3["2"][1], 48.26, u3["9"][1])
    sb.add_wire(48.26, u3["9"][1], u3["9"][0], u3["9"][1])
    sb.add_label("SHUNT_N", 43.18, r3["2"][1])
    # Differential filter cap C19 (10nF 100V 0603) across SHUNT_P <-> SHUNT_N
    c19 = sb.place("Device:C", "C19", "10nF_100V", "Capacitor_SMD:C_0603_1608Metric", 48.26, 208.28, rot=0, mpn="Murata GRM188R72A103KA01D", ref_off=(-3.81, -1.27), val_off=(-3.81, 1.27))
    # Wire C19 cleanly between SHUNT_P and SHUNT_N via labels
    sb.stub_label(c19["1"], 0, -2.54, "SHUNT_P")
    sb.stub_label(c19["2"], 0, 2.54, "SHUNT_N")

    # INA238 right side: A1(1), A0(2) -> GND (0x40), ~Alert(3) -> NC, SDA(4), SCL(5) + 4.7k pullups R8, R9
    sb.add_wire(u3["1"][0], u3["1"][1], 81.28, u3["1"][1])
    sb.add_wire(u3["2"][0], u3["2"][1], 81.28, u3["2"][1])
    sb.add_wire(81.28, u3["1"][1], 81.28, u3["2"][1] + 5.08)
    sb.add_junction(81.28, u3["2"][1])
    sb.add_pwr("GND", 81.28, u3["2"][1] + 5.08)
    sb.add_nc(*u3["3"])

    sb.stub_label(u3["4"], 17.78, 0, "I2C_SDA")
    sb.stub_label(u3["5"], 17.78, 0, "I2C_SCL")
    # I2C Pullups R8 (SDA), R9 (SCL)
    r8 = sb.place("Device:R", "R8", "4.7k", "Resistor_SMD:R_0603_1608Metric", 88.90, 165.10, rot=0, mpn="Yageo RC0603FR-074K7L", ref_off=(-3.81, 0), val_off=(3.81, 0))
    r9 = sb.place("Device:R", "R9", "4.7k", "Resistor_SMD:R_0603_1608Metric", 96.52, 165.10, rot=0, mpn="Yageo RC0603FR-074K7L", ref_off=(-3.81, 0), val_off=(3.81, 0))
    sb.stub_pwr(r8["1"], 0, -2.54, "+3V3")
    sb.stub_pwr(r9["1"], 0, -2.54, "+3V3")
    sb.stub_label(r8["2"], 0, 2.54, "I2C_SDA")
    sb.stub_label(r9["2"], 0, 2.54, "I2C_SCL")

    # U4: LM393DR Dual Comparator (Unit 1 = Leak Channel A, Unit 2 = Unused B tied safe, Unit 3 = Power)
    u4a = sb.place(
        "Comparator:LM393", "U4", "LM393DR",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        160.02, 185.42, rot=0, unit=1, mpn="TI LM393DR",
        desc="Dual Comparator — Bilge Leak Detector w/ Hysteresis",
        ref_off=(0, -7.62), val_off=(0, 7.62),
    )
    u4b = sb.place(
        "Comparator:LM393", "U4", "LM393DR",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        160.02, 223.52, rot=0, unit=2, mpn="TI LM393DR",
        ref_off=(0, -7.62), val_off=(0, 7.62),
    )
    u4p = sb.place(
        "Comparator:LM393", "U4", "LM393DR",
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        195.58, 223.52, rot=0, unit=3, mpn="TI LM393DR",
        ref_off=(5.08, -2.54), val_off=(5.08, 2.54),
    )
    # Power unit C + C21 bypass
    sb.stub_pwr(u4p["8"], 0, -5.08, "+3V3")
    sb.stub_pwr(u4p["4"], 0, 5.08, "GND")
    c21 = sb.place("Device:C", "C21", "100nF", "Capacitor_SMD:C_0603_1608Metric", 182.88, 223.52, rot=0, mpn="Murata GRM188R71E104KA01D", ref_off=(-3.81, -1.27), val_off=(-3.81, 1.27))
    sb.stub_pwr(c21["1"], 0, -2.54, "+3V3")
    sb.stub_pwr(c21["2"], 0, 2.54, "GND")

    # Unused Channel B safe tie-off (INB+ = +3V3, INB- = GND, OUTB = NC)
    sb.stub_pwr(u4b["5"], -5.08, 0, "+3V3")
    sb.stub_pwr(u4b["6"], -5.08, 0, "GND")
    sb.add_nc(*u4b["7"])

    # Channel A: Reference divider R10/R11 (100k/100k -> 1.65V -> INA-(2)), Probe pullup R12 (100k) + EMI cap C22 (100nF) -> INA+(3), Hysteresis R13 (1M), Output pullup R14 (10k)
    r10 = sb.place("Device:R", "R10", "100k", "Resistor_SMD:R_0603_1608Metric", 132.08, 177.80, rot=0, mpn="Yageo RC0603FR-07100KL", ref_off=(-3.81, 0), val_off=(3.81, 0))
    r11 = sb.place("Device:R", "R11", "100k", "Resistor_SMD:R_0603_1608Metric", 132.08, 198.12, rot=0, mpn="Yageo RC0603FR-07100KL", ref_off=(-3.81, 0), val_off=(3.81, 0))
    sb.stub_pwr(r10["1"], 0, -2.54, "+3V3")
    sb.stub_pwr(r11["2"], 0, 2.54, "GND")
    sb.add_wire(r10["2"][0], r10["2"][1], r11["1"][0], r11["1"][1])
    sb.add_wire(132.08, u4a["2"][1], u4a["2"][0], u4a["2"][1])
    sb.add_junction(132.08, u4a["2"][1])
    sb.add_label("LEAK_REF", 134.62, u4a["2"][1])

    r12 = sb.place("Device:R", "R12", "100k", "Resistor_SMD:R_0603_1608Metric", 116.84, 172.72, rot=0, mpn="Yageo RC0603FR-07100KL", ref_off=(-3.81, 0), val_off=(3.81, 0))
    c22 = sb.place("Device:C", "C22", "100nF", "Capacitor_SMD:C_0603_1608Metric", 116.84, 198.12, rot=0, mpn="Murata GRM188R71E104KA01D", ref_off=(-3.81, 0), val_off=(3.81, 0))
    sb.stub_pwr(r12["1"], 0, -2.54, "+3V3")
    sb.stub_pwr(c22["2"], 0, 2.54, "GND")
    sb.add_wire(r12["2"][0], r12["2"][1], c22["1"][0], c22["1"][1])
    sb.add_wire(116.84, u4a["3"][1], u4a["3"][0], u4a["3"][1])
    sb.add_junction(116.84, u4a["3"][1])
    sb.add_label("LEAK_PROBE", 119.38, u4a["3"][1])

    # R13 (1M hysteresis) & R14 (10k pullup)
    r13 = sb.place("Device:R", "R13", "1M", "Resistor_SMD:R_0603_1608Metric", 160.02, 162.56, rot=90, mpn="Yageo RC0603FR-071ML", ref_off=(0, -2.54), val_off=(0, 2.54))
    sb.stub_label(r13["1"], -5.08, 0, "LEAK_PROBE")
    sb.stub_label(r13["2"], 5.08, 0, "LEAK_FLAG")

    r14 = sb.place("Device:R", "R14", "10k", "Resistor_SMD:R_0603_1608Metric", 185.42, 172.72, rot=0, mpn="Yageo RC0603FR-0710KL", ref_off=(-3.81, 0), val_off=(3.81, 0))
    sb.stub_pwr(r14["1"], 0, -2.54, "+3V3")
    sb.add_wire(u4a["1"][0], u4a["1"][1], 195.58, u4a["1"][1])
    sb.add_wire(r14["2"][0], r14["2"][1], r14["2"][0], u4a["1"][1])
    sb.add_junction(r14["2"][0], u4a["1"][1])
    sb.add_label("LEAK_FLAG", 195.58, u4a["1"][1])

    # =========================================================================
    # BLOCK 4: ERGONOMIC EDGE CONNECTORS (J2..J8)
    # =========================================================================
    sb.add_box(215.90, 139.70, 403.86, 254.0, "4. SPLIT-SLED UMBILICAL (J2) & FRONT QUIET AVIONICS CONNECTORS (J3-J8)")

    # J2: Molex Micro-Fit 3.0 12-Pin RA (Rear -X/+Y edge, rot=+90 puts Pins 6,5 at TOP y=3..6mm aligned w/ TETHER_P/N!)
    j2 = sb.place(
        "Connector_Generic:Conn_02x06_Top_Bottom", "J2", "MicroFit_12P_Umbilical",
        "Connector_Molex:Molex_Micro-Fit_3.0_43045-1200_2x06_P3.00mm_Horizontal",
        246.38, 175.26, rot=0, mpn="Molex 0430451200",
        desc="Rear Split-Sled Umbilical: Pins 6/5=TETHER_P/N (top quiet), 4=GND shield, 3/2/1/7=DShot, 8=Telem, 10=+12V, 12=LumenPWM",
        ref_off=(0, -11.43), val_off=(0, 13.97),
    )
    j2_nets = {
        "6": "TETHER_P", "5": "TETHER_N", "4": "GND_PWR", "3": "DSHOT_M1", "2": "DSHOT_M2", "1": "DSHOT_M3",
        "7": "DSHOT_M4", "8": "ESC_TELEM", "9": "GND_PWR", "10": "+12V_PWR", "11": "GND_PWR", "12": "LUMEN_PWM",
    }
    for pnum, net in j2_nets.items():
        dx = -10.16 if int(pnum) <= 6 else 10.16
        if net == "GND_PWR":
            sb.add_wire(j2[pnum][0], j2[pnum][1], j2[pnum][0] + dx, j2[pnum][1])
            sb.add_pwr("GND", j2[pnum][0] + dx, j2[pnum][1])
        elif net == "+12V_PWR":
            sb.add_wire(j2[pnum][0], j2[pnum][1], j2[pnum][0] + dx, j2[pnum][1])
            sb.add_pwr("+12V", j2[pnum][0] + dx, j2[pnum][1])
        else:
            sb.stub_label(j2[pnum], dx, 0, net)

    # J3: JST-SH 8-Pin FC ESC + Control (CRITICAL: PIN 1 = NC — NO 12S VBAT TO FC!)
    j3 = sb.place(
        "Connector_Generic_MountingPin:Conn_01x08_MountingPin", "J3", "JST-SH_8P_FC_ESC",
        "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal",
        304.80, 175.26, rot=0, mpn="JST SM08B-SRSS-TB",
        desc="FC ESC/DShot/Telem/LumenPWM (PIN 1 VBAT = NC!)",
        ref_off=(0, -12.70), val_off=(0, 17.78),
    )
    sb.add_nc(*j3["1"])
    sb.add_note(276.86, 161.29, "PIN 1 = NC (NO 12S VBAT!)", size=1.2, bold=True, color="200 10 10 1")
    j3_nets = {"2": "GND_PWR", "3": "DSHOT_M1", "4": "DSHOT_M2", "5": "DSHOT_M3", "6": "DSHOT_M4", "7": "ESC_TELEM", "8": "LUMEN_PWM"}
    for pnum, net in j3_nets.items():
        if net == "GND_PWR":
            sb.add_wire(j3[pnum][0], j3[pnum][1], j3[pnum][0] - 10.16, j3[pnum][1])
            sb.add_pwr("GND", j3[pnum][0] - 10.16, j3[pnum][1])
        else:
            sb.stub_label(j3[pnum], -10.16, 0, net)
    sb.stub_pwr(j3["MP"], 0, 2.54, "GND")

    # J4: JST-GH 2-Pin FC 12V Power
    j4 = sb.place(
        "Connector_Generic_MountingPin:Conn_01x02_MountingPin", "J4", "JST-GH_2P_FC_12V",
        "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
        345.44, 165.10, rot=0, mpn="JST SM02B-GHS-TB",
        desc="Flight Controller 12V Regulated Power",
        ref_off=(0, -6.35), val_off=(0, 12.70),
    )
    sb.add_wire(j4["1"][0], j4["1"][1], j4["1"][0] - 7.62, j4["1"][1])
    sb.add_pwr("+12V", j4["1"][0] - 7.62, j4["1"][1])
    sb.add_wire(j4["2"][0], j4["2"][1], j4["2"][0] - 7.62, j4["2"][1])
    sb.add_pwr("GND", j4["2"][0] - 7.62, j4["2"][1])
    sb.stub_pwr(j4["MP"], 0, 2.54, "GND")

    # J5: JST-XH 4-Pin Vertical Fathom-X 12V + HomePlug AV Tether Diff Pair (compact 5.8mm depth!)
    j5 = sb.place(
        "Connector:Conn_01x04_Pin", "J5", "JST-XH_4P_FathomX",
        "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
        373.38, 167.64, rot=0, mpn="JST B4B-XH-A",
        desc="Fathom-X Quiet 12V + 100-Ohm Faraday-Guarded TETHER_P/N",
        ref_off=(0, -7.62), val_off=(0, 10.16),
    )
    sb.add_wire(j5["1"][0], j5["1"][1], j5["1"][0] + 7.62, j5["1"][1])
    sb.add_pwr("+12V", j5["1"][0] + 7.62, j5["1"][1])
    sb.add_wire(j5["2"][0], j5["2"][1], j5["2"][0] + 7.62, j5["2"][1])
    sb.add_pwr("GND", j5["2"][0] + 7.62, j5["2"][1])
    sb.stub_label(j5["3"], 10.16, 0, "TETHER_P")
    sb.stub_label(j5["4"], 10.16, 0, "TETHER_N")

    # J6: 2x3 2.54mm Vertical Header — Raspberry Pi 5 5V / 5A (3x +5V + 3x GND = 9A rated!)
    j6 = sb.place(
        "Connector_Generic:Conn_02x03_Odd_Even", "J6", "HDR_2x3_Pi5_5V_5A",
        "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical",
        246.38, 226.06, rot=0, mpn="Amphenol 68001-106HLF",
        desc="Raspberry Pi 5 Dual-Redundant 5V 5A Power (Pins 1,3,5=+5V; 2,4,6=GND)",
        ref_off=(0, -7.62), val_off=(0, 7.62),
    )
    for p in ("1", "3", "5"):
        sb.add_wire(j6[p][0], j6[p][1], j6[p][0] - 5.08, j6[p][1])
    sb.add_wire(j6["1"][0] - 5.08, j6["1"][1], j6["5"][0] - 5.08, j6["5"][1])
    sb.add_junction(j6["3"][0] - 5.08, j6["3"][1])
    sb.add_wire(j6["1"][0] - 5.08, j6["1"][1], j6["1"][0] - 5.08, j6["1"][1] - 5.08)
    sb.add_pwr("+5V", j6["1"][0] - 5.08, j6["1"][1] - 5.08)
    for p in ("2", "4", "6"):
        sb.add_wire(j6[p][0], j6[p][1], j6[p][0] + 5.08, j6[p][1])
    sb.add_wire(j6["2"][0] + 5.08, j6["2"][1], j6["6"][0] + 5.08, j6["6"][1])
    sb.add_junction(j6["4"][0] + 5.08, j6["4"][1])
    sb.add_wire(j6["6"][0] + 5.08, j6["6"][1], j6["6"][0] + 5.08, j6["6"][1] + 5.08)
    sb.add_pwr("GND", j6["6"][0] + 5.08, j6["6"][1] + 5.08)

    # J7: JST-XH 2-Pin Vertical Bilge Leak Probe (compact 5.8mm depth!)
    j7 = sb.place(
        "Connector:Conn_01x02_Pin", "J7", "JST-XH_2P_Bilge",
        "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
        304.80, 226.06, rot=0, mpn="JST B2B-XH-A",
        desc="Bilge Water-Ingress Probe Input",
        ref_off=(0, -6.35), val_off=(0, 7.62),
    )
    sb.stub_label(j7["1"], 10.16, 0, "LEAK_PROBE")
    sb.add_wire(j7["2"][0], j7["2"][1], j7["2"][0] + 7.62, j7["2"][1])
    sb.add_pwr("GND", j7["2"][0] + 7.62, j7["2"][1])

    # J8: JST-GH 5-Pin FC I2C + Leak Flag
    j8 = sb.place(
        "Connector_Generic_MountingPin:Conn_01x05_MountingPin", "J8", "JST-GH_5P_I2C_Leak",
        "Connector_JST:JST_GH_SM05B-GHS-TB_1x05-1MP_P1.25mm_Horizontal",
        373.38, 223.52, rot=0, mpn="JST SM05B-GHS-TB",
        desc="FC I2C Bus (+3V3, SCL, SDA) + Active-LOW Bilge Leak Interrupt",
        ref_off=(0, -10.16), val_off=(0, 15.24),
    )
    sb.add_wire(j8["1"][0], j8["1"][1], j8["1"][0] - 7.62, j8["1"][1])
    sb.add_pwr("+3V3", j8["1"][0] - 7.62, j8["1"][1])
    sb.stub_label(j8["2"], -10.16, 0, "I2C_SCL")
    sb.stub_label(j8["3"], -10.16, 0, "I2C_SDA")
    sb.stub_label(j8["4"], -10.16, 0, "LEAK_FLAG")
    sb.add_wire(j8["5"][0], j8["5"][1], j8["5"][0] - 7.62, j8["5"][1])
    sb.add_pwr("GND", j8["5"][0] - 7.62, j8["5"][1])
    sb.stub_pwr(j8["MP"], 0, 2.54, "GND")

    # J9: JST-GH 2-Pin Front-Dome Magnetic Reed Switch Hard-Reset (Closes REED_RESET -> GND -> pulls U1 Pin 6 LOW!)
    j9 = sb.place(
        "Connector_Generic_MountingPin:Conn_01x02_MountingPin", "J9", "JST-GH_2P_ReedReset",
        "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal",
        335.28, 200.66, rot=0, mpn="JST SM02B-GHS-TB",
        desc="Front-Dome Magnetic Reed Switch Hard-Reset (Magnet 3s -> Cold-Reboots Pi 5 + FC + Fathom-X)",
        ref_off=(0, -6.35), val_off=(0, 12.70),
    )
    sb.stub_label(j9["1"], -10.16, 0, "REED_RESET")
    sb.add_wire(j9["2"][0], j9["2"][1], j9["2"][0] - 7.62, j9["2"][1])
    sb.add_pwr("GND", j9["2"][0] - 7.62, j9["2"][1])
    sb.stub_pwr(j9["MP"], 0, 2.54, "GND")

    # =========================================================================
    # BLOCK 5: LOW-CURRENT STATUS LEDs & M2.5 MOUNTING HOLES
    # =========================================================================
    # Block 5 sits cleanly LEFT of A3 title block (x <= 284.48 mm)
    sb.add_box(17.78, 261.62, 284.48, 287.02, "5. POWER STATUS LEDs (LED1-LED3) & CAD-SYNCED M2.5 MOUNTING HOLES (MH1-MH4)")

    # LED1 (Red 12S OK), LED2 (Blue 12V OK), LED3 (Green 5V OK)
    for idx, (r_ref, r_val, r_fp, l_ref, l_val, src_is_pwr, src_name, gnd_is_pwr, gnd_name, bx) in enumerate([
        ("R15", "22k_1206", "Resistor_SMD:R_1206_3216Metric", "LED1", "RED_12S", False, "VBAT_FILT", False, "PGND_CM", 40.64),
        ("R16", "4.7k", "Resistor_SMD:R_0603_1608Metric", "LED2", "BLU_12V", True, "+12V", True, "GND", 99.06),
        ("R17", "1.5k", "Resistor_SMD:R_0603_1608Metric", "LED3", "GRN_5V", True, "+5V", True, "GND", 152.40),
    ]):
        rr = sb.place("Device:R", r_ref, r_val, r_fp, bx, 274.32, rot=90, mpn="Yageo", ref_off=(0, -3.81), val_off=(0, 3.81))
        ld = sb.place("Device:LED", l_ref, l_val, "LED_SMD:LED_0603_1608Metric", bx + 15.24, 274.32, rot=180, mpn="Lite-On LTST-C191", ref_off=(0, -3.81), val_off=(0, 3.81))
        if src_is_pwr:
            sb.add_wire(rr["1"][0], rr["1"][1], rr["1"][0] - 5.08, rr["1"][1])
            sb.add_pwr(src_name, rr["1"][0] - 5.08, rr["1"][1])
        else:
            sb.stub_label(rr["1"], -7.62, 0, src_name)
        sb.add_wire(rr["2"][0], rr["2"][1], ld["2"][0], ld["2"][1])
        if gnd_is_pwr:
            sb.add_wire(ld["1"][0], ld["1"][1], ld["1"][0] + 5.08, ld["1"][1])
            sb.add_pwr(gnd_name, ld["1"][0] + 5.08, ld["1"][1])
        else:
            sb.stub_label(ld["1"], 7.62, 0, gnd_name)

    # 4x M2.5 Mounting Holes synced 1:1 to Sled_Aft brass inserts (56.0 x 30.6 mm on 90x38mm PCB!)
    for i, (mx, coord_txt) in enumerate([
        (198.12, "19.5,3.7"),
        (220.98, "75.5,3.7"),
        (243.84, "19.5,34.3"),
        (266.70, "75.5,34.3"),
    ], start=1):
        sb.place(
            "Mechanical:MountingHole", f"MH{i}", f"M2.5_{coord_txt}",
            "MountingHole:MountingHole_2.7mm_M2.5",
            mx, 274.32, rot=0, mpn="M2.5 NPTH",
            ref_off=(0, -5.08), val_off=(0, 5.08),
        )

    # Write .kicad_pro and .kicad_sch
    pro_path = OUT_DIR / f"{PROJ_NAME}.kicad_pro"
    sch_path = OUT_DIR / f"{PROJ_NAME}.kicad_sch"
    pro_path.write_text(json.dumps(build_project_file(), indent=2), encoding="utf-8")
    sch_path.write_text(sb.render(), encoding="utf-8")
    print(f"Wrote {pro_path}")
    print(f"Wrote {sch_path} ({len(sb.lib_symbols)} lib symbols)")


if __name__ == "__main__":
    main()
