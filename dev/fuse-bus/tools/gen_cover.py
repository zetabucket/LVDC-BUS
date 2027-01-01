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
import math
import os

import pcbnew
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

import arcfit  # true lines and arcs for the STEP (same folder)

SILK_WIN = None
INPUT_WINS = []        # openings with a curtain wall: J1's (with the silkscreen) and the MIDI fuse's
FOOTPRINTS = []
FALLBACKS = []
RUN_BORE = []
J1_XY = None
MIDI_XY = None
HC_FUSES = []
HC_M8S = []
HC_LEDS = []
DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB = os.path.join(DEV, "kicad", "fuse_bus.kicad_pcb")
OUT = os.path.join(DEV, "fab_mech", "top_cover")
DOCS = os.path.join(DEV, "docs")

# H5-H7: the cover clamps the board straight to the plate. Each boss comes down to the board top
# and carries a SPIROL CL6000 aluminium compression limiter standing on the board's bare FR4 (the
# 12 mm copper-free ring round each hole): one M3 socket-head screw goes washer / limiter / board
# / nylon shim into the tapped plate. The clamp load runs through metal and FR4 only, never through
# the plastic, so the PETG/PC can't creep and let the TIM clamp relax.
WASHER_T = 0.5         # DIN 433 / DIN 125 M3 washer thickness
HEAD_H = 3.0           # ISO 4762 M3 socket head: 5.5 dia x 3.0
LIMITER_L = 8.0        # SPIROL CMPL 3 x 8 AK CL6000 (M3, knurled, plain aluminium)
LIMITER_ID = 4.1       # its bore (4.05-4.15)
LIMITER_OD = 5.5       # its body (5.42-5.58); knurl 5.83 bites into the host hole
LIMITER_HOLE = 5.65    # host hole, SPIROL's 5.61-5.69: straight (no draft) so the knurl holds
BOSS_GAP = 0.15        # plastic boss stands this far off the board, so only the limiter bears on it
SCREW_L = 16.0         # ISO 4762 M3 x 16: washer 0.5 + limiter 8 + board 1.6 + shim 0.5, then 5.4 mm in the 6.35 mm plate
BOSS_FLOOR_T = 0.0     # (no floor: the limiter is the floor)
BOSS_FLOOR_Z = LIMITER_L               # counterbore floor = limiter top
CB_D = 6.4             # counterbore above the limiter: DIN 433 washer (6.0) and the 5.5 mm screw head
CB_WASHER_OD = 6.0     # DIN 433 M3: 3.2 x 6.0 x 0.5 (small series, so the bore keeps 1 mm of wall beside the MAXI openings)
CJ_CB_D = 6.4          # corner joint counterbore: DIN 433 washer (6.0) and the 5.5 mm screw head
BOSS_R = 4.8           # boss radius where it meets the deck: 1.4 mm wall round the counterbore at the floor
BOSS_DRAFT = 3.0       # boss outside narrows going down (pull +Z)
BORE_DRAFT = 3.0       # counterbore and screw hole open going up (3 deg minimum on plastic)
SCREW_LAND_R = CJ_CB_D / 2 + 0.6       # ribs stay off the counterbores
DECK_Z = 8.5           # deck underside above the board top: 1.1 mm
                      # over the ATM holder tops (7.4), so the deck laps over the holders
DECK_T = 1.2          # deck thickness under the rib pockets (stiffened by the ribs on top)
WALL_T = 1.2          # perimeter skirt, standing on the plate outside the PCB
SKIRT_GAP = 0.5       # skirt inner face to the PCB edge, at the plate (0.4 at the board top after draft)
LOBE_WALL = 1.0       # plastic round each screw boss where it bulges out of the skirt
COVER_CORNER_R = 2.0  # rounded rectangle round the PCB: its R0.8 cavity corner clears the PCB corner by 0.27 mm at the board top
                      # (the slotted one included) without notching them
CORNER_JOINTS = True  # cover held at its four corners by M3 screws straight into the tapped heatsink,
                      # outside the PCB; H1-H4 carry no cover load (H5-H7 still screw into their standoffs)
CJ_X = 6.0            # joint screw centre outboard of the PCB's left / right edge
CJ_Y = 20.0           # and this far in from the PCB's top / bottom edge, toward the midline
CJ_R = 5.8            # lobe tip radius at the plate, concentric about each joint screw (1.3 mm wall round the counterbore at the top)
CJ_LOBE_ROOT = 3.0    # lobe flanks run back to the skirt this far either side of the tip circle
CJ_BLEND = 3.0        # radius where a lobe flank meets the skirt (on the corner side)
CJ_MID_R = 11.0       # ... and on the midline side: concentric with the plate's R10 there (1 mm lip)
CJ_FLOOR_T = 3.0      # boss floor standing on the plate, under the screw head
CJ_SCREW_L = 8.0      # ISO 4762 M3 x 8 + DIN 125 washer: 4.5 mm into the 6.35 mm plate
CJ_HOLE_NOM = 3.0     # corner hole rule: locator / slot nominal + 0.2, the free pair nominal + 15 %
CJ_SLOT_CC = 2.0
M5_TOOL_R = 6.0       # from any M5 hole centre: SHCS head 8.5 (or a 10 mm washer) + clearance, hex key from above
RIB_W = 1.4           # rib width at its root: 1.19 at the top after 3 deg draft each side
RIB_H = 2.0           # rib height above the deck top
RIB_PITCH = 16.0      # grid of ribs both ways across the deck
RIB_RIM = 0.0         # rim ribs start right at each opening's edge, so the opening wall runs straight on up the rib
SILK_REACH = 30.0     # silkscreen within this of J1, on its left, gets a viewing window
NUT_FLANGE = 7.0      # M3 DIN 125 washer (7.0 OD) under an M3 hex nut (6.4 across corners)
NUT_GUARD = 2.5       # windows stay this far from any nut flange
SILK_CLR = 1.0        # window margin round that silkscreen
CURTAIN_T = 1.2       # wall hung from the deck round the input (J1) window, down to the board
CURTAIN_GAP = 0.3     # its bottom edge stands this far off the board top: less than any loose
                      # washer or nut is thick, so nothing dropped into the window can slide under
PART_CLR = 0.3        # that wall stays at least this far from every part body, at any height
DRAFT = 3.0           # degrees, on every wall the mould pulls past (pull direction +Z): the 3 deg minimum keeps walls thick
MIN_WALL = 1.0        # no wall anywhere thinner than this
CUT_CLR = 1.0         # opening clearance round each body that reaches the deck (fuse puller jaws)
EDGE_RUN = 12.0       # openings this close to the top/bottom edge are terminals: run them out
import layout as _L
# terminal wire-entry spans (x, cover frame = layout x + MARGIN - LEFT_X): MAXI J2 / J3, ATM J4 / J5
_MP = (_L.MAXI_POLE_X[1] - _L.MAXI_POLE_X[0]) / 2
WIRE_SPANS = [(x + _L.MARGIN - _L.LEFT_X, y + _L.MARGIN - _L.LEFT_X) for x, y in
              ((_L.MAXI_POLE_X[0] - _MP, _L.MAXI_POLE_X[-1] + _MP),
               (_L.ATM_COL_X[0] - _L.DB_PITCH / 2, _L.ATM_COL_X[-1] + _L.DB_PITCH / 2))]
HC_SILL_Z = _L.M5_H - 0.5   # the output run-outs leave the skirt standing up to here (board top = 0)
HC_PLUG_CLR = 0.5     # run-out plug stands this far off the output stud's body
HC_LUG_SIDE = 1.0     # extra room each side of an M5 output stud's run-out, for a lug swung a little off-axis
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
    # high-current outputs: the MIDI fuses on their M5 studs and the M5 cable output terminals beside them
    global HC_FUSES, HC_M8S, HC_LEDS, MIDI_XY
    HC_FUSES = [xy(f.GetPosition()) for f in b.GetFootprints()
                if "Littelfuse_MIDI" in str(f.GetFPID().GetLibItemName())]
    HC_M8S = [xy(f.GetPosition()) for f in b.GetFootprints() if f.GetReference() in ("J8", "J11")]
    HC_LEDS = [xy(f.GetPosition()) for f in b.GetFootprints() if f.GetReference() in ("D29", "D30")]
    MIDI_XY = HC_FUSES[0] if HC_FUSES else None
    items = list(b.GetDrawings())
    board_items = list(items)
    hx0 = xy(b.FindFootprintByReference("H5").GetPosition())[0]
    hx1 = xy(b.FindFootprintByReference("H7").GetPosition())[0]
    for fp in b.GetFootprints():
        items += list(fp.GraphicalItems())
    boxes = []
    for d in items:
        if d.GetLayerName() != "F.Silkscreen" or d.GetClass() not in ("PCB_TEXT", "PCB_SHAPE"):
            continue
        bx = d.GetBoundingBox()
        (x0, y1), (x1, y0) = xy(bx.GetOrigin()), xy(bx.GetEnd())
        if MIDI_XY is None:
            if j1x - SILK_REACH < x0 and x1 < j1x - 11 and abs((y0 + y1) / 2 - j1y) < SILK_REACH:
                boxes.append(box(x0, y0, x1, y1))
        elif d in board_items and hx0 < x0 and x1 < hx1 and abs((y0 + y1) / 2 - j1y) < SILK_REACH:
            # with the HC column the info block sits between H5 and H7 (board drawings only)
            boxes.append(box(x0, y0, x1, y1))
    SILK_WIN = unary_union(boxes).envelope.buffer(SILK_CLR, join_style=2) if boxes else None
    import gen_plate
    return w, h, ([] if CORNER_JOINTS else gen_plate.cover_screws(w, h))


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


def corner_joints(w, h):
    """The four cover screws, outboard of the PCB's left and right edges and placed so each cover
    corner is an arc of CJ_R about its screw. C1 bottom-left is the 4-way locator, C4 top-right the
    2-way slot aimed at it, C2 / C3 free."""
    if not CORNER_JOINTS:
        return []
    return [("C1", -CJ_X, CJ_Y), ("C2", w + CJ_X, CJ_Y), ("C3", -CJ_X, h - CJ_Y), ("C4", w + CJ_X, h - CJ_Y)]


def cj_lobes(w, h):
    """Each joint's lobe in plan: its tip circle hulled back onto the skirt."""
    m = SKIRT_GAP + WALL_T
    out = []
    for _, x, y in corner_joints(w, h):
        ex = -m if x < 0 else w + m
        root = box(min(ex, ex - 1 if x < 0 else ex + 1), y - CJ_R - CJ_LOBE_ROOT, max(ex, ex - 1 if x < 0 else ex + 1),
                   y + CJ_R + CJ_LOBE_ROOT)
        # the flank runs back to the skirt on the corner side only: on the midline side the tip
        # circle meets the skirt through the CJ_MID_R blend (cj_mid_blends)
        c = -1 if y < h / 2 else 1               # toward the nearer top / bottom edge
        root = box(ex - 0.5, min(y, y + c * (CJ_R + CJ_LOBE_ROOT)), ex + 0.5, max(y, y + c * (CJ_R + CJ_LOBE_ROOT)))
        out.append(unary_union([Point(x, y).buffer(CJ_R, 128), root]).convex_hull)
    return out


def cj_hole(ref, x, y, w, h):
    """The corner screw's hole through the boss floor (at its narrow, plate end)."""
    if ref == "C1":
        return Point(x, y).buffer((CJ_HOLE_NOM + 0.2) / 2, 64)
    if ref == "C4":
        (ax, ay) = corner_joints(w, h)[0][1:]
        a = math.atan2(y - ay, x - ax)
        d = CJ_SLOT_CC / 2
        from shapely.geometry import LineString
        return LineString([(x - d * math.cos(a), y - d * math.sin(a)),
                           (x + d * math.cos(a), y + d * math.sin(a))]).buffer((CJ_HOLE_NOM + 0.2) / 2, 64)
    return Point(x, y).buffer(CJ_HOLE_NOM * 1.15 / 2, 64)


def cover_outline(w, h, bosses):
    if CORNER_JOINTS:
        m = SKIRT_GAP + WALL_T
        r = COVER_CORNER_R
        base = box(-m, -m, w + m, h + m).buffer(-r, join_style=2).buffer(r, 32)
        g = unary_union([base] + cj_lobes(w, h))
        g = g.buffer(CJ_BLEND, 64).buffer(-CJ_BLEND, 64)     # blend the lobe flanks into the skirt
        return unary_union([g] + cj_mid_blends(w, h))


def cj_mid_blends(w, h):
    """Each lobe's flank on the midline side runs into the skirt on a CJ_MID_R arc, concentric with
    the heatsink plate's R(CJ_MID_R - PLATE_LIP) blend there (the plate edge stands PLATE_LIP outside
    the cover), so the cover and plate edges stay parallel round the curve. Returns the fill pieces."""
    m = SKIRT_GAP + WALL_T
    out = []
    for _, jx, jy in corner_joints(w, h):
        sx = 1 if jx > w / 2 else -1            # outward
        sy = 1 if jy < h / 2 else -1            # toward the midline
        side = w + m if sx > 0 else -m          # skirt's outer face
        cx = side + sx * CJ_MID_R               # blend centre: CJ_MID_R off the skirt face...
        dx = abs(cx - jx)
        dy = math.sqrt((CJ_R + CJ_MID_R) ** 2 - dx ** 2)   # ...and tangent to the lobe's tip circle
        cy = jy + sy * dy
        t_lobe = (jx + (cx - jx) * CJ_R / (CJ_R + CJ_MID_R), jy + (cy - jy) * CJ_R / (CJ_R + CJ_MID_R))
        P = Polygon([(cx, cy), (side, cy), (side, jy), (jx, jy), t_lobe]).buffer(0)
        out.append(P.difference(Point(cx, cy).buffer(CJ_MID_R, 256)))
    return out
    m = SKIRT_GAP + WALL_T
    xs = [x for _, x, _ in bosses]
    x0 = min([-m] + [x - BOSS_OD / 2 - LOBE_WALL for x in xs])
    x1 = max([w + m] + [x + BOSS_OD / 2 + LOBE_WALL for x in xs])
    r = COVER_CORNER_R
    return box(x0, -m, x1, h + m).buffer(-r, join_style=2).buffer(r, 32)


R_IN = 1.0     # plastic rule: vertical inside corners (80-100 deg to the parting line) R1
R_OUT = 2.0    # ... and outside corners R2 (held to what a thin wall or rib can take)
RIB_WEBS = False
RIB_POCKETS = True
POCKET_EXTRA = 0.6     # pockets keep this much more off a filleted opening (its R2 reaches into the rim)
POCKET_MIN_W = 2.0     # narrowest pocket between ribs (die blade 2 mm, 2 mm tall)


def fillet(g, r_convex, r_concave, min_turn=12.0):
    """Round every corner of g that turns more than min_turn deg: r_convex where the boundary
    turns toward the inside (a corner of the region itself), r_concave where it turns away.
    The radius shrinks only where an edge is too short to take it. Shapely's own buffers would
    also eat thin walls and webs; this touches the corners alone."""
    from shapely.geometry.polygon import orient
    out = []
    for P in polys(g):
        if P.geom_type != "Polygon" or P.is_empty:
            continue
        P = orient(P, 1.0)
        rings = [_fillet_ring(list(P.exterior.coords)[:-1], r_convex, r_concave, min_turn)]
        rings += [_fillet_ring(list(i.coords)[:-1], r_convex, r_concave, min_turn) for i in P.interiors]
        q = Polygon(rings[0], rings[1:]).buffer(0)
        out.append(q)
    return unary_union(out) if out else Polygon()


def _fillet_ring(pts, rcv, rcc, min_turn):
    n = len(pts)
    if n < 3:
        return pts
    res = []
    for i in range(n):
        ax, ay = pts[i - 1]
        bx, by = pts[i]
        cx, cy = pts[(i + 1) % n]
        e1, e2 = (bx - ax, by - ay), (cx - bx, cy - by)
        l1, l2 = math.hypot(*e1), math.hypot(*e2)
        if l1 < 1e-9 or l2 < 1e-9:
            continue
        u1, u2 = (e1[0] / l1, e1[1] / l1), (e2[0] / l2, e2[1] / l2)
        turn = math.atan2(u1[0] * u2[1] - u1[1] * u2[0], u1[0] * u2[0] + u1[1] * u2[1])
        th = abs(turn)
        if math.degrees(th) < min_turn or math.degrees(th) > 179:
            res.append((bx, by))
            continue
        r = rcv if turn > 0 else rcc
        t = r * math.tan(th / 2)
        t = min(t, 0.5 * l1 - 1e-4, 0.5 * l2 - 1e-4)
        if t <= 1e-3:
            res.append((bx, by))
            continue
        r = t / math.tan(th / 2)
        p1 = (bx - u1[0] * t, by - u1[1] * t)
        s = 1 if turn > 0 else -1
        cx_, cy_ = p1[0] - s * u1[1] * r, p1[1] + s * u1[0] * r
        a0 = math.atan2(p1[1] - cy_, p1[0] - cx_)
        k = max(2, int(math.degrees(th) / 6) + 1)
        for j in range(k + 1):
            a = a0 + s * th * j / k
            res.append((cx_ + r * math.cos(a), cy_ + r * math.sin(a)))
    return res


def exact_wire(P, r_cvx, r_ccv, z, min_turn=12.0):
    """Wire of polygon P's exterior with every corner turning more than min_turn rounded by an
    exact tangent arc: r_cvx at convex corners, r_ccv at concave ones (shrunk only where an edge is
    too short). Lines and true circular arcs only."""
    import cadquery as cq
    from shapely.geometry.polygon import orient
    P = orient(P, 1.0)
    pts = list(P.exterior.coords)[:-1]
    n = len(pts)
    corners = []      # (t_in point, mid, t_out point) or plain vertex
    for i in range(n):
        ax, ay = pts[i - 1]; bx, by = pts[i]; cx, cy = pts[(i + 1) % n]
        e1, e2 = (bx - ax, by - ay), (cx - bx, cy - by)
        l1, l2 = math.hypot(*e1), math.hypot(*e2)
        u1, u2 = (e1[0] / l1, e1[1] / l1), (e2[0] / l2, e2[1] / l2)
        turn = math.atan2(u1[0] * u2[1] - u1[1] * u2[0], u1[0] * u2[0] + u1[1] * u2[1])
        th = abs(turn)
        if math.degrees(th) < min_turn:
            corners.append(((bx, by),)); continue
        r = r_cvx if turn > 0 else r_ccv
        t = min(r * math.tan(th / 2), 0.5 * l1, 0.5 * l2)      # two arcs sharing an edge meet at its middle
        if t < 0.02:
            corners.append(((bx, by),)); continue
        r = t / math.tan(th / 2)
        p1 = (bx - u1[0] * t, by - u1[1] * t); p2 = (bx + u2[0] * t, by + u2[1] * t)
        s = 1 if turn > 0 else -1
        c = (p1[0] - s * u1[1] * r, p1[1] + s * u1[0] * r)
        a0 = math.atan2(p1[1] - c[1], p1[0] - c[0])
        am = a0 + s * th / 2
        corners.append((p1, (c[0] + r * math.cos(am), c[1] + r * math.sin(am)), p2))
    V = lambda p: cq.Vector(p[0], p[1], z)
    edges = []
    for i in range(n):
        cur, nxt = corners[i], corners[(i + 1) % n]
        if len(cur) == 3:
            edges.append(cq.Edge.makeThreePointArc(V(cur[0]), V(cur[1]), V(cur[2])))
        a = cur[-1]; b = nxt[0]
        if math.hypot(a[0] - b[0], a[1] - b[1]) > 1e-6:
            edges.append(cq.Edge.makeLine(V(a), V(b)))
    return cq.Wire.assembleEdges(edges)


def sclean(sh):
    """clean() only when the result stays a valid solid (it can merge faces wrongly)."""
    try:
        c = sh.clean()
        return c if c.isValid() else sh
    except Exception:
        return sh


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
    cjs = corner_joints(w, h)
    if cjs:      # corner bosses: solid from the screw out to the skirt, kept off the PCB edge
        pcb_zone = box(-SKIRT_GAP, -SKIRT_GAP, w + SKIRT_GAP, h + SKIRT_GAP)
        cavity = cavity.difference(unary_union(cj_lobes(w, h)).buffer(CJ_BLEND, 64).difference(pcb_zone))
        cavity = cavity.intersection(pcb_zone)          # never hollow the lobes or their blends
    # the terminal blocks along the top and bottom edges take their wires from the edge side, so
    # each one's opening runs out through the cover edge: no deck or skirt in the wire entry
    ext = []
    big = SKIRT_GAP + WALL_T + 5
    for c in cuts:
        x0, y0, x1, y1 = c.buffer(CUT_CLR, join_style=2).bounds
        if y1 > h - EDGE_RUN or y0 < EDGE_RUN:
            # run out only over the wire entries (half a pitch past the outer poles, which also
            # takes in the status LEDs left of each pole), not a terminal's blank end
            for a, b in WIRE_SPANS:
                if a < (x0 + x1) / 2 < b:
                    x0, x1 = max(x0, a - CUT_CLR), min(x1, b + CUT_CLR)
        if y1 > h - EDGE_RUN:
            ext.append(box(x0, y0, x1, h + big))
        if y0 < EDGE_RUN:
            ext.append(box(x0, -big, x1, y1))
    # high-current output studs (J8 top, J11 bottom): only 8 mm tall, so a ring lug on one sits
    # below the deck. Each gets a straight run-out to its end of the cover: deck, curtain and
    # skirt are cut away down to a sill just under the stud top, so the lug and cable leave along
    # the column without touching the cover, while the skirt below the sill keeps the strip right
    # of the column tied to the rest of the cover.
    hc_runs = []
    if HC_M8S:
        import layout as L
        for jx, jy in HC_M8S:
            half = L.M5_BODY[0] / 2 + CUT_CLR + HC_LUG_SIDE
            r = box(jx - half, jy, jx + half, h + big) if jy > h / 2 else box(jx - half, -big, jx + half, jy)
            hc_runs.append(r)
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
        boxes += [box(jx - L.M5_HALF_X0 + 0.5, jy - L.M5_HALF_Y0 + 0.5,
                      jx + L.M5_HALF_X0 - 0.5, jy + L.M5_HALF_Y0 - 0.5) for jx, jy in HC_M8S]
        # (the HC fuse-OK LEDs sit in the edge strip left of the column and show through the
        # clear deck, like the 28 channel LEDs)
        # fuses, screws, washers, M5 studs, output studs and LEDs
        mparts = [f for f in FOOTPRINTS if any(f.intersects(g) for g in boxes)]
        mcut = unary_union([f.buffer(CUT_CLR + run_in, join_style=2) for f in mparts]).envelope
        # J1 sits off the column centre line (its right edge matches the studs'), so its own
        # rectangle joins the column's: one stepped opening, curtained all round
        jx, jy = J1_XY
        j1box = box(jx - L.TM_D / 2 + 0.5, jy - L.TM_W / 2 + 0.5, jx + L.TM_D / 2 - 0.5, jy + L.TM_W / 2 - 0.5)
        jparts = [f for f in FOOTPRINTS if f.intersects(j1box)]
        jcut = unary_union([f.buffer(CUT_CLR + run_in, join_style=2) for f in jparts]).envelope
        mcut = unary_union([mcut, jcut]).buffer(0.01, join_style=2)
        print(f"high-current output window {mcut.bounds[2] - mcut.bounds[0]:.1f} x {mcut.bounds[3] - mcut.bounds[1]:.1f} mm")
    others = unary_union([c for c in cuts if not is_input(c) and not (mcut and c.within(mcut))])
    import gen_plate
    nuts = unary_union([Point(x, y).buffer(NUT_FLANGE / 2 + NUT_GUARD, 32) for _, x, y in
                        gen_plate.board_data()[2]])
    global INPUT_WINS
    RUN_BORE.clear()
    INPUT_WINS = []
    if SILK_WIN is not None:
        # info-silk viewing window, curtained down to the board like the input openings so
        # debris can't get under the deck through it. It may join J1's opening (the silk runs up
        # to it) but keeps a ribbed web to every other opening (the ATM rows above and below)
        if MIDI_XY is None:
            j1cut = unary_union([c.buffer(CUT_CLR + run_in, join_style=2) for c in cuts
                                 if is_input(c, J1_XY)])
            # one clean rectangle over J1 and its silkscreen, both centred on J1's centre line
            win = unary_union([SILK_WIN, j1cut]).envelope
        else:
            # J1 sits in the high-current column's opening: the silk gets a window of its own
            print("silk block", [round(v, 1) for v in SILK_WIN.bounds], "column cut", [round(v, 1) for v in mcut.bounds])
            win = SILK_WIN
        win = win.difference(others.buffer(CUT_CLR + MIN_WEB + RIB_W, join_style=2))
        # and stays clear of the clamp nuts (H5 sits just left of it): the cover is there to guard them
        win = win.difference(nuts)
        win = max(polys(win), key=lambda g: g.area)
        INPUT_WINS.append(win)
        print(f"silkscreen window {win.bounds[2] - win.bounds[0]:.1f} x {win.bounds[3] - win.bounds[1]:.1f} mm")
    if mcut is not None:
        assert not mcut.intersects(nuts), "MIDI opening uncovers a clamp nut"
        INPUT_WINS.append(mcut)
        if hc_runs:
            # each output run-out's sides line up with the tangent points of the window bore's R1
            # corners at the sill: the run-out then cuts the curtain's end wall square, where its
            # inner and outer corner arcs run flat, so no knife-edge wedge is left at the corners.
            # Along the window's sides the run-out lies inside the bore and leaves the curtain whole.
            sh = (DECK_Z - HC_SILL_Z) * math.tan(math.radians(DRAFT))
            for k, (jx, jy) in enumerate(HC_M8S):
                bx0, _, bx1, _ = mcut.intersection(box(jx - 40, jy - 0.5, jx + 40, jy + 0.5)).bounds
                RUN_BORE.append((bx0 + sh, bx1 - sh))              # the bore's sides at the sill
                xa, xb = bx0 + sh + R_IN, bx1 - sh - R_IN
                print(f"run-out sides {xa:.2f} / {xb:.2f}, stud body {jx - L.M5_BODY[0] / 2:.2f} / {jx + L.M5_BODY[0] / 2:.2f}")
                assert xa < jx - L.M5_BODY[0] / 2 - 0.3 and xb > jx + L.M5_BODY[0] / 2 + 0.3, "run-out too narrow for the stud"
                hc_runs[k] = box(xa, jy, xb, h + big) if jy > h / 2 else box(xa, -big, xb, jy)
                print(f"run-out at {jx:.1f}, {jy:.1f}: {xb - xa:.2f} mm wide at the sill (the window's curtain bore)")
    holes = unary_union([holes] + INPUT_WINS)
    holes = holes.buffer(0.6, join_style=2).buffer(-0.6, join_style=2)   # merge near-touching openings
    holes_square = holes          # the openings before any arc cut-back: the rib pockets are laid out on these
    # MIN_WALL of plastic between each standoff counterbore and any opening, at the rib tops where
    # both have opened up most by their draft: an opening that comes closer is cut back on an arc
    # (H6 sits between two MAXI holders' openings)
    tb_ = math.tan(math.radians(BORE_DRAFT))
    cb_top_r = CB_D / 2 + (DECK_Z + DECK_T + RIB_H - LIMITER_L) * tb_
    clip_r = cb_top_r + MIN_WALL + (DECK_T + RIB_H) * math.tan(math.radians(DRAFT)) + 0.05
    import gen_plate as _gp0
    for r_, x, y in _gp0.board_data()[2]:
        if CORNER_JOINTS and r_ in ("H1", "H2", "H3", "H4"):
            continue
        disk = Point(x, y).buffer(clip_r, 128)
        if holes.intersects(disk):
            holes = holes.difference(disk)
            gap = min(c.distance(Point(x, y)) for c in cuts) - clip_r
            assert gap >= 0.4, f"{r_}: opening cut back to {gap:.2f} mm off a part body"
            print(f"{r_}: openings cut back on R{clip_r:.2f} round the counterbore ({MIN_WALL} mm wall), {gap:.2f} mm off the nearest part body")
    ext = unary_union(ext).buffer(MIN_WEB, join_style=2).buffer(-MIN_WEB, join_style=2)  # no thin posts between run-outs
    hc_run = unary_union(hc_runs) if hc_runs else Polygon()
    # the output run-outs cut the thin skirt and deck strip right of the column loose from the cover:
    # drop any piece that no longer joins the main body
    # material in plan: the skirt ring plus the deck (an opening only goes through where the
    # deck is open over the cavity)
    pieces = sorted(polys(outline.difference(cavity.intersection(holes)).difference(ext)), key=lambda g: g.area)
    if len(pieces) > 1:
        print(f"dropped {len(pieces) - 1} loose cover piece(s): {[round(g.area) for g in pieces[:-1]]} mm2")
        ext = unary_union([ext] + [g.buffer(0.05, join_style=2) for g in pieces[:-1]])
    deck = outline.difference(holes).difference(ext).difference(hc_run)
    slivers = deck.difference(deck.buffer(-MIN_WEB / 2, join_style=2).buffer(MIN_WEB / 2, join_style=2))
    slivers = slivers.difference(unary_union(lobes))
    holes = unary_union([holes, slivers.intersection(cavity)])      # thin deck webs become openings
    deck = outline.difference(holes).difference(ext).difference(hc_run)

    # keep clear of the plate's M5 mounting screws: head plus a socket or hex-key all round
    import gen_plate
    _, _, loc, _, (sp, sq), clr = gen_plate.plate_geometry(w, h)
    m5s = [loc, sp, sq, *clr]
    keep_out = unary_union([Point(c).buffer(M5_TOOL_R, 32) for c in m5s])
    raw_gap = min(outline.distance(Point(c)) for c in m5s)
    assert raw_gap >= M5_TOOL_R - 0.01, f"M5 tool keep-out would notch the skirt ({raw_gap:.2f} mm)"
    outline = outline.difference(keep_out)
    deck = deck.difference(keep_out)
    m5_gap = min(outline.distance(Point(c)) for c in m5s)
    assert m5_gap >= M5_TOOL_R - 0.01, f"cover is {m5_gap:.1f} mm from an M5 hole centre (needs {M5_TOOL_R})"
    print(f"cover to M5 hole centres: {m5_gap:.1f} mm (needs {M5_TOOL_R})")
    # plastic corner rule: R2 on every outside and R1 on every inside vertical edge. Voids (cavity,
    # openings, run-outs) have the sense reversed: their convex corners are the part's inside ones
    sharp = dict(outline=outline, holes=holes, ext=ext, hc_run=hc_run)
    outline = fillet(outline, R_OUT, R_IN)
    cavity = fillet(cavity, R_IN, R_OUT)
    holes = fillet(holes, R_IN, R_OUT)
    ext = fillet(ext, R_IN, R_OUT)
    hc_run = fillet(hc_run, R_IN, R_OUT) if not hc_run.is_empty else hc_run
    INPUT_WINS[:] = [fillet(wn, R_IN, R_OUT) for wn in INPUT_WINS]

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
    body = fuse_all(tapered(outline, PLATE_TOP, H + RIB_H, DRAFT))   # deck solid up to the rib tops; pockets cut later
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
        bore = fuse_all(tapered(inner, CURTAIN_GAP - 0.01, ch + DECK_T + RIB_H + 0.1, -DRAFT))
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
    body = body.cut(fuse_all(tapered(deck_holes, DECK_Z - 0.01, DECK_T + RIB_H + 0.02, -DRAFT)))
    body = body.cut(fuse_all(tapered(ext, PLATE_TOP - 0.01, H + RIB_H + 0.02, -DRAFT)))
    if not hc_run.is_empty:
        body = body.cut(fuse_all(tapered(hc_run, HC_SILL_Z, DECK_Z + DECK_T + RIB_H - HC_SILL_Z + 0.02, -DRAFT)))
        print(f"M5 output run-outs open above a {HC_SILL_Z:.1f} mm sill (stud top {_L.M5_H:.1f} mm)")
        # close the run-outs below the sill: a drafted block from CURTAIN_GAP off the board up to the
        # sill fills each run-out between the skirt and the stud, 0.5 mm round the stud body, so the
        # board beside J8 / J11 is covered and nothing dropped at the lug can get under the deck
        m_ = SKIRT_GAP + WALL_T - 0.5            # plug edge sits 0.5 into the skirt
        pl = []
        for (jx, jy), run in zip(HC_M8S, polys(hc_run) if len(polys(hc_run)) == len(HC_M8S) else hc_runs):
            stud = max([f for f in FOOTPRINTS if f.buffer(0.5).contains(Point(jx, jy))], key=lambda f: f.area)
            sx0, sy0, sx1, sy1 = stud.envelope.buffer(HC_PLUG_CLR, join_style=2).bounds
            rx0, _, rx1, _ = run.bounds
            top = jy > h / 2
            ye = h + m_ if top else -m_                  # the skirt end
            yn = sy1 if top else sy0                     # the stud's near edge
            yc = jy                                      # arms run to the stud's centre line
            # the plug's sides stand in the curtain walls either side: the plug narrows going up and
            # the curtain bore widens, and 0.6 mm outside the bore at the sill keeps each plug side
            # inside the 1.2 mm wall all the way from the foot to the sill (no groove, no fin)
            bs0, bs1 = RUN_BORE[HC_M8S.index((jx, jy))]
            rx0, rx1 = bs0 - 0.6, bs1 + 0.6
            strip = box(rx0, min(ye, yn), rx1, max(ye, yn))
            arms = [box(rx0, min(yn, yc), sx0, max(yn, yc)), box(sx1, min(yn, yc), rx1, max(yn, yc))]
            g = fillet(unary_union([strip] + arms), 0.74, R_IN)  # 1.5 mm arms end in a full round
            others = [f for f in FOOTPRINTS if f is not stud and f.distance(g) < PART_CLR]
            assert not others, f"run-out plug at {jx:.1f}, {jy:.1f} within {PART_CLR} mm of {len(others)} part bodies"
            pl.append(g)
        if pl:
            for g in pl:
                pg = tapered(g, CURTAIN_GAP, HC_SILL_Z - CURTAIN_GAP, BOSS_DRAFT)[0]
                nb = body.fuse(pg)
                assert pg.isValid() and nb.isValid() and len(nb.Solids()) == 1, "run-out plug won't join the cover"
                body = nb
            print(f"run-out plugs: {len(pl)} blocks, {sum(g.area for g in pl):.0f} mm2, {CURTAIN_GAP} mm off the board up to the sill, {HC_PLUG_CLR} mm round each stud")
    # ribs on the deck top: a grid both ways, a rim round every opening and one round the deck
    # edge, all drafted 5 deg. They go on top because the underside sits 0.4 mm over the ATM
    # holders, with no room for ribs.
    from shapely.geometry import LineString
    inset = H * tan          # the outer skin's draft run-in: the deck-edge rim carries the skirt's face on up
    # every opening as it is at the deck top: deck holes have grown by the deck's own draft run,
    # run-outs by their full height from the plate (or from the sill), so the rims start exactly
    # on each opening's wall and carry it on up
    room = outline.buffer(-inset, join_style=2).difference(unary_union([
        holes.buffer(DECK_T * tan + RIB_RIM, join_style=2),
        ext.buffer(H * tan + RIB_RIM, join_style=2),
        hc_run.buffer((DECK_Z + DECK_T - HC_SILL_Z) * tan + RIB_RIM, join_style=2)]))
    room = room.difference(keep_out)
    import gen_plate as _gp
    stand = [(x, y) for r, x, y in _gp.board_data()[2] if not (CORNER_JOINTS and r in ("H1", "H2", "H3", "H4"))]
    room = room.difference(unary_union([Point(x, y).buffer(SCREW_LAND_R, 32) for _, x, y in cjs]))
    room = room.difference(unary_union([Point(c).buffer(SCREW_LAND_R, 32) for c in stand]))
    x0, y0, x1, y1 = outline.bounds
    lines = [LineString([(x, y0), (x, y1)]) for x in
             [w / 2 + k * RIB_PITCH for k in range(-int(w / RIB_PITCH) - 2, int(w / RIB_PITCH) + 3)]]
    lines += [LineString([(x0, y), (x1, y)]) for y in
              [h / 2 + k * RIB_PITCH for k in range(-int(h / RIB_PITCH) - 2, int(h / RIB_PITCH) + 3)]]
    grid = unary_union([ln.buffer(RIB_W / 2, cap_style=2, join_style=2) for ln in lines])
    rims = room.difference(room.buffer(-RIB_W, join_style=2))
    # each grid bar and each rim ring is drafted as its own simple piece (one outline, at most
    # the opening it rings), then all are fused: the whole network as one outline with dozens of
    # pockets is more than the arc fit and the draft can take
    zr = DECK_Z + DECK_T
    zt = zr
    sq = lambda cs, z: cq.Wire.makePolygon([cq.Vector(a, b, z) for a, b in list(cs)[:-1]], close=True)

    def drafted_piece(p):
        """p's outline drafted DRAFT going up, its holes opening up by DRAFT; true arcs if the
        fit takes, else straight segments (still drafted)."""
        try:
            r = arcfit.drafted(Polygon(p.exterior), zr, RIB_H, DRAFT)[0]
            for i in p.interiors:
                r = r.cut(arcfit.drafted(Polygon(i), zr - 0.01, RIB_H + 0.02, -DRAFT)[0])
            bb, ob = r.BoundingBox(), outline.bounds
            if r.isValid() and r.Volume() > 0 and ob[0] - 1 < bb.xmin and ob[1] - 1 < bb.ymin and bb.xmax < ob[2] + 1 and bb.ymax < ob[3] + 1:
                return r
        except Exception as e:
            FALLBACKS.append(("piece-exc", p, repr(e)))
        FALLBACKS.append(("piece", p, ""))
        q = p.simplify(0.01)
        r = arcfit.drafted_prism(sq(q.exterior.coords, zr), zr, RIB_H, DRAFT)
        for i in q.interiors:
            r = r.cut(arcfit.drafted_prism(sq(i.coords, zr - 0.01), zr - 0.01, RIB_H + 0.02, -DRAFT))
        if not (r.isValid() and r.Volume() > 0):
            raise RuntimeError("drafted rib piece is not a valid solid")
        return r

    def plain_piece(p):
        q = orient(p.simplify(0.01), 1.0)
        r = arcfit.drafted_prism(sq(q.exterior.coords, zr), zr, RIB_H, DRAFT)
        for i in q.interiors:
            r = r.cut(arcfit.drafted_prism(sq(i.coords, zr - 0.01), zr - 0.01, RIB_H + 0.02, -DRAFT))
        if not (r.isValid() and r.Volume() > 0):
            raise RuntimeError("bad piece")
        return r

    from shapely.geometry.polygon import orient
    pieces = [g for ln in lines for g in polys(ln.buffer(RIB_W / 2, cap_style=2, join_style=2).intersection(room))]
    for P in polys(room):
        if P.geom_type != "Polygon":
            continue
        E = Polygon(P.exterior)
        rings = [E.difference(E.buffer(-RIB_W, join_style=2))]
        rings += [Polygon(i).buffer(RIB_W, join_style=2).difference(Polygon(i)) for i in P.interiors]
        for rg in rings:
            for g in polys(rg.intersection(P)):
                if g.geom_type != "Polygon":
                    continue
                if len(g.interiors) <= 1:
                    pieces.append(g)
                    continue
                # a ring with several holes (the deck-edge rim): cut it into overlapping spans
                # across x, so each drafted span's sloped ends sit inside its neighbours
                gx0, gy0, gx1, gy1 = g.bounds
                xs = [gx0 + k * RIB_PITCH for k in range(int((gx1 - gx0) / RIB_PITCH) + 2)]
                ys = [gy0 + k * RIB_PITCH for k in range(int((gy1 - gy0) / RIB_PITCH) + 2)]
                for xa, xb in zip(xs[:-1], xs[1:]):
                    for ya, yb in zip(ys[:-1], ys[1:]):
                        span = g.intersection(box(xa - 0.4, ya - 0.4, xb + 0.4, yb + 0.4))
                        pieces += [q for q in polys(span) if q.geom_type == "Polygon"]
    from shapely.geometry.polygon import orient
    pieces = [orient(g, 1.0) for g in pieces if g.geom_type == "Polygon" and g.area > 0.5]
    ribs = unary_union(pieces)
    # R1 where ribs meet: the fillet webs go onto the grid bar (or piece) they touch first
    fill = fillet(ribs, 0.0, R_IN).difference(ribs)
    webs = [f for f in polys(fill) if f.geom_type == "Polygon" and f.area > 0.005] if RIB_WEBS else []
    for f in webs:              # each web its own small piece, lapping 0.5 mm into both ribs
        q = unary_union([f, f.buffer(0.5, join_style=2).intersection(ribs)])
        q = max(polys(q), key=lambda t: t.area)
        if q.geom_type == "Polygon":
            pieces.append(orient(Polygon(q.exterior), 1.0))
    print(f"ribs: {len(webs)} R{R_IN:g} junction fillets")
    ribs = unary_union(pieces)
    rib_solids = []
    if RIB_POCKETS:
        # ribs: the deck is solid up to the rib tops and the cells between ribs are cut down to the
        # deck top as pockets. Each pocket is laid out on the sharp-cornered geometry (openings,
        # outline, square lands round the screws), so its edges are straight; every corner is then
        # rounded by an exact tangent arc (R1 where ribs meet, R2 on the pocket's inside corners)
        # and the walls drafted open upward: planes and cones only, no faceted edges
        # (the outline as its plain rectangle: the corner-joint lobes and the corner radii lie in
        # the solid rim anyway, and straight edges keep every pocket a plain lines-and-arcs shape)
        m_ = SKIRT_GAP + WALL_T
        so = box(-m_, -m_, w + m_, h + m_).buffer(-inset, join_style=2)
        dt = DECK_T * tan
        room_s = so.difference(unary_union([
            unary_union([sharp["holes"], holes_square]).buffer(dt + RIB_RIM, join_style=2),
            sharp["ext"].buffer((H + RIB_H) * tan + RIB_RIM, join_style=2),
            sharp["hc_run"].buffer((DECK_Z + DECK_T - HC_SILL_Z) * tan + RIB_RIM, join_style=2)]))
        lands = [(x, y) for _, x, y in cjs] + list(stand)
        room_s = room_s.difference(unary_union([box(x - SCREW_LAND_R, y - SCREW_LAND_R, x + SCREW_LAND_R, y + SCREW_LAND_R)
                                                for x, y in lands]))
        # a filleted void corner reaches into the rim by up to its own radius: keep the pockets that much clear
        cells_s = room_s.buffer(-(RIB_W + POCKET_EXTRA), join_style=2).difference(grid)
        n_cut, n_skip = 0, 0
        for c in polys(cells_s):
            if c.geom_type != "Polygon" or c.area < 1.0 or c.buffer(-POCKET_MIN_W / 2).is_empty:
                continue      # a slit narrower than POCKET_MIN_W stays solid: no thin blade in the die
            q = max(polys(c.simplify(0.05).buffer(0)), key=lambda t: t.area)
            if q.interiors:
                q = Polygon(q.exterior)
            cut = None
            for mt in (2.0, 8.0, 20.0):
                try:
                    t = arcfit.drafted_prism(exact_wire(q, R_IN, R_OUT, zt, mt), zt, RIB_H + 0.05, -DRAFT)
                    if t.isValid() and t.Volume() > 0:
                        cut = t
                        break
                except Exception:
                    pass
            if cut is None:
                n_skip += 1
                print(f"rib pocket at {[round(v, 1) for v in c.bounds]} won't build from true arcs: left solid")
                continue
            nb = body.cut(cut)
            if not nb.isValid():
                n_skip += 1
                print(f"rib pocket at {[round(v, 1) for v in c.bounds]} spoils the cover: left solid")
                continue
            body = nb
            n_cut += 1
        body = sclean(body)
        pieces = []
        print(f"ribs: {RIB_W} mm at the root, {RIB_W - 2 * RIB_H * tan:.2f} at the top; {n_cut} pockets cut "
              f"{RIB_H} mm deep (R{R_IN:g} / R{R_OUT:g} true arcs), {n_skip} left solid")

    def add_piece(g, depth=0):
        """Draft g; if the draft won't take, halve it (overlapping 0.8 mm) and try again."""
        try:
            rib_solids.append((drafted_piece(g), g))
            return
        except Exception:
            if g.area < 2.0:          # a crumb where a rim meets a screw land: leave it out
                print(f"rib crumb at {[round(v, 1) for v in g.bounds]} ({g.area:.2f} mm2) left out")
                return
            if depth >= 6:
                print(f"rib scrap at {[round(v, 1) for v in g.bounds]} ({g.area:.2f} mm2) won't take a draft: left out")
                return
        gx0, gy0, gx1, gy1 = g.bounds
        if gx1 - gx0 > gy1 - gy0:
            xm = (gx0 + gx1) / 2
            halves = [box(gx0 - 1, gy0 - 1, xm + 0.4, gy1 + 1), box(xm - 0.4, gy0 - 1, gx1 + 1, gy1 + 1)]
        else:
            ym = (gy0 + gy1) / 2
            halves = [box(gx0 - 1, gy0 - 1, gx1 + 1, ym + 0.4), box(gx0 - 1, ym - 0.4, gx1 + 1, gy1 + 1)]
        for hb in halves:
            for q in polys(g.intersection(hb)):
                if q.geom_type == "Polygon" and q.area > 0.05:
                    add_piece(q, depth + 1)

    for g in pieces:
        add_piece(g)
    acc = body

    def fuse_in(r, g, depth=0):
        """Fuse one drafted rib piece in; if it spoils the fuse, retry it from straight segments,
        then in halves."""
        nonlocal acc
        for cand in ([r, None] if depth == 0 else [r]):
            try:
                if cand is None:
                    cand = plain_piece(g)
                t = acc.fuse(cand)
                if t.Volume() >= acc.Volume() - 0.01 and len(t.Solids()) == 1:
                    acc = t
                    return
            except Exception:
                pass
        if depth >= 4 or g.area < 2.0:
            print(f"rib piece at {[round(v, 1) for v in g.bounds]} ({g.area:.1f} mm2) won't fuse: left out")
            return
        gx0, gy0, gx1, gy1 = g.bounds
        if gx1 - gx0 > gy1 - gy0:
            xm = (gx0 + gx1) / 2
            halves = [box(gx0 - 1, gy0 - 1, xm + 0.4, gy1 + 1), box(xm - 0.4, gy0 - 1, gx1 + 1, gy1 + 1)]
        else:
            ym = (gy0 + gy1) / 2
            halves = [box(gx0 - 1, gy0 - 1, gx1 + 1, ym + 0.4), box(gx0 - 1, ym - 0.4, gx1 + 1, gy1 + 1)]
        for hb in halves:
            for q in polys(g.intersection(hb)):
                if q.geom_type == "Polygon" and q.area > 0.05:
                    try:
                        qp = drafted_piece(q)
                    except Exception:
                        try:
                            qp = plain_piece(q)
                        except Exception:
                            print(f"rib crumb at {[round(v, 1) for v in q.bounds]} ({q.area:.2f} mm2) can't be built: left out", q.wkt[:300])
                            continue
                    fuse_in(qp, q, depth + 1)

    for r, g in rib_solids:
        fuse_in(r, g)
    body = sclean(acc)
    sols = sorted(body.Solids(), key=lambda q: -q.Volume())
    for q in sols[1:]:
        bb = q.BoundingBox()
        print(f"loose rib bit {q.Volume():.2f} mm3 at {[round(v, 1) for v in (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax)]}")
    assert len(body.Solids()) == 1 and body.Volume() > 0, "ribs did not fuse into one solid"
    print(f"ribs: {len(rib_solids)} drafted pieces")
    cover = cq.Workplane().add(sclean(body))
    for _, x, y in bosses:      # thread-forming pilots stay straight (screw maker's spec)
        cover = cover.cut(cq.Workplane().workplane(offset=PLATE_TOP - 0.01).center(x, y)
                          .circle(PILOT_D / 2).extrude(PILOT_DEPTH))
    # clamp bosses at H5-H7: a drafted cone from the deck down to BOSS_GAP off the board, with the
    # compression limiter's straight host hole up its middle and the counterbore (washer and screw
    # head) from the limiter top up to the rib tops, drafted open upward
    zt = DECK_Z + DECK_T
    cb_floor = LIMITER_L
    head_top = cb_floor + WASHER_T + HEAD_H
    engage = SCREW_L - WASHER_T - LIMITER_L - BOARD_T - SHIM_T
    import gen_plate as _gp2
    assert head_top <= DECK_Z + DECK_T + RIB_H, f"screw head top {head_top:.2f} stands above the rib tops"
    assert 4.5 <= engage <= _gp2.PLATE_T - 0.5, f"screw takes {engage:.2f} mm of the {_gp2.PLATE_T} mm plate"
    skin = fuse_all(tapered(outline, PLATE_TOP, H + RIB_H, DRAFT))     # the skirt's outer face carried up
    for x, y in stand:
        bc = Point(x, y).buffer(BOSS_R, 64)
        assert outline.buffer(0.01).contains(bc), f"boss at {x:.1f}, {y:.1f} pokes out of the cover"
        gap = unary_union([holes, ext, hc_run]).distance(Point(x, y)) - BOSS_R
        pb = min(f.distance(Point(x, y)) for f in FOOTPRINTS) - BOSS_R
        bc_ = min(c.distance(Point(x, y)) for c in cuts) - BOSS_R
        print(f"  boss {x:.1f}, {y:.1f}: {gap:.2f} mm to the nearest opening, {pb:.2f} to a part body, {bc_:.2f} to a body through the deck")
        V = cq.Vector
        tb, tc = math.tan(math.radians(BOSS_DRAFT)), math.tan(math.radians(BORE_DRAFT))

        def cone(r0, r1, z0, z1):             # radius r0 at z0 to r1 at z1
            return cq.Solid.makeCone(r0, r1, z1 - z0, V(x, y, z0))
        # outside: widest where it meets the deck, narrowing down to just off the board
        zb = BOSS_GAP
        boss = cone(BOSS_R - (DECK_Z - zb) * tb, BOSS_R + 0.1 * tb, zb, DECK_Z + 0.1)
        assert BOSS_R - (DECK_Z - zb) * tb - LIMITER_HOLE / 2 >= MIN_WALL, "boss wall round the limiter under 1 mm"
        # collar on the deck top, up to the rib tops: the counterbore starts flush with the ribs
        td = math.tan(math.radians(DRAFT))
        collar = cone(BOSS_R, BOSS_R - RIB_H * td, zt - 0.05, zt + RIB_H).intersect(skin)   # never past the skirt face
        boss = boss.fuse(collar)
        cover = cq.Workplane().add(sclean(cover.val().fuse(boss, tol=1e-3)))
        # limiter host hole, straight from the boss foot to the limiter top; counterbore above it
        hole = cq.Solid.makeCylinder(LIMITER_HOLE / 2, cb_floor + 0.001 - (zb - 0.1), V(x, y, zb - 0.1))
        zc = zt + RIB_H + 0.01
        bore = cone(CB_D / 2, CB_D / 2 + (zc - cb_floor) * tc, cb_floor, zc)
        cover = cq.Workplane().add(sclean(cover.val().cut(hole.fuse(bore))))
    # corner joints: counterbore from the rib tops down to a CJ_FLOOR_T floor on the plate, then
    # the locator / slot / clearance hole through the floor, all opening up at BORE_DRAFT
    zf = PLATE_TOP + CJ_FLOOR_T
    tcj = math.tan(math.radians(BORE_DRAFT))
    td = math.tan(math.radians(DRAFT))
    for ref, x, y in cjs:
        V = cq.Vector
        collar = cq.Solid.makeCone(BOSS_R, BOSS_R - RIB_H * td, RIB_H + 0.05, V(x, y, zt - 0.05)).intersect(skin)
        if not collar.isNull() and collar.Volume() > 0.01:
            fz = cover.val().fuse(collar)
            if not fz.isNull() and fz.isValid():
                cover = cq.Workplane().add(sclean(fz))
        zc = zt + RIB_H + 0.01
        bore = cq.Solid.makeCone(CJ_CB_D / 2, CJ_CB_D / 2 + (zc - zf) * tcj, zc - zf, V(x, y, zf))
        hole = arcfit.drafted(cj_hole(ref, x, y, w, h), PLATE_TOP - 0.1, CJ_FLOOR_T + 0.2, -BORE_DRAFT)[0]
        cv = cover.val()
        for nm, tool in (("bore", bore), ("hole", hole)):
            t = cv.cut(tool)
            if t.isNull() or not t.isValid():
                raise RuntimeError(f"corner joint {ref}: {nm} cut failed (cover {cv.isValid()}, tool {tool.isValid()} {tool.Volume():.1f})")
            cv = sclean(t)
        cover = cq.Workplane().add(cv)
    if cjs:
        print(f"corner joints x{len(cjs)} at {[(r, round(x, 2), round(y, 2)) for r, x, y in cjs]}: R{CJ_R} corners "
              f"lobe tips about each, floor {CJ_FLOOR_T} on the plate, M3 x {CJ_SCREW_L:.0f} takes "
              f"{CJ_SCREW_L - CJ_FLOOR_T - WASHER_T:.1f} mm of the plate; holes C1 {CJ_HOLE_NOM + 0.2:.1f}, "
              f"C4 {CJ_HOLE_NOM + 0.2:.1f} x {CJ_HOLE_NOM + 0.2 + CJ_SLOT_CC:.1f} slot, C2 / C3 {CJ_HOLE_NOM * 1.15:.2f}")
    print(f"clamp bosses x{len(stand)}: OD {2 * BOSS_R:.1f} at the deck, foot {BOSS_GAP} mm off the board, "
          f"{LIMITER_HOLE} mm host hole for a {LIMITER_L:.0f} mm CL6000 limiter on the board, counterbore {CB_D} from "
          f"{cb_floor:.1f} mm; M3 x {SCREW_L:.0f} head top {head_top:.2f} (rib tops {zt + RIB_H:.1f}), {engage:.1f} mm into the plate")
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
    cx0, cy0, cx1, cy1 = outline.difference(ext).bounds
    ax.text(w / 2, -16, f"Top cover {cx1 - cx0:.1f} x {cy1 - cy0:.1f} (M5 output run-outs over a sill), deck {DECK_T} mm at {DECK_Z} mm above the board, "
            f"{WALL_T} mm skirt, rounded rectangle (R{COVER_CORNER_R:.0f}) matching the plate's straight sides,\n"
            f"{RIB_W} x {RIB_H} mm ribs on top (darker), {DRAFT:.0f} deg draft on all walls. Shaded = plastic, white = open, grey = plate M5 holes and clearance.", ha="center", fontsize=7)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(os.path.join(DOCS, "top_cover.png"), bbox_inches="tight")
    print(f"cover deck {deck.area:.0f} mm2 of {w * h:.0f} ({100 * deck.area / (w * h):.0f}% covered), "
          f"{len(polys(holes))} openings, bosses {[(r, round(x, 2), round(y, 2)) for r, x, y in bosses]}")


if __name__ == "__main__":
    main()

