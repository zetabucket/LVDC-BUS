#!/usr/bin/env python3
"""Mounting / heatsink plate and TIM pad for the SNBussy board.

Reads the hole and through-hole pad positions from kicad/fuse_bus.kicad_pcb (run gen_pcb.py
first) and writes, in board coordinates (origin = board bottom-left = aux origin, +y up):

  fab_mech/heatsink_plate/heatsink_plate.dxf   milling profile: outline, M5 locators, M3 tap-drill holes, pin-clearance pockets
  fab_mech/heatsink_plate/heatsink_plate.step  3D plate (1/4" 6061-T6, milled)
  fab_mech/tim_pad/tim_pad.dxf                 0.03" TIM pad outline with the same windows and spacer holes
  docs/heatsink_plate.png                      dimensioned overview with the board outline overlaid

Stack (bottom up): plate 6.35 / 0.5 mm insulating shim washers at H1-H8 (compression stop)
+ TIM pad 0.76 mm compressed to 0.5 mm / board. Every through-hole pin tail on the board's
back is live (+12 V bus or an output), so the plate gets a blind rectangular pocket (deboss)
under each group of them, milled from the board side with R3 inside corners. The heatsink face
stays whole.
"""
import math
import os

import ezdxf
import pcbnew
from shapely.geometry import Point, box
from shapely.ops import unary_union
from shapely import affinity

DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
FAB = os.path.join(DEV, "fab_mech")
OUT = os.path.join(FAB, "heatsink_plate")
TIM_OUT = os.path.join(FAB, "tim_pad")
DOCS = os.path.join(DEV, "docs")

IN = 25.4
PLATE_T = 1 / 4 * IN           # 6.35 mm, 6061-T6, milled
PLATE_MAT = "6061-T6"
FLANGE = 13.0                  # M5 corner holes: their 6 mm tool keep-out just clears the cover's R2.6 corner
CORNER_R = 6.0                 # outside corners (the cover-screw lobes are R6)
PLATE_LIP = 1.0                # plate edge stands this far outside the top cover's footprint
COVER_SCREW_X = 5.0            # cover screws sit this far outboard of the PCB's left/right edges
COVER_SCREW_Y = (14.0, None, -14.0)  # from the bottom edge, mid-height, from the top edge
EAR_R = 7.0                    # corner ear radius about the M5 hole (4 mm edge web at 6.0 hole)
EAR_ROOT = 22.0                # tab sides meet the PCB edges this far from the corner
EAR_FILLET = 10.0              # heavy radius where tabs and screw lobes meet the body
M5_INSET = 7.0                 # M5 hole centre from the plate corner (x and y), nominal
HOLE_PITCH = (163.0, 184.0)    # corner M5 pattern, centre to centre, whole mm, centred on the board;
                               # 163 x 184 keeps the M5 tool keep-out (slot ends included) off the cover's corner-joint lobes
# corner mounting rule (Shawn): one hole nominal + 0.2 as the 4-way locator, the hole diagonally
# opposite a 2-way slot nominal + 0.2 wide with 2 mm centre to centre, aimed at the locator, and
# the other two free clearance at nominal + 15 %
M5_NOM = 5.0
LOC_D = M5_NOM + 0.2           # 4-way locator: 5.2
LOC_SLOT_CC = 2.0              # slot arc centres 2 mm apart: 5.2 x 7.2
LOC_SLOT_FLOAT = LOC_SLOT_CC / 2
M5_CLR = round(M5_NOM * 1.15, 2)   # free clearance: 5.75
PEM_HOLE = 2.5                 # M3 x 0.5 tap drill, tapped through the plate (7x)
PEM_PART = "M3 tapped"         # each board hole gets an M3 male-female hex standoff threaded into the plate:
                               # its 6 mm male end passes shim 0.5 + PCB 1.6 and takes 3.9 mm (~8 threads) of
                               # the 6.35 mm plate, so it stops 2.45 mm short of the heatsink face
WIN_CLR = 1.5                  # pin window: pad edge to plate edge, all round
WIN_CLOSE = 1.0                # merge windows closer than 2 x this into one opening
POCKET_DEPTH = 4.0             # blind pocket depth from the board face. Tallest pin tail is 2.37 mm under the
                               # board, 1.87 into the plate past the 0.5 mm TIM gap: 2.1 mm air to the floor,
                               # 2.35 mm floor left under it
POCKET_R = 3.0                 # inside corner radius (6 mm end mill)
POCKET_MIN = 6.5               # smallest pocket side: the cutter is 6.0
POCKET_WEB = 2.0               # pockets closer than this are merged into one rectangle
POCKET_SHIM_CLR = 0.5          # pockets stay this far off each nylon shim's footprint
SHIM_OD = 6.0                  # McMaster 95610A704 nylon washer, M3: ID 3.2, OD 6.0, 0.5-0.7 thick
COVER_CLR = 3.4                # top cover screw clearance through the plate
COVER_CSK = 6.3                # 90 deg countersink on the heatsink face: McMaster 95893A192 head (5.5) sits 0.4 below flush
TIM_EDGE = 1.0                 # TIM pad stops this far inside the board outline
TIM_HOLE = SHIM_OD + 2.0       # TIM cleared around each shim
TIM_WIN_EXTRA = 0.5            # TIM windows 0.5 mm bigger than the plate's
TIM_T, TIM_T_COMP = 0.03 * IN, 0.5


def board_data():
    b = pcbnew.LoadBoard(PCB)
    ao = b.GetDesignSettings().GetAuxOrigin()

    def xy(v):
        return pcbnew.ToMM(v.x - ao.x), -pcbnew.ToMM(v.y - ao.y)

    bb = b.GetBoardEdgesBoundingBox()
    w = pcbnew.ToMM(bb.GetWidth()) - 0.1          # less the 0.1 mm edge line
    h = pcbnew.ToMM(bb.GetHeight()) - 0.1
    screws, cover, pads = [], [], []
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            if p.GetAttribute() not in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                continue
            x, y = xy(p.GetPosition())
            if ref.startswith("H"):
                screws.append((ref, x, y))
                continue
            sx, sy = pcbnew.ToMM(p.GetSize().x), pcbnew.ToMM(p.GetSize().y)
            ang = p.GetOrientation().AsDegrees()
            pads.append((ref, x, y, sx, sy, ang))
    return w, h, sorted(screws), cover_screws(w, h), pads


def windows(pads, extra=0.0):
    shapes = []
    for ref, x, y, sx, sy, ang in pads:
        c = WIN_CLR + extra
        if abs(sx - sy) < 0.01:
            shapes.append(Point(x, y).buffer(sx / 2 + c, 32))
        else:                                       # slot pad (J1): rounded rectangle
            r = box(-sx / 2, -sy / 2, sx / 2, sy / 2)
            r = affinity.rotate(r, ang, origin=(0, 0)).buffer(c, 16)
            shapes.append(affinity.translate(r, x, y))
    u = unary_union(shapes)
    u = u.buffer(WIN_CLOSE, 16).buffer(-WIN_CLOSE, 16)
    # an island of plate left between pins (the DB252 rows) would drop out: cut it with them
    from shapely.geometry import Polygon
    return unary_union([Polygon(g.exterior) for g in polys(u)])   # close small gaps between pins


def pockets(pads, screws, w, h, extra=0.0):
    """Blind rectangular pockets under the pin tails: each window's bounding rectangle (at least
    POCKET_MIN a side), merged with any neighbour closer than POCKET_WEB until none are, then
    rounded to POCKET_R in the corners. Returns shapely polygons (grown by extra, for the TIM)."""
    rects = []
    for g in polys(windows(pads)):
        x0, y0, x1, y1 = g.bounds
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hx, hy = max(x1 - x0, POCKET_MIN) / 2, max(y1 - y0, POCKET_MIN) / 2
        rects.append((cx - hx, cy - hy, cx + hx, cy + hy))
    merged = True
    while merged:
        merged = False
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                if box(*rects[i]).distance(box(*rects[j])) < POCKET_WEB:
                    a, b = rects[i], rects[j]
                    rects[i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
                    del rects[j]
                    merged = True
                    break
            if merged:
                break
    keep = unary_union([Point(x, y).buffer(SHIM_OD / 2 + POCKET_SHIM_CLR, 32) for _, x, y in screws])
    out = []
    for r in sorted(rects):
        g = box(*r)
        assert not g.intersects(keep), f"pocket {[round(v, 1) for v in r]} runs under a shim"
        assert box(0, 0, w, h).contains(g), f"pocket {[round(v, 1) for v in r]} runs past the board edge"
        g = g.buffer(-POCKET_R, join_style=2).buffer(POCKET_R + extra, 64)
        out.append(g)
    return out


def polys(geom):
    return list(geom.geoms) if hasattr(geom, "geoms") else [geom]


# true lines and arcs for STEP and DXF (shapely stores round edges as flats)
from arcfit import ring_wire, poly_face  # noqa: E402,F401
import arcfit  # noqa: E402

COVER_ON_STANDOFFS = True      # cover screwed into the tops of the board-clamp hex standoffs (in counterbored bosses): no screws through the plate


def cover_screws(w, h):
    """Top cover screw positions: M3 x 12 flat-head thread-forming screws (McMaster 95893A192) up
    through countersinks in the plate, outboard of the PCB, into bosses in the cover. None when the
    cover is screwed into the tops of the board-clamp hex standoffs (in counterbored bosses)."""
    import gen_cover
    if gen_cover.CORNER_JOINTS:
        return gen_cover.corner_joints(w, h)       # M3 tapped through, screws from the top
    if COVER_ON_STANDOFFS:
        return []
    out, n = [], 1
    for x in (-COVER_SCREW_X, w + COVER_SCREW_X):
        for y in COVER_SCREW_Y:
            out.append((f"C{n}", x, h / 2 if y is None else (y if y > 0 else h + y)))
            n += 1
    return out


def plate_geometry(w, h):
    x0, y0, x1, y1 = -FLANGE, -FLANGE, w + FLANGE, h + FLANGE
    hx0, hx1 = w / 2 - HOLE_PITCH[0] / 2, w / 2 + HOLE_PITCH[0] / 2
    hy0, hy1 = h / 2 - HOLE_PITCH[1] / 2, h / 2 + HOLE_PITCH[1] / 2
    # The body is shrink-wrapped to the top cover's footprint (a rounded rectangle round the PCB and the cover
    # screws) plus PLATE_LIP, with straight corner tabs out to the M5 holes.
    import gen_cover
    core = gen_cover.cover_outline(w, h, cover_screws(w, h)).buffer(PLATE_LIP, 32)
    m = gen_cover.SKIRT_GAP + gen_cover.WALL_T + PLATE_LIP       # core edge past the PCB edge
    ears = []
    from shapely.geometry import MultiPoint
    for cx, cy, sx, sy in ((hx0, hy0, 0, 0), (hx1, hy0, w, 0),
                           (hx0, hy1, 0, h), (hx1, hy1, w, h)):
        # straight tapered tab: hull of the hole boss and two points EAR_ROOT along the body edges
        ux, uy = (1 if sx == 0 else -1), (1 if sy == 0 else -1)
        ex, ey = sx - ux * m, sy - uy * m
        root = [(ex + ux * EAR_ROOT, ey), (ex, ey + uy * EAR_ROOT), (ex, ey)]
        ears.append(unary_union([Point(cx, cy).buffer(EAR_R, 64), MultiPoint(root).convex_hull]).convex_hull)
    # left and right edges run straight from ear to ear, tangent to the outside of the cover-screw
    # lobes: no scalloped web between the screws
    reach = COVER_SCREW_X + gen_cover.BOSS_OD / 2 + gen_cover.LOBE_WALL + PLATE_LIP
    sides = [box(-reach, hy0, 0, hy1), box(w, hy0, w + reach, hy1)]
    if COVER_ON_STANDOFFS:
        sides = []
    outline = unary_union([core] + ears + sides)
    outline = outline.buffer(EAR_FILLET, 32).buffer(-EAR_FILLET, 32)     # radius inside corners
    outline = outline.buffer(-CORNER_R, 32).buffer(CORNER_R, 32)         # radius outside corners
    a = (hx0, hy0)               # bottom-left: 4-way round locator
    s = (hx1, hy1)               # top-right: 2-way slot aimed at it
    c1 = (hx0, hy1)              # top-left / bottom-right: free clearance
    c2 = (hx1, hy0)
    ang = math.atan2(s[1] - a[1], s[0] - a[0])
    half = LOC_SLOT_FLOAT
    p = (s[0] - half * math.cos(ang), s[1] - half * math.sin(ang))
    q = (s[0] + half * math.cos(ang), s[1] + half * math.sin(ang))
    from shapely.geometry import LineString
    slot = LineString([p, q]).buffer(LOC_D / 2, 32)
    return outline, outline.bounds, a, slot, (p, q), (c1, c2)


def dxf_poly(msp, geom, layer):
    """LINE / ARC / CIRCLE entities, not polylines."""
    return arcfit.dxf_add(msp, geom, layer)


def main():
    for d in (OUT, TIM_OUT, DOCS):
        os.makedirs(d, exist_ok=True)
    w, h, screws, cover, pads = board_data()
    pk = pockets(pads, screws, w, h)
    win = unary_union(pk)
    outline, ext, loc, slot, (sp, sq), clr = plate_geometry(w, h)

    # ------------------------------------------------------------- plate DXF
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    for name, col in (("CUT", 7), ("PEM_M3", 1), ("CSK_M3", 5), ("POCKET", 4), ("NOTES", 3), ("BOARD_REF", 8)):
        doc.layers.add(name, color=col)
    msp = doc.modelspace()
    dxf_poly(msp, outline, "CUT")
    msp.add_circle(loc, LOC_D / 2, dxfattribs={"layer": "CUT"})
    dxf_poly(msp, slot, "CUT")
    for c in clr:
        msp.add_circle(c, M5_CLR / 2, dxfattribs={"layer": "CUT"})
    for ref, x, y in screws:
        msp.add_circle((x, y), PEM_HOLE / 2, dxfattribs={"layer": "PEM_M3"})
    for ref, x, y in cover:
        msp.add_circle((x, y), PEM_HOLE / 2, dxfattribs={"layer": "PEM_M3"})
    dxf_poly(msp, win, "POCKET")
    msp.add_lwpolyline([(0, 0), (w, 0), (w, h), (0, h)], close=True, dxfattribs={"layer": "BOARD_REF"})
    msp.add_text(f"{PLATE_MAT} 1/4in ({PLATE_T:.2f} mm), milled. PEM_M3 layer: {PEM_HOLE} mm drill thru, tap M3x0.5-6H thru ({len(screws) + len(cover)}x: 7 board clamps, {len(cover)} cover corner joints), "
                 "light chamfer both sides; the heatsink face stays flat (nothing protrudes). "
                 f"POCKET layer: {len(pk)} blind pockets {POCKET_DEPTH} mm deep from the board (top) face, R{POCKET_R:.0f} inside corners, "
                 "flat floor; break edges. BOARD_REF = PCB outline, do not cut.",
                 height=2.5, dxfattribs={"layer": "NOTES"}).set_placement((ext[0], ext[1] - 6))
    doc.saveas(os.path.join(OUT, "heatsink_plate.dxf"))
    nl, na, nc = arcfit.count(unary_union([outline, slot]))
    print(f"plate DXF profile: {nl} lines, {na} arcs, {nc + 1 + len(clr) + len(screws) + len(cover)} circles")

    # ---------------------------------------------------------------- TIM DXF
    tim = box(TIM_EDGE, TIM_EDGE, w - TIM_EDGE, h - TIM_EDGE)
    tim = tim.difference(unary_union(pockets(pads, screws, w, h, TIM_WIN_EXTRA)))
    for ref, x, y in screws:
        tim = tim.difference(Point(x, y).buffer(TIM_HOLE / 2, 32))
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    doc.layers.add("CUT", color=7)
    msp = doc.modelspace()
    dxf_poly(msp, tim, "CUT")
    doc.saveas(os.path.join(TIM_OUT, "tim_pad.dxf"))

    # ------------------------------------------------------------------ STEP
    try:
        import cadquery as cq

        # one face (outline less every opening, done in 2D) extruded once: far faster than
        # dozens of boolean cuts on the solid
        holes = [Point(loc).buffer(LOC_D / 2, 64), slot] + \
                [Point(c).buffer(M5_CLR / 2, 64) for c in clr] + \
                [Point(x, y).buffer(PEM_HOLE / 2, 32) for _, x, y in screws] + \
                [Point(x, y).buffer(PEM_HOLE / 2, 32) for _, x, y in cover]
        face2d = outline.difference(unary_union(holes))
        face = poly_face(face2d)
        solid = cq.Workplane("XY").add(cq.Solid.extrudeLinear(face, cq.Vector(0, 0, PLATE_T)))
        for g in pk:                     # blind pin-clearance pockets from the board face
            pf = poly_face(g)
            cut = cq.Solid.extrudeLinear(pf, cq.Vector(0, 0, POCKET_DEPTH + 0.01))
            solid = solid.cut(cq.Workplane().add(cut.translate(cq.Vector(0, 0, PLATE_T - POCKET_DEPTH))))
        for _, x, y in []:               # (no countersinks: the cover screws come from the top) on the heatsink (bottom) face
            d = (COVER_CSK - COVER_CLR) / 2
            cone = cq.Solid.makeCone(COVER_CSK / 2, COVER_CLR / 2, d, cq.Vector(x, y, -0.001))
            solid = solid.cut(cq.Workplane().add(cone))
        cq.exporters.export(solid, os.path.join(OUT, "heatsink_plate.step"))
    except ImportError:
        print("cadquery missing: STEP skipped")

    # ------------------------------------------------------------- overview
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 11), dpi=150)

    def draw(g, **kw):
        for p in polys(g):
            ax.fill(*p.exterior.xy, **kw)
            for i in p.interiors:
                ax.fill(*i.xy, color="white")
    draw(outline, color="#b8c2cc", ec="k", lw=0.8)
    draw(win, color="#8c97a3", ec="k", lw=0.6)          # blind pockets: darker, not through
    for g in pk:
        c = g.centroid
        ax.text(c.x, c.y, f"{POCKET_DEPTH:g} deep", fontsize=5, ha="center", va="center", color="#223")
    draw(slot, color="white", ec="k", lw=0.6)
    for c, d, lab in [(loc, LOC_D, f"Ø{LOC_D} 4-way locator")] + [(c, M5_CLR, f"Ø{M5_CLR} M5 clearance") for c in clr]:
        ax.add_patch(plt.Circle(c, d / 2, color="white", ec="k", lw=0.6))
        ax.annotate(lab, c, xytext=(c[0] + (6 if c[0] < w / 2 else -6), c[1] + (6 if c[1] < h / 2 else -6)),
                    fontsize=7, ha="left" if c[0] < w / 2 else "right")
    sc = ((sp[0] + sq[0]) / 2, (sp[1] + sq[1]) / 2)
    ax.annotate(f"{LOC_D} x {LOC_D + 2 * LOC_SLOT_FLOAT:.1f} slot, 2-way", sc, xytext=(sc[0] - 6, sc[1] - 6),
                fontsize=7, ha="right")
    for ref, x, y in screws:
        ax.add_patch(plt.Circle((x, y), PEM_HOLE / 2, color="#c00"))
        ax.add_patch(plt.Circle((x, y), SHIM_OD / 2, fill=False, ec="#c00", ls=":", lw=0.6))
        ax.text(x + 2.2, y + 2.2, f"{ref} {PEM_PART}", fontsize=6, color="#c00")
    for ref, x, y in cover:
        ax.add_patch(plt.Circle((x, y), PEM_HOLE / 2, color="#55a"))
        ax.text(x, y + 3.0, f"{ref} M3 tapped (cover)", fontsize=6, color="#55a", ha="center")
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], "--", color="#2a7", lw=0.8)
    ax.text(w / 2, h + 3, f"PCB outline {w:.2f} x {h:.2f}", ha="center", fontsize=7, color="#2a7")
    X0, Y0, X1, Y1 = ext
    ax.text((X0 + X1) / 2, Y0 - 6, f"Plate {X1 - X0:.2f} x {Y1 - Y0:.2f} x {PLATE_T:.2f} (1/4\") {PLATE_MAT} milled, {POCKET_DEPTH} mm R{POCKET_R:.0f} pockets, "
            f"board clamped at H1-H7, cover screwed into C1-C4 and the H5-H7 standoffs. Origin = PCB bottom-left.", ha="center", fontsize=7)
    ax.set_aspect("equal")
    ax.set_xlim(X0 - 4, X1 + 4)
    ax.set_ylim(Y0 - 10, Y1 + 6)
    ax.axis("off")
    fig.savefig(os.path.join(DOCS, "heatsink_plate.png"), bbox_inches="tight")

    area_board = w * h
    print(f"plate {X1 - X0:.2f} x {Y1 - Y0:.2f} mm, pockets {win.area:.0f} mm2 "
          f"({100 * win.area / area_board:.1f}% of board), {len(pk)} pockets {POCKET_DEPTH} deep")
    print(f"TIM {tim.area:.0f} mm2, compression {TIM_T:.2f} -> {TIM_T_COMP} mm "
          f"({100 * (TIM_T - TIM_T_COMP) / TIM_T:.0f}%)")
    print("M3 tapped holes at", [(r, round(x, 2), round(y, 2)) for r, x, y in screws])
    print("locator", [round(v, 2) for v in loc], "slot centre", [round(v, 2) for v in sc],
          "clearance", [[round(v, 2) for v in c] for c in clr])


if __name__ == "__main__":
    main()
