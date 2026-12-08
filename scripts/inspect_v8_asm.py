"""Inspect V8 Assembly interferences, Part 03 bodies, and exact pour-foam/hull volumes."""

from pathlib import Path
from antigravity_cad import sc_client as SC

ROOT = Path(r"C:\Users\RYAN-PERSONAL\Engineering\Squid")
ASM = ROOT / "cad" / "asm_squid_rov.sc"
P03 = ROOT / "cad" / "parts" / "03_dorsal_light_cowl.sc"

r = SC.run_script([SC.cmd("inspect.interference")], in_file=ASM, results=True, timeout=240)[0]
print(f"INTERFERENCE COUNT: {r['count']}")
for i, x in enumerate(r["interferences"], start=1):
    print(f"  {i}. {x['a']} <-> {x['b']} | vol={x['volume_mm3']:.1f} mm3 | bbox={x['bbox']}")

ev3 = SC.eval_design(P03)
print("\nPART 03 BODIES:")
for b in ev3["bodies"]:
    print(f"  {b['name']:24s}: vol={b['volume_mm3']/1000:.2f} cm3 | bbox={b['bbox']}")
