# DSP-32

A USB-C phone dongle: ESP32-S3 (UAC2, DSP, Wi-Fi OTA, BLE app control) driving two CS43131 DAC/amps in
dual-mono, with 3.5 mm single-ended and 4.4 mm balanced outputs.

| Path | What |
| --- | --- |
| `docs/spec.md` | Hardware design spec: decisions, power tree, layout rules, sim results, BOM, risks |
| `HANDOFF.md` | Current state, open decisions, next steps, how to regenerate |
| `schematic/` | KiCad 7 project: schematic sheets, `esp32-dongle.kicad_pcb` (placed, not routed), rules |
| `schematic/tools/` | Python generators: `design.py` (circuit), `schgen.py`, `verify.py`, `bom.py`, `pcbgen.py`, `pcbcheck.py` |
| `schematic/out/` | Schematic PDF, netlist, BOM, DRC report, floorplan PNG, STEP model |
| `sim/` | ngspice decks (hot-plug, power sequencing, filters, I2C, output impedance) and the noise budget |
| `datasheets/fetch.sh` | Downloads the vendor datasheets the design was checked against |

Status: rev 4 (rev A board), schematic complete, board placed, routing next.
