#!/usr/bin/env python3
"""Mechanical fab package, final step: the TIM pad STEP and the assembly STEP.

gen_plate.py and gen_cover.py write their parts straight into fab_mech/; run them first, then this
(from dev/fuse-bus: python3 tools/gen_fab_mech.py).

  fab_mech/heatsink_plate/  heatsink_plate.step, heatsink_plate.dxf   (gen_plate.py)
  fab_mech/tim_pad/         tim_pad.dxf (gen_plate.py), tim_pad.step at 0.76 mm free height (here)
  fab_mech/top_cover/       top_cover.step, top_cover.stl            (gen_cover.py)
  fab_mech/assembly/        pcba.step (KiCad export, coloured), snbussy_assembly.step (here)

Every part file has its base face on z = 0, with x/y in board coordinates (origin at the PCB's
bottom-left corner), so the parts line up when placed in a CAD tool. The assembly STEP puts
them in the stack: board bottom z = 0, 0.5 mm shims/TIM, plate under it, cover on the plate.
The assembly also carries the bought hardware (hex standoffs, nylon shims, washers and cover
screws), modelled to catalogue dimensions without threads.
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_plate as G  # noqa: E402
import gen_cover as C  # noqa: E402
from shapely.geometry import Point, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

DEV = G.DEV
OUT = os.path.join(DEV, "fab_mech")
TIM_FREE = 0.03 * G.IN          # 0.76 mm pad as supplied, 0.5 mm once compressed to the shims
SHIM_T = C.SHIM_T


def face_solid(g, z0, t):
    import cadquery as cq
    out = []
    for p in G.polys(g):
        f = G.poly_face(p, z0)
        out.append(cq.Solid.extrudeLinear(f, cq.Vector(0, 0, t)))
    return out[0] if len(out) == 1 else cq.Compound.makeCompound(out)


def kicad_parts(path):  # noqa: C901
    """KiCad's PCBA STEP as [(instance name, [(shape, colour), ...]), ...], each part located in place
    and its pieces merged by colour. cq.Assembly.importStep
    refuses it because KiCad repeats part names (every 0603 resistor is R_0603_1608Metric)."""
    import cadquery as cq
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDocStd import TDocStd_Document
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ColorType, XCAFDoc_ColorTool
    from OCP.TDF import TDF_LabelSequence, TDF_Label
    from OCP.TDataStd import TDataStd_Name
    from OCP.Quantity import Quantity_ColorRGBA
    from OCP.TopLoc import TopLoc_Location
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    r = STEPCAFControl_Reader()
    r.SetColorMode(True)
    r.SetNameMode(True)
    r.ReadFile(path)
    r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    def name(lab):
        n = TDataStd_Name()
        return n.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), n) else "part"

    def colour(lab, shape):
        c = Quantity_ColorRGBA()
        for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
            if XCAFDoc_ColorTool.GetColor_s(lab, t, c) or ct.GetColor(shape, t, c):
                rgb = c.GetRGB()
                return cq.Color(rgb.Red(), rgb.Green(), rgb.Blue(), c.Alpha())
        return None

    out = []

    def leaf(lab, loc):
        shp = st.GetShape_s(lab)
        sub = TDF_LabelSequence()
        st.GetSubShapes_s(lab, sub)
        pieces = [(st.GetShape_s(sub.Value(i)), colour(sub.Value(i), st.GetShape_s(sub.Value(i))))
                  for i in range(1, sub.Length() + 1)]
        pieces = [(sh, c) for sh, c in pieces if c is not None] or [(shp, colour(lab, shp))]
        by = {}
        for sh, c in pieces:       # KiCad colours body and pins as separate sub-shapes
            key = c.toTuple() if c else None
            by.setdefault(key, (c, []))[1].append(cq.Shape.cast(sh.Moved(loc)))
        return [(cq.Compound.makeCompound(v) if len(v) > 1 else v[0], c) for c, v in by.values()]

    def walk(lab, loc, inst):
        if st.IsAssembly_s(lab):
            comps = TDF_LabelSequence()
            st.GetComponents_s(lab, comps)
            for i in range(1, comps.Length() + 1):
                c = comps.Value(i)
                ref = TDF_Label()
                st.GetReferredShape_s(c, ref)
                walk(ref, loc.Multiplied(st.GetLocation_s(c)), name(c) if inst is None or st.IsAssembly_s(ref) else inst)
        else:
            out.append((inst or name(lab), leaf(lab, loc)))

    free = TDF_LabelSequence()
    st.GetFreeShapes(free)
    for i in range(1, free.Length() + 1):
        walk(free.Value(i), TopLoc_Location(), None)
    return out


def add_hardware(a, screws, cover_screws, z_plate):
    """Bought parts, modelled to McMaster-Carr catalogue dimensions (simplified: no threads)."""
    import cadquery as cq
    steel, nylon, black = cq.Color(0.80, 0.80, 0.82), cq.Color(0.92, 0.90, 0.82), cq.Color(0.15, 0.15, 0.17)
    bt = C.BOARD_T
    for ref, x, y in screws:
        # 95610A704 nylon washer 3.2 x 6.0 x 0.5: TIM compression stop and isolator
        shim = cq.Workplane().circle(G.SHIM_OD / 2).circle(1.6).extrude(SHIM_T).translate((x, y, -SHIM_T))
        a.add(shim, name=f"nylon_washer_M3_{ref}", color=nylon)
        def shcs(zw, length, tag, wod=7.0, wstd="DIN125"):
            """Washer (DIN 125, or DIN 433 at 6.0 OD) at zw, then an ISO 4762 M3 socket-head screw of the given length."""
            w_ = cq.Workplane().circle(wod / 2).circle(1.6).extrude(C.WASHER_T).translate((x, y, zw))
            a.add(w_, name=f"washer_{wstd}_M3_{tag}_{ref}", color=steel)
            zh = zw + C.WASHER_T
            sc = (cq.Workplane().circle(2.75).extrude(C.HEAD_H).faces(">Z").workplane()
                  .polygon(6, 2.5 / math.cos(math.radians(30))).cutBlind(-1.5).translate((x, y, zh)))
            sc = sc.union(cq.Workplane().circle(1.5).extrude(length).translate((x, y, zh - length)))
            a.add(sc, name=f"shcs_ISO4762_M3x{length:g}_{tag}_{ref}", color=black)
        if C.CORNER_JOINTS and ref in ("H1", "H2", "H3", "H4"):
            # board clamp only (the cover is held at its own corner joints): washer and M3 x 8
            # through the board into the tapped plate, 5.4 mm of thread, short of the heatsink face
            shcs(bt, 8, "board")
            continue
        # M3 male-female hex standoff, 5.5 AF x 5 mm body, 6 mm male thread: the male end goes
        # through the board and shim into the tapped plate and the hex clamps the board
        hx = (cq.Workplane().polygon(6, C.STANDOFF_AF / math.cos(math.radians(30))).extrude(C.STANDOFF_L)
              .faces(">Z").workplane().hole(2.5, C.STANDOFF_L - 0.5).translate((x, y, bt)))
        male = cq.Workplane().circle(1.5).extrude(6.0).translate((x, y, bt - 6.0))
        a.add(hx.union(male), name=f"standoff_hex_MF_M3x5_{ref}", color=steel)
        # cover: DIN 433 washer on the boss floor, then an M3 x 6 socket-head cap screw into the standoff
        shcs(bt + C.BOSS_FLOOR_Z + C.BOSS_FLOOR_T, C.SCREW_L, "cover", C.CB_WASHER_OD, "DIN433")
    for ref, x, y in cover_screws:
        # cover corner joint: DIN 433 washer on the boss floor (which stands on the plate), M3 x 8
        # socket-head screw down into the tapped plate
        zw = z_plate + G.PLATE_T + C.CJ_FLOOR_T
        w_ = cq.Workplane().circle(C.CB_WASHER_OD / 2).circle(1.6).extrude(C.WASHER_T).translate((x, y, zw))
        a.add(w_, name=f"washer_DIN433_M3_corner_{ref}", color=steel)
        zh = zw + C.WASHER_T
        sc = (cq.Workplane().circle(2.75).extrude(C.HEAD_H).faces(">Z").workplane()
              .polygon(6, 2.5 / math.cos(math.radians(30))).cutBlind(-1.5).translate((x, y, zh)))
        sc = sc.union(cq.Workplane().circle(1.5).extrude(C.CJ_SCREW_L).translate((x, y, zh - C.CJ_SCREW_L)))
        a.add(sc, name=f"shcs_ISO4762_M3x8_corner_{ref}", color=black)


def main():
    import cadquery as cq
    for src in ("heatsink_plate/heatsink_plate.step", "top_cover/top_cover.step"):
        if not os.path.exists(os.path.join(OUT, src)):
            sys.exit(f"fab_mech/{src} missing: run gen_plate.py and gen_cover.py first")
    dirs = {d: os.path.join(OUT, d) for d in ("heatsink_plate", "tim_pad", "top_cover", "assembly")}
    for d in dirs.values():
        os.makedirs(d, exist_ok=True)

    # heatsink plate: z = 0..PLATE_T in board x/y
    plate = cq.importers.importStep(os.path.join(dirs["heatsink_plate"], "heatsink_plate.step")).val()

    # TIM pad at its free height
    w, h, screws, _, pads = G.board_data()
    tim2d = box(G.TIM_EDGE, G.TIM_EDGE, w - G.TIM_EDGE, h - G.TIM_EDGE).difference(
        unary_union(G.pockets(pads, screws, w, h, G.TIM_WIN_EXTRA)))
    for _, x, y in screws:
        tim2d = tim2d.difference(Point(x, y).buffer(G.TIM_HOLE / 2, 32))
    tim = face_solid(tim2d, 0, TIM_FREE)
    cq.exporters.export(cq.Workplane().add(tim), os.path.join(dirs["tim_pad"], "tim_pad.step"))

    # top cover: plate face on z = 0
    cover = cq.importers.importStep(os.path.join(dirs["top_cover"], "top_cover.step")).val()

    # assembly: KiCad's PCBA STEP (board bottom at z = 0) plus the made parts in the stack
    pcba = os.path.join(dirs["assembly"], "pcba.step")
    subprocess.run(["kicad-cli", "pcb", "export", "step", "--drill-origin", "--subst-models", "-f",
                    "-o", pcba, G.PCB], check=True, capture_output=True)
    a = cq.Assembly(name="SNBussy")
    # the PCBA keeps KiCad's colours, one node per reference designator
    pc = cq.Assembly(name="pcba")
    seen = {}
    for inst, pieces in kicad_parts(pcba):
        seen[inst] = seen.get(inst, 0) + 1
        nm = inst if seen[inst] == 1 else f"{inst}_{seen[inst]}"
        if len(pieces) == 1:
            pc.add(pieces[0][0], name=nm, color=pieces[0][1])
        else:
            part = cq.Assembly(name=nm)
            for k, (sh, col) in enumerate(pieces):
                part.add(sh, name=f"{nm}_{k}", color=col)
            pc.add(part)
    a.add(pc)
    a.add(face_solid(tim2d, -SHIM_T, SHIM_T), name="tim_pad_compressed", color=cq.Color(0.85, 0.45, 0.55))
    z_plate = -SHIM_T - G.PLATE_T
    a.add(plate.translate(cq.Vector(0, 0, z_plate)), name="heatsink_plate", color=cq.Color(0.72, 0.75, 0.78))
    a.add(cover.translate(cq.Vector(0, 0, C.PLATE_TOP + C.BOARD_T)), name="top_cover",
          color=cq.Color(0.80, 0.90, 0.97, 0.55))
    add_hardware(a, screws, G.cover_screws(w, h), z_plate)
    a.save(os.path.join(dirs["assembly"], "snbussy_assembly.step"))

    for d in dirs.values():
        for f in sorted(os.listdir(d)):
            print(f"fab_mech/{os.path.basename(d)}/{f}  {os.path.getsize(os.path.join(d, f)) / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
