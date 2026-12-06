# ESP32 Dongle DAC/DSP — Hardware Design Spec (rev 4)

Dec 6, 2026 · exported from the Claude spec doc (rev 41). This file is now the working copy.

## Rev 4 changes: fidelity, reliability and the board

Rev 4 puts sound quality and reliability ahead of part count. The CS43131 datasheet asks for VA and VCP on independent clean supplies and for VP to fall last, so the supply tree grows from three LDOs to eight. The board is now placed: 4 layers, every part on one face, three M3 holes for a 3D-printed case and fiducials for an assembler's pick-and-place line. Placements go from 111 to 143 and BOM lines from 38 to 43.

| Area | Change in rev 4 | Why |
| --- | --- | --- |
| Analog supplies | Separate TPS7A2018 LDOs for VA and for VCP of each DAC (four), each with its own bead + 1 Ω + 10 µF input filter | DS1155F2 Sec. 8.1 asks for VA and VCP on independent clean supplies; the charge pump's pulsed current no longer flows in the VA regulator |
| Clock supply | Own TPS7A2018 for the two oscillators and their select gate | No digital current on the oscillator supply, for the lowest phase noise |
| VP | One TPS7A2036 (3.6 V) per DAC from VBUS, behind a shared Schottky and 2 × 22 µF hold-up | Phone VBUS ripple through VP was the largest noise source in rev 3; 3.6 V is the datasheet's characterisation point, well under the 6.3 V absolute maximum |
| Unplug sequencing | VP stays at 3.6 V until reset is low and every 1.8 V rail is gone | Removes rev 3's 0.15 ms VP dip before reset, the cause of a possible unplug pop |
| VBUS input | 1 Ω + 4.7 µF snubber beside the 1 µF input capacitor; every VBUS capacitor 25 V X7R | Hot-plug ringing falls from over 8 V to about 5.7 V |
| Clock and I2S edges | 22 Ω series resistor at every I2S and clock source pin | Slower edges, less ringing and ground bounce next to the analog cells |
| HPREF | Each DAC's two HPREF pins run as separate Kelvin traces to the 3.5 mm sleeve pad, each joined there by its own net tie | DS1155F2 Sec. 8.3: sense the reference at the connector, not under the chip |
| Button | Moved to GPIO0, the boot strap | Held while plugging in, it starts the ROM USB download mode: a sealed dongle can always be reflashed |
| Jack detects | External 10 kΩ pull-ups and 1 kΩ series resistors | ESD reaching the jacks' detect contacts is current-limited before the GPIO |
| Status LED | Static drive while audio plays, or PWM above 100 kHz | No audio-band current steps in the ground plane |
| Firmware | Wi-Fi off while streaming, long BLE intervals, fixed CPU clock | No radio or clock-scaling current bursts during playback |
| Board | 30.5 × 68.5 × 0.8 mm, 4 layers, one component face, three M3 holes, three fiducials, test pads on the bare face | Placed and rule-checked; routing is next (see Board layout) |
| Totals | Placements 111 → 143, BOM lines 38 → 43 |  |

**Noise budget.** How much supply noise and ripple reaches each output, from datasheet figures: the CS43131's PSRR with 6 dB taken off for margin, the LDOs' noise and PSRR, and deliberately pessimistic ripple (50 mVpp on the phone's VBUS, 1 mVrms on the 3.3 V rail). In rev 3, VBUS ripple through VP added 3.5 µV to the DAC's own 0.55 µV idle noise, raising the floor by 16 dB. In rev 4 every supply path together adds 15 nV, a rise of 0.003 dB: the DAC itself now sets the noise floor, not the supplies (sim/noise\_budget.py). The budget counts LDO noise to 100 kHz and ignores A-weighting, so it overstates the supplies' share.

## Rev 3 changes: cost-down and one-sided build

Rev 3 drops the LED matrix, puts every part on one face for a single reflow pass, and cuts the board from 360 placements and 55 BOM lines to 111 placements and 38 lines. It also closes the CS43131 items rev 2 left open, from the datasheet, the schematic and ngspice runs.

| Area | Change in rev 3 |
| --- | --- |
| Display | LED matrix and IS31FL3741A removed (216 LEDs, the driver and 11 passives) |
| Assembly | Single-sided: every part on one face, one SMT pass; jack and plug pins go pin-in-paste in that same pass |
| Status LED | One common-anode RGB LED on three PWM GPIOs replaces three addressable LEDs, their level shifter and their load switch |
| MCU | ESP32-S3FN8 (8 MB flash in package, no PSRAM) replaces the S3R8 + external 16 MB flash |
| VBUS input | TPS22810 load switch (20 V abs max) with UVLO replaces the 6 V-rated TPS22917: hot-plug ringing reaches 8.4 V |
| Passives | Six pull resistors replaced by the S3's internal pulls; values pooled so a few reels cover the board |
| Output legs | 0 Ω / bead parts removed: HPOUT pins run straight to the jacks |
| Audio bus | Plain 2-slot I2S: each CS43131 runs in mono mode, so TDM is not needed |
| CS43131 rails | Confirmed: VA, VCP, VD, VL 1.8 V; VP 3.3–5.25 V from VBUS; VP must rise first and fall last |
| Totals | Placements 360 → 111, BOM lines 55 → 38, assembly sides 2 → 1 |

## Rev 2 changes

Rev 2 fixes three contradictions in rev 1 and adds the CS43131 supply and logic-level work that the power tree was missing. Items marked *to confirm* depend on the CS43131 datasheet and gate the schematic.

| Area | Change in rev 2 |
| --- | --- |
| Jacks | Both jacks share L+ and R+, so SE cannot be muted while BAL plays. Both stay live when both are plugged; firmware runs BAL and shows a warning |
| Output protection | Series resistors cut from 1–2 Ω to a 0 Ω / ferrite-bead footprint, so output impedance stays under 1 Ω. ESD diodes must be bidirectional |
| User input | One side button added: UAC1 fallback at plug-in, gain toggle, recovery entry |
| CS43131 supplies | Power tree adds the amp's high-voltage rail (VP) and a 1.8 V VL rail; ranges *to confirm* |
| Logic levels | 1.8 V DAC I/O vs 3.3 V S3 I/O: translators on the audio bus, a PCA9306 on a separate DAC I2C bus |
| Clocking | New fallback before the CPLD: S3 as I2S master clocked from the external oscillator. Async feedback measures LRCK against USB SOF |
| LED matrix | Amber LEDs, not white: white LEDs lack headroom on 3.3 V |
| Compatibility | Lightning camera adapters may cap accessory current near 100 mA |
| Firmware | Secure Boot and flash-encryption eFuses burn last in the factory flow |
| Assembly | Through-hole jack and plug tabs need pin-in-paste on the second reflow |
| Next steps | New first step: confirm CS43131 rails, VL range and TDM master/slave support |

## Summary and key decisions

Build a phone-plug dongle around an **ESP32-S3** (USB Audio Class 2.0, Wi-Fi and BLE on one chip) driving **two Cirrus CS43131 DAC/amps in dual-mono**: one chip per channel, each chip's two outputs driven in opposite polarity to give a true balanced pair. The same two chips feed a 3.5 mm single-ended jack and a 4.4 mm balanced jack.

| Decision | Choice | Why |
| --- | --- | --- |
| MCU | Bare ESP32-S3FN8 (8 MB flash in package), no modules | Native USB-OTG + UAC2, Wi-Fi for OTA, BLE for app control; no external flash; rated to 85 °C ambient |
| DAC + amp | 2 × CS43131 (dual-mono, one per channel, mono mode) | DAC and ground-centred class-H headphone amp in one small chip; dual-CS43131 balanced dongles are a proven design |
| Outputs | 3.5 mm TRS + 4.4 mm Pentaconn (TRRRS), side by side at the end opposite the plug | SE uses the + leg of each chip; balanced uses both legs; both jacks stay live together |
| Connector | Captive male USB-C plug on the PCB edge | Plugs straight into the phone, no cable |
| Clocking | Two local audio oscillators (22.5792 / 24.576 MHz) on their own LDO, DAC L is serial-port master, asynchronous USB feedback | Low jitter; the ESP32 clock is never the audio master clock |
| Supplies | Eight LDOs: VA and VCP of each DAC, VL/VD, clocks, and a 3.6 V VP per DAC | Supply noise adds 0.003 dB to the DAC's own floor; VP falls last on unplug |
| Logic levels | 1.8 V DAC I/O domain, translators to the 3.3 V S3 | CS43131 VL is 1.8 V only; the S3's GPIO bank runs at 3.3 V |
| Board | One 4-layer PCB, 30.5 × 68.5 × 0.8 mm, every part on one face, zoned from digital at the plug to analog at the jacks; two identical channel cells | One SMT pass; one unbroken ground plane; matched channels |
| Case | 3D-printed, held by three M3 screws into heat-set inserts; light pipe or thin wall over the status LED | The case, not the solder joints, takes plug and jack forces |
| Status LED | One RGB LED, common anode on 3.3 V, driven from three S3 GPIOs | Sample-rate family, mode, BLE, OTA and warnings by colour and blink |
| Button | One side-actuated tactile switch on GPIO0 | Held at plug-in: ROM USB download (cannot brick); after boot: gain, UAC1 fallback, recovery |
| Compatibility | Class-compliant UAC2, no drivers; optional UAC1 fallback mode | Works on any USB-C phone, tablet or computer |
| Updates | Dual OTA partitions over Wi-Fi + USB update fallback + ROM download | Never bricks; rollback on failed boot |
| Format ceiling | 24-bit / 96 kHz stereo (same as DSPi) | Limit of full-speed USB isochronous audio (see MCU section) |

The DSP firmware ports the DSPi feature set (EQ, crossovers, delay, dynamics, loudness, crossfeed, presets) to the S3. Apps come in phase 2, talking to the same command protocol over USB and BLE.

## System architecture

```
USB-C plug ──D+/D−──> ESP32-S3FN8 ──I2S (22 Ω)──> level shift ──1.8 V──> CS43131 L (A: L+, B: L−) ──┬──> 4.4 mm BAL (L+ L− R+ R−)
  Rd on CC            UAC2, DSP, async FB          AXC4T245 (I2S)          CS43131 R (A: R+, B: R−) ──┴──> 3.5 mm SE  (L+ R+)
                      Wi-Fi OTA, BLE app           PCA9306 (I2C)            ^ MCLK                         HPREF Kelvin to sleeve
Button (GPIO0) ──────>│                                                    Audio clocks 22.5792 / 24.576 MHz
Status LED <──────────┘  <────────────── jack detect (3.3 V GPIO) ─────────────────────────────────────────────┘

Power tree from VBUS 5 V
  VBUS ─ snubber ─ TPS22810 load switch ─┬─ TPS62840 3.3 V buck ─┬─ S3, status LED, 3.3 V side of the shifters
                                         │                       ├─ 4 × TPS7A2018 1.8 V: VA L, VA R, VCP L, VCP R
                                         │                       └─ 2 × TPS7A2018 1.8 V: VL/VD + shifters, clocks
                                         └─ bead + 1 Ω ─ Schottky ─ 2 × 22 µF hold-up ─ 2 × TPS7A2036 3.6 V: VP L, VP R
```

The phone streams UAC2 into the S3, which runs the DSP and sends one stereo I2S stream through the 1.8 V level shifter; each CS43131, in mono mode, drives one channel's + and − legs, and both jacks tap the same legs. The local oscillators clock the DACs, so the phone's clock never sets audio timing. Both jacks report insertion straight to S3 GPIOs. In the power tree, a 20 V-rated load switch feeds the 3.3 V buck and the two VP rails; the buck feeds six 1.8 V LDOs (VA and VCP of each DAC, VL/VD, clocks), the S3 and the status LED; each DAC's VP comes from its own 3.6 V LDO.

## MCU: ESP32-S3, with ESP32-P4 as the hi-res upgrade path

The ESP32-S3 is the right first chip: it is the only ESP32 with native USB audio **and** Wi-Fi/BLE in one package, which OTA and the phone app both need. Espressif's `usb_device_uac` component (TinyUSB, UAC 2.0 with an asynchronous feedback endpoint) supports the S2, S3 and P4 ([Espressif USB device solutions](https://docs.espressif.com/projects/esp-iot-solution/en/latest/usb/usb_overview/usb_device_solutions.html)).

|  | ESP32-S3 | ESP32-P4 (+ ESP32-C6 for radio) |
| --- | --- | --- |
| USB | Full-speed (12 Mbit/s) OTG | High-speed (480 Mbit/s) OTG |
| Max stereo PCM | 24-bit / 96 kHz | 32-bit / 384 kHz |
| Wi-Fi / BLE | Built in | Needs a second chip (ESP-Hosted over SDIO/SPI) |
| CPU | 2 × Xtensa LX7 @ 240 MHz, SIMD | 2 × RISC-V @ 400 MHz, FPU, more SRAM |
| Board area / power | Small, one chip | Two chips, two antennas or shared, higher draw |

**Why 96 kHz is the S3 ceiling.** Full-speed isochronous endpoints carry at most 1023 bytes per 1 ms frame. 24-bit stereo at 96 kHz needs 96 × 2 × 3 = 576 bytes (about 582 with async headroom), or 776 bytes in 32-bit slots: both fit. At 192 kHz it needs 1152 bytes: does not fit. DSPi itself also tops out at 96 kHz, so the S3 loses nothing against it.

**DSP headroom.** DSPi runs its full chain on a 150 MHz RP2350. The S3 has 240 MHz cores with a SIMD extension and Espressif's `esp-dsp` biquad routines; budget one core for USB + DSP and one for Wi-Fi/BLE, the status LED and control. Delay lines live in the 512 KB of SRAM: 100 ms of 96 kHz stereo float takes 77 KB, already more than DSPi's 42 ms.

**Package.** Use the bare **ESP32-S3FN8**, with 8 MB of quad flash inside the package, its 40 MHz crystal and a chip antenna on the same board. No modules and no external flash anywhere on the product board.

- The in-package flash uses pins 30–35 (SPICS0, SPICLK, SPID, SPIQ, SPIWP, SPIHD): leave them unconnected. GPIO45 stays open so VDD\_SPI runs at 3.3 V ([ESP32-S3 datasheet](https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf) Tables 2-14, 3-4).
- The FN8 is rated to 85 °C ambient; the S3R8 only to 65 °C, which a dongle in a warm pocket can approach (Table 1-1). If delay lines ever need PSRAM, the ESP32-S3FH4R2 (4 MB flash + 2 MB PSRAM in package) is the next step up.
- The S3 has no audio PLL, so it never generates audio clocks from its own PLL; the oscillators set all audio timing.
- The S3's GPIO bank runs at 3.3 V only, so the 1.8 V DAC interface needs level translation (see DAC section).

**Upgrade path.** The DAC/amp and jack blocks sit on their own schematic sheet (audio), so a later P4 + C6 board can reuse them unchanged for 192/384 kHz.

## DAC and amp: dual-mono CS43131

Each channel gets its own CS43131, which contains both the DAC and a ground-centred class-H headphone amp rated at 2 Vrms into 600 Ω ([Headfonics, TC44C review](https://headfonics.com/ddhifi-tc44c-dac-review/)). The left chip plays L on its A output and inverted L on its B output; the right chip does the same for R. Commercial dual-CS43131 dongles rate the balanced output at roughly 120–250 mW into 32 Ω depending on supply design ([FiiO KA2](https://fiio.com/ka2), [Hidizs S8 Pro](https://head-fi.org/showcase/hidizs-s8-pro-robin.27188/)).

**Audio data path.** The S3 sends one plain 2-slot I2S stream to both chips. Each CS43131 runs in mono mode: chip L takes the left slot and chip R the right, and each drives output A with the signal and output B inverted. Both chips share one register setup apart from the slot select; balance trims are per channel in the DSP.

- At 96 kHz with 2 × 32-bit slots, BCLK is 6.144 MHz (24.576 MHz ÷ 4); at 88.2 kHz it is 5.6448 MHz (22.5792 MHz ÷ 4). Both are integer divisions of the oscillators.

**Clocking.** Two low-jitter oscillators (22.5792 MHz for 44.1k-family rates, 24.576 MHz for 48k-family) with tri-state outputs share one MCLK net; one is enabled at a time by GPIO. MCLK feeds both DACs over a short, series-terminated star route.

1. **Plan A (chosen):** CS43131 L is the serial-port clock master and generates BCLK/LRCK from MCLK; the S3 and CS43131 R are slaves. The datasheet supports master mode with slave chips, and the schematic is wired this way.
2. **Plan B (fallback):** the S3 is I2S master, clocked from MCLK as an external clock source, and both DACs are slaves. BCLK/LRCK are then integer divisions of the oscillator, not of the S3's PLL. *To confirm* that ESP-IDF supports an external I2S clock source on the S3.
3. **Plan C (fallback):** a small clock divider (tiny CPLD or 74LVC counter) generates BCLK/LRCK from MCLK.

USB runs asynchronous in every plan. The S3 measures the real LRCK rate against the USB start-of-frame (PCNT or DMA counts) and reports it on the feedback endpoint, keeping the FIFO half full. The phone's clock never touches the DAC clock.

**Logic levels.** The CS43131 interface supply (VL) is 1.8 V only; the S3's GPIO bank is 3.3 V, and a 1.8 V high does not meet the S3's input threshold.

| Signals | Direction | Translation |
| --- | --- | --- |
| BCLK, LRCK | DAC L → S3 | SN74AXC4T245 bank 1 (B → A) |
| SDIN, oscillator select | S3 → DACs | SN74AXC4T245 bank 2 (A → B) |
| I2C SDA/SCL to both DACs | Bidirectional | PCA9306, 10 kΩ pull-ups on both sides, bus at 100 kHz |
| RESET, INT | S3 → DACs / DACs → S3 | None: both pins sit in the VP domain, so 3.3 V logic connects directly; INT is open drain on the S3's internal pull-up |

The oscillators run at 1.8 V so MCLK reaches the DACs without translation; the S3's oscillator-select line crosses on the translator's spare bit.

**Control.** Both chips sit on the 1.8 V I2C bus. ADR to GND gives address 0x30 and ADR tied to VL gives 0x33, so neither chip needs an address resistor. Firmware handles volume in the DAC's 0.5 dB steps, digital filter choice, mute, pop-free power sequencing and headphone-detect interrupts.

**Alternatives considered**

| Option | Pros | Cons |
| --- | --- | --- |
| 2 × CS43131 (chosen) | Proven dongle topology, tiny WLCSP/QFN, integrated amp | Power capped by its internal amp; 1.8 V I/O needs translation |
| 2 × ESS ES9219C | Integrated amp, ESS sound and filters | Smaller hobbyist community, harder to source in small quantities |
| 2 × ES9039Q2M + discrete op-amp/buffer per channel | Higher SNR and power | Much bigger, needs ± rails, too hungry for phone power |

## Outputs: 3.5 mm single-ended and 4.4 mm balanced

Both jacks hang off the same four amp legs, so the board needs no extra amplifiers, relays or switches, and both jacks are live whenever their legs are driven.

| Jack | Tip | Ring 1 | Ring 2 | Ring 3 | Sleeve |
| --- | --- | --- | --- | --- | --- |
| 3.5 mm TRS (SE) | L+ | R+ | — | — | GND |
| 4.4 mm Pentaconn (BAL) | L+ | L− | R+ | R− | GND (shield) |

- **Jack detect.** Use jacks with a switched detect pin, read by the S3. SE mode drives only the + legs and mutes the − legs, which saves power and avoids driving an open leg. BAL mode drives all four.
- **Both jacks plugged.** The 3.5 mm jack is wired straight to L+ and R+, which BAL also uses, so SE cannot be muted while BAL plays. Firmware runs BAL mode and flashes a warning on the status LED; the SE headphone plays at half the balanced voltage. Hard isolation would need a 4.4 mm jack with break contacts on the + legs, or an analog switch that costs THD and output impedance; neither is in rev A.
- **Gain.** Low/high gain, toggled by the button or the app. SE output is half the balanced voltage, so set a lower default volume on SE to protect sensitive IEMs.
- **Protection.** Bidirectional low-capacitance ESD diodes on each leg at the jack, because the ground-centred outputs swing either side of ground. The legs carry no series part, not even a 0 Ω or bead: anything in series sits outside the amp's feedback loop and adds directly to output impedance, which must stay under 1 Ω so IEM frequency response is unaffected.
- **Layout.** The L and R channel cells are identical copies (moved, not mirrored), so the channels match; each HPREF pin is Kelvin-sensed at the 3.5 mm sleeve pad; the four amp legs stay at least 5 mm from the RF feed. The antenna sits at the plug end beside the S3, about 25 mm from the jacks, over a zone with solid L2 ground in between.
- **Plug clearance.** 4.4 mm plug barrels can be 10–12 mm across. Check in CAD that a 3.5 mm and a 4.4 mm plug fit side by side at the chosen jack spacing.

## Power and the USB-C plug

Everything runs from the phone's 5 V VBUS, so the design target is under about 150 mA while playing, with radios mostly off.

**Power tree**

1. VBUS → 1 µF plus a 1 Ω + 4.7 µF snubber (5.7 µF in all, under the USB 10 µF limit) → TPS22810 load switch → bulk capacitance. The snubber holds hot-plug ringing to about 5.7 V and the switch is rated 20 V; CT = 100 nF ramps VBUS\_SW over about 9 ms, and a 200k/100k divider on EN/UVLO turns it on at 3.7 V and off at 3.4 V. Every capacitor on VBUS is 25 V X7R.
2. 3.3 V buck (TPS62840, forced PWM at 1.8 MHz: one fixed tone far above audio, no PFM bursts) → ESP32-S3, the status LED, the 3.3 V side of the translators, and the input of every 1.8 V LDO.
3. Six TPS7A2018 1.8 V LDOs (7 µVrms, 1 × 1 mm), each with its own bead + 1 Ω + 10 µF input filter, so no LDO's load current flows through another's filter: VA left and VA right (each DAC's reference and modulator), VCP left and VCP right (each DAC's charge pump, a pulsed load kept off VA), VL/VD (both DACs' interface and core, and the translators' 1.8 V side), and clocks (the two oscillators and their select gate only).
4. All six share AUDIO\_EN on GPIO12, because VL and VA must rise with VD; the LDOs' internal pull-downs keep them off until firmware enables them.
5. VP, the amp's high-voltage rail: VBUS\_SW → bead + 1 Ω (damped) → Schottky → 2 × 22 µF hold-up → one TPS7A2036 (3.6 V) per DAC, enable tied to input. VP rises first; on unplug the Schottky stops it draining back into VBUS and the hold-up keeps it at 3.6 V until reset is low and every other rail has gone. 3.6 V is inside the 3.3–5.25 V high-swing range and well below the 6.3 V absolute maximum.
6. No separate LED supply: the status LED runs from 3.3 V.

**Power policy in firmware**

- Wi-Fi on only during OTA or when the user turns it on; the S3 can pull several hundred mA in Wi-Fi transmit bursts, which some phones will refuse.
- BLE advertising at a slow interval when idle; connected only while the app is open.
- The status LED dims, and turns off after a timeout.
- Unused DAC legs and the DACs themselves power down on no-stream or no-jack.

**USB-C plug**

- Straddle-mount SMD male USB-C plug (USB 2.0 type: VBUS, GND, D+, D−, CC) at the board edge, with shell tabs. A straddle plug has pads on both faces and needs a 0.8 mm board, so it breaks the one-face assembly (see Assembly). A short captive cable to a moulded plug avoids that, at the cost of the direct-plug form.
- 5.1 kΩ Rd on CC so the phone sees a sink and turns on VBUS; the USBLC6 ESD array sits straight behind the D+/D− pins.
- The case clamps the plug shell and is screwed to the board at H1 and H2, either side of the plug, so the plastic, not the solder joints, takes the leverage. At 68.5 mm the board is about twice rev 3's estimate, so the lever on the phone's port is longer: keep the dongle under 15 g, or take the cable option.
- No second USB port: hosts the plug cannot reach use a small USB-C (female) adapter.

## Board layout, case and phone compatibility

Everything sits on one face of one 4-layer board, 30.5 × 68.5 × 0.8 mm. The other face carries only ground and bare test pads. A script generates the board from the netlist (tools/pcbgen.py). It has placement, outline, holes, planes, keep-outs, net classes and design rules. Tracks are not routed yet.

![Rev A floorplan, top face: zones A to D from the plug end, M3 holes H1 to H3, antenna keep-out](../schematic/out/pcb_floorplan.png)

**Floorplan.** Four zones from the plug end, noisiest first, so each zone's currents return through ground under that zone and never cross the analog cells.

| Zone (from the plug) | Parts | Span |
| --- | --- | --- |
| A. Digital, RF, power entry | USB-C plug, USBLC6 ESD, CC resistor; load switch and buck on the right edge with a tight switching loop; ESP32-S3 with its crystal; chip antenna on the left edge beside the S3's RF pin; status LED | 0–20.5 mm |
| B. Interface, LDOs, clocks | 1.8 V ↔ 3.3 V translators, VL/VD and clock LDOs, both oscillators and the select gate on the centre line, I2C translator, VP pre-filter and Schottky, side button on the right edge | 20.5–30.4 mm |
| C. Analog | Two channel cells, 15 mm wide: CS43131 in the middle, its VA, VCP and VP LDOs in a row above it, decoupling in the datasheet's order with the smallest capacitor nearest each pin | 30.4–44.7 mm |
| D. ESD, Kelvin ties, jacks | Output ESD diodes, jack-detect resistors, HPREF net ties at the 3.5 mm sleeve pad, 3.5 mm jack (left), 4.4 mm jack (right), an M3 hole between them | 44.7–68.5 mm |

**Why 68.5 mm.** Rev 3 estimated 31–35 mm, assuming shallow jacks and a few regulators. One component face, eight LDOs with their filters, the two 15 mm channel cells and the jacks' full depth (about 21–22 mm each) set the real length. To shorten it, pick a shallower or mid-mount 4.4 mm jack (5–8 mm), or move to the cable plug so length no longer loads the phone port.

**Channel cells.** The right cell is the left cell moved 15 mm sideways, not mirrored. Both channels then see the same trace lengths, via positions and coupling, so their noise, crosstalk and distortion match. The clocks reach both cells from the centre line above them, and nothing digital crosses a cell.

**Stackup** (0.8 mm, ENIG finish)

| Layer | Use |
| --- | --- |
| L1, component face | Parts, short signal routes, ground fill between them |
| L2 | Solid ground, never cut or split: the return path for everything on L1, 0.1 mm below it |
| L3 | Power runs (LDO outputs to the DACs, VP) inside a ground fill |
| L4, bare face | Ground fill stitched to L2; bottom test pads |

One unbroken ground, with no split planes and no separate analog ground. The zones keep the currents apart; a split would only force return currents around the gap. The thin prepreg under L1 keeps every L1 loop tight against L2. The design stays inside an assembler's standard 4-layer rules (0.1 mm track and gap, 0.2 mm drills, through vias only); 6 layers would add cost without a quieter ground.

**Layout rules** (in the KiCad project as net classes and custom DRC rules)

- Headphone legs 0.4–0.5 mm wide, as short as the jacks allow, routed as pairs, with nothing in series.
- HPREF: four separate thin traces, each from its DAC pin to the 3.5 mm sleeve pad, meeting ground only there (Kelvin sense, DS1155F2 Sec. 8.3).
- Clocks and I2S at least 1 mm from the headphone legs and HPREF, and 0.5 mm from the FILT+/FILT− and VA networks; 22 Ω source resistors at each driving pin.
- Buck switch node at least 0.5 mm from all other copper; its input and output capacitor loop on L1 over unbroken L2.
- Headphone legs at least 5 mm from the RF feed.
- Pads join copper fills through thermal spokes, so both ends of an 0402 reflow together and nothing tombstones.
- 0.15 mm courtyard spacing for placement and rework; pads at least 0.5 mm from the edge so depanelling does not crack capacitors.
- 0805 X7R capacitors on VBUS and VP, for margin against DC-bias derating.

**Antenna.** The ceramic chip antenna sits on the left edge at the S3's RF pin, with its pi matching network beside it. A keep-out on all four layers clears copper under and around it. The analog cells start about 9 mm further along the board and the jacks about 25 mm away. Tune the matching network inside the printed case.

**Assembly.** The boards are bought assembled, so the layout follows pick-and-place practice:

- Every part on one face, with three asymmetric fiducials (1 mm copper, 2 mm mask opening).
- Reference designators on the fab layer, because the assembler works from the placement file; pin-1 and polarity marks stay on silk.
- 0402 is the smallest size, and values are pooled to 43 BOM lines.
- Through-hole pins on the chosen jacks and plug go pin-in-paste in the same reflow.

The one exception is the straddle plug: its pads on the bare face need a second paste print and pass, or a hand-soldering step. The cable-plug option removes it. Test pads TP5–TP16 are bare copper on the bare face, at 2.8 mm pitch for a pogo-pin fixture, and add no assembly step.

**Case and mounting.** The case is a 3D-printed two-part shell. Three M3 holes (3.2 mm, unplated) take screws into heat-set brass inserts in the case:

- H1 and H2 sit either side of the plug, so the case clamps the board where the phone's leverage arrives.
- H3 sits between the jacks, so pushing a headphone plug in loads the case rather than the solder joints.

No outer-layer copper sits under a 5.5 mm screw head plus 0.5 mm, so a screw cannot short anything. The bare face lies on the case floor. A light pipe, or a thin printed wall, sits over the status LED, and a flexible key in the wall presses the side button. Print in PETG or ASA rather than PLA, which creeps and softens in a warm pocket or car. The STEP model (out/esp32-dongle.step) is the reference for the case design.

**Checks so far.** KiCad's DRC finds no courtyard, clearance or edge errors in the placement. The remaining reports are expected before routing: 268 unconnected pairs, and on unrouted pads 10 thermal-spoke and 2 isolated-fill warnings, plus 7 silkscreen notes.

**Working with any phone**

- **Class-compliant UAC2, no drivers:** the same audio interface works on Android, USB-C iPhones and iPads, Windows, macOS and Linux. DSPi's UAC2 device already plays on macOS, Windows, Linux and iOS ([CNX Software](https://www.cnx-software.com/2026/10/07/dspi-firmware-turns-raspberry-pi-rp2040-rp2350-into-a-usb-sound-card-with-an-onboard-dsp-engine/)).
- **UAC1 fallback:** an optional mode, chosen in the app or by a double press of the button, for older hosts that only support UAC 1.0. It is limited to 48 kHz.
- **Lightning iPhones:** the male USB-C plug cannot fit them. They need Apple's Lightning-to-USB camera adapter plus a small USB-C (female) to USB-A adapter on the dongle's plug. Camera adapters have historically allowed accessories only about 100 mA (approximate), so expect Wi-Fi off and the status LED dimmed there, or use the USB 3 camera adapter with its own power input.
- **Weak phone ports:** stay inside the power budget in the power section, so phones that limit accessory current still run it.
- **No app needed:** the last preset loads at boot and the phone's volume keys work through standard UAC volume control. The app adds DSP control over USB (Android, desktop) or BLE (iPhone, any phone).

## Status LED

One common-anode RGB LED shows state by colour and blink: sample-rate family, SE/BAL mode, BLE connected, OTA in progress, clip and the both-jacks warning. It has no driver chip: the anode sits on 3.3 V and each cathode sinks through 470 Ω into an S3 GPIO (9, 10, 11). While audio plays, firmware drives it static or with LEDC PWM above 100 kHz, so its current never steps at an audio-band rate in the ground plane; at idle it can dim at any rate.

Pick a part whose green and blue forward voltage stays under about 2.8 V at 1 mA, so all three colours light from 3.3 V. Sample rate and preset names, which the dropped matrix would have shown, go to the app instead.

## Firmware: DSP port, OTA and recovery

The firmware is ESP-IDF with TinyUSB UAC2, a float DSP chain modelled on DSPi, and dual-partition OTA with rollback. DSPi is GPL-3.0 ([WeebLabs/DSPi](https://github.com/WeebLabs/DSPi)): porting its code makes this firmware GPL-3.0 too; reimplementing the features from its documentation avoids that if you want a different licence.

**Core split**

- Core 1: USB audio RX → DSP chain → I2S out, in fixed 1 ms blocks, highest priority. The async feedback value is computed here from measured LRCK counts per USB frame.
- Core 0: Wi-Fi/BLE stacks, command protocol, status LED, button, storage, OTA.

**DSP feature parity with DSPi (stereo dongle subset)**

| DSPi feature | In this design |
| --- | --- |
| 10-band parametric EQ per input and output, 14 filter types | Same, per channel and per output leg; import AutoEQ headphone profiles |
| Crossovers (LR / Butterworth / Bessel) | Kept for users who drive active speakers from the balanced out |
| Per-output delay (42 ms on RP2350) | Longer, using PSRAM |
| Volume leveller and brickwall limiter | Same |
| ISO 226 loudness compensation tracking volume | Same, tied to the DAC volume |
| BS2B headphone crossfeed | Same; a headline feature for a headphone dongle |
| Subharmonic synth, psychoacoustic bass, tube emulation | Same, CPU permitting; profile on hardware first |
| Matrix mixer with gain and phase per crosspoint | 2 inputs × 4 output legs |
| 10 presets, startup preset, fade on switch | Same, stored in NVS |
| Third-octave RTA, signal generator | Same |
| Firmware update over USB | USB plus Wi-Fi OTA (below) |

Feature list from the [DSPi README](https://github.com/WeebLabs/DSPi).

**Button**

| Press | Action |
| --- | --- |
| Held while plugging in | ROM USB download mode (GPIO0 boot strap): reflash over the dongle's own plug, whatever state the firmware is in |
| Short press | Toggle low/high gain |
| Double press | Switch between UAC2 and the UAC1 fallback; the dongle re-enumerates |
| Held for 5 s after boot | Boot the factory recovery partition, ready to receive an update from the app |

**Flashing and updates**

1. **Factory flash:** over the same USB-C plug. The S3's built-in USB-Serial/JTAG shares the USB pins and can reset the chip into its ROM bootloader, so a blank chip flashes without pressing anything; the UART pins are also on test pads for the fixture.
2. **OTA over Wi-Fi:** `esp_https_ota` into `ota_0` / `ota_1` partitions; the app pushes a signed image or the device pulls from a release URL. The new image must confirm itself after boot or the bootloader rolls back.
3. **Update over USB from the app:** a vendor command streams the image into the inactive OTA slot, like DSPi's update-without-BOOTSEL.
4. **Update over BLE:** slower fallback when Wi-Fi is not available.
5. **Recovery, two levels:** the factory partition, entered by rollback or by holding the button 5 s after boot, receives an update from the app. Below that, holding the button while plugging in starts the ROM download mode, which works even with an erased or corrupt flash.
6. **Safety:** Secure Boot v2 image signing and optional flash encryption, with the ROM set to secure download mode so it accepts only signed writes and gives no flash reads. These eFuses are permanent, so the factory flow is flash → test → burn eFuses, in that order.

## Control protocol and apps (phase 2)

One binary command set (modelled on DSPi's vendor commands: get/set parameter, preset load/save, telemetry, change notifications, enter-update) runs over three transports, so the apps share one protocol layer.

| Transport | Used by | Note |
| --- | --- | --- |
| USB vendor interface (WinUSB / libusb) | Windows, macOS, Linux desktop app; Android app | Composite device beside the UAC2 audio interface, as DSPi does |
| BLE GATT service | iOS app; any platform without USB access | iOS generally does not let apps open a vendor USB interface on an accessory, so BLE is the iPhone path |
| Wi-Fi (local HTTP/WebSocket) | OTA, optional web UI | Off by default for power |

**App stack.** One codebase for Android, iOS and desktop (Flutter or Kotlin/Compose Multiplatform), with the protocol in a shared library. The app auto-opens when the dongle is attached on Android (USB device intent filter) and auto-connects over BLE on iOS. The firmware must work fully without the app: the last preset loads at boot and the phone's volume keys control the DAC volume through standard UAC2 volume controls.

## Schematic and simulation

The rev A schematic is four KiCad sheets (power, MCU, audio, clocks) generated from a script, and all 536 pins in KiCad's own netlist match the design description. KiCad 7's command line has no ERC, so the same rules were re-run on that netlist: no undriven power pins, output conflicts, single-pin nets or undecoupled rails remain. Run KiCad's ERC in the GUI once before layout.

| Check | Result | Change made |
| --- | --- | --- |
| Hot-plug ringing on VBUS (1 m cable) | 8.4 V peak with the 1 µF alone, over the TPS22917's 6 V absolute maximum; about 5.7 V with a 1 Ω + 4.7 µF snubber | TPS22810 (20 V) + snubber; 25 V capacitors |
| Plug-in order (rev 4) | VP reaches 3.0 V at 7.3 ms, VBUS\_SW 4.5 V at 9.7 ms, 3.3 V at 14.7 ms, the 1.8 V rails at 30.7 ms (firmware enable): VP first, as required | — |
| Inrush (rev 4) | A 5 A spike for about 3 µs charging the 5.7 µF input capacitance through the cable, which the USB limit on input capacitance allows for; then 220 mA for about 1 ms while the buck soft-starts at its 0.3 A limit | CT = 100 nF |
| Unplug order (rev 4) | Brown-out pulls reset low 0.4 ms after the switch opens and the 1.8 V rails are under 0.9 V by 1.8 ms; VP is still 3.60 V at each of those points and 19 ms later | Schottky + 2 × 22 µF hold-up; fixes rev 3's 0.15 ms VP dip |
| LDO input filter (bead + 1 Ω + 10 µF) | −61 dB at the 1.8 MHz buck frequency; without the 1 Ω it peaks +7.4 dB | Kept on all six 1.8 V LDOs |
| VP pre-filter (bead + 10 µF) | Peaks +7.9 dB near 50 kHz | 1 Ω added: no peak, −51 dB at 1 MHz |
| Supply noise at the outputs (noise budget) | Rev 3: VBUS ripple through VP raises the 0.55 µV idle noise by 16 dB. Rev 4: all supply paths add 15 nV, a 0.003 dB rise | Separate VA and VCP LDOs; a 3.6 V LDO per VP |
| DAC I2C rise time through the PCA9306 | 46 ns with 2.2 kΩ; 209 ns with 10 kΩ on the 3.3 V side, inside the 300 ns fast-mode limit | Pull-ups → 10 kΩ |
| Output impedance into a 2-way IEM (4–45 Ω) | Response shifts 0.09 dB at 0.05 Ω, 1.6 dB at 1 Ω, 2.9 dB at 2 Ω | No series parts on the legs |

The models are behavioural, built from datasheet numbers (switch slew, start-up delays, current limits, dropout). Confirm the 9 ms ramp and the unplug window on the first boards.

## Cost-down

Rev 3 applies every cut that keeps the sound, both outputs and the feature list: 249 fewer placements, 17 fewer BOM lines and one assembly side instead of two. The cuts in the second table change the product and need a decision.

Rev 4 spends part of that back on sound and reliability: 32 placements and 5 BOM lines, mostly the five extra LDOs and their filters (see Rev 4 changes). The cost options below were all decided in favour of fidelity.

| Cut (applied) | Placements saved | Why it is safe |
| --- | --- | --- |
| LED matrix and IS31FL3741A | 229 | Requested; the app shows what the matrix would have |
| Three addressable LEDs, level shifter, LED load switch → one RGB LED + 3 resistors | 8 | Same states by colour; no 5 V LED rail |
| S3R8 + external flash → S3FN8 | 3 | SRAM covers DSPi-class delay; higher temperature rating |
| External pull-ups/downs → S3 internal pulls (boot, button, INT, jack detects) and the LDOs' own EN pull-downs | 6 | Datasheet reset states checked per pin; DAC reset keeps its pull-down |
| DAC R address resistor → ADR tied to VL | 1 | 0 Ω to VL is a listed address option |
| 0 Ω / bead parts on the output legs | 4 | They were fitted as 0 Ω |
| VP damping (added) | −2 | Simulation showed a +7.9 dB peak |
| Value pooling | 0 | 38 lines: seven capacitor values, every resistor 0402 1 % |

| Option | Saves | Costs the product | Decision (rev 4: fidelity first) |
| --- | --- | --- | --- |
| One CS43131 in stereo, 3.5 mm only | 1 DAC, 3 LDOs, about 18 passives, 2 ESD diodes, the 4.4 mm jack | Balanced output, the product's main feature | Not taken: dual-mono kept |
| Keep dual-mono, drop the 3.5 mm jack | 1 jack and the both-jacks conflict | SE users need a 4.4 → 3.5 mm adapter that leaves the − legs open | Not taken: both jacks kept |
| One 24.576 MHz oscillator; CS43131 PLL makes 22.5792 MHz | Second low-jitter XO, inverter and 3 passives | PLL jitter on 44.1 kHz-family rates; the datasheet does not specify audio performance in PLL mode | Not taken: two oscillators, now on their own LDO |
| 2-layer PCB | Board price | No inner ground under a 0.4 mm QFN-56, two DACs and the radio: risk of hiss and Wi-Fi coupling | Not taken: 4 layers |
| 6-layer PCB | — (adds cost) | Roughly doubles the bare board price | Not needed: 4 layers already give one unbroken ground under every route |
| Drop the button | 1 part and the case key | UAC1 fallback and gain move to the app | Not taken: the button is now the ROM-download recovery |

Outside the schematic: draw passives and common parts from the assembler's stock library to avoid per-line setup fees; panelize the board; flash and test through the USB plug with an audio loopback on the jacks, keeping the bare-face test pads for a fixture if yield needs one; and print the case in a translucent filament so a thin wall over the status LED replaces a light pipe.

## Draft BOM

Key parts as drawn in the rev A schematic; passives and test pads are not listed. The full board is 143 placements on 43 BOM lines.

| Block | Part | Qty |
| --- | --- | --- |
| MCU | ESP32-S3FN8 bare QFN-56 (8 MB quad flash in package) | 1 |
| MCU crystal | 40 MHz crystal, 2016 | 1 |
| Antenna | 2.4 GHz ceramic chip antenna + pi matching network | 1 |
| DAC + amp | Cirrus Logic CS43131-CNZ (QFN-40) | 2 |
| Audio clocks | 22.5792 MHz and 24.576 MHz low-jitter oscillators, 1.8 V, output tri-stated when disabled | 2 |
| Oscillator select | 74LVC1G04 inverter | 1 |
| Analog supplies | TPS7A2018 ultra-low-noise LDO (X2SON 1 × 1 mm): VA and VCP of each DAC | 4 |
| Interface supply | TPS7A2018 for VL/VD and the translators | 1 |
| Clock supply | TPS7A2018 for the oscillators and select gate | 1 |
| VP supplies | TPS7A2036 (3.6 V), one per DAC | 2 |
| VP reverse blocking | B5819WS Schottky (40 V, 1 A) | 1 |
| Digital supply | TPS62840 3.3 V buck + 2.2 µH inductor | 1 |
| VBUS input | TPS22810 load switch (20 V abs max, CT slew, UVLO) + 1 Ω / 4.7 µF snubber | 1 |
| USB ESD | USBLC6-2SC6 | 1 |
| Audio-bus translator | SN74AXC4T245, 1.8 V ↔ 3.3 V | 1 |
| I2C translator | PCA9306 | 1 |
| USB plug | USB-C 2.0 male plug, straddle mount for a 0.8 mm board | 1 |
| Jacks | 3.5 mm TRS with an isolated detect switch; 4.4 mm Pentaconn with detect (both still to select) | 1 each |
| Output protection | Bidirectional low-capacitance ESD diode per leg | 4 |
| Supply filters | 600 Ω @ 100 MHz ferrite beads (six LDO inputs, one VP pre-filter) | 7 |
| Button | Side-actuated SMD tactile switch (Panasonic EVQPUL class) | 1 |
| Status LED | RGB LED, common anode, low-Vf green and blue | 1 |
| Mounting | M3 holes, 3.2 mm unplated; heat-set inserts in the case | 3 |
| Assembly | Fiducials, 1 mm | 3 |

## Risks, open questions and next steps

The datasheet items are closed; the biggest open items are now on the bench (mono-mode I2S with DAC L as clock master across both chips, and how much current target phones allow) and in layout (the plug style, the jack parts, then routing).

**Risks**

| Risk | Impact | Mitigation |
| --- | --- | --- |
| DAC L as clock master with DAC R as slave misbehaves on hardware | Clocking redesign | Plan B (S3 master on external MCLK), then plan C (divider); eval-board test before layout is frozen |
| Straddle plug needs pads on the bare face | A second paste print and reflow, or hand soldering; the board is fixed at 0.8 mm | Confirm with the assembler; or a short captive cable plug, which keeps one-face assembly |
| 68.5 mm board is a long lever on the phone port | Bent plug or damaged port | Case screwed at the plug (H1/H2); under 15 g; shallower jacks; or the cable plug |
| Jack footprints are placeholders | Zone D and the board length change | Select the 3.5 mm (isolated detect) and 4.4 mm parts and replace the footprints before routing |
| Side button faces the wrong way | Button cannot be pressed through the case | Check the switch drawing's actuator direction against the placement |
| Phone refuses or browns out the dongle on Wi-Fi bursts | Dropouts, disconnects | Wi-Fi only for OTA; measure peak current on target phones early |
| Lightning camera adapter caps current near 100 mA | Dongle resets on older iPhones | Wi-Fi off and LED dimmed on low-power hosts; USB 3 adapter with power input |
| A chosen oscillator does not tri-state its output when disabled | Two clocks fight on MCLK | Check the XO datasheet before ordering |
| RF or digital noise into the analog stage | Audible hiss or buzz | Zoned floorplan, eight LDOs, unbroken L2 ground, Wi-Fi off while streaming |
| Chip antenna detuned in the case | Short Wi-Fi/BLE range | Tune the matching network in the printed case |
| Printed case creeps or inserts loosen | Plug or jacks carry the load | PETG or ASA, heat-set brass inserts, solid infill around the plug clamp |
| Both jacks plugged at once | SE headphone plays during BAL listening | Firmware warning on the status LED; hard isolation deferred past rev A |
| DSP load at 96 kHz with all effects on | Glitches | Profile per effect; cap enabled effects at high rates |

**Open questions**

- Licence: port DSPi code under GPL-3.0, or reimplement the features?
- Plug: a direct straddle plug on a 0.8 mm board, or a short captive cable?
- Which 3.5 mm and 4.4 mm jacks? They set zone D and the board's length.
- Case filament and colour, which set how bright the status LED must be.

**Next steps**

- [ ] Breadboard: ESP32-S3 dev board + two CS43131 eval boards, get UAC2 → I2S → balanced audio playing in mono mode, with async feedback from measured LRCK
- [ ] Measure phone current limits (Android and iPhone) with Wi-Fi on and off
- [ ] Port a first DSP slice (EQ + crossfeed + limiter) and profile CPU load at 96 kHz
- [ ] Pick the RGB LED (green and blue under 2.8 V at 1 mA) and oscillators that tri-state when disabled
- [ ] Choose the plug style and the two jacks; replace the placeholder footprints and check plug clearance side by side
- [ ] Check the side button's actuator direction against its drawing
- [ ] Run KiCad's ERC in the GUI once (KiCad 7's command line has none)
- [ ] Route rev A: headphone legs and HPREF Kelvin traces first, then clocks and I2S, then power on L3; re-run DRC
- [ ] Design the printed case around the STEP model, with heat-set inserts at H1–H3
- [ ] OTA with rollback, the ROM-download recovery and the USB update path working on rev A
