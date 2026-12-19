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

import math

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
DRIVERS = [(50.0, 84.0, 270), (33.0, 84.0, 270), (20.0, 59.0, 180)]
FUSE_AT = [(64.0, 56.0), (76.0, 56.0), (64.0, 73.0)]  # the electronic fuse of each (U14 to U16), in the middle of the board: its middle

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


def turned(x: float, y: float, angle: float) -> tuple[float, float]:
    """A point of a footprint when the footprint is turned, as KiCad turns it."""
    a = math.radians(angle)
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))


class Quad:
    """Where the pins of a square chip with leads on four sides are on the board, to put parts at
    them and lay tracks to them by hand.  ``reach`` is from the chip's middle to the middle of a pad."""

    def __init__(self, part, per_side: int, pitch: float, reach: float):
        self.ref, self.at, self.per_side, self.pitch, self.reach = part.ref, part.pos, per_side, pitch, reach

    def pin(self, n: int, out: float = 0.0, along: float = 0.0) -> tuple[float, float]:
        """The middle of pin n's pad, moved ``out`` mm away from the chip and ``along`` mm towards the pins with higher numbers."""
        side, k = divmod(n - 1, self.per_side)
        s = (k - (self.per_side - 1) / 2) * self.pitch + along
        r = self.reach + out
        dx, dy = turned(*[(-r, s), (s, r), (r, -s), (-s, -r)][side], self.at[2])
        return (round(self.at[0] + dx, 4), round(self.at[1] + dy, 4))

    def beside(self, n: int, out: float, along: float = 0.0) -> tuple[float, float, int]:
        """The place of a part with two pads that points at pin n with its pad 1, its middle ``out`` mm outside the pin's pad."""
        return (*self.pin(n, out, along), (self.at[2] + [180, 270, 0, 90][(n - 1) // self.per_side]) % 360)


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

    def ground(self, pad: str, at: tuple[float, float]) -> None:
        """By hand: a track from a pad on GND to a via into the GND layer."""
        self.track("GND", pad, at)
        self.via("GND", *at)

    def bypass(self, sheet, x, y, kind, net, chip: Quad, pin: int, out: float = 2.6, along: float = 0.0):
        """A capacitor (0603) for one supply pin of a chip: it lies outside that pin and points at it, and its
        tracks are laid by hand, from the pin and to a via into the GND layer.  ``along`` moves it off the
        pin's line, away from a neighbouring pin whose track has to pass."""
        c = self.c(sheet, x, y, kind, net, pos=chip.beside(pin, out, along))
        self.track(net, f"{chip.ref}.{pin}", chip.pin(pin, out - 0.775), f"{c.ref}.1")
        self.ground(f"{c.ref}.2", chip.pin(pin, out + 1.725, along))
        return c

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
    d.sheet("fuses", "The valve drivers' fuses")
    power(d)
    valve_mcu(d)
    drivers, cin = valves(d)
    selector(d)
    mfc(d)
    fuses(d, drivers, cin)  # last, so that the parts that were there before keep their references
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
    f = d.r(s, g(26), g(15), "fuse_holder", "VIN_RAW", "VIN", prefix="F", value="5 A slow, 5x20 mm", pos=(10.0, 25.5, 0))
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
    d.r(s, g(26), g(36), "jumper_closed", "VIN", "VVALVE", prefix="JP", pos=(37.5, 17.0, 0))
    d.part("J2", "term508_2", s, (g(12), g(37)), 180, value="VALVE SUPPLY", dnp=True, pos=(34.54, 10.0, 180)).connect(Pin_1="VVALVE", Pin_2="GND")
    d.flag(s, g(34), g(40), "VVALVE")

    d.text(s, g(8), g(48), "USB: powers both controllers, the sensors and the encoders")
    j = d.part("J3", "usb_b", s, (g(12), g(60)), pos=(48.75, 14.5, 90))
    j.connect(VBUS="VBUS", GND="GND", Shield="USB_SHIELD")
    j["D+"] = "USB_DP"
    j["D-"] = "USB_DM"
    d.r(s, g(12), g(72), "r100k", "USB_SHIELD", "GND")
    d.r(s, g(12), g(75), "c100n_r", "USB_SHIELD", "GND", prefix="C")
    u = d.part("U", "usblc6", s, (g(32), g(60)), pos=(50.95, 18.7, 90))
    u["I/O1"] = "USB_DP"  # its two channels are alike: this way round the two lines need not cross
    u["I/O2"] = "USB_DM"
    u.connect(VBUS="VBUS", GND="GND")
    usb_esd = u
    ptc = d.r(s, g(32), g(50), "ptc_usb", "VBUS", "+5V", prefix="F", pos=(44.0, 20.5, 0))
    d.caps(s, g(46), g(56), ["c10u", "c100n"], "+5V", near=ptc)
    d.flag(s, g(42), g(50), "+5V")
    u = d.part("U", "ldo33", s, (g(62), g(56)), pos=(72.0, 22.0, 0)).connect(VI="+5V", VO="+3V3", GND="GND")
    reg = u
    d.caps(s, g(72), g(60), ["c10u", "c10u", "c100n"], "+3V3", near=u)
    d.led(s, g(46), g(68), "led_green", "r1k", "+5V", "LED_USB", sink="LED_GND", pos=(32.0, 34.5))

    d.text(s, g(88), g(8), "USB to four serial ports. A: valve controller. B: selector controller. C: RS-232. D: RS-485.")
    u = d.part("U", "ft4232", s, (g(118), g(50)), pos=(56.0, 38.0, 270))
    q = Quad(u, 16, 0.5, 5.675)  # pins 1 to 16 are its top row, from the right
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
    ref = d.r(s, x, y + g(12), "r12k", "FT_REF", "GND", pos=q.beside(6, 2.9, -0.35))
    d.r(s, x, y + g(15), "r10k", "+3V3", "FT_RESET")
    fb_phy = d.r(s, x, y + g(18), "ferrite", "+3V3", "+3V3_PHY", prefix="FB", pos=(59.0, 24.1, 0))
    fb_pll = d.r(s, x, y + g(21), "ferrite", "+3V3", "+3V3_PLL", prefix="FB", pos=(48.7, 27.0, 0))
    # The capacitors of the chip's supply pins, each at its pin.  The large ones (4.7 uF) are a little further off.
    c_phy = d.c(s, g(90), g(84), "c4u7", "+3V3_PHY", pos=(59.0, 25.9, 180))
    c_phy4 = d.c(s, g(94), g(84), "c100n", "+3V3_PHY", pos=q.beside(4, 3.4, -0.9))
    c_pll = d.c(s, g(100), g(84), "c4u7", "+3V3_PLL", pos=(52.0, 27.0, 0))
    c_pll9 = d.bypass(s, g(104), g(84), "c100n", "+3V3_PLL", q, 9, along=0.35)
    d.flag(s, x + g(14), y + g(17), "+3V3_PHY")
    d.flag(s, x + g(14), y + g(20), "+3V3_PLL")
    c_core12 = d.bypass(s, g(110), g(84), "c100n", "+1V8", q, 12, along=0.35)
    d.bypass(s, g(114), g(84), "c100n", "+1V8", q, 37, along=-0.3)
    d.bypass(s, g(118), g(84), "c100n", "+1V8", q, 64, along=0.3)
    c_out = d.c(s, g(122), g(84), "c4u7", "+1V8", pos=(64.9, 42.9, 0))
    d.bypass(s, g(128), g(84), "c100n", "+3V3", q, 20, along=-0.3)
    d.bypass(s, g(132), g(84), "c100n", "+3V3", q, 31, along=0.3)
    d.bypass(s, g(136), g(84), "c100n", "+3V3", q, 42)
    c_in = d.bypass(s, g(140), g(84), "c100n", "+3V3", q, 50, along=0.3)
    d.bypass(s, g(144), g(84), "c100n", "+3V3", q, 56)
    d.c(s, g(148), g(84), "c4u7", "+3V3", near=(c_in.ref, "+3V3"))
    y1 = d.part("Y", "xtal12", s, (g(96), g(96)), pos=(63.25, 31.0, 90))
    y1.connect(**{"1": "FT_OSCI", "3": "FT_OSCO"})
    y1["G"] = "GND"
    c_osci = d.c(s, g(88), g(100), "c_xtal12", "FT_OSCI", pos=(66.6, 32.1, 0))
    c_osco = d.c(s, g(104), g(100), "c_xtal12", "FT_OSCO", pos=(62.4, 27.3, 90))
    usb_tracks(d, q, usb_esd, reg, y1, ref, (c_phy, c_phy4, fb_phy), (c_pll, c_pll9, fb_pll, c_core12), c_out, (c_osci, c_osco))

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


def usb_tracks(d: Board, q: Quad, esd, reg, xtal, ref, phy, pll, c_out, c_xtal) -> None:
    """The tracks around the USB chip, all of its own laid by hand: on the top layer unless it says otherwise."""
    u = q.ref
    # USB: the two lines side by side (0.3 mm wide, 0.2 mm apart: about 90 ohm over the GND layer), through
    # the protection chip, with no via, and as long as each other from there on.  D+ passes between two pins
    # of the socket, which makes it 2 mm the longer.
    d.track("USB_DP", "J3.3", (50.0, 13.75), f"{esd.ref}.6", f"{esd.ref}.1", (50.0, 21.1), (50.7, 21.8), (50.7, 22.207), (56.25, 27.757), f"{u}.8")
    d.track("USB_DM", "J3.2", (51.9, 15.15), f"{esd.ref}.4", f"{esd.ref}.3", (51.9, 21.1), (51.2, 21.8), (51.2, 22.0), (56.75, 27.55), f"{u}.7")
    d.track("VBUS", f"{esd.ref}.5", (50.75, 15.8))
    d.via("VBUS", 50.75, 15.8)
    d.ground(f"{esd.ref}.2", (50.95, 20.9))

    # Under the chip.  Its GND pins: each to a via into the GND layer.
    for pin, out in ((1, -1.375), (5, -1.375), (25, -1.575), (35, -1.225), (47, -1.225)):
        d.ground(f"{u}.{pin}", q.pin(pin, out))
    d.track("GND", f"{u}.10", q.pin(10, -0.975), q.pin(10, -1.225, 0.25), q.pin(10, -1.375, 0.25))
    d.track("GND", f"{u}.11", q.pin(11, -0.975), q.pin(10, -1.225, 0.25))
    d.via("GND", *q.pin(10, -1.375, 0.25))
    d.track("GND", f"{u}.13", q.pin(13, -1.075), q.pin(14, -1.575), q.pin(14, -2.075))
    d.track("GND", f"{u}.15", q.pin(15, -1.075), q.pin(14, -1.575))
    d.via("GND", *q.pin(14, -2.075))
    d.track("GND", f"{u}.51", q.pin(51, -1.075), q.pin(52, -1.575))
    d.via("GND", *q.pin(52, -1.575))
    # Its 1.8 V pins, joined: 49 makes it, 12, 37 and 64 take it.
    d.track("+1V8", f"{u}.12", f"{u}.37")
    d.track("+1V8", f"{u}.64", q.pin(64, -1.475), (58.85, 35.6), (54.25, 35.6))
    d.track("+1V8", f"{u}.49", (54.25, 41.75))
    # Its 3.3 V pins: each to a via, and those joined on the bottom layer, where the regulator feeds them.
    for pin, out in ((20, -1.575), (31, -1.575), (42, -1.225), (56, -1.375)):
        d.track("+3V3", f"{u}.{pin}", q.pin(pin, out))
        d.via("+3V3", *q.pin(pin, out))
    d.track("+3V3", f"{u}.50", q.pin(50, -1.775), q.pin(50, -2.075, 0.25))
    d.via("+3V3", *q.pin(50, -2.075, 0.25))
    below = {"width": 0.4, "layer": "B.Cu"}
    d.track("+3V3", q.pin(20, -1.575), (52.9, 36.75), (52.9, 40.25), q.pin(31, -1.575), **below)
    d.track("+3V3", (52.9, 38.9), (59.65, 38.9), q.pin(56, -1.375), **below)
    d.track("+3V3", (56.75, 38.9), q.pin(42, -1.225), **below)
    d.track("+3V3", (58.5, 38.9), (58.5, 39.9), q.pin(50, -2.075, 0.25), **below)
    d.track("+3V3", f"{reg.ref}.2", (66.9, 22.0), width=0.5)
    d.via("+3V3", 66.9, 22.0)
    d.track("+3V3", (66.9, 22.0), (66.9, 35.6), (64.25, 38.25), q.pin(56, -1.375), width=0.5, layer="B.Cu")

    # The supply of its oscillator (pin 9): from the ferrite to the large capacitor, down to the bottom
    # layer and up again under the chip, since the pin's other three sides are taken.
    c_pll, c_pll9, fb_pll, c_core12 = pll
    d.track("+3V3_PLL", f"{fb_pll.ref}.2", f"{c_pll.ref}.1", (51.05, 28.3), width=0.4)
    d.via("+3V3_PLL", 51.05, 28.3)
    d.track("+3V3_PLL", (51.05, 28.3), (51.05, 30.6), (53.35, 32.9), (55.2, 32.9), (55.75, 33.45), q.pin(9, -2.075), layer="B.Cu")
    d.via("+3V3_PLL", *q.pin(9, -2.075))
    d.track("+3V3_PLL", q.pin(9, -2.075), f"{u}.9")
    d.track("GND", f"{c_pll.ref}.2", q.pin(12, 2.6 + 1.725, 0.35))  # to the via of the capacitor on pin 12
    # The supply of its USB side (pin 4), the same way but all on top.
    c_phy, c_phy4, fb_phy = phy
    d.track("+3V3_PHY", f"{u}.4", q.pin(4, 1.125), (58.5, 30.95), (58.5, 30.05), (58.85, 29.7), f"{c_phy4.ref}.1")
    d.track("+3V3_PHY", f"{c_phy4.ref}.1", (60.4, 29.7), (60.4, 26.6), f"{c_phy.ref}.1", f"{fb_phy.ref}.2", width=0.4)
    d.ground(f"{c_phy4.ref}.2", (59.15, 27.2))
    d.ground(f"{c_phy.ref}.2", (57.0, 25.9))
    # Pin 6: the resistor that sets the USB side's currents.
    d.track("FT_REF", f"{u}.6", q.pin(6, 2.075), f"{ref.ref}.1", width=0.2)
    d.ground(f"{ref.ref}.2", (57.6, 27.65))
    # The 1.8 V it makes (pin 49), to its large capacitor.
    d.track("+1V8", f"{u}.49", (62.6, 41.75), (63.75, 42.9), f"{c_out.ref}.1")
    d.ground(f"{c_out.ref}.2", (66.8, 42.9))
    # Pin 14, whose only way out is past a capacitor: the first part of it.
    d.track("FT_RESET", f"{u}.14", (53.25, 31.4), (52.45, 30.6), width=0.2)

    # The crystal: one line to its near corner, the other between its pads to the far corner.
    c_osci, c_osco = c_xtal
    y = xtal.ref
    d.track("FT_OSCO", f"{u}.3", (58.75, 31.35), (59.65, 30.45), (61.7, 30.45), f"{y}.3", f"{c_osco.ref}.1", width=0.2)
    d.track("FT_OSCI", f"{u}.2", (59.25, 31.45), (59.7, 31.0), (63.25, 31.0), (63.8, 31.55), f"{y}.1", f"{c_osci.ref}.1", width=0.2)
    d.ground(f"{y}.2", (65.3, 29.9))
    d.ground(f"{y}.4", (62.4, 33.35))
    d.ground(f"{c_osci.ref}.2", (68.3, 32.1))
    d.ground(f"{c_osco.ref}.2", (62.4, 25.6))


# ----------------------------------------------------------------------
def _avr_support(d: Board, s: str, x: float, y: float, p: str, reset: str, dtr: str, xtal: tuple[str, str], isp: dict[str, str], avcc: str, u, at: dict):
    """Crystal, reset, programming header and decoupling of a controller.  Returns the crystal and its two capacitors,
    and the ferrite and the two capacitors of the supply of its analogue side."""
    d.text(s, x, y - g(3), "Reset: by its button, by the serial port's DTR (as an Arduino), or by a programmer")
    d.r(s, x, y, "r10k", "+5V", reset)
    d.r(s, x, y + g(3), "c100n_r", dtr, reset, prefix="C")
    d.r(s, x, y + g(6), "button", reset, "GND", prefix="SW", pos=at["button"])
    j = d.part("J", "isp", s, (x + g(22), y + g(3)), value=f"ISP {p}", pos=at["isp"])
    j.connect(Pin_1=isp["MISO"], Pin_2="+5V", Pin_3=isp["SCK"], Pin_4=isp["MOSI"], Pin_5=reset, Pin_6="GND")
    yy = y + g(16)
    q = d.part("Y", "xtal16", s, (x + g(8), yy), pos=at["xtal"])
    q.connect(**{"1": xtal[1], "3": xtal[0]})  # it works either way round: this way its two lines do not cross
    q["G"] = "GND"
    c1 = d.c(s, x + g(16), yy + g(4), "c_xtal16", xtal[0], pos=at["c1"])
    c2 = d.c(s, x, yy + g(4), "c_xtal16", xtal[1], pos=at["c2"])
    fb = d.r(s, x, yy + g(12), "ferrite", "+5V", avcc, prefix="FB", pos=at.get("fb"))
    c_avcc = d.c(s, x + g(12), yy + g(14), "c100n", avcc, pos=at["avcc"])
    d.flag(s, x + g(10), yy + g(9), avcc)
    c_aref = d.c(s, x + g(18), yy + g(14), "c100n", f"{p}_AREF", pos=at["aref"])
    return q, c1, c2, fb, c_avcc, c_aref


def valve_mcu(d: Board) -> None:
    s = "valve_mcu"
    d.text(s, g(8), g(6), "The pins are named as on an Arduino Mega 2560, so the olfactometer firmware and its configs work unchanged.")
    u = d.part("U", "mega2560", s, (g(70), g(58)), pos=(40.0, 62.0, 0))
    u.connect(VCC="+5V", GND="GND", AVCC="AVCC_V", AREF="V_AREF", XTAL1="V_XTAL1", XTAL2="V_XTAL2", PE0="VALVE_RXD", PE1="VALVE_TXD")
    u["~{RESET}"] = "V_RESET"
    for n, pin in enumerate(VALVE_PINS, 1):
        u[MEGA_PINS[pin]] = f"IN{n}"
    u.connect(PB7="V_D13", PF0="V_A0", PF1="V_A1", PF2="V_A2")
    u.connect(PF3="V_A3", PK0="V_A8", PK1="V_A9", PK2="V_A10", PK3="V_A11")  # the valves' supply, and their fuses
    for (pin, port) in TRIGGER_PINS:
        u[port] = f"V_D{pin}"
    u.open_rest()

    x = g(100)
    q = Quad(u, 25, 0.5, 7.6625)  # pins 1 to 25 are its left side, from the top
    at = {"button": (15.0, 105.0, 0), "isp": (13.5, 93.0, 0), "xtal": (36.5, 73.1, 0), "c1": (38.4, 76.45, 270), "c2": (35.4, 76.45, 270)}
    at.update({"avcc": q.beside(100, 2.6, 0.8), "aref": q.beside(98, 2.6, 0.3), "fb": (30.9, 52.5125, 0)})
    y, c1, c2, fb, c_avcc, c_aref = _avr_support(d, s, x, g(14), "V", "V_RESET", "VALVE_DTR", ("V_XTAL1", "V_XTAL2"), {"MISO": "IN14", "SCK": "IN16", "MOSI": "IN15"}, "AVCC_V", u, at)
    # By hand: the crystal just below its two pins (33 and 34), one of its lines between its pads; a capacitor
    # at each supply pin (pin 100 is that of the analogue side, pin 98 its reference); and the GND pins beside
    # those to vias under the chip.
    d.track("V_XTAL2", f"{u.ref}.33", (37.5, 70.6), (36.5, 71.6), (36.5, 73.3), (36.1, 73.7), f"{y.ref}.1", f"{c2.ref}.1", width=0.2)
    d.track("V_XTAL1", f"{u.ref}.34", (38.0, 71.85), f"{y.ref}.3", (38.65, 72.25), (38.65, 75.3), f"{c1.ref}.1", width=0.2)
    d.ground(f"{y.ref}.4", (34.15, 72.6))
    d.ground(f"{y.ref}.2", (36.9, 75.2))
    d.ground(f"{c1.ref}.2", (39.45, 77.225))
    d.ground(f"{c2.ref}.2", (34.35, 77.225))
    d.bypass(s, x, g(54), "c100n", "+5V", q, 10)
    c31 = d.c(s, x + g(4), g(54), "c100n", "+5V", pos=(32.8, 71.5, 180))  # pin 31 is beside the crystal's: its capacitor is to their left
    d.track("+5V", f"{u.ref}.31", (36.5, 70.55), (35.85, 71.2), (34.3, 71.2), f"{c31.ref}.1")
    d.ground(f"{c31.ref}.2", (31.1, 71.5))
    d.bypass(s, x + g(8), g(54), "c100n", "+5V", q, 61)
    d.bypass(s, x + g(12), g(54), "c100n", "+5V", q, 80)
    d.c(s, x + g(16), g(54), "c10u", "+5V", near=(u.ref, "+5V"))
    d.track("AVCC_V", f"{fb.ref}.2", f"{c_avcc.ref}.1")
    d.track("AVCC_V", f"{u.ref}.100", q.pin(100, 1.04), q.pin(100, 1.44, 0.4), f"{c_avcc.ref}.1")
    d.ground(f"{c_avcc.ref}.2", q.pin(100, 4.325, 0.8))
    d.track("V_AREF", f"{u.ref}.98", q.pin(98, 1.825), f"{c_aref.ref}.1")
    d.ground(f"{c_aref.ref}.2", q.pin(98, 4.325, 0.3))
    for pin in (11, 32, 62, 81, 99):
        d.ground(f"{u.ref}.{pin}", q.pin(pin, -1.5))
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
def valves(d: Board) -> tuple[list, list]:
    """Returns the three drivers, and their three large capacitors, which are at the drivers' fuses and on their sheet."""
    s = "valves"
    d.text(s, g(8), g(6), "Each output switches the valve supply onto its valve. The valves' other wires share GND (pins 7 to 9 of each cable).")
    d.text(s, g(8), g(9), "Each driver's supply comes through a fuse of its own: see their sheet.")
    drivers, cin = [], []
    for k in range(3):
        x, y = g(24 + 52 * k), g(24)
        supply = f"VVALVE{k + 1}"
        u = d.part("U", "tbd62783", s, (x, y), pos=DRIVERS[k]).connect(VCC=supply, GND="GND")
        drivers.append(u)
        d.caps(s, x + g(12), y - g(10), ["c100n"], supply, near=u)
        # in front of the fuse, not behind it: behind it, it would empty itself into a short past the fuse
        cin.append(d.c("fuses", g(10 + 44 * k), g(34), "c10u50", "VVALVE_S", pos=(FUSE_AT[k][0] - 2.0, FUSE_AT[k][1] - 4.4, 0)))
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
    sh = d.r(s, x, y, "shunt", "VVALVE", "VVALVE_S", pos=(29.9, 18.6, 180))
    jp = d.r(s, x, y + g(6), "jumper_open", "VVALVE", "VVALVE_S", prefix="JP15", pos=(23.4, 18.0, 0))
    a = d.part("U13", "ina169", s, (x + g(24), y + g(2)), pos=(19.2, 18.1, 0))
    a.connect(**{"+": "VVALVE", "-": "VVALVE_S", "V+": "VVALVE", "GND": "GND", "1": "VALVE_I"})
    c = d.c(s, x + g(40), y - g(2), "c100n", "VVALVE", pos=(15.6, 19.05, 180))
    r = d.r(s, x + g(40), y + g(6), "r20k", "VALVE_I", "GND", pos=(15.6, 17.15, 180))
    valve_supply_tracks(d, sh.ref, jp.ref, a.ref, c.ref, r.ref)
    d.r(s, x + g(54), y + g(2), "r10k", "VALVE_I", "V_A2")
    d.c(s, x + g(66), y + g(4), "c10n", "V_A2")
    return drivers, cin


def valve_supply_tracks(d: Board, sh: str, jp: str, amp: str, c: str, r: str) -> None:
    """The valves' supply, all laid by hand: from the supply terminal to the fuse, through the resistor that
    measures the current, and on the bottom layer to the three drivers' fuses."""
    d.track("VIN_RAW", "J1.1", (18.54, 10.8), (16.5, 12.84), (16.5, 22.5), (15.0, 24.0), (15.0, 25.5), (10.0, 25.5), width=2.0, layer="B.Cu")
    # to the resistor: from the bridge that joins the valves' supply to the board's, and from the valves' own terminal
    d.track("VVALVE", "JP1.2", (38.15, 15.5), (32.862, 15.5), f"{sh}.1", width=1.0)
    d.track("VVALVE", "J2.1", (34.54, 15.5), width=1.0)
    # The amplifier sees the resistor alone and none of the tracks that carry the current: its two lines leave
    # the resistor's pads on the inside, under the resistor.  The one before the resistor is also the way to
    # the bridge that does without the measurement, and carries current only when that bridge is closed.
    d.track("VVALVE", f"{sh}.1", (31.6, 18.6), (30.9, 17.9), (30.9, 16.2), (22.75, 16.2), f"{jp}.1", width=0.8)
    d.track("VVALVE", f"{jp}.1", (21.9, 17.15), f"{amp}.5")
    d.track("VVALVE", f"{amp}.5", (19.6, 17.15), (19.2, 17.55), (19.2, 18.65), (18.8, 19.05), f"{amp}.3", f"{c}.1", width=0.2)
    d.track("VVALVE_S", f"{sh}.2", (28.2, 18.6), (28.7, 19.1), (28.7, 22.2), (21.9, 22.2), (20.34, 20.64), f"{amp}.4", width=0.2)
    d.track("VVALVE_S", f"{jp}.2", (25.0, 18.0), (25.6, 18.6), f"{sh}.2", width=0.8)
    d.track("GND", f"{amp}.2", (13.9, 18.1), width=0.2)
    d.track("GND", f"{r}.2", (13.9, 18.1))
    d.ground(f"{c}.2", (13.9, 18.1))
    d.track("VALVE_I", f"{r}.1", f"{amp}.1", width=0.2)
    # after the resistor: down through two vias, and along the bottom layer to a via at each of the three fuses
    for x, y in ((26.4, 21.3), (27.4, 21.3)):
        d.track("VVALVE_S", f"{sh}.2", (x, y), width=0.8)
        d.via("VVALVE_S", x, y, wide=True)
    (ax, ay), (bx, by), (cx, cy) = [(x - 5.0, y - 4.4) for x, y in FUSE_AT]
    d.track("VVALVE_S", (27.4, 21.3), (22.1, 21.3), (20.6, 22.8), (20.6, 76.9), (22.7, 79.0), (cx - 2.9, 79.0), (cx, 76.1), (cx, cy), (ax, ay), (bx, by), width=1.0, layer="B.Cu")


def fuses(d: Board, drivers: list, cin: list) -> None:
    """An electronic fuse (TPS26600) in the supply of each valve driver, which has no protection of its own."""
    s = "fuses"
    d.text(s, g(8), g(6), "Each valve driver's supply comes through a fuse that holds the current at its limit, and is off within a microsecond at twice that.")
    d.text(s, g(8), g(9), "The limit is 12 / R in A, R in k: 0.31 A with 39 k, which the supply's voltage doubles to 0.62 A below 17 V, for 12 V valves.")
    d.text(s, g(8), g(12), "For more: a resistor in the empty place of a fuse (as much again with 39 k, 0.6 A more with 20 k), or the bridge, for twice the limit at 24 V too.")
    d.flag(s, g(8), g(20), "VVALVE_S")
    for k, (cx, cy) in enumerate(FUSE_AT):
        n = k + 1
        x, y = g(30 + 44 * k), g(40)
        ilim, rtn, sw, flt = f"ILIM{n}", f"RTN{n}", f"LIMIT{n}_SW", f"FUSE{n}_FLT"
        u = d.part(f"U{14 + k}", "efuse", s, (x, y), pos=(cx, cy, 0))
        u.connect(IN="VVALVE_S", UVLO="VVALVE_S", OVP=rtn, MODE=rtn, RTN=rtn, GND="GND", ILIM=ilim, OUT=f"VVALVE{n}")
        u["~{FLT}"] = flt
        u.open("~{SHDN}", "IMON", "dVdT", "NC")
        ra = d.r(s, x + g(20), y + g(4), "r39k", ilim, rtn, pos=(cx + 3.8, cy + 4.2, 180))
        rc = d.r(s, x + g(20), y + g(7), "r_slot", ilim, rtn, dnp=True, pos=(cx + 3.8, cy + 5.9, 180))
        rb = d.r(s, x + g(20), y + g(10), "r39k", ilim, sw, pos=(cx + 3.8, cy + 7.6, 180))
        q = d.part("Q", "nmos", s, (x + g(32), y + g(13)), pos=(cx + 0.3, cy + 7.6, 0)).connect(G="LIMIT_12V", D=sw, S=rtn)
        d.r(s, x + g(20), y - g(2), "r10k", "+5V", flt, near=(u.ref, flt))
        d.r(s, x + g(20), y - g(5), "r100k", flt, f"V_A{8 + k}", near=(u.ref, flt))
        out = d.c(s, x + g(32), y - g(8), "c100n", f"VVALVE{n}", pos=(cx + 2.2, cy - 4.4, 180))

        def at(dx: float, dy: float) -> tuple[float, float]:
            return (round(cx + dx, 4), round(cy + dy, 4))

        # By hand.  The supply: up from the bottom layer at the capacitor, and to pins 1 to 3.
        d.track("VVALVE_S", at(-5.0, -4.4), f"{cin[k].ref}.1", width=0.8)
        d.via("VVALVE_S", *at(-5.0, -4.4), wide=True)
        d.track("VVALVE_S", f"{cin[k].ref}.1", at(-3.475, -3.1), f"{u.ref}.1", f"{u.ref}.2", f"{u.ref}.3")
        d.ground(f"{cin[k].ref}.2", at(-0.525, -5.6))
        d.track(f"VVALVE{n}", f"{u.ref}.15", f"{u.ref}.16", f"{out.ref}.1", width=0.4)
        d.track("GND", f"{out.ref}.2", f"{cin[k].ref}.2")
        d.track("GND", f"{u.ref}.9", at(3.9, 2.275), at(4.3, 2.6))
        d.via("GND", *at(4.3, 2.6))
        # The chip's own ground (RTN) is not the board's: that is how it stands a supply the wrong way round.
        # Pins 5, 6 and 8 to the pad under the chip, and from there to the resistors and the transistor.
        for pin in (5, 6, 8):
            d.track(rtn, f"{u.ref}.{pin}", at(-1.5, {5: 0.325, 6: 0.975, 8: 2.275}[pin]))
        d.track(rtn, at(1.2, 2.0), at(1.2, 4.2), f"{ra.ref}.2", f"{rc.ref}.2")
        d.track(rtn, at(-1.0, 2.0), at(-1.0, 3.2), at(-2.2, 4.4), at(-2.2, 8.55), f"{q.ref}.2")
        # The resistors that set the limit: the first always, the second through the transistor, and the empty place.
        d.track(ilim, f"{u.ref}.11", at(5.4, 0.975), at(5.4, 7.6), f"{rb.ref}.1", width=0.2)
        d.track(ilim, at(5.4, 4.2), f"{ra.ref}.1", width=0.2)
        d.track(ilim, at(5.4, 5.9), f"{rc.ref}.1", width=0.2)
        d.track(sw, f"{rb.ref}.2", f"{q.ref}.3", width=0.2)
        d.track("LIMIT_12V", f"{q.ref}.1", at(-0.3, 4.9), width=0.2)
        d.via("LIMIT_12V", *at(-0.3, 4.9))

    # Which limit: a transistor that is on above 17 V takes the gates of the three others to GND.
    d.text(s, g(8), g(80), "Above about 17 V the first transistor is on, and the other three, which add the second resistor to each fuse, are off. The bridge keeps them on.")
    d.text(s, g(8), g(83), "To the controller: A3 the supply's voltage, a sixth of it; A11 high while the limit is the double one; A8 to A10 low while fuse 1 to 3 is off or limiting.")
    x, y = g(20), g(92)
    top = d.r(s, x, y, "r100k", "VVALVE_S", "LIMIT_B", pos=(73.5, 68.2, 0))
    d.r(s, x + g(14), y, "r3k6", "LIMIT_B", "GND", pos=(77.0, 68.2, 0))
    d.r(s, x + g(28), y, "jumper_open", "LIMIT_B", "GND", prefix="JP17", pos=(80.6, 68.2, 0))
    d.part("Q", "npn", s, (x + g(8), y + g(10)), pos=(77.6, 71.3, 0)).connect(B="LIMIT_B", E="GND", C="LIMIT_12V")
    up = d.r(s, x + g(22), y + g(7), "r100k", "VVALVE_S", "LIMIT_12V", pos=(73.5, 69.9, 0))
    d.r(s, x + g(36), y + g(7), "r100k", "LIMIT_12V", "GND", pos=(73.5, 71.6, 0))
    d.r(s, x + g(36), y + g(10), "c100n_r", "LIMIT_12V", "GND", prefix="C", pos=(73.5, 75.0, 0))
    d.r(s, x + g(50), y + g(7), "r100k", "LIMIT_12V", "V_A11", pos=(73.5, 73.3, 0))
    sense = d.r(s, x + g(70), y, "r100k", "VVALVE_S", "V_A3", pos=(73.5, 76.7, 0))
    d.r(s, x + g(84), y, "r20k", "V_A3", "GND", pos=(77.0, 76.7, 0))
    d.r(s, x + g(84), y + g(3), "c100n_r", "V_A3", "GND", prefix="C", pos=(77.0, 75.0, 0))
    # By hand: the supply to these, down between the first two fuses.
    (ax, ay), (bx, by), (cx, cy) = FUSE_AT
    d.track("VVALVE_S", (bx - 5.0, by - 4.4), (bx - 5.0, 76.7), f"{sense.ref}.1", width=0.4)
    d.track("VVALVE_S", (bx - 5.0, 68.2), f"{top.ref}.1", width=0.4)
    d.track("VVALVE_S", (bx - 5.0, 69.9), f"{up.ref}.1", width=0.4)
    # And from each fuse to its driver: on the bottom layer, in lanes beside the supply's own track.  The third
    # ends beyond that track, and crosses it on top.
    lanes = [
        [(ax + 4.3, ay - 2.275), (60.2, ay - 2.275), (60.2, 76.6), (56.6, 80.2), (43.7, 80.2)],
        [(bx + 4.3, by - 2.275), (81.6, 55.0), (81.6, 59.8), (61.4, 59.8), (61.4, 77.8), (57.8, 81.4), (26.7, 81.4)],
        [(cx + 4.3, cy - 2.275), (62.6, cy - 2.275), (62.6, 78.3), (58.3, 82.6), (25.5, 82.6), (23.1, 80.2), (22.2, 80.2), (19.4, 77.4), (19.4, 52.3)],
    ]
    for n, (lane, u) in enumerate(zip(lanes, drivers), 1):
        net = f"VVALVE{n}"
        d.track(net, f"U{13 + n}.16", lane[0], width=0.4)
        d.track(net, *lane, width=0.6, layer="B.Cu")
        d.track(net, lane[-1], *([(24.65, 52.3)] if n == 3 else []), f"{u.ref}.9", width=0.4)
        for x, y in (lane[0], lane[-1]):
            d.via(net, x, y)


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
    q = Quad(u, 8, 0.8, 4.1625)  # pins 1 to 8 are its left side, from the top
    at = {"button": (86.0, 74.0, 0), "isp": (95.0, 70.0, 0), "xtal": (92.3, 58.4, 90), "c1": (88.95, 57.3, 180), "c2": (93.15, 62.1, 270)}
    at.update({"avcc": q.beside(18, 2.6), "aref": q.beside(20, 2.6)})
    y, c1, c2, _, c_avcc, c_aref = _avr_support(d, s, x, g(14), "S", "S_RESET", "SEL_DTR", ("S_XTAL1", "S_XTAL2"), {"MISO": "S_MISO", "SCK": "S_SCK", "MOSI": "S_MOSI"}, "AVCC_S", u, at)
    # By hand: the crystal's two lines from pins 7 and 8, one of them between its pads, and a capacitor at the
    # supply pins: one for pins 4 and 6, as the crystal leaves no room for a second, one for the analogue
    # side (pin 18) and one for its reference (pin 20).
    d.track("S_XTAL1", f"{u.ref}.7", (94.6, 58.0), (94.2, 58.4), (92.3, 58.4), (91.8, 57.9), f"{y.ref}.3", f"{c1.ref}.1", width=0.2)
    d.track("S_XTAL2", f"{u.ref}.8", (94.9, 58.8), (94.4, 59.3), (93.6, 59.3), f"{y.ref}.1", f"{c2.ref}.1", width=0.2)
    d.ground(f"{y.ref}.4", (91.45, 60.95))
    d.ground(f"{c1.ref}.2", (87.3, 57.3))
    d.ground(f"{c2.ref}.2", (93.15, 63.8))
    c4 = d.bypass(s, x, g(54), "c100n", "+5V", q, 4, along=-0.05)
    d.track("+5V", f"{u.ref}.6", (94.7, 57.2), (94.2, 56.7), (94.2, 55.8), f"{c4.ref}.1")
    d.track("GND", f"{y.ref}.2", f"{c4.ref}.2")
    for pin, c, net in ((18, c_avcc, "AVCC_S"), (20, c_aref, "S_AREF")):
        d.track(net, f"{u.ref}.{pin}", f"{c.ref}.1")
        d.ground(f"{c.ref}.2", q.pin(pin, 4.325))
    for pin in (3, 5, 21):
        d.ground(f"{u.ref}.{pin}", q.pin(pin, -1.5))
    d.caps(s, x + g(4), g(54), ["c100n", "c10u"], "+5V", near=u)
    d.led(s, x, g(64), "led_yellow", "r1k", "S_SCK", "S_LED13", sink="LED_GND", pos=(106.0, 72.0))
    d.text(s, x, g(70), "Spare pins (header not fitted). A2 is also the drivers' serial line. A6 and A7 can only be read as analog inputs.")
    j = d.part("J", "header_1x5", s, (x + g(4), g(80)), 180, value="SPARE", dnp=True, pos=(112.0, 48.0, 0))
    j.connect(Pin_1="+5V", Pin_2="S_A2", Pin_3="S_A6", Pin_4="S_A7", Pin_5="GND")

    d.text(s, g(112), g(6), "Sockets for stepper driver modules (TMC2209 'StepStick'). One cable per stepper: motor and encoder.")
    for n in range(1, STEPPERS + 1):
        x, y = g(128), g(26 + 30 * (n - 1))
        cy = STEPPER_Y[n - 1]
        m = d.part(f"A{n}", "stepstick", s, (x, y), value=f"DRIVER {n} socket", pos=(133.0 + 6.35, cy - 2.6 + 8.89, 180))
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
        d.r(s, x + g(16), y - g(3), "ptc_24", "VIN", f"VMFC{i + 1}", prefix=f"F{6 + i}", pos=(MFC_X[i] - 4.0, 14.75, 0))
    d.text(s, g(86), g(74), "Terminals: 1 supply, 2 GND, 3 to the controller's RX, 4 from its TX")

    d.text(s, g(8), g(84), "RS-485, half duplex. It only transmits once TXDEN is turned on in the settings memory.")
    u = d.part("U", "sp3485", s, (g(40), g(100)), pos=(143.7, 34.0, 90))
    u.connect(VCC="+3V3", GND="GND", RO="RS485_RO", DI="RS485_DI", DE="RS485_DE", A="RS485_A", B="RS485_B")
    u["~{RE}"] = "RS485_DE"
    d.r(s, g(14), g(108), "r10k", "RS485_DE", "GND")
    d.c(s, g(52), g(88), "c100n", "+3V3", near=(u.ref, "+3V3"))
    j = d.part("J", "term381_3", s, (g(100), g(98)), 180, value="RS-485", pos=top(141.0, 3))
    j.connect(Pin_1="RS485_A", Pin_2="RS485_B", Pin_3="GND")
    d.r(s, g(70), g(104), "r120", "RS485_A", "RS485_T")
    d.r(s, g(84), g(104), "jumper_open", "RS485_T", "RS485_B", prefix="JP")
