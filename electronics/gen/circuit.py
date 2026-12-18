"""The driver board's circuit.

One USB cable reaches four serial ports: the valve controller (an ATmega2560,
wired as an Arduino Mega 2560), the selector controller (an ATmega328P, wired
as an Arduino Nano), an RS-232 port for mass flow controllers and an RS-485
port.  24 valve outputs switch the valve supply onto each valve, as the
MIC2981 boards do now.  Two sockets take stepper driver modules, for two
selectors or for the two axes of the stage (septum_vials.md), and six inputs
take the stage's switches.
"""

from __future__ import annotations

import symlib
from model import Design
from parts import FP, PART

BOARD = (160.0, 120.0)
HOLES = [(4.5, 4.5), (155.5, 4.5), (4.5, 115.5), (155.5, 115.5)]
EDGE = 8.0  # from an edge to the pins of a 3.81 mm terminal block there
DB9_X = [30.5, 63.5, 96.5, 129.5]  # middle of each valve connector, on the bottom edge
STEPPER_Y = [27.0, 61.0]  # middle of each stepper's terminal block, on the right edge
LED_BRIDGE = (35.5, 36.0, 0)  # the bridge that all four LEDs return through
SENSORS_Y = 95.0  # and of the sensors' terminal block
MFC_X = [68.0, 87.0, 106.0, 125.0]  # middle of each flow controller's terminal block, on the top edge


def top(x, n):
    """Terminal block of n pins on the top edge, its middle at x."""
    return (x + (n - 1) * 3.81 / 2, EDGE, 180)


def right(y, n):
    return (BOARD[0] - EDGE, y + (n - 1) * 3.81 / 2, 90)


def left(y, n):
    return (EDGE, y - (n - 1) * 3.81 / 2, 270)


VALVES = 24
PER_CABLE = 6
STEPPERS = 2
MFC_PORTS = 4
# The three valve drivers, each next to the pins of the controller that feed it: x, y, angle.
# Their outputs cross the board to the connectors on the bottom layer.
DRIVERS = [(50.0, 84.0, 270), (33.0, 84.0, 270), (17.5, 59.0, 180)]

# Arduino Mega pin of each valve output, in order, and the ATmega2560 port pin
# it is.  Outputs 1 to 18 are the pins the 18-valve rig uses now (37 to 53,
# and 2).
MEGA_PINS = {
    37: "PC0", 38: "PD7", 39: "PG2", 40: "PG1", 41: "PG0", 42: "PL7", 43: "PL6", 44: "PL5", 45: "PL4",
    46: "PL3", 47: "PL2", 48: "PL1", 49: "PL0", 50: "PB3", 51: "PB2", 52: "PB1", 53: "PB0",
    2: "PE4", 3: "PE5", 4: "PG5", 5: "PE3", 6: "PH3", 7: "PH4", 8: "PH5",
}  # fmt: skip
VALVE_PINS = list(MEGA_PINS)  # output n is on Arduino pin VALVE_PINS[n - 1]
# Stepper n: Arduino Nano pins of step, direction, enable and encoder, and
# the ATmega328P port pins they are, as control/README.md has them for the
# two selectors.
STEPPER_PINS = [
    {"STEP": (2, "PD2"), "DIR": (3, "PD3"), "EN": (4, "PD4"), "ENC": ("A0", "PC0")},
    {"STEP": (5, "PD5"), "DIR": (6, "PD6"), "EN": (7, "PD7"), "ENC": ("A1", "PC1")},
]
# Sensor input n: its Arduino Nano pin and port pin.  All six can be read as
# digital pins.  For the stage: the tray's home switch, the head's upper and
# lower switch, and three Hall switches that give the row in binary.
SENSOR_PINS = [("D8", "PB0"), ("D9", "PB1"), ("D10", "PB2"), ("A3", "PC3"), ("A4", "PC4"), ("A5", "PC5")]
SENSOR_USE = ["tray home", "head up", "head down", "row, 1", "row, 2", "row, 4"]
# The unpopulated trigger connector: Arduino Mega pin and port pin.  The
# firmware's external timing input is pin 20.
TRIGGER_PINS = [(20, "PD1"), (21, "PD0"), (18, "PD3"), (19, "PD2")]


def g(n: float) -> float:
    """Grid units of 2.54 mm."""
    return round(n * 2.54, 4)


# Nets that should be short and direct: the crystals, USB, and the settings memory in its tight corner.
SHORT = ("XTAL", "OSC", "USB_D", "EE_")


class Board(Design):
    """The design, with short ways to add the common parts."""

    def part(self, prefix, kind, sheet, at, angle=0, value=None, **kw):
        lib_id, val, fp, lcsc, mpn, hand = PART[kind]
        return self.add(prefix, lib_id, value or val, FP.get(fp, fp), sheet, at, angle, lcsc=lcsc, mpn=mpn, hand=hand, **kw)

    def r(self, sheet, x, y, kind, left, right, **kw):
        """A resistor (or anything with two pins in a line) lying down."""
        pins = symlib.pins(*PART[kind][0].split(":"))
        upright = abs(pins[0].x - pins[1].x) < abs(pins[0].y - pins[1].y)
        return self.part(kw.pop("prefix", "R"), kind, sheet, (x, y), 90 if upright else 0, **kw).connect(**{"1": left, "2": right})

    def c(self, sheet, x, y, kind, top, bottom="GND", **kw):
        """A capacitor standing up."""
        return self.part(kw.pop("prefix", "C"), kind, sheet, (x, y), 0, **kw).connect(**{"1": top, "2": bottom})

    def caps(self, sheet, x, y, kinds, top, bottom="GND", pitch=g(4), near=None):
        """Capacitors side by side.  ``near`` is the part whose supply pins they belong to."""
        hint = (near.ref, top) if near is not None else None
        return [self.c(sheet, x + i * pitch, y, k, top, bottom, near=hint) for i, k in enumerate(kinds)]

    def flag(self, sheet, x, y, net):
        """Tells the electrical check that a net is fed from a connector."""
        return self.add("#FLG", "power:PWR_FLAG", "PWR_FLAG", "", sheet, (x, y), 90).connect(**{"1": net})

    def led(self, sheet, x, y, kind, resistor, source, name, sink="GND", pos=None, near=None):
        """source -[R]- name -[LED]- sink.  ``pos`` is the middle of the pair on the board: the resistor above the LED, the source on top."""
        r = self.r(sheet, x, y, resistor, source, name, pos=pos and (pos[0], pos[1] - 1.7, 270), near=near)
        led = self.part("D", kind, sheet, (x + g(9), y), 180, pos=pos and (pos[0], pos[1] + 1.7, 90), near=None if pos else (r.ref, name)).connect(A=name, K=sink)
        led.stub["2"] = g(5)  # reaches the resistor's wire, which carries the label
        led.quiet.add("2")
        return led


def build() -> Board:
    d = Board("olf_driver", "Olfactometer driver board")
    d.sheet("power", "Power, USB and the four serial ports", "A2")
    d.sheet("valve_mcu", "Valve controller (Arduino Mega 2560 compatible)", "A2")
    d.sheet("valves", "Valve outputs")
    d.sheet("selector", "Selector controller (Arduino Nano compatible) and steppers", "A2")
    d.sheet("mfc", "Serial ports for flow controllers")
    power(d)
    valve_mcu(d)
    valves(d)
    selector(d)
    mfc(d)
    d.classes.update({n: "Power" for n in d.nets() if n.startswith(("VVALVE", "VMFC")) or (n.startswith("M") and n[1:2].isdigit())})
    d.classes.update({n: "Feed" for n in d.nets() if n.startswith("VVALVE") and n not in ("VVALVE", "VVALVE_S")})
    d.classes.update({n: "Supply" for n in ("+5V", "+3V3", "VBUS", "+1V8", "+3V3_PHY", "+3V3_PLL", "AVCC_V", "AVCC_S")})
    d.classes.update({"VIN_RAW": "Input", "VIN": "Plane", "GND": "Plane"})
    d.classes.update({n: "Short" for n in d.nets() if any(k in n for k in SHORT)})
    return d


# ----------------------------------------------------------------------
def power(d: Board) -> None:
    s = "power"
    d.text(s, g(8), g(8), "Supply in: 12 to 24 V DC, the voltage of the valves")
    j = d.part("J1", "term508_2", s, (g(12), g(16)), 180, value="12-24 V IN", pos=(18.54, 10.0, 180)).connect(Pin_1="VIN_RAW", Pin_2="GND")
    f = d.r(s, g(26), g(15), "fuse_holder", "VIN_RAW", "VIN", prefix="F", value="5 A slow, 5x20 mm", pos=(10.0, 24.0, 0))
    d.part("D", "tvs", s, (g(36), g(20)), 270, pos=(36.5, 26.0, 90)).connect(K="VIN", A="GND")
    d.c(s, g(42), g(20), "c100u", "VIN", pos=(17.5, 34.0, 0))
    d.c(s, g(46), g(20), "c10u50", "VIN", pos=(25.5, 31.0, 0))
    d.c(s, g(50), g(20), "c100n", "VIN", pos=(25.5, 34.5, 0))
    pw = d.led(s, g(60), g(15), "led_green", "r10k", "VIN", "LED_PWR", sink="LED_GND", pos=(29.5, 34.5))
    d.text(s, g(56), g(11), "All four LEDs return through this bridge: cut it and the board is dark.", size=2.0)
    d.r(s, g(86), g(15), "jumper_closed", "LED_GND", "GND", prefix="JP16", pos=LED_BRIDGE)
    d.flag(s, g(20), g(22), "VIN_RAW")
    d.flag(s, g(26), g(22), "VIN")

    d.text(s, g(8), g(30), "Valve supply: the bridge joins it to the supply. To feed the valves separately, cut it and fit J2.")
    d.r(s, g(26), g(36), "jumper_closed", "VIN", "VVALVE", prefix="JP", pos=(36.5, 17.0, 0))
    d.part("J2", "term508_2", s, (g(12), g(37)), 180, value="VALVE SUPPLY", dnp=True, pos=(34.54, 10.0, 180)).connect(Pin_1="VVALVE", Pin_2="GND")
    d.flag(s, g(34), g(40), "VVALVE")

    d.text(s, g(8), g(48), "USB: powers both controllers, the sensors and the encoders")
    j = d.part("J3", "usb_b", s, (g(12), g(60)), pos=(48.75, 14.5, 90))
    j.connect(VBUS="VBUS", GND="GND", Shield="USB_SHIELD")
    j["D+"] = "USB_DP"
    j["D-"] = "USB_DM"
    d.r(s, g(12), g(72), "r100k", "USB_SHIELD", "GND")
    d.r(s, g(12), g(75), "c100n_r", "USB_SHIELD", "GND", prefix="C")
    u = d.part("U", "usblc6", s, (g(32), g(60)), pos=(50.0, 21.0, 90))
    u["I/O1"] = "USB_DM"
    u["I/O2"] = "USB_DP"
    u.connect(VBUS="VBUS", GND="GND")
    ptc = d.r(s, g(32), g(50), "ptc_usb", "VBUS", "+5V", prefix="F", pos=(44.0, 20.5, 0))
    d.caps(s, g(46), g(56), ["c10u", "c100n"], "+5V", near=ptc)
    d.flag(s, g(42), g(50), "+5V")
    u = d.part("U", "ldo33", s, (g(62), g(56)), pos=(72.0, 22.0, 0)).connect(VI="+5V", VO="+3V3", GND="GND")
    d.caps(s, g(72), g(60), ["c10u", "c10u", "c100n"], "+3V3", near=u)
    d.led(s, g(46), g(68), "led_green", "r1k", "+5V", "LED_USB", sink="LED_GND", pos=(32.0, 34.5))

    d.text(s, g(88), g(8), "USB to four serial ports. A: valve controller. B: selector controller. C: RS-232. D: RS-485.")
    u = d.part("U", "ft4232", s, (g(118), g(50)), pos=(56.0, 34.0, 270))
    ft = u
    u.connect(DP="USB_DP", DM="USB_DM", OSCI="FT_OSCI", OSCO="FT_OSCO", REF="FT_REF", TEST="GND", GND="GND", AGND="GND")
    u["~{RESET}"] = "FT_RESET"
    u.connect(VREGIN="+3V3", VREGOUT="+1V8", VCORE="+1V8", VCCIO="+3V3", VPHY="+3V3_PHY", VPLL="+3V3_PLL")
    u.connect(EECS="EE_CS", EECLK="EE_CLK", EEDATA="EE_DATA")
    # each port: xDBUS0 is TXD (out), 1 is RXD (in), 4 is DTR (out), 7 can be made TXDEN
    u.connect(ADBUS0="FT_A_TXD", ADBUS1="FT_A_RXD", ADBUS4="FT_A_DTR")
    u.connect(BDBUS0="FT_B_TXD", BDBUS1="FT_B_RXD", BDBUS4="FT_B_DTR")
    u.connect(CDBUS0="MFC_TXD", CDBUS1="MFC_RXD")
    u.connect(DDBUS0="RS485_DI", DDBUS1="RS485_RO", DDBUS7="RS485_DE")
    u.open_rest()
    x, y = g(150), g(14)
    d.r(s, x, y + g(3), "r1k", "VALVE_TXD", "FT_A_RXD")
    d.r(s, x, y + g(9), "r1k", "SEL_TXD", "FT_B_RXD")
    d.r(s, x, y + g(12), "r12k", "FT_REF", "GND")
    d.r(s, x, y + g(15), "r10k", "+3V3", "FT_RESET")
    d.r(s, x, y + g(18), "ferrite", "+3V3", "+3V3_PHY", prefix="FB")
    d.r(s, x, y + g(21), "ferrite", "+3V3", "+3V3_PLL", prefix="FB")
    d.caps(s, g(90), g(84), ["c4u7", "c100n"], "+3V3_PHY", near=ft)
    d.caps(s, g(100), g(84), ["c4u7", "c100n"], "+3V3_PLL", near=ft)
    d.flag(s, x + g(14), y + g(17), "+3V3_PHY")
    d.flag(s, x + g(14), y + g(20), "+3V3_PLL")
    d.caps(s, g(110), g(84), ["c100n", "c100n", "c100n", "c4u7"], "+1V8", near=ft)
    d.caps(s, g(128), g(84), ["c100n", "c100n", "c100n", "c100n", "c100n", "c4u7"], "+3V3", near=ft)
    y1 = d.part("Y", "xtal12", s, (g(96), g(96)), pos=(59.0, 23.6, 0))
    y1.connect(**{"1": "FT_OSCI", "3": "FT_OSCO"})
    y1["G"] = "GND"
    d.c(s, g(88), g(100), "c_xtal12", "FT_OSCI", near=(y1.ref, "FT_OSCI"))
    d.c(s, g(104), g(100), "c_xtal12", "FT_OSCO", near=(y1.ref, "FT_OSCO"))

    d.text(s, g(88), g(108), "The serial ports work at 3.3 V and the controllers at 5 V. This buffer lifts what goes to the controllers to 5 V.")
    b = d.part("U", "buffer", s, (g(96), g(118)), pos=(40.0, 44.0, 0))
    for gate, (a, y_, src, dst) in enumerate([("2", "3", "FT_A_TXD", "VALVE_RXD"), ("5", "6", "FT_B_TXD", "SEL_RXD"), ("9", "8", "FT_A_DTR", "VALVE_DTR"), ("12", "11", "FT_B_DTR", "SEL_DTR")]):
        b.connect(**{a: src, y_: dst})
    b.connect(**{"1": "GND", "4": "GND", "10": "GND", "13": "GND", "VCC": "+5V", "GND": "GND"})
    d.c(s, g(150), g(108), "c100n", "+5V", near=(b.ref, "+5V"))

    d.text(s, g(142), g(46), "Settings memory: gives each board its own serial number, and turns on TXDEN for RS-485")
    e = d.part("U", "eeprom", s, (g(156), g(56)), pos=(70.0, 36.0, 0))
    e.connect(CS="EE_CS", CLK="EE_CLK", DI="EE_DATA", DO="EE_DO", VCC="+3V3", GND="GND")
    d.r(s, g(150), g(66), "r2k2", "EE_DO", "EE_DATA")
    d.r(s, g(150), g(69), "r10k", "+3V3", "EE_DO")
    d.c(s, g(170), g(60), "c100n", "+3V3", near=(e.ref, "+3V3"))

    for i, (x, y) in enumerate([(g(8), g(104)), (g(16), g(104)), (g(24), g(104)), (g(32), g(104))]):
        d.add(f"H{i + 1}", "Mechanical:MountingHole", "M3", FP["hole_m3"], s, (x, y), pos=(*HOLES[i], 0))


# ----------------------------------------------------------------------
def _avr_support(d: Board, s: str, x: float, y: float, p: str, reset: str, dtr: str, xtal: tuple[str, str], isp: dict[str, str], avcc: str, u, at: dict) -> None:
    """Crystal, reset, programming header and decoupling of a controller."""
    d.text(s, x, y - g(3), "Reset: by its button, by the serial port's DTR (as an Arduino), or by a programmer")
    d.r(s, x, y, "r10k", "+5V", reset)
    d.r(s, x, y + g(3), "c100n_r", dtr, reset, prefix="C")
    d.r(s, x, y + g(6), "button", reset, "GND", prefix="SW", pos=at["button"])
    j = d.part("J", "isp", s, (x + g(22), y + g(3)), value=f"ISP {p}", pos=at["isp"])
    j.connect(Pin_1=isp["MISO"], Pin_2="+5V", Pin_3=isp["SCK"], Pin_4=isp["MOSI"], Pin_5=reset, Pin_6="GND")
    yy = y + g(16)
    q = d.part("Y", "xtal16", s, (x + g(8), yy), pos=at["xtal"])
    q.connect(**{"1": xtal[0], "3": xtal[1]})
    q["G"] = "GND"
    d.c(s, x, yy + g(4), "c_xtal16", xtal[0], near=(q.ref, xtal[0]))
    d.c(s, x + g(16), yy + g(4), "c_xtal16", xtal[1], near=(q.ref, xtal[1]))
    d.r(s, x, yy + g(12), "ferrite", "+5V", avcc, prefix="FB")
    d.caps(s, x + g(12), yy + g(14), ["c100n"], avcc, near=u)
    d.flag(s, x + g(10), yy + g(9), avcc)
    d.caps(s, x + g(18), yy + g(14), ["c100n"], f"{p}_AREF", near=u)


def valve_mcu(d: Board) -> None:
    s = "valve_mcu"
    d.text(s, g(8), g(6), "The pins are named as on an Arduino Mega 2560, so the olfactometer firmware and its configs work unchanged.")
    u = d.part("U", "mega2560", s, (g(70), g(58)), pos=(40.0, 62.0, 0))
    u.connect(VCC="+5V", GND="GND", AVCC="AVCC_V", AREF="V_AREF", XTAL1="V_XTAL1", XTAL2="V_XTAL2", PE0="VALVE_RXD", PE1="VALVE_TXD")
    u["~{RESET}"] = "V_RESET"
    for n, pin in enumerate(VALVE_PINS, 1):
        u[MEGA_PINS[pin]] = f"IN{n}"
    u.connect(PB7="V_D13", PF0="V_A0", PF1="V_A1", PF2="V_A2")
    for (pin, port) in TRIGGER_PINS:
        u[port] = f"V_D{pin}"
    u.open_rest()

    x = g(100)
    at = {"button": (15.0, 105.0, 0), "isp": (13.5, 93.0, 0), "xtal": (36.0, 73.8, 0)}
    _avr_support(d, s, x, g(14), "V", "V_RESET", "VALVE_DTR", ("V_XTAL1", "V_XTAL2"), {"MISO": "IN14", "SCK": "IN16", "MOSI": "IN15"}, "AVCC_V", u, at)
    d.caps(s, x, g(54), ["c100n", "c100n", "c100n", "c100n", "c10u"], "+5V", near=u)
    d.led(s, x, g(64), "led_yellow", "r1k", "V_D13", "V_LED13", sink="LED_GND", pos=(22.0, 96.0))

    d.text(s, x, g(70), "Pressure sensors: 0.5 to 4.5 V from a 5 V supply (SSI P51). Arduino pins A0 and A1.")
    for i in range(2):
        y = g(76 + 14 * i)
        j = d.part("J", "term381_3", s, (x + g(4), y), 180, value=f"PRESSURE {i + 1}", pos=left(38.0 + 16.0 * i, 3))
        j.connect(Pin_1="+5V", Pin_2=f"PRESS{i + 1}", Pin_3="GND")
        d.r(s, x + g(20), y - g(2), "r1k", f"PRESS{i + 1}", f"V_A{i}")
        d.r(s, x + g(20), y + g(1), "r100k", f"PRESS{i + 1}", "GND")
        d.c(s, x + g(34), y + g(3), "c100n", f"V_A{i}")

    x = g(150)
    d.text(s, x, g(56), "Trigger signals (connector not fitted). Pin 20 is the firmware's external timing input.")
    j = d.part("J", "term381_6", s, (x + g(4), g(66)), 180, value="TRIGGER", dnp=True, pos=left(78.0, 6))
    j.connect(Pin_1="GND", Pin_6="+5V")
    for i, (pin, _) in enumerate(TRIGGER_PINS):
        j[f"Pin_{i + 2}"] = f"TRIG{pin}"
        d.r(s, x + g(20), g(60 + 3 * i), "r220", f"TRIG{pin}", f"V_D{pin}")
    d.r(s, x + g(20), g(72), "r100k", "TRIG20", "GND")



# ----------------------------------------------------------------------
def valves(d: Board) -> None:
    s = "valves"
    d.text(s, g(8), g(6), "Each output switches the valve supply onto its valve. The valves' other wires share GND (pins 7 to 9 of each cable).")
    for k in range(3):
        x, y = g(24 + 52 * k), g(24)
        supply = f"VVALVE{k + 1}"
        u = d.part("U", "tbd62783", s, (x, y), pos=DRIVERS[k]).connect(VCC=supply, GND="GND")
        d.r(s, x - g(4), y - g(12), "ptc_24", "VVALVE_S", supply, prefix="F", near=(u.ref, supply))
        d.caps(s, x + g(12), y - g(10), ["c100n", "c10u50"], supply, near=u)
        d.flag(s, x + g(6), y - g(14), supply)
        for i in range(8):
            n = 8 * k + i + 1
            u[f"I{i + 1}"] = f"IN{n}"
            u[f"O{i + 1}"] = f"VALVE{n}"
    for c in range(VALVES // PER_CABLE):
        x, y = g(20 + 36 * c), g(76)
        j = d.part("J", "db9", s, (x, y), 180, value=f"VALVES {PER_CABLE * c + 1}-{PER_CABLE * c + PER_CABLE}", pos=(DB9_X[c] + 5.54, BOARD[1] - 7.7, 0))
        for i in range(PER_CABLE):
            j[str(i + 1)] = f"VALVE{PER_CABLE * c + i + 1}"
        for i in (7, 8, 9):
            j[str(i)] = "GND"
        j["PAD"] = "GND"

    # What the valves draw together, for the controller to see whether a valve is there.
    x, y = g(24), g(102)
    d.text(s, g(8), g(90), "The valves' supply current, to pin A2: 4 V for each A, so 0.11 V (23 counts) for one 24 V valve of 0.67 W. Up to 1.25 A.")
    d.text(s, g(8), g(93), "Not needed: to do without, leave off the six parts and close the bridge.")
    sh = d.r(s, x, y, "shunt", "VVALVE", "VVALVE_S", near=("JP1", "VVALVE"))
    d.r(s, x, y + g(6), "jumper_open", "VVALVE", "VVALVE_S", prefix="JP15", near=(sh.ref, "VVALVE_S"))
    a = d.part("U13", "ina169", s, (x + g(24), y + g(2)), near=(sh.ref, "VVALVE_S"))
    a.connect(**{"+": "VVALVE", "-": "VVALVE_S", "V+": "VVALVE", "GND": "GND", "1": "VALVE_I"})
    d.caps(s, x + g(40), y - g(2), ["c100n"], "VVALVE", near=a)
    d.r(s, x + g(40), y + g(6), "r20k", "VALVE_I", "GND", near=(a.ref, "VALVE_I"))
    d.r(s, x + g(54), y + g(2), "r10k", "VALVE_I", "V_A2")
    d.c(s, x + g(66), y + g(4), "c10n", "V_A2")


# ----------------------------------------------------------------------
def selector(d: Board) -> None:
    s = "selector"
    d.text(s, g(8), g(6), "The pins are named as on an Arduino Nano. control/firmware/selector runs on it.")
    u = d.part("U", "mega328", s, (g(40), g(40)), pos=(100.0, 56.0, 0))
    u.connect(VCC="+5V", GND="GND", AVCC="AVCC_S", AREF="S_AREF", PD0="SEL_RXD", PD1="SEL_TXD", PB3="S_MOSI", PB4="S_MISO", PB5="S_SCK")
    u["XTAL1/PB6"] = "S_XTAL1"
    u["XTAL2/PB7"] = "S_XTAL2"
    u["~{RESET}/PC6"] = "S_RESET"
    for n, pins in enumerate(STEPPER_PINS, 1):
        u.connect(**{pins["STEP"][1]: f"STEP{n}", pins["DIR"][1]: f"DIR{n}", pins["EN"][1]: f"EN{n}", pins["ENC"][1]: f"S_A{n - 1}"})
    for pin, port in SENSOR_PINS:
        u[port] = f"S_{pin}"
    u.connect(PC2="S_A2", ADC6="S_A6", ADC7="S_A7")
    x = g(70)
    at = {"button": (86.0, 74.0, 0), "isp": (95.0, 70.0, 0), "xtal": (92.3, 58.4, 90)}
    _avr_support(d, s, x, g(14), "S", "S_RESET", "SEL_DTR", ("S_XTAL1", "S_XTAL2"), {"MISO": "S_MISO", "SCK": "S_SCK", "MOSI": "S_MOSI"}, "AVCC_S", u, at)
    d.caps(s, x, g(54), ["c100n", "c100n", "c10u"], "+5V", near=u)
    d.led(s, x, g(64), "led_yellow", "r1k", "S_SCK", "S_LED13", sink="LED_GND", pos=(106.0, 72.0))
    d.text(s, x, g(70), "Spare pins (header not fitted). A2 is also the drivers' serial line. A6 and A7 can only be read as analog inputs.")
    j = d.part("J", "header_1x5", s, (x + g(4), g(80)), 180, value="SPARE", dnp=True, pos=(112.0, 48.0, 0))
    j.connect(Pin_1="+5V", Pin_2="S_A2", Pin_3="S_A6", Pin_4="S_A7", Pin_5="GND")

    d.text(s, g(112), g(6), "Sockets for stepper driver modules (TMC2209 'StepStick'). One cable per stepper: motor and encoder.")
    for n in range(1, STEPPERS + 1):
        x, y = g(128), g(26 + 30 * (n - 1))
        cy = STEPPER_Y[n - 1]
        m = d.part(f"A{n}", "stepstick", s, (x, y), value=f"DRIVER {n} socket", pos=(133.0 + 6.35, cy - 4.0 + 8.89, 180))
        m.connect(VMOT="VIN", VDD="+5V", GND="GND", STEP=f"STEP{n}", DIR=f"DIR{n}", MS1=f"MS1_{n}", MS2=f"MS2_{n}", MS3=f"PDN{n}")
        m["~{ENABLE}"] = f"EN{n}"
        m["~{RESET}"] = f"P5_{n}"
        m["~{SLEEP}"] = f"CLK{n}"
        m.connect(**{"1A": f"M{n}_1A", "1B": f"M{n}_1B", "2A": f"M{n}_2A", "2B": f"M{n}_2B"})
        d.c(s, x + g(14), y - g(8), "c100u", "VIN", pos=(119.5, cy - 2.0, 0))
        d.r(s, x - g(30), y - g(4), "r10k", "+5V", f"EN{n}")
        d.r(s, x - g(30), y - g(1), "jumper_open", "+5V", f"MS1_{n}", prefix="JP")
        d.r(s, x - g(30), y + g(2), "jumper_open", "+5V", f"MS2_{n}", prefix="JP")
        d.r(s, x - g(30), y + g(5), "r100k", f"PDN{n}", "GND")
        d.r(s, x - g(30), y + g(8), "jumper_closed", f"CLK{n}", "GND", prefix="JP")
        d.r(s, x - g(30), y + g(11), "jumper_open", f"P5_{n}", f"CLK{n}", prefix="JP")
        # the drivers' serial line: on the fifth pin of a TMC2209 SilentStepStick, on the fourth of other makes
        d.r(s, x - g(30), y + g(14), "jumper_closed", "TMC_UART", f"P5_{n}", prefix="JP")
        d.r(s, x - g(30), y + g(17), "jumper_open", "TMC_UART", f"PDN{n}", prefix="JP")
        j = d.part("J", "term381_8", s, (x + g(40), y), 180, value=f"STEPPER {n}", pos=right(cy, 8))
        j.connect(Pin_1=f"M{n}_1A", Pin_2=f"M{n}_1B", Pin_3=f"M{n}_2A", Pin_4=f"M{n}_2B", Pin_5="GND", Pin_6="+5V", Pin_7=f"ENC{n}", Pin_8="GND")
        d.r(s, x + g(56), y - g(2), "r1k", f"ENC{n}", f"S_A{n - 1}")
        d.r(s, x + g(56), y + g(1), "r100k", f"ENC{n}", "GND")
        d.c(s, x + g(70), y + g(3), "c100n", f"S_A{n - 1}")
    d.text(s, g(112), g(10), "MS1, MS2 open: 8 microsteps on a TMC2209. For an A4988 or DRV8825: open the CLK and UART bridges and close the one between them.")
    d.text(s, g(112), g(14), "One serial line (A2, through 1 k) reaches both drivers, to set them up and to read them. A driver's address is its MS1 and MS2: close MS1 of driver 2.")
    d.r(s, g(98), g(46), "r1k", "S_A2", "TMC_UART")
    d.r(s, g(98), g(49), "r10k", "+5V", "TMC_UART")

    d.text(s, g(112), g(74), "Sensor inputs, for switches to GND and open-collector Hall switches: each is pulled up to 5 V, and filtered on its way to the controller.")
    d.text(s, g(112), g(77), "For the stage: " + ", ".join(f"IN{i} {use}" for i, use in enumerate(SENSOR_USE, 1)) + ".")
    x, y = g(112), g(84)
    j = d.part("J", "term381_8", s, (x + g(56), y + g(8)), 180, value="SENSORS", pos=right(SENSORS_Y, 8))
    j.connect(Pin_1="+5V", Pin_2="GND")
    for i, (pin, _) in enumerate(SENSOR_PINS, 1):
        j[f"Pin_{i + 2}"] = f"SENS{i}"
        row = y + g(3) * (i - 1)
        d.r(s, x, row, "r10k", "+5V", f"SENS{i}", near=(j.ref, f"SENS{i}"))
        d.r(s, x + g(14), row, "r1k", f"SENS{i}", f"S_{pin}", near=(j.ref, f"SENS{i}"))
        d.r(s, x + g(28), row, "c100n_r", f"S_{pin}", "GND", prefix="C")


# ----------------------------------------------------------------------
def mfc(d: Board) -> None:
    s = "mfc"
    d.text(s, g(8), g(6), "RS-232 for flow controllers: all ports share one line, as in a multi-drop box. Each port also carries the supply.")
    u = d.part("U", "max3232", s, (g(40), g(40)), pos=(96.5, 22.5, 0))
    u.connect(VCC="+3V3", GND="GND", T1IN="MFC_TXD", R1OUT="MFC_RXD", T1OUT="RS232_TX", R1IN="RS232_RX", T2IN="GND")
    u["C1+"] = "CP1P"
    u["C1-"] = "CP1N"
    u["C2+"] = "CP2P"
    u["C2-"] = "CP2N"
    u["VS+"] = "RS_VP"
    u["VS-"] = "RS_VN"
    u.open("T2OUT", "R2IN", "R2OUT")
    d.r(s, g(14), g(18), "c100n_r", "CP1P", "CP1N", prefix="C")
    d.r(s, g(64), g(18), "c100n_r", "CP2P", "CP2N", prefix="C")
    d.c(s, g(70), g(40), "c100n", "RS_VP")
    d.r(s, g(70), g(48), "c100n_r", "RS_VN", "GND", prefix="C")
    d.c(s, g(52), g(24), "c100n", "+3V3", near=(u.ref, "+3V3"))
    for i in range(MFC_PORTS):
        x, y = g(100), g(20 + 14 * i)
        j = d.part("J", "term381_4", s, (x, y), 180, value=f"MFC {i + 1}", pos=top(MFC_X[i], 4))
        j.connect(Pin_1=f"VMFC{i + 1}", Pin_2="GND", Pin_3="RS232_TX", Pin_4="RS232_RX")
        d.r(s, x + g(16), y - g(3), "ptc_24", "VIN", f"VMFC{i + 1}", prefix="F", pos=(MFC_X[i] - 4.0, 14.0, 0))
    d.text(s, g(86), g(74), "Terminals: 1 supply, 2 GND, 3 to the controller's RX, 4 from its TX")

    d.text(s, g(8), g(84), "RS-485, half duplex. It only transmits once TXDEN is turned on in the settings memory.")
    u = d.part("U", "sp3485", s, (g(40), g(100)), pos=(145.5, 16.0, 0))
    u.connect(VCC="+3V3", GND="GND", RO="RS485_RO", DI="RS485_DI", DE="RS485_DE", A="RS485_A", B="RS485_B")
    u["~{RE}"] = "RS485_DE"
    d.r(s, g(14), g(108), "r10k", "RS485_DE", "GND")
    d.c(s, g(52), g(88), "c100n", "+3V3", near=(u.ref, "+3V3"))
    j = d.part("J", "term381_3", s, (g(100), g(98)), 180, value="RS-485", pos=top(142.0, 3))
    j.connect(Pin_1="RS485_A", Pin_2="RS485_B", Pin_3="GND")
    d.r(s, g(70), g(104), "r120", "RS485_A", "RS485_T")
    d.r(s, g(84), g(104), "jumper_open", "RS485_T", "RS485_B", prefix="JP")
