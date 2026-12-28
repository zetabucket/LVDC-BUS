"""Fab outputs and previews.

fab/ holds exactly the three files JLCPCB's order page takes, and nothing else:
  fuse_bus_gerbers.zip       Gerbers + Excellon drill (+ drill maps)
  fuse_bus_BOM_JLCPCB.csv    BOM: Comment, Designator, Footprint, LCSC Part #
  fuse_bus_CPL_JLCPCB.csv    placement: body centres, aux origin, rotations 0-359
docs/ gets the PNG/PDF previews.

Usage: python3 gen_outputs.py   (after gen_pcb.py)
"""
import csv
import os
import shutil
import subprocess
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(__file__))
import netlist as N  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.normpath(os.path.join(HERE, ".."))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
SCH = os.path.join(DEV, "kicad", "fuse_bus.kicad_sch")
FAB = os.path.join(DEV, "fab")
DOCS = os.path.join(DEV, "docs")


def run(*args, soft=False):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
        if soft:
            return False
        raise SystemExit(r.returncode)
    return True


def jlc():
    """JLCPCB assembly files: BOM (Comment, Designator, Footprint, LCSC Part #) and CPL."""
    kdir = FAB
    groups = OrderedDict()
    for c in N.components():
        if c["ref"].startswith("H") or not c.get("fitted", True):
            continue
        comment = {"Device:R": N.R_VALUE, "Device:LED": "LED blue 0402"}.get(c["symbol"], c["mpn"])
        key = (comment, c["footprint"].split(":")[1], c["mpn"])
        groups.setdefault(key, []).append(c["ref"])
    with open(os.path.join(kdir, "fuse_bus_BOM_JLCPCB.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "Manufacturer Part"])
        for (comment, fp, mpn), refs in groups.items():
            refs.sort(key=lambda r: (r[0], int(r[1:])))
            w.writerow([comment, ",".join(refs), fp, N.LCSC.get(mpn, ""), N.JLC_MPN.get(mpn, mpn)])
    # CPL straight from the board: JLC places each part by its body centre, so use the centre
    # of the pads rather than the footprint anchor (the terminal blocks are anchored on pin 1,
    # which would put them 17-23 mm off). Coordinates are relative to the aux (drill/place)
    # origin at the board's bottom-left corner, Y up, the same frame as the gerbers.
    import pcbnew
    b = pcbnew.LoadBoard(PCB)
    org = b.GetDesignSettings().GetAuxOrigin()
    rows = []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("H") or not len(fp.Pads()):
            continue
        xs = [p.GetPosition().x for p in fp.Pads()]
        ys = [p.GetPosition().y for p in fp.Pads()]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        x = pcbnew.ToMM(cx - org.x)
        y = pcbnew.ToMM(org.y - cy)
        rot = round(fp.GetOrientationDegrees()) % 360
        rows.append((ref, x, y, rot))
    rows.sort(key=lambda r: (r[0][0], int(r[0][1:])))
    with open(os.path.join(kdir, "fuse_bus_CPL_JLCPCB.csv"), "w", newline="") as fo:
        w = csv.writer(fo)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, x, y, rot in rows:
            w.writerow([ref, f"{x:.4f}mm", f"{y:.4f}mm", "Top", rot])
    print("jlc ->", kdir)


def main():
    import tempfile
    if os.path.isdir(FAB):
        shutil.rmtree(FAB)
    os.makedirs(FAB)
    os.makedirs(DOCS, exist_ok=True)
    g = tempfile.mkdtemp(prefix="fuse_bus_gerbers_")      # loose gerbers only go into the zip
    layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
    run("kicad-cli", "pcb", "export", "gerbers", "--layers", layers, "--subtract-soldermask",
        "--use-drill-file-origin", "-o", g + "/", PCB)
    run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
        "--generate-map", "--map-format", "pdf", "-o", g + "/", PCB)
    shutil.make_archive(os.path.join(FAB, "fuse_bus_gerbers"), "zip", g)
    shutil.rmtree(g)
    jlc()

    # previews
    views = {
        "top": "F.Cu,F.Silkscreen,F.Fab,Edge.Cuts",
        "inner1": "In1.Cu,Edge.Cuts",
        "inner2": "In2.Cu,Edge.Cuts",
        "bottom": "B.Cu,B.Silkscreen,Edge.Cuts",
    }
    for name, ls in views.items():
        svg = os.path.join("/tmp", f"fb_{name}.svg")
        extra = ["--mirror"] if name == "bottom" else []
        run("kicad-cli", "pcb", "export", "svg", "--layers", ls, "--exclude-drawing-sheet",
            "--page-size-mode", "2", *extra, "-o", svg, PCB)
        run("rsvg-convert", "-w", "1800", "-b", "white", svg, "-o", os.path.join(DOCS, f"pcb_{name}.png"))
    # the schematic may have been saved by a newer KiCad than this kicad-cli reads
    if run("kicad-cli", "sch", "export", "pdf", "-o", os.path.join(DOCS, "fuse_bus_schematic.pdf"), SCH, soft=True):
        run("kicad-cli", "sch", "export", "svg", "-o", "/tmp/fb_sch", SCH)
        run("rsvg-convert", "-w", "2400", "-b", "white", "/tmp/fb_sch/fuse_bus.svg", "-o",
            os.path.join(DOCS, "schematic.png"))
    else:
        print("schematic export skipped (newer file format than this kicad-cli)")
    run("kicad-cli", "pcb", "export", "pdf", "--layers", "F.Cu,F.Silkscreen,F.Fab,Edge.Cuts",
        "-o", os.path.join(DOCS, "pcb_top_assembly.pdf"), PCB)
    print("outputs done")


if __name__ == "__main__":
    main()
