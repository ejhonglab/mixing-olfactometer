"""What is printed on the board: what each connector is, and its pins."""

from __future__ import annotations

import pcbnew

import circuit as C
from layout import where

L, R, M = pcbnew.GR_TEXT_H_ALIGN_LEFT, pcbnew.GR_TEXT_H_ALIGN_RIGHT, pcbnew.GR_TEXT_H_ALIGN_CENTER
PINS = {
    "12-24 V IN": ["+", "GND"],
    "VALVE SUPPLY": ["+", "GND"],
    "MFC": ["V+", "GND", "TX", "RX"],
    "RS-485": ["A", "B", "GND"],
    "PRESSURE": ["5V", "IN", "GND"],
    "TRIGGER": ["GND"] + [f"D{p}" for p, _ in C.TRIGGER_PINS] + ["5V"],
    "STEPPER": ["1A", "1B", "2A", "2B", "GND", "5V", "ENC", "GND"],
    "SENSORS": ["5V", "GND"] + [f"IN{i}" for i in range(1, len(C.SENSOR_PINS) + 1)],
}


def draw(lay) -> None:
    W, H = C.BOARD
    t = lay.text
    t("Olfactometer driver board  rev A", 62.0, 47.5, 1.3, justify=L)
    t("github.com/ejhonglab/mixing-olfactometer", 62.0, 50.0, 0.9, justify=L)
    for part in lay.d.parts.values():
        fp = lay.fps.get(part.ref)
        if fp is None:
            continue
        name = part.value
        key = next((k for k in PINS if name.startswith(k)), None)
        pads = sorted(fp.Pads(), key=lambda p: int(p.GetNumber()) if p.GetNumber().isdigit() else 99)
        if key:
            xs, ys = [where(p)[0] for p in pads], [where(p)[1] for p in pads]
            if max(ys) < 12 and key == "MFC":  # on the top edge, with a fuse under half of it
                x = sum(xs) / len(xs) + 3.3
                t(name, x, max(ys) + 3.6, 0.9, justify=M)
                t("RX TX G V+", x, max(ys) + 5.2, 0.7, justify=M)
            elif max(ys) < 12:  # on the top edge
                t(name, sum(xs) / len(xs), max(ys) + 3.4, 1.0, justify=M)
                for p, label in zip(pads, PINS[key]):
                    t(label, where(p)[0], where(p)[1] + 5.2, 0.8, justify=M)
            elif min(xs) > W - 12:  # right edge
                t(name, W - C.EDGE - 3.6, min(ys) - 3.0, 1.0, justify=R)
                for p, label in zip(pads, PINS[key]):
                    t(label, where(p)[0] - 2.6, where(p)[1], 0.8, justify=R)
            else:  # left edge
                t(name, C.EDGE + 2.6, min(ys) - 3.0, 1.0, justify=L)
                for p, label in zip(pads, PINS[key]):
                    t(label, where(p)[0] + 2.6, where(p)[1], 0.8, justify=L)
        elif name.startswith("VALVES"):
            xs = [where(p)[0] for p in pads if p.GetNumber().isdigit()]
            t(name + "  (7-9 GND)", (min(xs) + max(xs)) / 2, where(pads[0])[1] - 2.6, 0.9, justify=M)
        elif name.startswith("DRIVER"):
            by = {p.GetNumber(): where(p) for p in pads}
            t(name.replace(" socket", ""), (by["1"][0] + by["16"][0]) / 2, (by["1"][1] + by["8"][1]) / 2, 1.0, justify=M)
            t("EN", by["9"][0], by["9"][1] - 1.9, 0.8, justify=M)
            t("VM", by["8"][0], by["8"][1] - 1.9, 0.8, justify=M)
            t("DIR", by["16"][0], by["16"][1] + 1.9, 0.8, justify=M)
            t("GND", by["1"][0], by["1"][1] + 1.9, 0.8, justify=M)
        elif name.startswith("ISP"):
            x, y = where(pads[0])
            t("ISP " + ("VALVES" if name.endswith("V") else "SELECTOR"), x + 1.3, y - 2.6, 0.8, justify=M)
        elif name == "RESET":
            x, y = where(fp)
            t("RESET", x, y + 4.4, 0.8, justify=M)
        elif name == "USB B":
            t("USB", where(pads[0])[0] + 1.2, 18.4, 1.0, justify=M)
    for c in range(C.VALVES // C.PER_CABLE):
        t(f"VALVES {C.PER_CABLE * c + 1}-{C.PER_CABLE * (c + 1)}", C.DB9_X[c], 100.4, 1.0, justify=M)
    t("PWR", 29.5, 30.6, 0.7, justify=M)
    t("USB", 32.0, 39.0, 0.7, justify=M)
    t("LEDS", C.LED_BRIDGE[0], C.LED_BRIDGE[1] + 2.0, 0.7, justify=M)
    x, y = where(lay.fps["JP15"])
    t("NO SENSE", x, y + 2.0, 0.7, justify=M)
