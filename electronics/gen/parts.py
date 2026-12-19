"""The parts the circuit uses: symbol, value, footprint, JLCPCB part number,
manufacturer's number, and whether it is soldered by hand.

The JLCPCB numbers were read from jlcpcb.com on 2026-12-16, and those of the
valves' current sensor and of the valve drivers' fuses on 2026-12-18.  Parts
without a number are fitted by hand, or not at all.

``JLC_TURN`` is how far JLCPCB's footprint of each placed part is turned from
KiCad's: ``jlc_check.py`` finds it, and fails if a number here is wrong.
"""

FP = {
    "r0603": "Resistor_SMD:R_0603_1608Metric",
    "sot23": "Package_TO_SOT_SMD:SOT-23",
    "htssop16": "Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm_Mask2.66x2.46mm",
    "r2512": "Resistor_SMD:R_2512_6332Metric",
    "c0603": "Capacitor_SMD:C_0603_1608Metric",
    "c0805": "Capacitor_SMD:C_0805_2012Metric",
    "c1206": "Capacitor_SMD:C_1206_3216Metric",
    "led0805": "LED_SMD:LED_0805_2012Metric",
    "fb0603": "Inductor_SMD:L_0603_1608Metric",
    "ptc1812": "Fuse:Fuse_1812_4532Metric",
    "ptc1206": "Fuse:Fuse_1206_3216Metric",
    "smb": "Diode_SMD:D_SMB",
    "xtal": "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
    "elec": "Capacitor_SMD:CP_Elec_6.3x7.7",
    "jp_closed": "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
    "jp_open": "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    "hole_m3": "MountingHole:MountingHole_3.2mm_M3",
    "term508_2": "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal",
    "term381_3": "Connector_Phoenix_MC:PhoenixContact_MC_1,5_3-G-3.81_1x03_P3.81mm_Horizontal",
    "term381_4": "Connector_Phoenix_MC:PhoenixContact_MC_1,5_4-G-3.81_1x04_P3.81mm_Horizontal",
    "term381_6": "Connector_Phoenix_MC:PhoenixContact_MC_1,5_6-G-3.81_1x06_P3.81mm_Horizontal",
    "term381_8": "Connector_Phoenix_MC:PhoenixContact_MC_1,5_8-G-3.81_1x08_P3.81mm_Horizontal",
    "db9": "Connector_Dsub:DSUB-9_Socket_Horizontal_P2.77x2.84mm_EdgePinOffset7.70mm_Housed_MountingHolesOffset9.12mm",
    "usb_b": "Connector_USB:USB_B_OST_USB-B1HSxx_Horizontal",
    "isp": "Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical",
    "header_1x5": "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
    "fuse_holder": "Fuse:Fuseholder_Clip-5x20mm_Littelfuse_111_Inline_P20.00x5.00mm_D1.05mm_Horizontal",
    "button": "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A",
    "stepstick": "Module:Pololu_Breakout-16_15.2x20.3mm",
}

# Kind: the hole its pins get, mm, where the part that is ordered needs a
# larger one than KiCad's footprint has, which is drawn for another maker's
# part.  From the data sheets of the parts in PART, read 2026-12-18.
HOLE = {
    "fuse_holder": 1.4,  # legs of 1.1 x 0.35 mm, 1.15 from corner to corner; KiCad has 1.05
    "stepstick": 1.0,  # the socket strip's legs are 0.64 x 0.4 mm, its data sheet asks for 1.02; KiCad has 0.8
    "term508_2": 1.6,  # pins 1 mm square, data sheet 1.6; KiCad has 1.4
    **{f"term381_{n}": 1.4 for n in (3, 4, 6, 8)},  # pins 0.8 mm wide, data sheet 1.4; KiCad has 1.2
}
# Kind: the drawing of the part for KiCad's 3D view, where KiCad's library of
# models has none for the footprint.  shapes.py draws them, as plain blocks.
SHAPE = {"ptc1812": "fuse_1812", "button": "button", "usb_b": "usb_b", "fuse_holder": "fuse_clips", "stepstick": "socket_strips"}
# Those footprints are copies in the project's own library, olf_driver/olf_driver.pretty,
# which layout.py writes: KiCad's check compares each footprint on the board with its library.
LOCAL = "olf_driver"
OWN = {}  # footprint: (KiCad's library it is copied from, its hole or None, its shape or None)
for _kind in sorted(set(HOLE) | set(SHAPE)):
    _lib, _name = FP[_kind].split(":")
    OWN[_name] = (_lib, HOLE.get(_kind), SHAPE.get(_kind))
    FP[_kind] = f"{LOCAL}:{_name}"

# kind: (symbol, value, footprint, JLCPCB number, manufacturer's number, by hand)
PART = {
    "mega2560": ("MCU_Microchip_ATmega:ATmega2560-16A", "ATmega2560-16AU", "Package_QFP:TQFP-100_14x14mm_P0.5mm", "C22460", "ATMEGA2560-16AU", False),
    "mega328": ("MCU_Microchip_ATmega:ATmega328P-A", "ATmega328P-AU", "Package_QFP:TQFP-32_7x7mm_P0.8mm", "C14877", "ATMEGA328P-AU", False),
    "ft4232": ("Interface_USB:FT4232H", "FT4232HL", "Package_QFP:LQFP-64_10x10mm_P0.5mm", "C56742", "FT4232HL-REEL", False),
    "tbd62783": ("Transistor_Array:TBD62783A", "TBD62783AFWG", "Package_SO:SOIC-18W_7.5x11.6mm_P1.27mm", "C146353", "TBD62783AFWG,EL", False),
    "ina169": ("Amplifier_Current:INA169", "INA169", "Package_TO_SOT_SMD:SOT-23-5", "C44322", "INA169NA/3K", False),
    "efuse": ("Power_Management:TPS26600PWP", "TPS26600", "htssop16", "C544399", "TPS26600PWPR", False),
    "nmos": ("Transistor_FET:2N7002", "2N7002", "sot23", "C8545", "2N7002", False),
    "npn": ("Transistor_BJT:MMBT3904", "MMBT3904", "sot23", "C20526", "MMBT3904", False),
    "buffer": ("74xx:74AHCT125", "SN74AHCT125PWR", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "C36365", "SN74AHCT125PWR", False),
    "max3232": ("Interface_UART:MAX3232", "SP3232EEY", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm", "C13482", "SP3232EEY-L/TR", False),
    "sp3485": ("Interface_UART:SP3485EN", "SP3485EN", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "C8963", "SP3485EN-L/TR", False),
    "ldo33": ("Regulator_Linear:AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "C6186", "AMS1117-3.3", False),
    "usblc6": ("Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519", "USBLC6-2SC6", False),
    "eeprom": ("Memory_EEPROM:93LCxxBxxOT", "93LC56B", "Package_TO_SOT_SMD:SOT-23-6", "C190271", "93LC56BT-I/OT", False),
    "xtal16": ("Device:Crystal_GND24", "16 MHz 9pF", "xtal", "C13738", "X322516MLB4SI", False),
    "xtal12": ("Device:Crystal_GND24", "12 MHz 20pF", "xtal", "C9002", "X322512MSB4SI", False),
    "c_xtal16": ("Device:C", "12p", "c0603", "C38523", "CL10C120JB8NNNC", False),
    "c_xtal12": ("Device:C", "27p", "c0603", "C107045", "CC0603JRNPO9BN270", False),
    "c100n": ("Device:C", "100n 50V", "c0603", "C14663", "CC0603KRX7R9BB104", False),
    "c100n_r": ("Device:C", "100n 50V", "c0603", "C14663", "CC0603KRX7R9BB104", False),
    "c10n": ("Device:C", "10n 50V", "c0603", "C57112", "0603B103K500NT", False),
    "c4u7": ("Device:C", "4.7u 25V", "c0805", "C1779", "CL21A475KAQNNNE", False),
    "c10u": ("Device:C", "10u 25V", "c0805", "C15850", "CL21A106KAYNNNE", False),
    "c10u50": ("Device:C", "10u 50V", "c1206", "C13585", "CL31A106KBHNNNE", False),
    # 6.3 x 7.7 mm.  JLCPCB places this one in its Economic service; ROQANG's RVT1H101M0607 (C3151829), which was
    # here first, only in Standard.  ACMECON's RVT1H101M0607 (C22383806) is a second of the same size that it does.
    "c100u": ("Device:C_Polarized", "100u 50V", "elec", "C18203137", "189RV0057", False),
    "r120": ("Device:R", "120", "r0603", "C22787", "0603WAF1200T5E", False),
    "r220": ("Device:R", "220", "r0603", "C22962", "0603WAF2200T5E", False),
    "r1k": ("Device:R", "1k", "r0603", "C21190", "0603WAF1001T5E", False),
    "r2k2": ("Device:R", "2.2k", "r0603", "C4190", "0603WAF2201T5E", False),
    "r10k": ("Device:R", "10k", "r0603", "C25804", "0603WAF1002T5E", False),
    "r12k": ("Device:R", "12k 1%", "r0603", "C22790", "0603WAF1202T5E", False),
    "r20k": ("Device:R", "20k 1%", "r0603", "C4184", "0603WAF2002T5E", False),
    "r100k": ("Device:R", "100k", "r0603", "C25803", "0603WAF1003T5E", False),
    "r39k": ("Device:R", "39k 1%", "r0603", "C23153", "0603WAF3902T5E", False),
    "r3k6": ("Device:R", "3.6k 1%", "r0603", "C22980", "0603WAF3601T5E", False),
    "r_slot": ("Device:R", "more current", "r0603", "", "a resistor: see the README", False),  # a place left empty
    "shunt": ("Device:R", "0.2 1% 3W", "r2512", "C2903473", "HoJLR2512-3W-200mR-1%", False),
    "ferrite": ("Device:FerriteBead", "600R@100MHz", "fb0603", "C1002", "GZ1608D601TF", False),
    "led_green": ("Device:LED", "green", "led0805", "C2297", "KT-0805G", False),
    "led_yellow": ("Device:LED", "yellow", "led0805", "C2296", "KT-0805Y", False),
    "tvs": ("Device:D_Zener", "SMBJ26A", "smb", "C19077580", "SMBJ26A", False),
    "ptc_usb": ("Device:Polyfuse", "0.5 A 30V", "ptc1206", "C720075", "JK-nSMD050-30", False),
    "ptc_24": ("Device:Polyfuse", "1.1 A 33V", "ptc1812", "C269134", "SMD1812B110TF/33", False),
    "jumper_closed": ("Jumper:SolderJumper_2_Bridged", "bridged", "jp_closed", "", "", False),
    "jumper_open": ("Jumper:SolderJumper_2_Open", "open", "jp_open", "", "", False),
    "fuse_holder": ("Device:Fuse", "5 A slow", "fuse_holder", "C3130", "5x20 mm fuse clip (two)", True),
    "button": ("Switch:SW_Push", "RESET", "button", "C318884", "TS-1187A-B-A-B", False),
    "term508_2": ("Connector_Generic:Conn_01x02", "", "term508_2", "C3697", "WJ2EDGRC-5.08-02P", True),
    "term381_3": ("Connector_Generic:Conn_01x03", "", "term381_3", "C8406", "WJ15EDGRC-3.81-03P", True),
    "term381_4": ("Connector_Generic:Conn_01x04", "", "term381_4", "C7245", "WJ15EDGRC-3.81-04P", True),
    "term381_6": ("Connector_Generic:Conn_01x06", "", "term381_6", "C7246", "WJ15EDGRC-3.81-06P", True),
    "term381_8": ("Connector_Generic:Conn_01x08", "", "term381_8", "C14235", "WJ15EDGRC-3.81-8P", True),
    "db9": ("Connector:DE9_Socket_MountingHoles", "", "db9", "C75749", "DS1037-09FNAKT74-0CC", True),
    "usb_b": ("Connector:USB_B", "USB B", "usb_b", "C720549", "USB-B10-BRW", True),
    "isp": ("Connector_Generic:Conn_02x03_Odd_Even", "ISP", "isp", "C124384", "B-2100S06P-B110", True),
    "header_1x5": ("Connector_Generic:Conn_01x05", "", "header_1x5", "", "", True),
    "stepstick": ("Driver_Motor:Pololu_Breakout_A4988", "", "stepstick", "C42431840", "2 x PM2.54-1X8PM-H85 socket strip", True),
}

# JLCPCB number: degrees to add to KiCad's angle in the placement file, since
# JLCPCB counts from the way its own footprint of that part is drawn.  It goes
# by the part, not the package: of the two SOT-23-6 one needs 270 and one 180,
# and of the three square packages with leads all round two need 270 and one 0.
# Every part JLCPCB places is here, so that a new one is not left unchecked.
# From jlc_check.py, 2026-12-18.
JLC_TURN = {
    "C22460": 270,  # ATmega2560, TQFP-100
    "C14877": 270,  # ATmega328P, TQFP-32
    "C56742": 0,  # FT4232HL, LQFP-64
    "C146353": 270,  # TBD62783AFWG, SOIC-18W
    "C36365": 270,  # SN74AHCT125PWR, TSSOP-14
    "C13482": 270,  # SP3232EEY, TSSOP-16
    "C8963": 270,  # SP3485EN, SOIC-8
    "C190271": 180,  # 93LC56B, SOT-23-6
    "C7519": 270,  # USBLC6-2SC6, SOT-23-6
    "C6186": 180,  # AMS1117-3.3, SOT-223
    "C318884": 0,  # push button
    "C9002": 0,  # crystals
    "C13738": 0,
    "C2297": 0,  # LEDs: cathode on the same side in both
    "C2296": 0,
    "C19077580": 0,  # SMBJ26A: cathode on the same side in both
    "C18203137": 0,  # electrolytic: as JLCPCB's preview drew it on 2026-12-18.  jlc_check.py has no footprint of it
    # and the parts that go either way round
    **{n: 0 for n in ("C14663", "C1779", "C15850", "C13585", "C107045", "C38523", "C1002", "C720075", "C269134")},
    **{n: 0 for n in ("C22962", "C21190", "C4190", "C25804", "C22790", "C25803", "C22787")},
    **{n: 0 for n in ("C2903473", "C4184", "C57112")},
    "C44322": 180,  # INA169NA/3K, SOT-23-5
    "C544399": 270,  # TPS26600PWPR, HTSSOP-16
    "C8545": 180,  # 2N7002, SOT-23
    "C20526": 180,  # MMBT3904, SOT-23
    **{n: 0 for n in ("C23153", "C22980")},
}
