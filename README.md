# Squid

<img src="docs/img/squid.webp" alt="An underwater vehicle with four ducted thrusters and a clear dome" width="420" align="right">

A fast underwater camera vehicle on a tether, designed to dive to 40 m.

**Status: designed and ready to order. Not built yet**, so every number here is calculated.

- **Size:** 960 mm long, 296 mm across, 13.6 kg
- **Thrust:** four ducted propellers, printed in 316L steel
- **Speed:** 4.3 to 4.7 m/s expected with 15 m of tether out
- **Tightest margin:** the foam, at about twice its 40 m depth

![Water flowing past the hull](docs/img/flow.webp)

## Where things are

| Folder | What's in it |
| :--- | :--- |
| `docs/` | [Build manual](docs/SQUID_V9_9_BUILD_MANUAL.md), with pictures and wiring |
| `manufacturing/` | [Order checklist](manufacturing/ORDER_CHECKLIST_V9_9.md), parts list, print files, sheet metal, propellers, board files |
| `cad/` | SolidCraft files. Start with `asm_squid_rov.sc` |
| `electronics/` | The power board, in KiCad |
| `firmware/`, `sim/` | ArduSub setup and simulations |
| `reports/` | [What was checked](reports/SQUID_V9_9_PREORDER_VERIFICATION.md) |

Working on it with an AI agent? Point it at [HANDOFF.md](HANDOFF.md) and [PROJECT_STATE.md](PROJECT_STATE.md). The checks and CAD tools come from [Veriment](https://github.com/GoldenSpamfish/VeriMent).
