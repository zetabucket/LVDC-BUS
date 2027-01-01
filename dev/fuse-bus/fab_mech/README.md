# Mechanical fab package

Everything mechanical lives here. It is generated, so do not edit the files by hand: run
`tools/gen_plate.py` (plate and TIM DXF), then `tools/gen_cover.py` (cover), then
`tools/gen_fab_mech.py` (TIM STEP and the assembly), from `dev/fuse-bus`. Preview drawings go to
`docs/heatsink_plate.png` and `docs/top_cover.png`.

Each made part has its own folder with its STEP and its cut or print file. Every part file has its
base face on z = 0, with x/y in board coordinates (origin at the PCB's bottom-left corner), so
they line up when you drop them into one CAD file.

All geometry is true lines and arcs: the STEPs carry planar, cylindrical and conical faces, and
the DXFs carry LINE, ARC and CIRCLE entities (no polylines), so CAM and CAD can pick up hole
sizes and radii directly. `tools/arcfit.py` rebuilds them from the 2D outlines.

| Folder | Part | Qty | Material / process | Files |
|---|---|---|---|---|
| `heatsink_plate/` | Heatsink and mounting plate | 1 | 1/4" (6.35 mm) 6061-T6, CNC milled: profile, 28 blind pin-clearance pockets, drill 2.5 and tap 7x M3 through | `heatsink_plate.step`, `heatsink_plate.dxf` |
| `tim_pad/` | Thermal pad | 1 | 0.03" (0.76 mm) gap pad, die or knife cut. Compresses to 0.5 mm at the shims | `tim_pad.step`, `tim_pad.dxf` |
| `top_cover/` | Top cover | 1 | Clear PETG or PC, printed or moulded. 3° draft on the walls, pull +Z | `top_cover.step`, `top_cover.stl` |
| `assembly/` | Full assembly | - | `snbussy_assembly.step` is the whole unit in position (board bottom at z = 0): the PCBA with KiCad's colours and one node per reference designator, the TIM (compressed to 0.5 mm), plate, cover and all the hardware below. `pcba.step` is KiCad's board export on its own | `snbussy_assembly.step`, `pcba.step` |

## Bought hardware
These are in the assembly STEP, modelled to catalogue dimensions without threads.

| Item | Qty | Part |
|---|---|---|
| SPIROL compression limiter, M3 x 8, knurled aluminium, pressed into the cover's H5-H7 bosses (5.65 mm hole) | 3 | SPIROL CMPL 3 X 8 AK CL6000 (ordering code inferred from SPIROL's format: confirm) |
| ISO 4762 M3 x 16 socket-head cap screw, 18-8 (cover and board clamp at H5-H7, into the plate) | 3 | any ISO 4762 / DIN 912 M3 x 16 |
| ISO 4762 M3 x 8 socket-head cap screw, 18-8 (board clamp at H1-H4, and the four cover corner joints C1-C4) | 8 | any ISO 4762 / DIN 912 M3 x 8 |
| M3 nylon washer, 3.2 ID x 6.0 OD x 0.5-0.7 (TIM stop and isolator, H1-H7) | 7 | McMaster 95610A704 |
| DIN 125 M3 washer, 3.2 x 7.0 x 0.5, 18-8 (under the H1-H4 board clamp screws) | 4 | any DIN 125 / ISO 7089 M3 |
| DIN 433 M3 washer, 3.2 x 6.0 x 0.5, 18-8 (under the seven cover screws, in their counterbores) | 7 | any DIN 433 / ISO 7092 M3 |

The washer's thickness band (0.5-0.7) sets the TIM gap: 34-8 % compression of a 0.76 mm pad. Nylon creeps under clamp load; for a tighter, creep-free stop, cut 0.5 mm G-10/FR4 or PEI shims.

## Heatsink plate
- 6061-T6, 1/4" (6.35 mm), milled, 165.00 x 195.00 mm overall. The body is the cover's footprint plus a 1 mm lip, with straight tapered corner ears out to the M5 holes. The ears are as short as the 6 mm tool keep-out round each M5 hole allows: the cover stays clear of an M5 socket-head (8.5 head) or a 10 mm washer, and a hex key reaches it from above.
- M5 mounting, one hole in each corner ear, the ear tip radiused concentric about its hole (R7):
  - pattern 151 x 181 mm centre to centre (whole millimetres), centred on the board
  - bottom-left: 5.2 mm round (nominal + 0.2), 4-way locator
  - top-right (diagonally opposite): 5.2 x 7.2 mm slot, arc centres 2 mm apart, aimed at the round hole, 2-way locator
  - top-left, bottom-right: 5.75 mm clearance (nominal + 15 %)
- Board fixing: 7x M3 x 0.5 tapped through holes at H1-H7 (2.5 mm drill). At H1-H4 an M3 x 8 socket-head screw and DIN 125 washer clamp the board (steel on the ground pads, which carries the LED ground to the plate), 5.4 mm into the plate. At H5-H7 the cover does the clamping: an M3 x 16 through the cover's compression limiter, the board and the shim, 5.4 mm into the plate. Nothing reaches the heatsink face.
- Cover joints: 4x more M3 x 0.5 tapped through holes, C1-C4, 6 mm outboard of the PCB's left and right edges and 20 mm in from its top and bottom edges, under the cover's side lobes. Torque about 0.5 N·m: 6061-T6 threads take well over twice the preload that gives.
- DXF layers: CUT = cut through; PEM_M3 = 2.5 mm tap-drill holes, tap M3 x 0.5 through (11x: H1-H7 and C1-C4); POCKET = blind pockets 4.0 mm deep from the board (top) face; BOARD_REF = PCB outline, do not cut. No countersinks: nothing screws through the plate from below.
- Pin-clearance pockets (debosses) under every through-hole pin (F1-F8, J1-J11): rectangles covering pad edge + 1.5 mm, at least 6.5 mm a side, merged where the web between them would be under 2 mm, with R3 inside corners (6 mm end mill) and a flat floor. 4.0 mm deep: the longest pin tail reaches 1.87 mm into the plate past the 0.5 mm TIM gap, leaving about 2.1 mm air to the floor and 1.9 mm to the walls, with 2.35 mm of floor under it. The heatsink face is unbroken. The pockets stay 0.5 mm off every nylon shim.

## Stack at each board hole
H1-H4: plate (tapped) / 0.5 mm nylon washer / TIM / PCB / DIN 125 washer + M3 x 8 socket-head screw (head top 3.5 mm above the board, under the deck).

H5-H7: plate (tapped) / 0.5 mm nylon washer (isolator) / TIM 0.76 mm compressed to 0.5 mm (34 %) / PCB / 8 mm aluminium compression limiter pressed into the cover boss, standing on the bare FR4 inside the 12 mm copper-free ring / DIN 433 washer + M3 x 16 socket-head screw (5.4 mm into the plate, head top at 11.5 mm, under the rib tops at 11.7 mm). The clamp load runs through metal and FR4 only, never through the plastic, so the cover can't creep. With the cover off, only H1-H4 hold the board. The nylon washers are the TIM compression stop.

## Electrical isolation
The PCB back copper and the thermal vias are the +12 V bus. The plate is normally chassis ground. The TIM must be an electrically insulating gap pad, and no pin tail or solder fillet may reach the plate. The pockets are blind, so the tails can't be inspected once the board is down: check tail length (2.4 mm max below the board) and the pockets for chips before assembly, then hipot / megger the bus to the plate before power-up. H5, H6 and H7 sit in the +12 V pour with 12 mm copper-free rings: the compression limiter (5.83 mm over the knurl) and the 6.0 mm DIN 433 washer stay well inside them, so the grounded screw stack sits at least 3 mm from +12 V copper.

## Top cover
- Printed in clear PETG or polycarbonate so the blue LEDs and the silkscreen show through. 1.2 mm deck with its underside 8.5 mm above the board (1.1 mm over the ATM holder tops), 1.2 mm skirt standing on the plate, 0.5 mm off the PCB edge all round (0.4 mm at the board top), with a lobe out past the left and right edges at each joint, R2 outside and R1 inside on every vertical edge (plastic corner rule). Footprint 162.6 x 172.0 mm over the lobes, 13.8 mm tall from the plate. No wall anywhere is under 1.0 mm (checked by ray-casting the solid from 200,000 surface points).
- Ribs on the deck top, 1.4 mm wide at the root and 1.19 mm at the top (3° draft each side), 2.0 mm tall: a 16 mm grid both ways, a rim on every opening that carries the opening's own wall straight up, and one round the deck edge that carries the skirt's outer face straight up, so there are no ledges. The deck is solid up to the rib tops and the cells between ribs are pocketed 2.0 mm down to the deck. Each pocket is laid out on straight lines and every corner is an exact tangent arc (R1 where ribs meet, R2 on the pocket's inside corners), so the STEP holds planes and cones only: no corner, fillet or radius anywhere on the cover is built from straight segments. A gap narrower than 2 mm is left solid so the die has no thin blades.
- Every face of the cover is drafted for a +Z pull: 3° on everything: skirt, curtains, openings, ribs, boss outsides, counterbores and screw holes. Nothing on the cover is under 3°.
- Held at four side joints by M3 x 8 socket-head screws and DIN 433 washers straight into the tapped heatsink (C1-C4), outside the PCB, plus three M3 x 16 screws at H5-H7 that clamp cover and board together into the plate; H1-H4 carry no cover load and sit under a closed deck. Each joint is a lobe off the skirt, 20 mm in from the board's top / bottom edge: its tip is an R5.8 arc concentric about the screw and its flanks blend into the skirt at R3. The lobe is solid, with a 3.0 mm floor standing on the plate and a 6.4 mm counterbore (3° draft) from the rib tops down to it, leaving 1.3 mm of wall at the top. Holes through the floor follow the corner-hole rule: C1 (bottom-left) 3.2 mm 4-way locator, C4 (top-right) 3.2 x 5.2 mm 2-way slot aimed at C1, C2 / C3 3.45 mm clearance. The screw takes 4.5 mm of the plate.
- At H5-H7 a boss hangs from the deck as a 3° cone (9.6 mm where it meets the deck) down to 0.15 mm off the board, so only the limiter bears on the board. A straight 5.65 mm hole holds the pressed-in compression limiter (the only undrafted faces on the cover: the knurl needs a parallel bore), and a 6.4 mm counterbore (opening 3° going up) runs from the limiter top at 8 mm up to the rib tops. At H6, between two MAXI holders, the openings are cut back on an arc round the counterbore so 1.0 mm of wall stays (0.53 mm still clear of the nearest fuse body). The washer and M3 x 16 socket-head screw go down the counterbore: a 2.5 mm hex key reaches them.
- One stepped opening over J1 and the high-current column (J6-J11, both MIDI fuses and their nuts), curtained all round: a 1.2 mm wall hangs from the deck down to 0.3 mm off the board (thinner than any loose washer or nut), so hardware dropped at the terminals can't slide into the cavity and bridge parts under the deck.
- At each end of that column the output stud (J8 top, J11 bottom) gets a 15.3 mm wide run-out to the cover edge (0.4 mm clear of the stud body each side at the sill, lined up with the flat ends of the window curtain's corner radii so no knife edge is left), cut down to a 7.5 mm sill (just under the 8 mm stud top), so a ring lug and its cable leave along the column without touching the cover. Below the sill the run-out is filled solid, from 0.3 mm off the board up to the sill and 0.5 mm round the stud body, its sides standing in the curtain walls, so no board is left open beside the stud. The skirt below the sill keeps the strip right of the column tied to the rest of the cover.
- A viewing window over the silkscreen block (ratings, logo, version) between H5 and H7, with the same curtain wall down to the board.
- Openings follow every part body that reaches the deck (ATM fuses, MAXI holders, terminals) with 1.0 mm clearance for fuse-puller jaws. The terminal openings run out through the top and bottom edges, only over the wire entries.
- The channel LEDs sit in the PCB's edge strip outside the terminal blocks and show through the clear deck.
