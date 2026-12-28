#!/usr/bin/env python3
"""Top cover for the SNBussy board: a printed deck over the nuts, the LED/resistor bands and
the open copper, with the fuses, MAXI holders and terminals coming up through it.

Reads the board (run gen_pcb.py first) and writes, in board coordinates (origin = board
bottom-left, +y up, z = 0 on the board's top face):

  fab_mech/top_cover/top_cover.step   cover solid, plate face on z = 0
  fab_mech/top_cover/top_cover.stl    the same, for printing
  docs/top_cover.png                  plan view with the board outline and screw bosses

The cover stands on the heatsink plate, not the board: its skirt runs round the outside of the
PCB and six bosses outboard of the left and right edges take M3 x 12 flat-head thread-forming
screws (McMaster 95893A192) driven up through countersinks in the plate. The board has no
extra holes.
"""
import os

import pcbnew
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

import arcfit  # true lines and arcs for the STEP (same folder)

SILK_WIN = None
INPUT_WINS = []        # openings with a curtain wall: J1's (with the silkscreen) and the MIDI fuse's
FOOTPRINTS = []
J1_XY = None
MIDI_XY = None
HC_FUSES = []
HC_M8S = []
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
OUT = os.path.join(DEV, "fab_mech", "top_cover")
DOCS = os.path.join(DEV, "docs")

DECK_Z = 7.8          # deck underside above the board top: 0.4 mm over the ATM holder tops (7.4),
                      # so the deck laps over the holders and only the fuses come through
DECK_T = 1.0          # deck thickness (stiffened by the ribs on top)
WALL_T = 1.0          # perimeter skirt, standing on the plate outside the PCB
SKIRT_GAP = 0.8       # skirt inner face to the PCB edge, at the plate
LOBE_WALL = 1.0       # plastic round each screw boss where it bulges out of the skirt
COVER_CORNER_R = 12.0 # the cover is a plain rounded rectangle; R12 keeps its corners 6 mm off the M5 holes
                      # (the slotted one included) without notching them
M5_TOOL_R = 6.0       # from any M5 hole centre: SHCS head 8.5 (or a 10 mm washer) + clearance, hex key from above
RIB_W = 1.0           # rib width at its root (= wall: thick enough to print, 5 deg draft each side)
RIB_H = 2.0           # rib height above the deck top
RIB_PITCH = 16.0      # grid of ribs both ways across the deck
RIB_RIM = 0.3         # rim ribs stand this far back from each opening's edge
SILK_REACH = 30.0     # silkscreen within this of J1, on its left, gets a viewing window
NUT_FLANGE = 8.0      # McMaster 93033A107 M3 flange nut
NUT_GUARD = 2.5       # windows stay this far from any nut flange
SILK_CLR = 1.0        # window margin round that silkscreen
CURTAIN_T = 1.2       # wall hung from the deck round the input (J1) window, down to the board
CURTAIN_GAP = 0.3     # its bottom edge stands this far off the board top: less than any loose
                      # washer or nut is thick, so nothing dropped into the window can slide under
PART_CLR = 0.3        # that wall stays at least this far from every part body, at any height
DRAFT = 5.0           # degrees, on every wall the mould pulls past (pull direction +Z)
CUT_CLR = 1.0         # opening clearance round each body that reaches the deck (fuse puller jaws)
EDGE_RUN = 12.0       # openings this close to the top/bottom edge are terminals: run them out
MIN_WEB = 2.5         # deck strips narrower than this are dropped (they would print badly and snap)
BOSS_OD = 8.0         # at mid-height: 8.5 at the plate, drafting to ~7.5 at the top
PILOT_D = 2.45        # McMaster 95893A192 (M3 x 12 Torx flat-head thread-forming for plastic): 41 ga drill
BOARD_T = 1.6
SHIM_T = 0.5
PLATE_TOP = -(BOARD_T + SHIM_T)      # plate top face, below the board top
PILOT_DEPTH = 9.0                    # screw stands 12 - 4.76 = 7.2 mm above the plate


def board():
    b = pcbnew.LoadBoard(PCB)
    ao = b.GetDesignSettings().GetAuxOrigin()

    def xy(v):
        return pcbnew.ToMM(v.x - ao.x), -pcbnew.ToMM(v.y - ao.y)

    bb = b.GetBoardEdgesBoundingBox()
    w, h = pcbnew.ToMM(bb.GetWidth()) - 0.1, pcbnew.ToMM(bb.GetHeight()) - 0.1
    # silkscreen block left of J1 (logo, version, ratings): a viewing window goes over it
    global SILK_WIN, J1_XY, MIDI_XY
    J1_XY = j1x, j1y = xy(b.FindFootprintByReference("J1").GetPosition())
    # high-current outputs: the MIDI fuses on their M5 studs and the M8 cable terminals beside them
    global HC_FUSES, HC_M8S, MIDI_XY
    HC_FUSES = [xy(f.GetPosition()) for f in b.GetFootprints()
                if "Littelfuse_MIDI" in str(f.GetFPID().GetLibItemName())]
    HC_M8S = [xy(f.GetPosition()) for f in b.GetFootprints()
              if "TM86260206" in str(f.GetFPID().GetLibItemName()) and f.GetReference() != "J1"]
    MIDI_XY = HC_FUSES[0] if HC_FUSES else None
    items = list(b.GetDrawings())
    for fp in b.GetFootprints():
        items += list(fp.GraphicalItems())
    boxes = []
    for d in items:
        if d.GetLayerName() != "F.Silkscreen" or d.GetClass() not in ("PCB_TEXT", "PCB_SHAPE"):
            continue
        bx = d.GetBoundingBox()
        (x0, y1), (x1, y0) = xy(bx.GetOrigin()), xy(bx.GetEnd())
        if j1x - SILK_REACH < x0 and x1 < j1x - 11 and abs((y0 + y1) / 2 - j1y) < SILK_REACH:
            boxes.append(box(x0, y0, x1, y1))
    SILK_WIN = unary_union(boxes).envelope.buffer(SILK_CLR, join_style=2) if boxes else None
    import gen_plate
    return w, h, gen_plate.cover_screws(w, h)


def bodies_through_deck(w, h):
    """Plan outline of every part body that passes through the deck: the 3D assembly (KiCad
    STEP export, board bottom at z = 0) cut by the deck slab, each slice face projected to 2D."""
    import subprocess
    import tempfile
    import cadquery as cq
    step = os.path.join(tempfile.mkdtemp(), "board.step")
    subprocess.run(["kicad-cli", "pcb", "export", "step", "--drill-origin", "--subst-models", "-f",
                    "-o", step, PCB], check=True, capture_output=True)
    asm = cq.importers.importStep(step).val()
    zc = BOARD_T + DECK_Z
    out = []
    global FOOTPRINTS
    FOOTPRINTS = []
    for solid in asm.Solids() or asm.Shells():
        bb = solid.BoundingBox()
        if bb.zmax > BOARD_T + 0.01 and bb.zmin > -0.5:      # every part body on the top side
            v, _ = solid.tessellate(0.1, 0.3)
            pts = [(p.x, p.y) for p in v if p.z > BOARD_T - 0.05]
            if len(pts) >= 3:
                FOOTPRINTS.append(MultiPoint(pts).convex_hull)
        if bb.zmax <= zc:
            continue                       # wholly under the deck: LEDs, resistors, holder bases
        verts, _ = solid.tessellate(0.1, 0.3)
        pts = [(v.x, v.y) for v in verts if v.z >= zc - 0.01]
        if len(pts) >= 3:
            # the cover drops on from above, so open up the whole plan outline of everything that
            # reaches the deck (e.g. under the M8 terminal's bridge), not just its slice
            out.append(MultiPoint(pts).convex_hull)
    return out


def cover_outline(w, h, bosses):
    """The cover's footprint on the plate (before the M5 keep-outs): a rounded rectangle, PCB +
    gap + wall top and bottom, out to LOBE_WALL past the screw bosses left and right, so it
    matches the heatsink plate's straight sides. gen_plate shrink-wraps the plate to this."""
    m = SKIRT_GAP + WALL_T
    xs = [x for _, x, _ in bosses]
    x0 = min([-m] + [x - BOSS_OD / 2 - LOBE_WALL for x in xs])
    x1 = max([w + m] + [x + BOSS_OD / 2 + LOBE_WALL for x in xs])
    r = COVER_CORNER_R
    return box(x0, -m, x1, h + m).buffer(-r, join_style=2).buffer(r, 32)


def polys(g):
    return list(g.geoms) if hasattr(g, "geoms") else [g]


def main():
    import math
    w, h, bosses = board()
    cuts = bodies_through_deck(w, h)
    lobes = [Point(x, y).buffer(BOSS_OD / 2 + LOBE_WALL, 32) for _, x, y in bosses]
    outline = cover_outline(w, h, bosses)
    # cavity corners need a radius bigger than the draft run-in (H x tan 5 deg = 0.87 mm) or the
    # drafted corner cone would pass its apex
    cavity = outline.buffer(-WALL_T, 32)            # skirt WALL_T thick all round, bosses stand in it
    # the terminal blocks along the top and bottom edges take their wires from the edge side, so
    # each one's opening runs out through the cover edge: no deck or skirt in the wire entry
    ext = []
    big = SKIRT_GAP + WALL_T + 5
    for c in cuts:
        x0, y0, x1, y1 = c.buffer(CUT_CLR, join_style=2).bounds
        if y1 > h - EDGE_RUN:
            ext.append(box(x0, y0, x1, h + big))
        if y0 < EDGE_RUN:
            ext.append(box(x0, -big, x1, y1))
    holes = unary_union([c.buffer(CUT_CLR, join_style=2) for c in cuts])
    inputs = [p for p in [J1_XY] + HC_FUSES if p is not None]

    def is_input(c, p=None):
        return any(c.buffer(CUT_CLR).contains(Point(q)) for q in ([p] if p else inputs))

    # each input's opening grows by the curtain's draft run-in, so the wall foot keeps CUT_CLR
    # off the part too
    run_in = (DECK_Z - CURTAIN_GAP) * math.tan(math.radians(DRAFT))
    mcut = None
    if MIDI_XY is not None:
        # high-current outputs: one plain rectangle over both MIDI fuses, their screws, the M5
        # studs and the two M8 terminals, curtained like J1's so a dropped M5 nut or washer can't get under the deck
        import layout as L
        boxes = [box(mx - L.MIDI_W / 2 + 0.5, my - L.MIDI_L / 2 + 0.5,          # fuses run along y
                     mx + L.MIDI_W / 2 - 0.5, my + L.MIDI_L / 2 - 0.5) for mx, my in HC_FUSES]
        boxes += [box(jx - L.M8_HALF_X + 0.5, jy - L.M8_HALF_Y + 0.5,
                      jx + L.M8_HALF_X - 0.5, jy + L.M8_HALF_Y - 0.5) for jx, jy in HC_M8S]
        # fuses, screws, washers, M5 studs and M8 terminals
        mparts = [f for f in FOOTPRINTS if any(f.intersects(g) for g in boxes)]
        mcut = unary_union([f.buffer(CUT_CLR + run_in, join_style=2) for f in mparts]).envelope
        print(f"high-current output window {mcut.bounds[2] - mcut.bounds[0]:.1f} x {mcut.bounds[3] - mcut.bounds[1]:.1f} mm")
    others = unary_union([c for c in cuts if not is_input(c) and not (mcut and c.within(mcut))])
    import gen_plate
    nuts = unary_union([Point(x, y).buffer(NUT_FLANGE / 2 + NUT_GUARD, 32) for _, x, y in
                        gen_plate.board_data()[2]])
    global INPUT_WINS
    INPUT_WINS = []
    if SILK_WIN is not None:
        # the window may join J1's opening (the silk runs up to it) but keeps a ribbed web to
        # every other opening (the ATM rows above and below)
        j1cut = unary_union([c.buffer(CUT_CLR + run_in, join_style=2) for c in cuts
                             if is_input(c, J1_XY)])
        # one clean rectangle over J1 and its silkscreen, both centred on J1's centre line
        win = unary_union([SILK_WIN, j1cut]).envelope
        win = win.difference(others.buffer(CUT_CLR + MIN_WEB + RIB_W, join_style=2))
        # and stays clear of the clamp nuts (H5 sits just left of it): the cover is there to guard them
        win = win.difference(nuts)
        win = max(polys(win), key=lambda g: g.area)
        INPUT_WINS.append(win)
        print(f"silkscreen window {win.bounds[2] - win.bounds[0]:.1f} x {win.bounds[3] - win.bounds[1]:.1f} mm")
    if mcut is not None:
        assert not mcut.intersects(nuts), "MIDI opening uncovers a clamp nut"
        INPUT_WINS.append(mcut)
    holes = unary_union([holes] + INPUT_WINS)
    holes = holes.buffer(0.6, join_style=2).buffer(-0.6, join_style=2)   # merge near-touching openings
    ext = unary_union(ext).buffer(MIN_WEB, join_style=2).buffer(-MIN_WEB, join_style=2)  # no thin posts between run-outs
    deck = outline.difference(holes).difference(ext)
    slivers = deck.difference(deck.buffer(-MIN_WEB / 2, join_style=2).buffer(MIN_WEB / 2, join_style=2))
    slivers = slivers.difference(unary_union(lobes))
    holes = unary_union([holes, slivers.intersection(cavity)])      # thin deck webs become openings
    deck = outline.difference(holes).difference(ext)

    # keep clear of the plate's M5 mounting screws: head plus a socket or hex-key all round
    import gen_plate
    _, _, loc, _, (sp, sq), clr = gen_plate.plate_geometry(w, h)
    m5s = [loc, sp, sq, *clr]
    keep_out = unary_union([Point(c).buffer(M5_TOOL_R, 32) for c in m5s])
    outline = outline.difference(keep_out)
    deck = deck.difference(keep_out)
    m5_gap = min(outline.distance(Point(c)) for c in m5s)
    assert m5_gap >= M5_TOOL_R, f"cover is {m5_gap:.1f} mm from an M5 hole centre (needs {M5_TOOL_R})"
    print(f"cover to M5 hole centres: {m5_gap:.1f} mm (needs {M5_TOOL_R})")

    import cadquery as cq
    tan = math.tan(math.radians(DRAFT))
    H = DECK_Z + DECK_T - PLATE_TOP

    def tapered(g, z0, height, taper):
        """Each polygon of g as a prism up from z0, side faces drafted taper deg (> 0 shrinks going
        up). True lines and arcs (arcfit), so the walls come out as planes and cones."""
        return arcfit.drafted(g, z0, height, taper)

    def fuse_all(solids):
        body = solids[0]
        for sol in solids[1:]:
            body = body.fuse(sol)
        return body.clean()

    # outer skin and the cavity under the deck both draft inward going up (cover pulls upward)
    body = fuse_all(tapered(outline, PLATE_TOP, H, DRAFT))
    body = body.cut(fuse_all(tapered(cavity, PLATE_TOP - 0.01, DECK_Z - PLATE_TOP + 0.01, DRAFT)))
    # input window curtain: a wall hung from the deck all round J1's window, down to CURTAIN_GAP
    # off the board, so a dropped nut, washer or lug can't wander from the M8 terminal into the
    # cavity and bridge parts under the deck. Both faces draft with the opening (it grows going
    # up), so the wall meets the deck opening exactly and keeps CURTAIN_T all the way down.
    curtain = None
    for win in INPUT_WINS:
        ch = DECK_Z - CURTAIN_GAP
        inner = win.buffer(-ch * tan, join_style=2)          # the opening at the wall foot
        ring = inner.buffer(CURTAIN_T, join_style=2).difference(inner)
        top_ring = win.buffer(CURTAIN_T, join_style=2).difference(win)
        hits = [f for f in FOOTPRINTS if f.distance(unary_union([ring, top_ring])) < PART_CLR]
        assert not hits, f"input curtain is within {PART_CLR} mm of {len(hits)} part bodies"
        near = min(FOOTPRINTS, key=lambda f: f.distance(ring.union(top_ring)))
        print(f"input curtain {CURTAIN_T} mm, foot {CURTAIN_GAP} mm off the board, closest part body "
              f"{near.distance(ring.union(top_ring)):.2f} mm (body at {[round(v, 1) for v in near.bounds]})")
        cw = tapered(inner.buffer(CURTAIN_T, join_style=2), CURTAIN_GAP, ch + DECK_T * 0.5, -DRAFT)
        bore = fuse_all(tapered(inner, CURTAIN_GAP - 0.01, ch + DECK_T + 0.1, -DRAFT))
        body = body.fuse(fuse_all(cw)).cut(bore)        # the bore is also the window through the deck
        curtain = ring
    # bosses: 5 deg cones standing on the plate
    for _, x, y in bosses:
        r0 = BOSS_OD / 2 + 0.5
        body = body.fuse(cq.Solid.makeCone(r0, r0 - H * tan, H, cq.Vector(x, y, PLATE_TOP)))
    # deck openings grow going up (5 deg); terminal run-outs cut through the skirt from the plate
    # (the input window's opening is already cut through the deck by its curtain's inner face)
    deck_holes = holes if curtain is None else unary_union(
        [p for p in polys(holes) if not any(p.intersects(w.representative_point()) for w in INPUT_WINS)])
    body = body.cut(fuse_all(tapered(deck_holes, DECK_Z - 0.01, DECK_T + 0.02, -DRAFT)))
    body = body.cut(fuse_all(tapered(ext, PLATE_TOP - 0.01, H + 0.02, -DRAFT)))
    # ribs on the deck top: a grid both ways, a rim round every opening and one round the deck
    # edge, all drafted 5 deg. They go on top because the underside sits 0.4 mm over the ATM
    # holders, with no room for ribs.
    from shapely.geometry import LineString
    inset = H * tan + 0.2                                    # the outer skin's draft run-in
    room = outline.buffer(-inset, join_style=2).difference(
        unary_union([holes, ext]).buffer(DECK_T * tan + RIB_RIM, join_style=2))
    room = room.difference(keep_out)
    x0, y0, x1, y1 = outline.bounds
    lines = [LineString([(x, y0), (x, y1)]) for x in
             [w / 2 + k * RIB_PITCH for k in range(-int(w / RIB_PITCH) - 2, int(w / RIB_PITCH) + 3)]]
    lines += [LineString([(x0, y), (x1, y)]) for y in
              [h / 2 + k * RIB_PITCH for k in range(-int(h / RIB_PITCH) - 2, int(h / RIB_PITCH) + 3)]]
    grid = unary_union([ln.buffer(RIB_W / 2, cap_style=2, join_style=2) for ln in lines])
    rims = room.difference(room.buffer(-RIB_W, join_style=2))
    ribs = unary_union([grid.intersection(room), rims]).buffer(0)
    ribs = unary_union([p for p in polys(ribs) if p.geom_type == "Polygon" and p.area > 1.0])
    rib_solids = []
    for p in polys(ribs):
        r = arcfit.drafted(Polygon(p.exterior), DECK_Z + DECK_T, RIB_H, DRAFT)[0]
        for i in p.interiors:                 # pockets between ribs open up going up
            for t in arcfit.drafted(Polygon(i), DECK_Z + DECK_T - 0.01, RIB_H + 0.02, -DRAFT):
                r = r.cut(t)
        rib_solids.append(r)
    body = body.fuse(fuse_all(rib_solids))
    cover = cq.Workplane().add(body.clean())
    for _, x, y in bosses:      # thread-forming pilots stay straight (screw maker's spec)
        cover = cover.cut(cq.Workplane().workplane(offset=PLATE_TOP - 0.01).center(x, y)
                          .circle(PILOT_D / 2).extrude(PILOT_DEPTH))
    assert cover.val().isValid(), "cover solid is invalid"
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    # built with z = 0 at the board top; the fab file sits with its plate face on z = 0
    fab = cover.translate((0, 0, -PLATE_TOP))
    cq.exporters.export(fab, os.path.join(OUT, "top_cover.step"))
    cq.exporters.export(fab, os.path.join(OUT, "top_cover.stl"), tolerance=0.05, angularTolerance=0.2)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 10), dpi=150)
    for p in [g for g in polys(deck) if g.geom_type == "Polygon"]:
        ax.fill(*p.exterior.xy, color="#cfe3f0", ec="k", lw=0.7)
        for i in p.interiors:
            ax.fill(*i.xy, color="white", ec="k", lw=0.5)
    for p in polys(ribs):
        ax.fill(*p.exterior.xy, color="#6f9fc4", lw=0)
        for i in p.interiors:
            ax.fill(*i.xy, color="#cfe3f0", lw=0)
    for p in [g for g in polys(deck) if g.geom_type == "Polygon"]:      # openings back on top
        for i in p.interiors:
            ax.fill(*i.xy, color="white", ec="k", lw=0.5)
    for ref, x, y in bosses:
        ax.add_patch(plt.Circle((x, y), BOSS_OD / 2, fill=False, ec="#c00", lw=0.8))
        ax.add_patch(plt.Circle((x, y), PILOT_D / 2, color="#c00"))
        ax.text(x + 4, y + 1, f"{ref}", fontsize=6, color="#c00")
    ax.plot([0, w, w, 0, 0], [0, 0, h, h, 0], "--", color="#2a7", lw=0.7)
    for c in m5s:
        ax.add_patch(plt.Circle(c, 2.55, fill=False, ec="#555", lw=0.8))
        ax.add_patch(plt.Circle(c, M5_TOOL_R, fill=False, ec="#999", lw=0.6, ls=":"))
    ax.text(w / 2, -16, f"Top cover {w:.2f} x {h:.2f}, deck {DECK_T} mm at {DECK_Z} mm above the board, "
            f"{WALL_T} mm skirt, rounded rectangle (R{COVER_CORNER_R:.0f}) matching the plate's straight sides,\n"
            f"{RIB_W} x {RIB_H} mm ribs on top (darker), {DRAFT:.0f} deg draft on all walls. Shaded = plastic, white = open, grey = plate M5 holes and clearance.", ha="center", fontsize=7)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(os.path.join(DOCS, "top_cover.png"), bbox_inches="tight")
    print(f"cover deck {deck.area:.0f} mm2 of {w * h:.0f} ({100 * deck.area / (w * h):.0f}% covered), "
          f"{len(polys(holes))} openings, bosses {[(r, round(x, 2), round(y, 2)) for r, x, y in bosses]}")


if __name__ == "__main__":
    main()
