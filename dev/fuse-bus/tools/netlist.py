"""Component list and connectivity, shared by gen_pcb.py and gen_sch.py."""
import uuid

NS = uuid.UUID("5f0b6a52-6c1e-4d0e-9b55-0f5e0b05b0a1")
PROJECT = "fuse_bus"
ROOT_UUID = str(uuid.uuid5(NS, "root-sheet"))

BUS = "+12V"
GND = "GND"
DCDC = "/DCDC_IN"     # isolated M5 stud: DC-DC / charger ring lug and the MIDI fuse input end

R_VALUE = "15k"
LED_VALUE = "Blue 0402 (XL-1005UBC)"


def uid(name):
    return str(uuid.uuid5(NS, name))


# Channel table -------------------------------------------------------------
# (channel, kind, half, index-in-group, terminal ref, terminal pole)
CHANNELS = []
for i in range(4):                               # top-left MAXI, J2 pole 1 at left
    CHANNELS.append((f"M{i + 1}", "MAXI", "top", i, "J2", i + 1))
for i in range(4):                               # bottom-left MAXI, J3 rotated 180
    CHANNELS.append((f"M{i + 5}", "MAXI", "bot", i, "J3", 4 - i))
for i in range(10):                              # top-right ATM, J4 pole 1 at left
    CHANNELS.append((f"A{i + 1}", "ATM", "top", i, "J4", i + 1))
for i in range(10):                              # bottom-right ATM, J5 rotated 180
    CHANNELS.append((f"A{i + 11}", "ATM", "bot", i, "J5", 10 - i))


def out_net(ch):
    return f"/{ch}"


def led_net(ch):
    return f"/LED_{ch}"


def components():
    """Return list of dicts: ref, value, footprint, symbol, pins {pad: net}."""
    comps = []
    comps.append(dict(ref="J1", value="TM86260206-2000 M8 (12-24V IN)",
                      footprint="FuseBus:XFCN_TM86260206-2000_M8",
                      symbol="Connector_Generic:Conn_01x02",
                      pins={"1": BUS, "2": BUS}, mpn="XFCN TM86260206-2000"))
    # DC-DC / charger input through a MIDI fuse: the cable lands on J8 (M8), the /DCDC_IN pour
    # carries it to J7 (fuse input end), and J6 (fuse output end) is on the bus. F29 is the user-fitted fuse: outline and
    # 3D body only, no pads, not in the BOM or CPL.
    comps.append(dict(ref="J6", value="91165401D5 M5 (MIDI OUT, +12V)",
                      footprint="FuseBus:SAMZO_91165401D5_M5",
                      symbol="Connector_Generic:Conn_01x01",
                      pins={"1": BUS}, mpn="SAMZO 91165401D5"))
    comps.append(dict(ref="J8", value="TM86260206-2000 M8 (DCDC/CHG IN)",
                      footprint="FuseBus:XFCN_TM86260206-2000_M8",
                      symbol="Connector_Generic:Conn_01x02",
                      pins={"1": DCDC, "2": DCDC}, mpn="XFCN TM86260206-2000"))
    comps.append(dict(ref="J7", value="91165401D5 M5 (MIDI IN)",
                      footprint="FuseBus:SAMZO_91165401D5_M5",
                      symbol="Connector_Generic:Conn_01x01",
                      pins={"1": DCDC}, mpn="SAMZO 91165401D5"))
    comps.append(dict(ref="F29", value="MIDI 498 <=60A (user fitted)",
                      footprint="FuseBus:Littelfuse_MIDI_498",
                      symbol="Device:Fuse", pins={}, mpn="-", fitted=False))
    term = {"J2": ("KF207RB-10.16-4P", "Kefa_KF207RB-10.16-4P", 4, "Conn_01x04", "Kefa"),
            "J3": ("KF207RB-10.16-4P", "Kefa_KF207RB-10.16-4P", 4, "Conn_01x04", "Kefa"),
            "J4": ("DB252-5.0-10P-BK", "Dorabo_DB252-5.0-10P", 10, "Conn_01x10", "Dorabo"),
            "J5": ("DB252-5.0-10P-BK", "Dorabo_DB252-5.0-10P", 10, "Conn_01x10", "Dorabo")}
    for ref, (pn, fpn, n, sym, mfr) in term.items():
        pins = {}
        for ch, kind, half, idx, tref, pole in CHANNELS:
            if tref == ref:
                pins[str(pole)] = out_net(ch)
        assert len(pins) == n
        comps.append(dict(ref=ref, value=pn, footprint=f"FuseBus:{fpn}",
                          symbol=f"Connector_Generic:{sym}", pins=pins, mpn=f"{mfr} {pn}"))
    for n, (ch, kind, half, idx, tref, pole) in enumerate(CHANNELS, start=1):
        if kind == "MAXI":
            comps.append(dict(ref=f"F{n}", value=f"{ch} MAXI <=40A",
                              footprint="FuseBus:XFCN_XF-507P-A_MAXI",
                              symbol="Device:Fuse", pins={"1": BUS, "2": out_net(ch)},
                              mpn="XFCN XF-507P-A"))
        else:
            comps.append(dict(ref=f"F{n}", value=f"{ch} ATM <=10A",
                              footprint="FuseBus:XFCN_XF-508PVS-B-B-R_ATM",
                              symbol="Device:Fuse", pins={"1": BUS, "2": out_net(ch)},
                              mpn="XFCN XF-508PVS-B-B-R"))
        comps.append(dict(ref=f"R{n}", value=R_VALUE, footprint="FuseBus:R_0603_1608Metric",
                          symbol="Device:R", pins={"1": out_net(ch), "2": led_net(ch)},
                          mpn="15k 1% 0603"))
        comps.append(dict(ref=f"D{n}", value=LED_VALUE, footprint="FuseBus:LED_0402_1005Metric",
                          symbol="Device:LED", pins={"1": GND, "2": led_net(ch)},
                          mpn="XINGLIGHT XL-1005UBC"))
    for k in range(1, 5):
        comps.append(dict(ref=f"H{k}", value="M3 GND", footprint="FuseBus:MountingHole_3.2mm_M3_Pad7.6",
                          symbol="Mechanical:MountingHole_Pad", pins={"1": GND}, mpn="-"))
    for ref in ("H5", "H6", "H7", "H8"):   # H5 centre; H6/H8 left edge either side of the MIDI fuse, H7 right edge
        comps.append(dict(ref=ref, value="M3", footprint="FuseBus:MountingHole_3.2mm_M3",
                          symbol="Mechanical:MountingHole", pins={}, mpn="-"))
    for c in comps:
        c["uuid"] = uid("sym-" + c["ref"])
    return comps


# LCSC / JLCPCB part numbers (blank = not stocked at LCSC; use JLC Global
# Sourcing or hand-solder). Checked on lcsc.com 2026-12-23.
LCSC = {
    "XFCN XF-507P-A": "C5249802",
    "XFCN XF-508PVS-B-B-R": "C42419935",
    "15k 1% 0603": "C22809",                # UNI-ROYAL 0603WAF1502T5E, JLC basic part
    "XINGLIGHT XL-1005UBC": "C22355736",    # XINGLIGHT 0402 blue, Vf 3.3 V
    "XFCN TM86260206-2000": "C45384762",
    "SAMZO 91165401D5": "C54451086",
    "Kefa KF207RB-10.16-4P": "C2975094",
    "Dorabo DB252-5.0-10P-BK": "C5454557",
}
JLC_MPN = {
    "15k 1% 0603": "UNI-ROYAL 0603WAF1502T5E",
    "XINGLIGHT XL-1005UBC": "XINGLIGHT XL-1005UBC",
}


def channel_index(ch):
    for n, row in enumerate(CHANNELS, start=1):
        if row[0] == ch:
            return n
    raise KeyError(ch)
