"""Supply-borne noise at one HPOUT leg vs the CS43131's own idle-channel noise (rev 3 vs rev 4).

A calculation, not a simulation: every number is a datasheet figure or a stated assumption.
  CS43131 DS1155F2 Table 3-4: idle channel noise 0.55 uV (20 Hz-20 kHz, A-weighted)
  CS43131 Table 3-17 PSRR (typical; note 1 says it can be ~6 dB worse, so 6 dB is taken off):
      VA 75 dB @1 kHz, 70 dB @20 kHz;  VCP 80 / 60 dB;  VP 100 / 80 dB
  TPS7A20 SBVS338H: output noise 7 uVrms (10 Hz-100 kHz, 300 mA), 10 uVrms (2.8 V, 1 mA);
      PSRR 65 dB @100 Hz, 92 dB @1 kHz, 75 dB @10 kHz (300 mA, VIN = VOUT + 1 V): worst in-band 65 dB is used
Assumptions (conservative, stated in the doc):
  - The whole LDO noise band (to 100 kHz) is counted as in-band, and A-weighting is ignored: both overstate it.
  - Each path uses the worst in-band PSRR of the DAC pin (the 20 kHz figure) minus 6 dB.
  - Phone VBUS ripple in the audio band: 50 mVpp (17.7 mVrms), a deliberately pessimistic OTG/charging figure.
  - 3.3 V rail in-band ripple from S3 load steps: 1 mVrms (50 mA steps into ~20 mOhm buck output impedance).
Paths that differ between revs:
  rev 3: VA and VCP of each DAC shared one LDO, so VCP's charge-pump ripple current also flowed in VA's LDO output
         (not modelled here: it is the reason the datasheet asks for separate supplies), and VP was VBUS through a bead.
  rev 4: separate VA and VCP LDOs, VP from its own TPS7A2036.
"""
import math


def db(x):
    return 10 ** (-x / 20)


FLOOR = 0.55e-6
PSRR = {"VA": 70 - 6, "VCP": 60 - 6, "VP": 80 - 6}
LDO_NOISE = 7e-6
LDO_NOISE_VP = 10e-6
LDO_PSRR_INBAND = 65
VBUS_RIPPLE = 50e-3 / (2 * math.sqrt(2))
RAIL33_RIPPLE = 1e-3

paths = {
    "rev 3": [
        ("VA LDO noise", LDO_NOISE * db(PSRR["VA"])),
        ("VCP noise (same LDO as VA)", LDO_NOISE * db(PSRR["VCP"])),
        ("3.3 V ripple via VA LDO", RAIL33_RIPPLE * db(LDO_PSRR_INBAND) * db(PSRR["VA"])),
        ("VBUS ripple via VP (bead only)", VBUS_RIPPLE * db(PSRR["VP"])),
    ],
    "rev 4": [
        ("VA LDO noise", LDO_NOISE * db(PSRR["VA"])),
        ("VCP LDO noise", LDO_NOISE * db(PSRR["VCP"])),
        ("3.3 V ripple via VA LDO", RAIL33_RIPPLE * db(LDO_PSRR_INBAND) * db(PSRR["VA"])),
        ("3.3 V ripple via VCP LDO", RAIL33_RIPPLE * db(LDO_PSRR_INBAND) * db(PSRR["VCP"])),
        ("VP LDO noise", LDO_NOISE_VP * db(PSRR["VP"])),
        ("VBUS ripple via VP LDO", VBUS_RIPPLE * db(LDO_PSRR_INBAND) * db(PSRR["VP"])),
    ],
}

for rev, items in paths.items():
    print("== %s" % rev)
    tot = 0
    for name, v in items:
        tot += v * v
        print("  %-32s %9.2f nV  (%+6.1f dB re DAC floor)" % (name, v * 1e9, 20 * math.log10(v / FLOOR)))
    tot = math.sqrt(tot)
    rise = 10 * math.log10((FLOOR ** 2 + tot ** 2) / FLOOR ** 2)
    print("  %-32s %9.2f nV  -> output noise rises by %.4f dB (0.55 uV becomes %.3f uV)" % (
        "RSS of supply paths", tot * 1e9, rise, math.sqrt(FLOOR ** 2 + tot ** 2) * 1e6))
