"""ESP32-S3 dongle DAC/DSP - rev A schematic description.

Pin numbers and passive values come from the datasheets in ../../datasheets:
  CS43131 DS1155F2 (Fig. 2-1, Table 1-1, Table 3-2, Table 4-12, Sec. 4.2.3 mono mode)
  ESP32-S3 datasheet v2.2 (Tables 2-11, 2-14, 3-1, 3-3, 3-4, 5-2, 5-4)
  TPS62840 SLVSEC6D (pin table, Table 1 VSET, Table 3 L/C)
  TPS7A20 SBVS338H (DQN pinout)
  TPS22917 SLVSDW8B, TPS22810 SLVSDH0C, PCA9306, SN74AXC4T245 SCES877B
Run:  python3 design.py  (writes the .kicad_sch files one level up)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from schgen import Design, Part, make_ic, write  # noqa: E402

D = Design("ESP32-S3 Dongle DAC/DSP", "A-draft rev 4", "2026-12-06")

# ------------------------------------------------------------------ footprints
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
R0402 = "Resistor_SMD:R_0402_1005Metric"
L0402 = "Inductor_SMD:L_0402_1005Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"

# ------------------------------------------------------------------ custom symbols
D.custom["dongle:CS43131"] = make_ic(
    "dongle:CS43131",
    pins_left=[("34", "SCLK1", "bidirectional"), ("38", "LRCK1", "bidirectional"),
               ("2", "SDIN1", "input"), None,
               ("37", "XTI/MCLK", "input"), ("36", "XTO", "output"), ("33", "CLKOUT", "output"), None,
               ("39", "SDA", "bidirectional"), ("1", "SCL", "input"), ("30", "ADR", "input"), None,
               ("28", "~{RESET}", "input"), ("27", "~{INT}", "open_collector"), None,
               ("40", "DSDA/SDIN2", "input"), ("29", "DSDB/LRCK2", "bidirectional"),
               ("32", "DSDCLK/SCLK2", "bidirectional"), ("3", "TSO", "passive")],
    pins_right=[("14", "HPOUTA", "output"), ("13", "HPREFA", "passive"),
                ("16", "HPOUTB", "output"), ("17", "HPREFB", "passive"),
                ("22", "HP_DETECT", "input"), ("12", "HPINA", "input"), ("15", "HPINB", "input"), None,
                ("5", "FILT+", "passive"), ("6", "FILT-", "passive"), ("9", "-VA", "passive"),
                ("10", "FLYP_VA", "passive"), ("11", "FLYN_VA", "passive"), None,
                ("21", "VCP_FILT+", "passive"), ("18", "VCP_FILT-", "passive"),
                ("24", "FLYP_VCP", "passive"), ("23", "FLYC_VCP", "passive"), ("20", "FLYN_VCP", "passive")],
    pins_top=[("31", "VL", "power_in"), ("4", "VD", "power_in"), ("7", "VA", "power_in"),
              ("25", "VCP", "power_in"), ("26", "VP", "power_in")],
    pins_bottom=[("35", "GNDD", "power_in"), ("8", "GNDA", "power_in"),
                 ("19", "GNDCP", "power_in"), ("41", "EP", "passive")],
    value="CS43131-CNZ",
    footprint="Package_DFN_QFN:QFN-40-1EP_5x5mm_P0.4mm_EP3.6x3.6mm",
    datasheet="https://www.cirrus.com/docs/ds/cs43131-datasheet.pdf",
    desc="130 dB DAC + class-H headphone amp, 40-QFN 5x5 (EP = GNDA)")

D.custom["dongle:TPS62840DLC"] = make_ic(
    "dongle:TPS62840DLC",
    pins_left=[("2", "VIN", "power_in"), ("4", "EN", "input"), ("3", "MODE", "input"),
               ("6", "STOP", "input"), ("5", "VSET", "passive")],
    pins_right=[("7", "SW", "power_out"), None, ("8", "VOS", "input")],
    pins_bottom=[("1", "GND", "power_in")],
    value="TPS62840DLC", footprint="Package_SON:VSON-8_1.5x2mm_P0.5mm",
    datasheet="https://www.ti.com/lit/ds/symlink/tps62840.pdf",
    desc="750 mA step-down, 1.8 MHz DCS-Control")

D.custom["dongle:TPS22810DBV"] = make_ic(
    "dongle:TPS22810DBV",
    pins_left=[("1", "VIN", "power_in"), ("3", "EN/UVLO", "input"), ("4", "CT", "passive")],
    pins_right=[("6", "VOUT", "power_out"), ("5", "QOD", "passive")],
    pins_bottom=[("2", "GND", "power_in")],
    value="TPS22810DBVR", footprint="Package_TO_SOT_SMD:SOT-23-6",
    datasheet="https://www.ti.com/lit/ds/symlink/tps22810.pdf",
    desc="2.7-18 V (20 V abs max) load switch, 79 mOhm, CT slew control, EN/UVLO")

D.custom["dongle:TPS7A20xxDQN"] = make_ic(
    "dongle:TPS7A20xxDQN",
    pins_left=[("4", "IN", "power_in"), ("3", "EN", "input")],
    pins_right=[("1", "OUT", "power_out")],
    pins_bottom=[("2", "GND", "power_in"), ("5", "EP", "passive")],
    value="TPS7A2018PDQNR", footprint="Package_SON:Texas_X2SON-4_1x1mm_P0.65mm",
    datasheet="https://www.ti.com/lit/ds/symlink/tps7a20.pdf",
    desc="300 mA ultra-low-noise LDO, 7 uVrms, 95 dB PSRR @1 kHz, 1x1 mm X2SON (EP to GND)")

D.custom["dongle:Jack_4.4mm_Pentaconn"] = make_ic(
    "dongle:Jack_4.4mm_Pentaconn",
    pins_right=[("T", "TIP L+", "passive"), ("R1", "R1 L-", "passive"), ("R2", "R2 R+", "passive"),
                ("R3", "R3 R-", "passive"), ("S", "SLEEVE", "passive"), None,
                ("D1", "DET", "passive"), ("D2", "DET_COM", "passive")],
    ref="J", value="4.4mm Pentaconn 5-pole, detect switch", footprint="",
    desc="JEITA RC-8141C 4.4 mm balanced jack with isolated detect switch (part TBD)")

D.custom["dongle:Jack_3.5mm_TRS_Det"] = make_ic(
    "dongle:Jack_3.5mm_TRS_Det",
    pins_right=[("T", "TIP L", "passive"), ("R", "RING R", "passive"), ("S", "SLEEVE", "passive"), None,
                ("D1", "DET", "passive"), ("D2", "DET_COM", "passive")],
    ref="J", value="3.5mm TRS, detect switch", footprint="",
    desc="3.5 mm TRS jack with isolated detect switch (part TBD)")


def C(ref, val, a, b, fp=C0402, **k):
    return Part(ref, "Device:C_Small", val, {"1": a, "2": b}, footprint=fp, rot=k.pop("rot", 90), **k)


def R(ref, val, a, b, fp=R0402, **k):
    return Part(ref, "Device:R_Small", val, {"1": a, "2": b}, footprint=fp, rot=k.pop("rot", 90), **k)


def FB(ref, val, a, b, fp=L0402, **k):
    return Part(ref, "Device:FerriteBead_Small", val, {"1": a, "2": b}, footprint=fp,
                rot=k.pop("rot", 90), **k)


def FLAG(ref, net):
    return Part(ref, "power:PWR_FLAG", "PWR_FLAG", {"1": net}, footprint="")


def TP(ref, net, val=None):
    return Part(ref, "Connector:TestPoint", val or net, {"1": net},
                footprint="TestPoint:TestPoint_Pad_D1.0mm")


# =================================================================== sheet 1: power
P = D.sheet("Power and USB", "power.kicad_sch", "Power and USB-C", paper="A1")
g = P.group("USB-C plug, ESD, CC sink")
P.add(g, Part("J1", "Connector:USB_C_Plug_USB2.0", "USB-C plug (USB 2.0), mid-mount",
              {"A4": "VBUS_IN", "A5": "CC", "B5": "NC", "A6": "USB_DP", "A7": "USB_DN",
               "A1": "GND", "S1": "GND"}, footprint=""))
P.add(g, R("R1", "5.1k", "CC", "GND"))
P.add(g, Part("U1", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6",
              {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "5": "VBUS_IN", "2": "GND"}))
P.add(g, C("C1", "1u 25V X7R", "VBUS_IN", "GND"))
P.add(g, R("R9", "1R", "VBUS_IN", "VBUS_SNB"))
P.add(g, C("C16", "4.7u 25V X7R", "VBUS_SNB", "GND", fp=C0805))
P.add(g, Part("D25", "Device:D_TVS", "ESD 5V bidir", {"1": "CC", "2": "GND"},
              footprint="Diode_SMD:D_0402_1005Metric"))
P.add(g, FLAG("#FLG01", "VBUS_IN"))
P.add(g, FLAG("#FLG02", "GND"))

g = P.group("Soft-start load switch (inrush)")
P.add(g, Part("U2", "dongle:TPS22810DBV", "TPS22810DBVR",
              {"1": "VBUS_IN", "3": "LSW_EN", "4": "LSW_CT", "5": "NC", "6": "VBUS_SW", "2": "GND"}))
P.add(g, C("C2", "100n", "LSW_CT", "GND"))
P.add(g, R("R3", "200k", "VBUS_IN", "LSW_EN"))
P.add(g, R("R4", "100k", "LSW_EN", "GND"))
P.add(g, C("C3", "22u 25V", "VBUS_SW", "GND", fp=C0805))

g = P.group("3.3 V buck (S3, translators, LED; analog LDO pre-regulator)")
P.add(g, Part("U3", "dongle:TPS62840DLC", "TPS62840DLCR",
              {"2": "VBUS_SW", "4": "VBUS_SW", "3": "VBUS_SW", "6": "GND", "5": "BUCK_VSET",
               "7": "BUCK_SW", "8": "+3V3", "1": "GND"}))
P.add(g, C("C4", "4.7u 25V X7R", "VBUS_SW", "GND", fp=C0805))
P.add(g, R("R2", "267k", "BUCK_VSET", "GND"))
P.add(g, Part("L1", "Device:L_Small", "2.2u DFE201610E", {"1": "BUCK_SW", "2": "+3V3"},
              footprint="Inductor_SMD:L_Murata_DFE201610P", rot=90))
P.add(g, C("C5", "22u", "+3V3", "GND", fp=C0603))
P.add(g, C("C6", "22u", "+3V3", "GND", fp=C0603))
P.add(g, FLAG("#FLG03", "+3V3"))

g = P.group("Audio LDOs: VA and VCP on independent clean supplies per DAC (DS1155F2 Sec. 8.1)")
for rail, fb, r, cin, u, cout, fl in (("AL", "FB4", "R5", "C9", "U4", "C10", 5), ("AR", "FB5", "R6", "C11", "U5", "C12", 6),
                                      ("CPL", "FB9", "R10", "C18", "U7", "C19", 7),
                                      ("CPR", "FB10", "R11", "C20", "U8", "C21", 9)):
    P.add(g, FB(fb, "600R@100M", "+3V3", "+3V3_F%s" % rail))
    P.add(g, R(r, "1R", "+3V3_F%s" % rail, "+3V3_%s" % rail))
    P.add(g, C(cin, "10u", "+3V3_%s" % rail, "GND", fp=C0603))
    P.add(g, Part(u, "dongle:TPS7A20xxDQN", "TPS7A2018PDQNR",
                  {"4": "+3V3_%s" % rail, "3": "AUDIO_EN", "1": "+1V8_%s" % rail, "2": "GND", "5": "GND"}))
    P.add(g, C(cout, "2.2u", "+1V8_%s" % rail, "GND"))
    P.add(g, FLAG("#FLG%02d" % fl, "+3V3_%s" % rail))
g = P.group("Digital 1.8 V (VL, VD, translators) and clock 1.8 V (oscillators only)")
P.add(g, FB("FB6", "600R@100M", "+3V3", "+3V3_FD"))
P.add(g, C("C13", "1u", "+3V3_FD", "GND"))
P.add(g, Part("U6", "dongle:TPS7A20xxDQN", "TPS7A2018PDQNR",
              {"4": "+3V3_FD", "3": "AUDIO_EN", "1": "+1V8_D", "2": "GND", "5": "GND"}))
P.add(g, C("C14", "2.2u", "+1V8_D", "GND"))
P.add(g, FLAG("#FLG12", "+3V3_FD"))
P.add(g, FB("FB11", "600R@100M", "+3V3", "+3V3_FCK"))
P.add(g, R("R12", "1R", "+3V3_FCK", "+3V3_CK"))
P.add(g, C("C22", "10u", "+3V3_CK", "GND", fp=C0603))
P.add(g, Part("U9", "dongle:TPS7A20xxDQN", "TPS7A2018PDQNR",
              {"4": "+3V3_CK", "3": "AUDIO_EN", "1": "+1V8_CK", "2": "GND", "5": "GND"}))
P.add(g, C("C23", "2.2u", "+1V8_CK", "GND"))
P.add(g, FLAG("#FLG11", "+3V3_CK"))
g = P.group("Rail test pads (bottom side, bare copper: no assembly)")
for i, net in enumerate(["VBUS_SW", "+3V3", "+1V8_D", "+1V8_AL", "+1V8_AR", "+1V8_CPL", "+1V8_CPR",
                         "+1V8_CK", "VP_L", "VP_R", "GND", "GND"]):
    P.add(g, TP("TP%d" % (5 + i), net, val=net if net != "GND" else "GND"))

g = P.group("VP rails: shared reverse-blocking pre-filter, then a 3.6 V low-noise LDO per DAC (HV_EN=1: 3.3-5.25 V)")
P.add(g, Part("D26", "Device:D_Schottky", "B5819WS 1A 40V Schottky", {"2": "VBUS_SW", "1": "VP_D"},
              footprint="Diode_SMD:D_SOD-323", rot=0))
P.add(g, FB("FB7", "600R@100M", "VP_D", "VP_F"))
P.add(g, R("R7", "1R", "VP_F", "VP_IN"))
P.add(g, FLAG("#FLG14", "VP_IN"))
for side, c, u in (("L", "C15", "U22"), ("R", "C17", "U23")):
    P.add(g, C(c, "22u 25V", "VP_IN", "GND", fp=C0805))
    P.add(g, Part(u, "dongle:TPS7A20xxDQN", "TPS7A2036PDQNR",
                  {"4": "VP_IN", "3": "VP_IN", "1": "VP_%s" % side, "2": "GND", "5": "GND"}))

P.note("Power notes\n"
       "- VBUS_IN bulk is C1 (1 uF) plus the R9/C16 snubber (1R + 4.7 uF): 5.7 uF, under the USB 10 uF limit. The snubber holds\n"
       "  hot-plug ringing to about 5.7 V instead of 8.9 V (sim/hotplug.cir). Every capacitor on VBUS is X7R rated 25 V.\n"
       "- U2 is a TPS22810 (20 V abs max). CT = 100 nF: SR = 46.62/CT(pF) V/us, about 9 ms to 4.2 V, about 25 mA inrush.\n"
       "- R3/R4 (200k/100k) set U2's UVLO: on at 1.23 V x 3 = 3.7 V, off at 1.13 V x 3 = 3.4 V.\n"
       "- U3: R2 = 267k selects 3.3 V (Table 1). MODE high = forced PWM at 1.8 MHz: one fixed tone far above audio, no PFM bursts.\n"
       "- Five 1.8 V LDOs, as DS1155F2 Sec. 8.1 asks ('VA and VCP connected to independent clean supplies'):\n"
       "  U4/U5 = VA of each DAC (the reference and modulator supply), U7/U8 = VCP of each DAC (the charge pump, a pulsed load),\n"
       "  U6 = VL+VD of both DACs and the translators' 1.8 V side, U9 = the two oscillators and their select gate only.\n"
       "  Each LDO has its own bead + 1R + 10 uF input filter off the buck, so no LDO's load current flows through another's filter.\n"
       "- All LDOs share AUDIO_EN: CS43131 requires VL and VA to rise with VD (DS1155F2 Sec. 4.1.8).\n"
       "- VP must be 3.3-5.25 V for HV_EN=1 (Table 3-2), 6.3 V abs max (Table 3-3). U22/U23 (TPS7A2036, 3.6 V = the datasheet's\n"
       "  characterisation point) regulate it from VBUS behind U2: VP PSRR is only 80 dB at 20 kHz (Table 3-17), so phone VBUS\n"
       "  ripple would otherwise reach the outputs. EN tied to IN, so VP still rises first and falls last. Clamps VP below 6.3 V.\n"
       "  Their output capacitors are the 4.7 uF + 100 nF at each DAC's VP pin.\n"
       "- D26 (Schottky) stops VP_IN draining back into VBUS_SW at unplug, and C15/C17 (2 x 22 uF) hold it up, so VP stays at\n"
       "  3.6 V until RESET is low and every 1.8 V rail is gone (Sec. 5.2: 'VP must be powered down last'; sim/power_seq_rev4.cir).\n"
       "- R7 (1R) damps the VP bead filter: without it the filter peaks +7.9 dB near 50 kHz (sim/vp_filter_options.cir).\n"
       "  The pre-filter is shared; each channel keeps its own LDO and its own 22 uF input capacitor (dual mono from the LDO on).\n"
       "- Capacitors: X7R/X5R, 0402 rated 10 V on 1.8/3.3 V rails, 0805 X7R on VBUS and VP for DC-bias margin.\n"
       "- TP5-TP16 are bare pads on the bottom face for bed-of-nails test; they add no assembly step.")

g = P.group("Mechanical: M3 mounting holes (NPTH) and assembly fiducials")
for i in (1, 2, 3):
    P.add(g, Part("H%d" % i, "Mechanical:MountingHole", "M3", {}, footprint="MountingHole:MountingHole_3.2mm_M3_ISO14580"))
for i in (1, 2, 3):
    P.add(g, Part("FID%d" % i, "Mechanical:Fiducial", "Fiducial", {},
                  footprint="Fiducial:Fiducial_1mm_Mask2mm"))

# =================================================================== sheet 2: MCU
M = D.sheet("MCU", "mcu.kicad_sch", "ESP32-S3FN8 (in-package flash), RF, button, status LED", paper="A2")
g = M.group("ESP32-S3FN8 (8 MB quad flash in package, no PSRAM)")
M.add(g, Part("U10", "MCU_Espressif:ESP32-S3", "ESP32-S3FN8", {
    "1": "RF_LNA", "2": "+3V3", "20": "+3V3", "46": "+3V3", "55": "+3V3", "29": "VDD_SPI", "57": "GND",
    "4": "CHIP_PU", "53": "XTAL_N", "54": "XTAL_P",
    "5": "BOOT", "6": "NC", "7": "NC", "8": "NC",
    "9": "I2S_BCLK_3V3", "10": "I2S_WS_3V3", "11": "I2S_DOUT_S3",
    "12": "I2C_DAC_SDA_3V3", "13": "I2C_DAC_SCL_3V3",
    "14": "LED_R", "15": "LED_G", "16": "LED_B", "17": "AUDIO_EN",
    "18": "DAC_RESET_N", "19": "DAC_INT_N", "21": "NC", "22": "NC",
    "23": "OSC_SEL_3V3", "24": "JACK_DET_BAL", "25": "USB_DN", "26": "USB_DP", "27": "JACK_DET_SE",
    "28": "NC", "30": "NC", "31": "NC", "32": "NC", "33": "NC", "34": "NC", "35": "NC",
    "36": "NC", "37": "NC", "38": "NC", "39": "NC", "40": "NC", "41": "NC", "42": "NC",
    "43": "NC", "44": "NC", "45": "NC", "47": "NC", "48": "NC",
    "49": "U0TXD", "50": "U0RXD", "51": "NC", "52": "NC"}))
for i, v in enumerate(["10u", "1u", "100n", "100n", "100n", "100n"]):
    M.add(g, C("C%d" % (30 + i), v, "+3V3", "GND", fp=C0603 if v == "10u" else C0402))
M.add(g, C("C36", "1u", "VDD_SPI", "GND"))
M.add(g, FLAG("#FLG30", "VDD_SPI"))
g = M.group("Reset, boot strap, UART pads")
M.add(g, R("R30", "10k", "+3V3", "CHIP_PU"))
M.add(g, C("C37", "1u", "CHIP_PU", "GND"))
M.add(g, TP("TP1", "BOOT"))
M.add(g, TP("TP2", "U0TXD"))
M.add(g, TP("TP3", "U0RXD"))
M.add(g, TP("TP4", "CHIP_PU"))
M.add(g, R("R53", "22R", "I2S_DOUT_S3", "I2S_DOUT_3V3"))
g = M.group("40 MHz crystal")
M.add(g, Part("Y1", "Device:Crystal_GND24", "40MHz 10ppm CL=8pF",
              {"1": "XTAL_P", "3": "XTAL_N", "2": "GND", "4": "GND"},
              footprint="Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm"))
M.add(g, C("C38", "TBD (CL) C0G", "XTAL_P", "GND"))
M.add(g, C("C39", "TBD (CL) C0G", "XTAL_N", "GND"))
g = M.group("2.4 GHz chip antenna + pi match (tune in case)")
M.add(g, C("C41", "DNP", "RF_LNA", "GND", dnp=True))
M.add(g, Part("L10", "Device:L_Small", "0R (tune)", {"1": "RF_LNA", "2": "RF_ANT"}, footprint=L0402, rot=90))
M.add(g, C("C42", "DNP", "RF_ANT", "GND", dnp=True))
M.add(g, Part("AE1", "Device:Antenna_Chip", "2.4GHz chip antenna", {"1": "RF_ANT", "2": "NC"},
              footprint="RF_Antenna:Johanson_2450AT18x100"))
g = M.group("Button on GPIO0 (held at plug-in = ROM USB download), DAC reset hold-down, jack-detect pulls")
M.add(g, Part("SW1", "Switch:SW_Push", "Side-actuated tact", {"1": "BOOT", "2": "GND"},
              footprint="Button_Switch_SMD:Panasonic_EVQPUL_EVQPUC"))
M.add(g, R("R35", "100k", "DAC_RESET_N", "GND"))
M.add(g, R("R36", "10k", "+3V3", "BOOT"))
for n, jd in ((37, "BAL"), (38, "SE")):
    M.add(g, R("R%d" % n, "10k", "+3V3", "JDET_%s_SW" % jd))
    M.add(g, R("R%d" % (n + 17), "1k", "JDET_%s_SW" % jd, "JACK_DET_%s" % jd))
g = M.group("Status LED (one RGB, common anode, PWM from LEDC)")
M.add(g, Part("D1", "Device:LED_ARGB", "RGB LED common anode, low-Vf blue",
              {"1": "+3V3", "2": "LED_RK", "3": "LED_GK", "4": "LED_BK"},
              footprint="LED_SMD:LED_RGB_1210"))
M.add(g, R("R31", "470R", "LED_RK", "LED_R"))
M.add(g, R("R32", "470R", "LED_GK", "LED_G"))
M.add(g, R("R33", "470R", "LED_BK", "LED_B"))
M.note("MCU notes\n"
       "- ESP32-S3FN8: in-package quad flash uses pins 30-35; leave them unconnected (Table 2-14). No PSRAM; rated to 85 C.\n"
       "- SW1 is on GPIO0 (BOOT strap, Table 3-1): holding it while plugging in starts the ROM USB download mode, so a sealed\n"
       "  dongle can always be re-flashed over its own plug, whatever the firmware state. After boot it is an ordinary button.\n"
       "  R36 (10k) makes the strap level robust; the internal pull-up alone is about 45k.\n"
       "- Jack detects: R37/R38 (10k) external pull-ups and R54/R55 (1k) series resistors limit ESD current from the jack\n"
       "  switch contacts into the GPIOs. DAC INT uses the S3's internal pull-up (on-board net only).\n"
       "- GPIO45 open: weak pull-down selects 3.3 V VDD_SPI for the in-package flash (Table 3-4). GPIO3/GPIO46 open.\n"
       "- AUDIO_EN on GPIO12 (no reset pull; the TPS7A20 EN pins have internal 500k pull-downs, so LDOs stay off until firmware).\n"
       "- DAC_RESET_N keeps R35: GPIO13 floats at reset and the CS43131 must see RESET low until its supplies are up.\n"
       "- R53 (22R) series-terminates I2S data at the S3 pin: slower edges, less ringing and ground bounce.\n"
       "- CHIP_PU RC (10k, 1 uF) delays enable beyond the 50 us rail-settling time (Table 2-13).\n"
       "- D1 sinks into GPIO9/10/11 (active low) from 3.3 V. Firmware drives it static (no PWM) while audio plays,\n"
       "  or with LEDC above 100 kHz, so no audio-band current steps reach the ground plane.\n"
       "- Firmware: Wi-Fi off while streaming (OTA only), long BLE intervals, fixed CPU clock (no DFS current steps).\n"
       "- GPIO map: 0 boot + button, 4/5/6 I2S BCLK/WS/DOUT, 7/8 DAC I2C, 9/10/11 LED R/G/B, 12 audio power,\n"
       "  13 DAC reset, 14 DAC INT, 17 oscillator select, 18/21 jack detect, 19/20 USB, 43/44 UART pads.")

# =================================================================== sheet 3: audio
A = D.sheet("Audio", "audio.kicad_sch", "Dual-mono CS43131 DAC/amp and jacks", paper="A1")
for side, uref, cbase, adr, bclk, ws in (("L", "U20", 200, "GND", "I2S_BCLK_M", "I2S_WS_M"),
                                         ("R", "U21", 230, "+1V8_D", "I2S_BCLK_1V8", "I2S_WS_1V8")):
    g = A.group("CS43131 %s channel (mono mode: A = %s+, B = %s-)" % (side, side, side))
    A.add(g, Part(uref, "dongle:CS43131", "CS43131-CNZ", {
        "34": bclk, "38": ws, "2": "I2S_DIN_1V8",
        "37": "MCLK", "36": "NC", "33": "NC",
        "39": "I2C_DAC_SDA_1V8", "1": "I2C_DAC_SCL_1V8", "30": adr,
        "28": "DAC_RESET_N", "27": "DAC_INT_N",
        "40": "NC", "29": "NC", "32": "NC", "3": "NC",
        "14": "OUT_%sP" % side, "13": "HPREF_%sA" % side, "16": "OUT_%sN" % side, "17": "HPREF_%sB" % side,
        "22": "NC", "12": "NC", "15": "NC",
        "5": "FILTP_%s" % side, "6": "FILTN_%s" % side, "9": "NVA_%s" % side,
        "10": "FLYP_VA_%s" % side, "11": "FLYN_VA_%s" % side,
        "21": "VCPF_P_%s" % side, "18": "VCPF_N_%s" % side,
        "24": "FLYP_VCP_%s" % side, "23": "FLYC_VCP_%s" % side, "20": "FLYN_VCP_%s" % side,
        "31": "+1V8_D", "4": "+1V8_D", "7": "+1V8_A%s" % side, "25": "+1V8_CP%s" % side, "26": "VP_%s" % side,
        "35": "GND", "8": "GND", "19": "GND", "41": "GND"}))
    c = cbase
    vals = [("100n", "+1V8_D", "GND"),                       # VL
            ("100n", "+1V8_D", "GND"),                       # VD
            ("2.2u", "+1V8_A%s" % side, "GND"),              # VA
            ("15u", "FILTP_%s" % side, "+1V8_A%s" % side),   # FILT+ to VA
            ("2.2u", "NVA_%s" % side, "GND"),                # -VA
            ("15u", "FILTN_%s" % side, "NVA_%s" % side),     # FILT- to -VA
            ("2.2u", "FLYP_VA_%s" % side, "FLYN_VA_%s" % side),
            ("2.2u", "+1V8_CP%s" % side, "GND"),             # VCP
            ("2.2u", "VCPF_P_%s" % side, "GND"),
            ("2.2u", "VCPF_N_%s" % side, "GND"),
            ("2.2u", "FLYP_VCP_%s" % side, "FLYC_VCP_%s" % side),
            ("2.2u", "FLYC_VCP_%s" % side, "FLYN_VCP_%s" % side),
            ("100n", "VP_%s" % side, "GND"),
            ("4.7u 25V X7R", "VP_%s" % side, "GND"),
            ("100n", "+1V8_A%s" % side, "GND")]              # VA high-frequency cap, closest to pin 7
    for v, a, b in vals:
        fp = C0603 if v == "15u" else C0805 if "25V" in v else C0402
        A.add(g, C("C%d" % c, v, a, b, fp=fp))
        c += 1

    A.add(g, Part("NT%d" % (2 if side == "L" else 4), "Device:NetTie_2", "HPREF%sA Kelvin" % side,
                  {"1": "HPREF_%sA" % side, "2": "JACK_GND"}, footprint="NetTie:NetTie-2_SMD_Pad0.5mm"))
    A.add(g, Part("NT%d" % (3 if side == "L" else 5), "Device:NetTie_2", "HPREF%sB Kelvin" % side,
                  {"1": "HPREF_%sB" % side, "2": "JACK_GND"}, footprint="NetTie:NetTie-2_SMD_Pad0.5mm"))
g = A.group("I2S source termination at the master DAC (U20 drives SCLK/LRCK)")
A.add(g, R("R48", "22R", "I2S_BCLK_M", "I2S_BCLK_1V8"))
A.add(g, R("R49", "22R", "I2S_WS_M", "I2S_WS_1V8"))
g = A.group("Output legs: bidirectional ESD at the jack")
for leg in ("LP", "LN", "RP", "RN"):
    i = ("LP", "LN", "RP", "RN").index(leg)
    A.add(g, Part("D2%d" % i, "Device:D_TVS", "ESD 5V bidir", {"1": "OUT_%s" % leg, "2": "JACK_GND"},
                  footprint="Diode_SMD:D_0402_1005Metric"))
g = A.group("Jacks (both always wired to the same legs)")
A.add(g, Part("J20", "dongle:Jack_4.4mm_Pentaconn", "4.4mm balanced", {
    "T": "OUT_LP", "R1": "OUT_LN", "R2": "OUT_RP", "R3": "OUT_RN", "S": "JACK_GND",
    "D1": "JDET_BAL_SW", "D2": "GND"}))
A.add(g, Part("J21", "dongle:Jack_3.5mm_TRS_Det", "3.5mm single-ended", {
    "T": "OUT_LP", "R": "OUT_RP", "S": "JACK_GND", "D1": "JDET_SE_SW", "D2": "GND"}))
A.add(g, Part("NT1", "Device:NetTie_2", "Jack sleeve to ground plane", {"1": "JACK_GND", "2": "GND"},
              footprint="NetTie:NetTie-2_SMD_Pad0.5mm"))
A.note("Audio notes\n"
       "- Each CS43131 runs in mono (differential) mode, DS1155F2 Sec. 4.2.3: both channels read the same I2S phase and B is inverted.\n"
       "- U20 ADR to GND = I2C 0x30, U21 ADR to VL = 0x33 (Table 4-12). U20 is serial-port master; U21 and the S3 are slaves.\n"
       "  R48/R49 (22R) series-terminate U20's SCLK/LRCK at its pins; the line daisy-chains to U21 and U31.\n"
       "- VA (U4/U5) and VCP (U7/U8) come from separate LDOs (Sec. 8.1). PSRR at 20 kHz: VA 70 dB, VCP 60 dB, VP 80 dB (Table 3-17).\n"
       "- HPREFA/HPREFB of each DAC are four separate nets, each joined to JACK_GND by its own net tie (NT2-NT5) placed\n"
       "  at the 3.5 mm sleeve pad, so each is a Kelvin sense trace to the connector reference pin (Sec. 8.3).\n"
       "  NT1 joins the sleeve to the ground plane through a via at the same pad.\n"
       "- Decoupling follows Fig. 2-1 (EXT_VCPFILT = 0) plus a 100 nF at VA, closest to the pin (Sec. 8.2).\n"
       "  FILT+ caps go straight to VA, FILT- caps straight to -VA, VCP_FILT caps straight to GNDCP; no clock near FILT pins.\n"
       "- HPOUT pins run straight to the jacks: no series part, so nothing adds to output impedance (sim/zout_iem.cir).\n"
       "- D20-D23: bidirectional ESD, standoff >= 3.3 V (full scale is 5.70 Vpp = +/-2.85 V at OUT_FS=11), < 1 pF, low leakage.")

# =================================================================== sheet 4: clocks + level shift
K = D.sheet("Clocks and level shift", "clocks.kicad_sch", "Audio clocks, 1.8 V <-> 3.3 V translation", paper="A2")
g = K.group("Audio master clocks (1.8 V CMOS XO, one enabled)")
K.add(g, Part("X1", "Oscillator:ASE-xxxMHz", "24.576MHz XO 1.8V low-jitter",
              {"1": "OSC_SEL_1V8", "2": "GND", "3": "MCLK48", "4": "+1V8_CK"},
              footprint="Oscillator:Oscillator_SMD_Kyocera_KC2520Z-4Pin_2.5x2.0mm"))
K.add(g, Part("X2", "Oscillator:ASE-xxxMHz", "22.5792MHz XO 1.8V low-jitter",
              {"1": "OSC44_EN", "2": "GND", "3": "MCLK44", "4": "+1V8_CK"},
              footprint="Oscillator:Oscillator_SMD_Kyocera_KC2520Z-4Pin_2.5x2.0mm"))
K.add(g, R("R40", "22R", "MCLK48", "MCLK"))
K.add(g, R("R41", "22R", "MCLK44", "MCLK"))
K.add(g, C("C70", "100n", "+1V8_CK", "GND"))
K.add(g, C("C71", "100n", "+1V8_CK", "GND"))
K.add(g, Part("U30", "74xGxx:74LVC1G04", "74LVC1G04GW", {"2": "OSC_SEL_1V8", "4": "OSC44_EN",
                                                        "5": "+1V8_CK", "3": "GND"},
              footprint="Package_TO_SOT_SMD:SOT-353_SC-70-5"))
K.add(g, C("C72", "100n", "+1V8_CK", "GND"))
g = K.group("I2S translator (bank 1 DAC->S3, bank 2 S3->DAC)")
K.add(g, Part("U31", "Logic_LevelTranslator:SN74AVC4T245PW", "SN74AXC4T245PWR", {
    "1": "+3V3", "16": "+1V8_D", "2": "GND", "3": "+3V3", "15": "GND", "14": "GND",
    "4": "I2S_BCLK_TR", "5": "I2S_WS_TR", "13": "I2S_BCLK_1V8", "12": "I2S_WS_1V8",
    "6": "I2S_DOUT_3V3", "7": "OSC_SEL_3V3", "11": "I2S_DIN_TR", "10": "OSC_SEL_1V8", "8": "GND"},
    footprint="Package_SO:TSSOP-16_4.4x5mm_P0.65mm"))
K.add(g, C("C73", "100n", "+3V3", "GND"))
K.add(g, R("R50", "22R", "I2S_DIN_TR", "I2S_DIN_1V8"))
K.add(g, R("R51", "22R", "I2S_BCLK_TR", "I2S_BCLK_3V3"))
K.add(g, R("R52", "22R", "I2S_WS_TR", "I2S_WS_3V3"))
K.add(g, C("C74", "100n", "+1V8_D", "GND"))
K.add(g, R("R42", "100k", "OSC_SEL_1V8", "GND"))
g = K.group("DAC I2C translator (PCA9306)")
K.add(g, Part("U32", "Interface:PCA9306DC", "PCA9306DCUR", {
    "2": "+1V8_D", "3": "I2C_DAC_SCL_1V8", "4": "I2C_DAC_SDA_1V8",
    "6": "I2C_DAC_SCL_3V3", "5": "I2C_DAC_SDA_3V3", "7": "PCA_EN", "8": "PCA_EN", "1": "GND"},
    footprint="Package_SO:VSSOP-8_2.3x2mm_P0.5mm"))
K.add(g, R("R43", "200k", "+3V3", "PCA_EN"))
K.add(g, C("C75", "100n", "PCA_EN", "GND"))
K.add(g, FLAG("#FLG40", "PCA_EN"))  # VREF2/EN is biased through R43 (datasheet 200k), not a regulator
K.add(g, R("R44", "10k", "+1V8_D", "I2C_DAC_SCL_1V8"))
K.add(g, R("R45", "10k", "+1V8_D", "I2C_DAC_SDA_1V8"))
K.add(g, R("R46", "10k", "+3V3", "I2C_DAC_SCL_3V3"))
K.add(g, R("R47", "10k", "+3V3", "I2C_DAC_SDA_3V3"))
K.note("Clock and translation notes\n"
       "- MCLK must be 22.5792 or 24.576 MHz with 45-55 % duty (DS1155F2 Sec. 4.6); XO part numbers to be chosen for 1.8 V and phase noise (Fig. 4-14).\n"
       "- OSC_SEL high selects 24.576 MHz (48 kHz family); U30 inverts it for the 22.5792 MHz part. R42 parks it low (44.1 kHz family) while the S3 boots.\n"
       "- X1, X2 and U30 run from their own LDO (U9, +1V8_CK): no digital current on the oscillator supply, for lowest phase noise.\n"
       "- Both XO outputs meet at MCLK through R40/R41: the chosen XOs must tri-state their output when disabled (check before ordering).\n"
       "- U31 SN74AXC4T245: VCCA = 3.3 V (S3 side), VCCB = 1.8 V (DAC side). 1DIR = 0 (B->A): BCLK/LRCK from the master DAC to the S3.\n"
       "  2DIR = 1 (A->B): I2S data and oscillator select to the 1.8 V side. KiCad symbol is the pin-identical SN74AVC4T245PW.\n"
       "  R50-R52 (22R) series-terminate each U31 output at its pin.\n"
       "- U32 PCA9306 per its typical application: VREF1 = 1.8 V, VREF2 = EN via 200k to 3.3 V, 10k pull-ups on both sides\n"
       "  (10k is already in the BOM): 209 ns rise on the 3.3 V side, inside the 300 ns fast-mode limit (sim/i2c_rise_10k.cir); run the bus at 100 kHz.")

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    write(D, out)
    print("wrote", [s.filename for s in D.sheets])
