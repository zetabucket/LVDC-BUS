"""Single source of truth for the Fuse-Bus floorplan.

All numbers are millimetres in board coordinates: origin at the top-left
board corner, +x right, +y down (KiCad convention). Both gen_footprints.py,
gen_pcb.py and gen_sch.py import this, so the schematic, PCB and docs never
drift apart.

Datasheet sources for every dimension are listed in dev/README.md.
"""

# ---------------------------------------------------------------- stack-up
CU_LAYERS = 4            # 4 layers, 2 oz (70 um) on every layer
EDGE_PAD = 3.0           # Dorabo front pin row to board edge (body 0.4 inside the edge)

# --------------------------------------------------------------- terminals
# Kefa KF207RA/RB-10.16 (LCSC C2975087 2P "RA", C2975094 4P "RB"): 10.16 mm
# pitch lever terminal, 16 mm2 / AWG 6, UL 58 A / IEC 67 A per pole. Two pins per
# pole (3.6 mm apart) in ONE of two rows 10.16 apart; poles alternate rows.
# RA: pole 1 in the back row; RB: pole 1 in the front row. Body 31.9 deep, 31.2 tall,
# P x 10.16 + 1.0 long. Datasheet: lcsc.com/datasheet/C2975087.pdf
KF_PITCH = 10.16
KF_PAIR = 3.6            # the two pins of one pole
KF_ROW = 10.16           # front row to back row
KF_ENTRY = 31.9 - 6.6 - 10.16   # front row to wire-entry face (15.14)
KF_BACK = 6.6            # back row to back face
KF_LEFT = 3.77           # body edge to pole 1's first pin
KF_RIGHT = 3.79          # last pole's second pin to body edge
KF_DRILL = 2.0
KF_PAD = 3.2
KF_H = 31.2
KF_MID = KF_PAIR / 2     # pole centre from its first pin
# Input: XFCN TM86260206-2000 (LCSC C45384762) M8 PCB solder terminal. U-shaped H62
# brass strap 3.0 thick, 26.0 across the legs x 20.6 deep x 20.0 tall, clinched M8 nut.
# Each leg ends in 3 tabs (4.75 wide x 4.0 long) at 7.63 mm pitch. Maker PCB layout:
# two rows of slots 23.0 apart, slot 5.25 x 3.5. 300 A rated, M8 torque 3.0 N*m.
TM_W = 26.0              # across the legs (x)
TM_D = 20.6              # along the legs (y)
TM_H = 20.0
TM_T = 3.0               # strap thickness
TM_ROW = 23.0            # slot row spacing
TM_PITCH = 7.63
# The maker shows square 3.5 x 5.25 holes, but a drilled/routed plated slot has round
# ends (radius = width/2). A 3.0 x 4.75 rectangular tab only clears a round-ended slot if
# the slot is long enough for its corners: 3.8 wide needs >= 6.6 long. 3.8 x 6.8 gives
# 0.4 mm side clearance and 0.16 mm at the corners, inside JLC's +/-0.15 slot tolerance.
TM_SLOT = (3.8, 6.8)     # finished plated slot, x by y
TM_PAD = (6.4, 8.4)      # pads of one leg merge (same net)
TM_TAB_W = 4.75
TM_TAB_L = 4.0

# High-current outputs: a Littelfuse MIDI (498) bolt-down fuse on two M5 PCB terminals, and a
# third M5 terminal of the same part as the cable output.
# SAMZO 14580400M5 (LCSC C32710809, drawing 145-P001 / model 14580400-M*): brass H65, tin
# plated, U-strap 14.5 x 14.5, 8.0 above the board, press-riveted M5 nut, 110 A. Six legs
# 1.5 x 2.0 in two columns 13.0 apart (x), three per column 6.25 apart (y). The maker's layout
# asks for dia 2.5 holes, which is exactly the legs' diagonal (2.5): the drill here is 2.7
# finished so the legs drop in with JLC's -0.08 plating tolerance. No torque on the drawing.
# MIDI: holes 30 mm apart, M5, 41 x 12 x 8.3.
M5_BODY = (14.5, 14.5)
M5_H = 8.0
M5_T = 1.5               # strap thickness
M5_LEG_DX = 13.0         # between the leg columns (x)
M5_LEG_PITCH = 6.25      # along a column (y), three legs
M5_LEG = (1.5, 2.0)      # leg section, x by y
M5_LEG_L = 4.0
M5_DRILL = 2.7
M5_PAD = (4.4, 4.4)
MIDI_PITCH = 30.0
MIDI_L, MIDI_W, MIDI_H = 41.0, 12.0, 8.3
MIDI_TAB_T = 0.6

# Dorabo DB252-5.0-10P (LCSC C5454557): 5 mm pitch, 45 deg entry, lever,
# 1.5 mm2 / AWG 16, UL 10 A / IEC 17.5 A. Two pins per pole, one in each row.
# Body 11.05 deep, 12.7 tall, N x 5 + 1.5 long. Datasheet: lcsc.com/datasheet/C5454557.pdf
DB_PITCH = 5.0
DB_ROW = 6.0
DB_ENTRY = 2.6           # front row to front (entry side) face
DB_BACK = 11.05 - 2.6 - 6.0
DB_LEFT = 2.5
DB_RIGHT = 4.0
DB_DRILL = 1.4
DB_PAD = 2.2
DB_H = 12.7

# ------------------------------------------------------------ fuse holders
# XFCN XF-507P-A (LCSC C5249802): through-hole MAXI blade fuse holder, 50 A @ 500 V AC
# (maker's rating), PBT UL94V-0, brass tin-over-nickel. Base 35.8 x 6.1, 11.4 tall above
# the board, pins 3.3 long. Four pins on one line, 7.3 / 13.7 / 7.3 apart (two per clip),
# PCB holes 4.2 mm. Datasheet: lcsc.com/datasheet/C5249802.pdf (drawing rev A1 2025-08-22).
XF507_L = 35.8           # base length (blade axis)
XF507_W = 6.1            # base width
XF507_H = 11.4
XF507_PIN_IN = 13.7 / 2  # inner pin of each clip from holder centre
XF507_PIN_OUT = XF507_PIN_IN + 7.3   # outer pin (14.15)
XF507_DRILL = 4.2
XF507_PAD = 6.0          # 0.9 mm annular ring
K3555_FUSE_W = 8.8       # MAXI fuse body thickness envelope (8.5 nom + margin)
# XFCN XF-508PVS-B-B-R (LCSC C42419935): SMT vertical-entry mini (ATM) blade fuse holder,
# 30 A @ 500 V AC (maker's rating), nylon 6T UL94V-0, tin-over-nickel brass clips. Body
# 16.00 x 6.73 x 7.37 mm. Mounting detail: per blade two 2.0 x 3.0 mm pads, blades 9.92
# apart, pads 8.00 overall across the blade axis. Datasheet: lcsc.com/datasheet/C42419935.pdf
# (drawing rev A1 2024-07-19). Constant names kept from the Keystone 3588 it replaced.
K3588_AX = 9.92          # blade-to-blade (pad column) spacing
K3588_PAD = (2.0, 3.0)   # along / across the blade axis
K3588_PAD_Y = 8.0 / 2 - 3.0 / 2   # pad centre off the blade axis (2.5)
K3588_BODY = (16.0, 6.73)
K3588_H = 7.37
# names kept from the through-hole layout (now XF-508PVS values)
K3568_AX = K3588_AX
K3568_PRE = (K3588_BODY[0] - K3588_AX) / 2           # body before first terminal
K3568_POST = K3568_PRE

# Kefa front pin row to board edge: the 15.14 mm entry overhang plus 0.4 mm, so the
# whole body sits on the board (no overhang).
KF_EDGE = KF_ENTRY + 0.4

# Corner holes
HOLE_D = 3.2
HOLE_INSET = 4.5         # hole centre from the OUTER board edge
# Outboard strip on every side (outside the terminal bodies): big output numbers next
# to the terminal faces and the GND ring tying the four corner holes together, so no
# GND track crosses the +12 V bus. Layout coordinates below are the inner frame; the
# board edge sits MARGIN outside it.
MARGIN = 4.5
NUM_OUT = -1.5           # number row centre, outside the inner frame edge
RING_OUT = -MARGIN + 1.0 # GND ring centre (1.0 mm track, 0.5 mm to the edge)
# fuse-OK indicators sit in the edge strip outboard of each terminal block (outside the inner
# frame, beyond the output number row): 0603 R then 0402 LED, both upright on the pole line
IND_R_Y = NUM_OUT - 2.7
IND_D_Y = IND_R_Y - 2.8
HOLE_C = HOLE_INSET - MARGIN   # hole centre in inner-frame coordinates
HOLE_KEEP_R = 4.0        # washer keep-out radius: M3 DIN 125 washer (7.0 OD) on a 7.0 GND pad + 0.5
H5_KEEP_R = 6.0          # centre hole (metal M3 allowed): 12 mm copper-free on F/B.Cu,
                         # 1.5 mm over a 9 mm DIN 125 washer / 8 mm standoff
H5_KEEP_IN = HOLE_D / 2 + 1.5  # inner layers: 1.5 mm from the hole wall

# ---------------------------------------------------------------- floorplan
GAP = 0.3                # body-to-body gap
BAND = 3.4               # output-number row + LED + resistor band height

# MAXI side (sets board height)
MAXI_FRONT_Y = KF_EDGE
MAXI_BACK_Y = MAXI_FRONT_Y + KF_ROW
MAXI_BODY_Y = MAXI_BACK_Y + KF_BACK                  # 19.76
MAXI_NUM_Y = MAXI_BODY_Y + 0.9                       # output number row
MAXI_LED_Y = MAXI_BODY_Y + 2.6                       # parts row centre
MAXI_GND_Y = MAXI_BODY_Y + 3.8                       # GND trace centre
MAXI_HOLDER_TOP = MAXI_BODY_Y + BAND + GAP           # 23.6, outer (load) end of the base
MAXI_C = MAXI_HOLDER_TOP + XF507_L / 2               # holder centre, top row
MAXI_HOLDER_BOT = MAXI_HOLDER_TOP + XF507_L          # inner (line) end of the base
Y_C = MAXI_HOLDER_BOT + 0.15                         # bus centre line (bases 0.3 apart)
BOARD_H = 2 * Y_C

MAXI_PITCH = 12.0                                    # fuse 8.5 thick: 3.5 mm finger gap
# Input is on the right edge now, so the MAXI group starts at the left edge: its
# terminal clears the corner hole's screw-head keep-out by 0.3 mm.
MAXI_X0 = (HOLE_C + HOLE_KEEP_R + 0.3 + KF_MID + max(KF_LEFT, KF_RIGHT)
           + 1.5 * (KF_PITCH - MAXI_PITCH))           # first holder centre (terminal-driven)
# The holders sit MAXI_SHIFT right of the terminal-centred position so the left-edge
# heatsink clamp screw (H6) keeps its copper-free ring clear of M1/M5's bus pins.
MAXI_SHIFT = 1.0
MAXI_X = [MAXI_X0 + MAXI_SHIFT + i * MAXI_PITCH for i in range(4)]

# MAXI terminal centred over the un-shifted holder positions (pole centres)
MAXI_POLE_PITCH = KF_PITCH
_maxi_mean = MAXI_X0 + 1.5 * MAXI_PITCH
MAXI_POLE_X = [_maxi_mean + (i - 1.5) * MAXI_POLE_PITCH for i in range(4)]
MAXI_TERM_L = MAXI_POLE_X[0] - KF_MID - KF_LEFT
MAXI_TERM_R = MAXI_POLE_X[3] + KF_MID + KF_RIGHT


# ATM side
# The bottom MAXI terminal is rotated 180 deg, so its left/right margins swap.
MAXI_TERM_R_BOT = MAXI_POLE_X[3] + KF_MID + KF_LEFT
# First ATM column: clear the MAXI terminals and the GND jog (GND_X_MID) with the
# ATM holder's outer pads, and clear the last MAXI holder's courtyard.
ATM_COL0 = max(max(MAXI_TERM_R, MAXI_TERM_R_BOT) + 0.6 + max(DB_LEFT, DB_RIGHT,
                                                             K3588_PAD_Y + K3588_PAD[1] / 2 + 0.3),
               MAXI_X[3] + K3555_FUSE_W / 2 + 0.2 + K3588_PAD_Y + K3588_PAD[1] / 2 + 0.3)
ATM_TERM_L = ATM_COL0 - max(DB_LEFT, DB_RIGHT)
ATM_COL_X = [ATM_COL0 + i * DB_PITCH for i in range(10)]
ATM_TERM_R = ATM_COL_X[-1] + max(DB_LEFT, DB_RIGHT)
ATM_FRONT_Y = EDGE_PAD
ATM_BACK_Y = ATM_FRONT_Y + DB_ROW
ATM_BODY_Y = ATM_BACK_Y + DB_BACK                    # 11.45
ATM_NUM_Y = ATM_BODY_Y + 0.9
ATM_LED_Y = ATM_BODY_Y + 2.6
ATM_GND_Y = ATM_BODY_Y + 3.8
# The ATM holders sit on a wider pitch than the 5 mm terminal (see ATM_HOLD_X), so each
# output strip fans out sideways over ATM_FAN mm between the LED row and the holders.
ATM_FAN = 4.0
ATM_FAN_Y0 = ATM_BODY_Y + BAND + GAP                 # fan start (below the LED row)
OUTER_TOP = ATM_FAN_Y0 + ATM_FAN                     # fan end = top of the outer holders
OUTER_OUT_Y = OUTER_TOP + K3568_PRE                  # output pin pair
OUTER_BUS_Y = OUTER_OUT_Y + K3568_AX                 # bus pin pair
OUTER_BOT = OUTER_BUS_Y + K3568_POST
INNER_TOP = OUTER_BOT + 0.4
INNER_OUT_Y = INNER_TOP + K3568_PRE
INNER_BUS_Y = INNER_OUT_Y + K3568_AX
INNER_BOT = INNER_BUS_Y + K3568_POST

CORE_W = ATM_TERM_R + 0.3 + HOLE_KEEP_R - HOLE_C    # right hole keep-out clears J4/J5
# Input terminal on the right edge, centred on the bus line in the gap between the
# top and bottom ATM rows, its outer face 0.8 mm in from the inner frame edge.
# J1 is turned 90 deg: legs run across the board (x), slot rows sit above and below.
INPUT_HALF_X = TM_PITCH + TM_PAD[1] / 2              # pad extent from the stud, x
INPUT_HALF_Y = TM_ROW / 2 + TM_PAD[0] / 2            # pad extent from the stud, y
# Heatsink clamp screws in the +12 V bus at mid-height on the left and right edges (in line
# with the corner holes), same copper-free ring as H5. J1 sits inboard of the right one.
# ATM holder columns: the first stays where the MAXI holders allow, the rest spread to the
# right so the strips and bus fingers that pass between staggered holders get wider. The
# last holder's bus pads stay >= 2 mm inside the GND ring (pitch 5.6 vs the 5.0 terminal).
ATM_HOLD_PITCH = 5.6
ATM_HOLD_X = [ATM_COL0 + i * ATM_HOLD_PITCH for i in range(10)]
# Input column at the right edge, all in one vertical line: J8 (HC1 M5 cable terminal) at
# the top edge, HC1's MIDI fuse (load stud J7 above, bus stud J6 below), J1 on the bus line,
# HC2's MIDI fuse (bus stud J9 above, load stud J10 below), J11 (HC2 M5) at the bottom edge.
# All six HC terminals are the same SAMZO 14580400M5.
# The bus studs stand right against J1's pads on J1's pour, so the HC outputs draw straight
# from J1 and never cross the ATM / MAXI bus. Fuses run along y; M5s at 0 deg (legs along
# y in two columns), J1 at 90 deg. The ATM and MAXI blocks keep their coordinates; J1's old place becomes
# plain bus pour. The stack is taller than the old board, so the outline grows TOP_EXT past
# the old top and bottom edges (the terminal rows stay where they were).
# Between a curtained cover opening and a plain one (ATM fuses) there is room for: 1.0
# opening clearance + 2.5 deck web + 1.2 curtain + 0.65 draft run-in + 1.0 clearance.
LEFT_X = 0.0
CURTAIN_GAP_TO_OPENING = 1.0 + 2.5 + 1.2 + 0.65 + 1.0
MIDI_TAB = (MIDI_L - MIDI_PITCH) / 2          # fuse end past each stud (5.5)
M5_HALF_X0 = M5_LEG_DX / 2 + M5_PAD[0] / 2    # M5 at 0 deg: pad extent across (x) 8.7
M5_HALF_Y0 = M5_LEG_PITCH + M5_PAD[1] / 2     # along (y) 8.45
M8_HALF_X = TM_ROW / 2 + TM_PAD[0] / 2        # M8 at 0 deg: pad extent across (x) 14.7
M8_HALF_Y = TM_PITCH + TM_PAD[1] / 2          # along (y) 11.83
ATM_RIGHT = ATM_HOLD_X[-1] + K3588_PAD_Y + K3588_PAD[1] / 2 + 0.2   # last ATM holder, courtyard
# The right-hand clamp screws (H2, H7, H3) stand in one line between the ATM block and the
# column, so no nut sits outboard of J1 and the right edge can come in to the cover's wall.
# Each nut (8 mm flange) keeps NUT_GUARD from the J4 / J5 wire run-outs on its left and the
# column's cover opening on its right. The column is as wide as J1's body (20.6 across).
COL_HALF = max(M5_BODY[0] / 2, MIDI_W / 2)    # the M5 studs set the column width
WIN_CLR = 1.0 + 0.65                  # cover opening past a part body (clearance + draft run-in)
NUT_R = 7.0 / 2 + 2.5                 # washer radius (M3 DIN 125, 7.0 OD) + guard to any opening
# The cover's wire run-outs over J4 / J5 span only the wire entries (half a pitch past the
# outer poles, where the status LEDs also sit, left of each pole), not the terminal's blank
# right end; the body's own opening stops short of the edge strip, clear of the nut.
WIRE_RUN_R = ATM_COL_X[-1] + DB_PITCH / 2            # right end of the J4 / J5 run-out (before clearance)
SCREW_X = WIRE_RUN_R + 1.0 + NUT_R + 0.1
HC_X = SCREW_X + NUT_R + WIN_CLR + COL_HALF + 0.1
MIDI_X = HC_X
# J1 is off the column centre line, to the left, so its outboard pads (and pour) end where
# the M5 studs' do: one straight right-hand copper edge down the column
INPUT_X = HC_X + M5_HALF_X0 - INPUT_HALF_X
INPUT_BODY_X = INPUT_X - max(TM_D / 2, INPUT_HALF_X)
COL_RIGHT = max(HC_X + COL_HALF, INPUT_X + TM_D / 2)      # right-most part body in the column
HC_BUS_DY = INPUT_HALF_Y + 0.6 + M5_HALF_Y0    # bus stud pads 0.6 past J1's (courtyards clear)
HC_LOAD_DY = HC_BUS_DY + MIDI_PITCH
HC_FUSE_DY = HC_BUS_DY + MIDI_PITCH / 2
HC_OUT_DY = HC_LOAD_DY + 2 * M5_HALF_Y0 + 0.6  # output stud pads 0.6 past the load stud's
HC_BUS_Y = (Y_C - HC_BUS_DY, Y_C + HC_BUS_DY)               # J6, J9
HC_LOAD_Y = (Y_C - HC_LOAD_DY, Y_C + HC_LOAD_DY)            # J7, J10
HC_FUSE_Y = (Y_C - HC_FUSE_DY, Y_C + HC_FUSE_DY)            # F29, F30
HC_OUT_Y = (Y_C - HC_OUT_DY, Y_C + HC_OUT_DY)               # J8, J11 (M5 cable outputs)
# outline growth top and bottom: the cover opening (1.65 past the M8 body) keeps its 1.2 wall
# and 2.5 web inside the skirt (0.8 outside the board edge), and the M8 pads stay 1.0 clear
# of the GND ring in the margin
_win_top = Y_C - HC_OUT_DY - M5_HALF_Y0 - 1.65
TOP_EXT = max(0.0, round(-_win_top + 1.2 + 2.5 - MARGIN - 0.8 + 0.05, 2),
              round(-(Y_C - HC_OUT_DY - M5_HALF_Y0) - (MARGIN - 1.0 - 0.5 - 1.0), 2))
# right edge: the column's opening keeps its 1.2 curtain and 2.5 web inside the skirt (0.8
# outside the board edge), as at the top and bottom
BOARD_W = COL_RIGHT + WIN_CLR + 1.2 + 2.5 - 0.8 + 0.05 - MARGIN
GND_X_LEFT = LEFT_X + RING_OUT
GND_X_RIGHT = BOARD_W - RING_OUT
OUTER_W = BOARD_W - LEFT_X + 2 * MARGIN
OUTER_H = BOARD_H + 2 * TOP_EXT + 2 * MARGIN
# H2 / H3 nut (at the top / bottom edge) clears the J4 / J5 body opening's corner
assert ((SCREW_X - ATM_TERM_R - 1.0) ** 2 +
        (HOLE_C - TOP_EXT - (ATM_FRONT_Y - DB_ENTRY - WIN_CLR)) ** 2) ** 0.5 > NUT_R + 0.3
GND_X_MID = MAXI_TERM_R_BOT + 0.3                       # jog between the two terminals

# Mid-height clamp screws: H6 on the left edge (in line with H1 / H4, copper-free ring clear
# of M1 / M5's bus pins), H7 on the last ATM holder column, between the inner ATM rows, so
# its copper-free ring sits out of J1's feed into the bus.
EDGE_HOLE_L = (LEFT_X + HOLE_C, Y_C)
# H7's nut keeps NUT_R from J1's cover opening (J1 now reaches further left than the column)
EDGE_HOLE_R = (min(ATM_HOLD_X[-1], INPUT_X - TM_D / 2 - WIN_CLR - NUT_R - 0.1), Y_C)
CENTER_HOLE = (MAXI_X[3] + K3555_FUSE_W / 2 + H5_KEEP_R + 0.4, Y_C)


def mirror_y(y):
    """Top-half y to bottom-half y."""
    return BOARD_H - y


def summary():
    return {
        "board_w": round(OUTER_W, 2), "board_h": round(OUTER_H, 2),
        "y_c": round(Y_C, 2), "maxi_x": [round(v, 2) for v in MAXI_X],
        "maxi_pole_x": [round(v, 2) for v in MAXI_POLE_X],
        "maxi_term": (round(MAXI_TERM_L, 2), round(MAXI_TERM_R, 2)),
        "atm_cols": [round(v, 2) for v in ATM_COL_X],
        "atm_term": (round(ATM_TERM_L, 2), round(ATM_TERM_R, 2)),
        "outer": (round(OUTER_TOP, 2), round(OUTER_BOT, 2)),
        "inner": (round(INNER_TOP, 2), round(INNER_BOT, 2)),
        "center_hole": tuple(round(v, 2) for v in CENTER_HOLE),
    }


if __name__ == "__main__":
    for k, v in summary().items():
        print(f"{k:12s} {v}")
