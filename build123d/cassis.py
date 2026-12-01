"""Cassis - decorative tent-stove lamp (Anycubic Kobra S1, PETG, Edition 91).

One file, read top-down:
  1. hardware constants (caliper / datasheet, absolute mm - never scaled)
  2. master size, scale S, tolerance ratio
  3. derived variables (every size = S * blueprint units)
  4. parts (pure build123d builders)
  5. assembly (front: frame + hinged door + static knob)
  6. plates (print-bed layout, STL export, layout pictures)

`import cassis` is side-effect-free (headless geometry checks just import
it). `python cassis.py` builds the print plates, their STLs and pictures;
`python cassis.py <part>...` builds a subset bed through the same gates.
For the ocp_vscode preview run in a viewer environment:
    from cassis import *   # then build parts and show_all()

The working discipline behind this file is published as two skills:
  - build123d-modeling: measured constants with source comments,
    docs-first modeling, headless verification gates, printed-round
    calibration (each tolerance ratio here traces to a printed round)
  - kobra-s1-printing: slicing with vendor presets, gate-checked bed
    layouts, and the printer drive - upload/start/watch go through
    mcp-raker (https://github.com/lexfrei/mcp-raker), a stdio MCP server
    over the Moonraker API; gcode originates locally and reaches the
    printer without the shell pipeline fragility of ad-hoc curl recipes.
"""
import json
import math
import os
import random
import sys

from build123d import *

# ================================================================= ======
# 1. Hardware constants (caliper / datasheet, absolute mm - never scaled)
# ================================================================= ======

LED_D_REAL_F      = 59.47  # Bambu MH001 puck, caliper (2x: 59.50 / 59.47)
LED_HOLE_SHRINK_F = 0.14   # hole shrink, v13 caliper: CAD 60.83 -> printed 60.69
                           # (supersedes the 1.16 outlier; with shrink the
                           # printed play over the puck equals TOL_F exactly)

FRONT_HOLES_F = 9          # vent holes across the front frame

# ================================================================= ======
# 2. Master size, scale, tolerance
# ================================================================= ======

BACK_Y_F = 91  # smallest edition: walls 0.8 mm per Design Guide, flange margin +7.9

# Tolerance: a RATIO of the master size, so every edition keeps the same
# relative play in its moving fits (legs in ears, door on axles,
# walls on the bottom, lamp drop-in). Print history: 0.05 jammed the legs
# (round 1), 0.20 left the legs and lamp loose (round 2) - the committed
# value is the middle of the two printed rounds; the reprint set for it is
# bottom + top (new ears + new pocket), the other printed parts keep mating.
TOL_F = BACK_Y_F / 728   # 0.125 at the committed edition (BACK_Y_F = 91)

# One blueprint unit of the original 114-unit drawing, in mm
S = BACK_Y_F / 114

# ================================================================= ======
# 3. Derived variables (every size is S * blueprint units)
# ================================================================= ======

WALL_X = S * 171
WALL_Z = BACK_Y_F
WALL_T = S                     # shell thickness: walls and front alike
BACK_X_O = (WALL_X - WALL_T) / 2
LEFT_Y_O = (BACK_Y_F + WALL_T) / 2

LEG_X = S * 18
LEG_T = LEG_X / 8
LEG_Z = S * 180
LEG_FILLET = S * 0.5

BOTTOM_T = S * 2
BOTTOM_Z = S * 8
LEG_PART_Z = WALL_Z + BOTTOM_T * 3   # the leg's step rides over wall + skins
BOTTOM_X = WALL_X + TOL_F * 2 + BOTTOM_T * 2
BOTTOM_Y = BACK_Y_F + (BOTTOM_T + WALL_T + TOL_F) * 2
BOTTOM_Z_O = WALL_Z / 2 + BOTTOM_T

EAR_X = LEG_X + TOL_F * 2 + BOTTOM_T * 2
EAR_X_O = BOTTOM_X / 2 - EAR_X - EAR_X / 2
EAR_Y = (LEG_T + TOL_F * 2 + BOTTOM_T) * 2 + BOTTOM_Y

WALL_HOLDER_O = WALL_T + TOL_F * 2
HOLDER_X = EAR_X - BOTTOM_T - WALL_HOLDER_O
HOLDER_X_O = BOTTOM_X / 2 - BOTTOM_T - WALL_HOLDER_O
HOLDER_Y_O = BOTTOM_Y / 2 - BOTTOM_T - WALL_HOLDER_O

LAMP_DOOR_O = BOTTOM_X / 2

TOP_Z = BOTTOM_Z - BOTTOM_T

TUBE_D = S * 40
TUBE_T = BOTTOM_T / 2
TUBE_BACK_O = S * 40
TUBE_Z = S * 150
TUBE_X_O = BOTTOM_X / 2 - TUBE_BACK_O
TUBE_Z_O = BOTTOM_Z_O - BOTTOM_T - TUBE_T
TUBE_INTERNAL_D = TUBE_D - TUBE_T * 2
TUBE_EXTERNAL_D = TUBE_INTERNAL_D + TUBE_D / 5

DOOR_Y_O = S * 15
DOOR_Z_O = S * 15
DOOR_O = S * 0.5
DOOR_Z = S * 70

HINGE_Y = S * 10
HINGE_D = HINGE_Y / 10 * 3.2
HINGE_Z = HINGE_Y / 10 * 4

AXLE_D = HINGE_Y / 10 * 2.6

FRONT_T = WALL_T  # the front is the fourth enclosure member - same shell thickness
FRONT_HOLE_D = S * 8
FRONT_HOLE_Z_O = S * 12

FRONT_DOOR_X = BACK_Y_F - DOOR_Y_O * 2
FRONT_DOOR_Z = DOOR_Z + DOOR_O * 2
FRONT_DOOR_CENTER_Z_O = WALL_Z / 2 - DOOR_Z_O - FRONT_DOOR_Z / 2

HINGE_CENTER_Y_O = HINGE_Y / 4 + DOOR_O / 2

# ---------------------------------------------------------------- ------
# Door knob (static, v2): replaces the printed latch - its 3.2 mm cone
# shoe snapped in handling. A frustum fused coplanar to the door face:
# narrow base on the door, wide head above (a mushroom). Same idiom as
# the LED collar union in create_bottom.
# ---------------------------------------------------------------- ------
KNOB_BASE_D = S * 6   # 4.8 mm on the door
KNOB_TOP_D = S * 12   # 9.6 mm head
KNOB_H = S * 6        # 4.8 mm above the door face

# ---------------------------------------------------------------- ------
# LED Lamp Kit-001 pocket
# ---------------------------------------------------------------- ------
# The puck (caliper D59.47; datasheet D59 x H8) drops in from the bottom.
# The pocket is a ring collar below the bottom plate, built in build123d
# order: create_base, then ADD the outer collar disc from the bottom flat
# side, then SUBTRACT the lamp bore from the same bottom flat side.
# DRY chain, one TOL_F occurrence:
#   CAD hole - LED_HOLE_SHRINK_F (printed reality) = LED_D_REAL_F + TOL_F
LED_POCKET_D = LED_D_REAL_F + TOL_F + LED_HOLE_SHRINK_F       # CAD 59.735
LED_RIM_W = 3       # collar wall thickness, mm (absolute, style choice)
LED_POCKET_H = 3    # collar height below the plate, mm

# ---------------------------------------------------------------- ------
# Fire plate (Kit-002): red-translucent internal panel seated right behind
# the front door, on the holder pads at FIRE_PLATE_X_O - nothing between it
# and part_front, so the words read when the door is open. Printed flat in
# red PETG (separate job/color), words engraved on the door side and
# stacked as a flame ladder: narrow word drifts right, wide base anchored.
# ---------------------------------------------------------------- ------
FIRE_WORDS_F     = ("ШАГ", "ИСКРА", "ВЕЧНОСТЬ")  # motion -> spark -> eternal
FIRE_FONT_F      = S * 12.5            # kegel, S-locked (10.0 at edition 91)
FIRE_ROW_PITCH_F = FIRE_FONT_F * 2.4   # line spacing scales with the kegel
FIRE_DX_F        = FIRE_FONT_F * 0.6   # the "slightly" side drift per row
FIRE_DEPTH_F     = WALL_T / 3          # engrave a third of the wall
FIRE_FONT_NAME_F = "DejaVu Sans"       # full Cyrillic, used with BOLD style
FIRE_PLATE_X_O   = EAR_X_O             # seat anchor: the two holder pads

# ---------------------------------------------------------------- ------
# Coals cover (flame diffuser): thin disc laid ON the LED puck, in front
# of the fire plate. The relief height wanders randomly between T_MIN and
# T_MAX so the puck light loses its coherent rings and dithers into a
# flicker. The relief is DETERMINISTIC (seeded): a reprint reproduces the
# same "coals" field; bump parameters are style choices, seeded.
# ---------------------------------------------------------------- ------
COVER_D_F        = 46.5                # user measure 2026-12-01
COVER_T_MIN_F    = 0.4                 # user spec: height range 0.4..0.8
COVER_T_MAX_F    = 0.8
COALS_SEED_F     = 91                  # deterministic relief
COALS_CAPS_F     = 30                  # style choice: how many dishing caps
COALS_CAP_R_F    = (3.0, 6.0)          # cap base radius range, mm
COALS_CAP_PITCH_F = (0.1, 0.4)         # protrusion above the base range, mm

# ================================================================= ======
# 4. Parts (pure builders - no side effects, import-safe)
# ================================================================= ======

def create_base(base_height):

    sk_ear = Rectangle(EAR_X, EAR_Y)
    sk_ear -= offset(sk_ear, -BOTTOM_T)
    ears = Pos(-EAR_X_O,0) * sk_ear + Pos(EAR_X_O,0) * sk_ear
    sk_base = Rectangle(BOTTOM_X, BOTTOM_Y)
    part_base = extrude(sk_base + ears, base_height)
    part_base -= extrude(Plane(part_base.faces().sort_by()[-1]) * offset(sk_base, -BOTTOM_T), -(base_height-BOTTOM_T))

    #! Replace with flipped parts?
    sk_holders = Pos(-HOLDER_X_O,HOLDER_Y_O) * Rectangle(HOLDER_X, BOTTOM_T, align=(Align.MIN, Align.MAX)) + \
                 Pos(-HOLDER_X_O,HOLDER_Y_O) * Rectangle(BOTTOM_T, HOLDER_X, align=(Align.MIN, Align.MAX)) + \
                 Pos(HOLDER_X_O,HOLDER_Y_O) * Rectangle(HOLDER_X, BOTTOM_T, align=(Align.MAX, Align.MAX)) + \
                 Pos(HOLDER_X_O,HOLDER_Y_O) * Rectangle(BOTTOM_T, HOLDER_X, align=(Align.MAX, Align.MAX)) + \
                 Pos(HOLDER_X_O,-HOLDER_Y_O) * Rectangle(HOLDER_X, BOTTOM_T, align=(Align.MAX, Align.MIN)) + \
                 Pos(HOLDER_X_O,-HOLDER_Y_O) * Rectangle(BOTTOM_T, HOLDER_X, align=(Align.MAX, Align.MIN)) + \
                 Pos(-HOLDER_X_O,-HOLDER_Y_O) * Rectangle(HOLDER_X, BOTTOM_T, align=(Align.MIN, Align.MIN)) + \
                 Pos(-HOLDER_X_O,-HOLDER_Y_O) * Rectangle(BOTTOM_T, HOLDER_X, align=(Align.MIN, Align.MIN))

    sk_holders += Pos(EAR_X_O, HOLDER_Y_O) * Rectangle(LEG_X, BOTTOM_T, align=(Align.CENTER, Align.MAX)) + \
                  Pos(EAR_X_O, -HOLDER_Y_O) * Rectangle(LEG_X, BOTTOM_T, align=(Align.CENTER, Align.MIN))

    part_base += extrude(sk_holders, base_height)

    return part_base

def create_bottom():

    part_bottom = create_base(BOTTOM_Z)

    # lamp collar: outer disc added from the bottom flat side
    part_bottom += extrude(
        Plane.XY.offset(0) * Circle((LED_POCKET_D + 2*LED_RIM_W) / 2),
        LED_POCKET_H,
    )

    # lamp bore: inner circle subtracted from the same bottom flat side,
    # through the plate - the puck inserts from the bottom
    part_bottom -= extrude(
         Plane.XY.offset(0) *  Circle(LED_POCKET_D / 2),
         LED_POCKET_H,
    )

    part_bottom.label = "Bottom"
    return Pos(0,0,-BOTTOM_Z_O) * part_bottom


def create_top():

    part_top = create_base(TOP_Z)

    sk_hole = Pos(-(BOTTOM_X/2-TUBE_BACK_O),0) * Circle(TUBE_D/2)
    part_top -= extrude(sk_hole , TOP_Z)

    #! FIx orientation?
    part_top.label = "Top"
    return Pos(0,0,BOTTOM_Z_O) * Rot(180, 0, 0) * part_top

def create_back():

    wall = Plane.YZ * Box(BACK_Y_F, WALL_Z, WALL_T)

    wall.label = "Back"
    return Pos(-BACK_X_O, 0, 0) * wall

def create_fire_plate():

    # Built FLAT (the reliable boolean domain) with the panel extruded AWAY
    # from the reader and each word cutter reaching INTO the body from the
    # same face - one plain same-plane cut per word, no lead, no offsets.
    # Sign rule (burned): extruding the panel and cutting with two + amounts
    # mirrors the words. Words go in whole (per-letter pieces share the Text
    # plane origin and stack instead of spelling), per-word volume asserts
    # carry a 1e-9 relative slack because OCP noise is ~1e-15.
    plate = extrude(Rectangle(BACK_Y_F, WALL_Z), -WALL_T)
    ladder = ((FIRE_ROW_PITCH_F, FIRE_DX_F),      # ШАГ:  top row, drifts right
              (0.0, -FIRE_DX_F),                  # ИСКРА: middle, drifts left
              (-FIRE_ROW_PITCH_F, 0.0))           # ВЕЧНОСТЬ: base, centered
    for word, (y, dx) in zip(FIRE_WORDS_F, ladder):
        glyph = Text(word, FIRE_FONT_F, FIRE_FONT_NAME_F, font_style=FontStyle.BOLD,
                     align=(Align.CENTER, Align.CENTER))
        expect = sum(f.area for f in glyph.faces()) * FIRE_DEPTH_F
        before = plate.volume
        plate -= extrude(Plane.XY * Pos(dx, y, 0) * glyph, -FIRE_DEPTH_F)
        assert before - plate.volume >= expect * (1 - 1e-9), ("word not engraved", word)

    # Stand it up: Rot(0, 90, 90) maps flat +Z (engraved face) -> +X (door),
    # flat +X (reading) -> +Y (viewer-right), flat +Y (ШАГ row) -> +Z (top).
    # Prints ENGRAVING FACE UP (plates rot Rot(0,-90,0) restores the flat
    # pose: words are top-side recesses over solid material - zero bridges;
    # face-down would bridge the pocket floors, 455 mm2 > 5 % gate).
    plate = Pos(FIRE_PLATE_X_O, 0, 0) * Rot(0, 90, 90) * plate
    plate.label = "Fire Plate"
    return plate

def create_coals():
    """Flame-diffuser cover disc: base skin + seeded random dome caps.

    Shallow wide caps need R = (r^2 + h^2)/(2h), which dives deep below
    the disc when h is small - so each sphere is split by the base-top
    plane and only the TOP cap is kept (no floating fins in slicing).
    """
    rng = random.Random(COALS_SEED_F)
    r_min, r_max = COALS_CAP_R_F
    p_min, p_max = COALS_CAP_PITCH_F
    part = extrude(Circle(COVER_D_F / 2), COVER_T_MIN_F)
    placed = []          # (x, y, r) - caps keep a rim ring and modest overlap
    margin = 1.0
    for _ in range(COALS_CAPS_F):
        r = rng.uniform(r_min, r_max)
        for _try in range(200):
            a = rng.uniform(0, 2 * math.pi)
            d = rng.uniform(0, COVER_D_F / 2 - margin - r)
            x, y = d * math.cos(a), d * math.sin(a)
            if all((x-px)**2 + (y-py)**2 >= (r+pr) * 0.6 for px, py, pr in placed):
                placed.append((x, y, r))
                break
        h = rng.uniform(p_min, p_max)
        R = (r*r + h*h) / (2*h)
        cap = Pos(x, y, COVER_T_MIN_F + h - R) * Sphere(R)
        cap = split(cap, bisect_by=Plane.XY.offset(COVER_T_MIN_F), keep=Keep.TOP)
        part += cap
    part.label = "Coals"
    return part

def create_left():

    wall = Plane.XZ * Box(WALL_X, WALL_Z, WALL_T)

    wall.label = "Left"
    return Pos(0, -LEFT_Y_O, 0) * wall

def create_right():

    wall = Plane.XZ * Box(WALL_X, WALL_Z, WALL_T)

    wall.label = "Right"
    return Pos(0, LEFT_Y_O, 0) * wall

def create_tube():

    part_tube = extrude(Circle(TUBE_EXTERNAL_D/2) - Circle(TUBE_INTERNAL_D/2), TUBE_T)
    part_tube += extrude(Circle(TUBE_D/2) - Circle(TUBE_INTERNAL_D/2), TUBE_Z)

    part_tube.label = "Tube"
    return Pos(-TUBE_X_O,0,TUBE_Z_O) * part_tube

def create_leg():

    l1 = Line((0, 0), (0, LEG_Z))
    l2 = Line(l1 @ 1, (LEG_T, LEG_Z))
    l3 = Line(l2 @ 1, (LEG_T, LEG_Z-LEG_PART_Z))
    l4 = Line(l3 @ 1, (LEG_T*2, (l3 @ 1).Y))
    l5 = Line(l4 @ 1, (LEG_T, (l4 @ 1).Y-LEG_T))
    l6 = Line(l5 @ 1, (LEG_T, LEG_T))
    l7 = Line(l6 @ 1, (LEG_T*2, 0))
    l8 = Line(l7 @ 1, l1 @ 0)
    ln = Curve() + [l1, l2, l3, l4, l5, l6, l7, l8]
    sk_leg = make_face(ln)
    part_leg = extrude(sk_leg, LEG_X)
    part_leg = fillet(part_leg.edges(),LEG_FILLET)

    part_leg.label = "Leg"
    return part_leg

# ================================================================= ======
# 5. Assembly (front: frame + hinged door + static knob)
# ================================================================= ======

def create_front_assembly():

    sk_front = Rectangle(BACK_Y_F - TOL_F * 2, WALL_Z) - Pos(-(BACK_Y_F/2-DOOR_Y_O), WALL_Z/2-DOOR_Z_O) * Rectangle(FRONT_DOOR_X, FRONT_DOOR_Z, align=(Align.MIN, Align.MAX))

    holes = Sketch() + [
        loc * Pos(Y=-WALL_Z/2+FRONT_HOLE_Z_O) * Circle(FRONT_HOLE_D/2)
        for loc in GridLocations(BACK_Y_F / FRONT_HOLES_F, 0, FRONT_HOLES_F, 1)
    ]
    sk_front -= holes
    part_front = extrude(sk_front, FRONT_T)

    plane_door = Plane.XY * Pos(0, FRONT_DOOR_CENTER_Z_O, FRONT_T)

    # Reorient?
    plane_hinge = Plane.XZ * Pos(-FRONT_DOOR_X/2+DOOR_O/2, FRONT_T, -FRONT_DOOR_Z/2-FRONT_DOOR_CENTER_Z_O)

    sk_hinge = plane_hinge * split(Circle(HINGE_Y/2), keep=Keep.BOTTOM)
    sk_hinge -= plane_hinge * Pos(Y=HINGE_CENTER_Y_O) * Circle(HINGE_D/2)
    part_hinge = extrude(sk_hinge, -HINGE_Z)
    part_hinge += mirror(part_hinge, about=Plane.XZ.offset(-FRONT_DOOR_CENTER_Z_O))
    part_front += part_hinge

    sk_door = plane_door * Rectangle(FRONT_DOOR_X - DOOR_O*2, DOOR_Z)
    part_door = extrude(sk_door, -FRONT_T)

    # old API: plane_hinge.offset(DOOR_O) shifted the plane along its normal;
    # on build123d 0.13 `Plane * Pos` yields a Location - so compose with Pos
    # along the local normal (+Z) instead
    plane_hinge = plane_hinge * Pos(0, 0, DOOR_O)
    sk_door = plane_hinge * split(Circle(HINGE_Y/2), keep=Keep.BOTTOM)
    sk_door = split(sk_door, bisect_by=Plane.YZ.offset(-FRONT_DOOR_X/2+DOOR_O/2))
    sk_door += plane_hinge * Pos(Y=HINGE_CENTER_Y_O) * Circle(HINGE_Y/4-DOOR_O/2)
    part_hinge = extrude(sk_door, HINGE_Z)
    sk_axle = plane_hinge * Pos(Y=HINGE_CENTER_Y_O) * Circle(AXLE_D/2)
    part_hinge += extrude(sk_axle, -(HINGE_Z+DOOR_O))
    part_hinge += mirror(part_hinge, about=Plane.XZ.offset(-FRONT_DOOR_CENTER_Z_O))
    part_door += part_hinge

    # static knob (v2): mushroom knob in place of the snapped latch,
    # base coplanar ON the door face, fully inside the door edge
    part_door += plane_door * Pos(FRONT_DOOR_X/2 - KNOB_TOP_D/2 - DOOR_O, 0, 0) * Cone(
        KNOB_BASE_D/2, KNOB_TOP_D/2, KNOB_H, align=(Align.CENTER, Align.CENTER, Align.MIN))

    front = Compound(label="Front", children=[part_front, part_door])

    #! Why Y and not Z were rotated? )
    return Pos(BACK_X_O-FRONT_T/2,0,0) * Rot(90, 90, 0) * front

# ================================================================= ======
# 6. Plates (print-bed layout, STL export, pictures)
# ================================================================= ======

def _flat(part, rot=None):
    """Drop a part's bbox onto the bed plane, optionally rotated."""
    if rot is not None:
        part = rot * part
    bb = part.bounding_box()
    return Pos(-bb.min.X, -bb.min.Y, -bb.min.Z) * part, bb.size.X, bb.size.Y, bb.size.Z

# Orientation-gate candidates: both signs of every 90 deg turn about X and
# Y, plus the X-flip. Every ITEMS rotation above is in this table, so the
# probe re-verifies the very rotation the layout ships (plate-layout rule:
# a stepped profile rests on its tabs under one sign and on its full face
# under the other - a partial enumeration returns a wrong verdict).
ORIENT_CANDIDATES = {
    "identity":     None,
    "Rot(180,0,0)": Rot(180, 0, 0),
    "Rot(90,0,0)":  Rot(90, 0, 0),
    "Rot(-90,0,0)": Rot(-90, 0, 0),
    "Rot(0,90,0)":  Rot(0, 90, 0),
    "Rot(0,-90,0)": Rot(0, -90, 0),
}

def _cand_name(rot):
    if rot is None:
        return "identity"
    for name, cand in ORIENT_CANDIDATES.items():
        if cand == rot:
            return name
    return str(rot)

def _rest_contact(part, rot=None):
    """Bed contact vs bridging (support-needing) area at one rotation.

    contact: -Z faces resting within 0.05 mm of the dropped bbox bottom;
    down: -Z faces above that (needs supports).
    """
    placed = part if rot is None else rot * part
    drop = Pos(0, 0, -placed.bounding_box().min.Z) * placed
    z0 = drop.bounding_box().min.Z
    contact = down = 0.0
    for f in drop.faces():
        if f.normal_at().Z > -0.99:
            continue
        gap = f.bounding_box().min.Z - z0  # height above the bed plane
        if gap <= 0.05:
            contact += f.area
        else:
            down += f.area
    return contact, down

def _orientation_gate(n, part, rot):
    """Probe ALL candidate rotations, gate the chosen one, print the table.

    Hard gates: bridging area <= 5 % of bed contact (a wrong orientation -
    thousands of mm2 of overhang - trips this); the chosen rest within 5 %
    of the best-contact candidate. Returns the layout record.
    """
    contact, down = _rest_contact(part, rot)
    rows = {cn: _rest_contact(part, cr) for cn, cr in ORIENT_CANDIDATES.items()}
    best = max(c for c, _ in rows.values())
    assert down <= contact * 0.05, ("bridging over 5 % of contact", n, contact, down)
    assert contact >= best * 0.95, ("a flatter rest exists", n, rows, (contact, down))
    name = _cand_name(rot)
    print(f"orientation probe {n}: selected {name} contact {contact:.1f} down {down:.1f}"
          f" (best candidate contact {best:.1f})")
    for cn, (c, dn) in rows.items():
        mark = "  <= selected" if cn == name else ""
        print(f"      {cn:14s} contact {c:9.1f}  down {dn:8.1f}{mark}")
    return {"rot": name, "contact": round(contact, 1), "down": round(down, 1)}

def build_plates(select=None):
    """Assert the bed layouts, export the plate STLs, render the pictures.

    Importing this module has no side effects: every artifact is produced
    inside this function (called by `python cassis.py`). With `select`
    (part names, e.g. ["bottom", "top", "front"]) a single subset bed is
    built instead, through the same checks and with the orientation gate.
    """
    import numpy as np
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "out")
    os.makedirs(out, exist_ok=True)
    BED, MARGIN, LIM = 250.0, 8.0, 242.0

    # subset reprints: `python cassis.py bottom top front` -> one bed with
    # only those parts, on their previously gated positions. "front"
    # resolves to the front assembly.
    SUBSET_BED = {"bottom": (8, 8), "top": (8, 119), "front_assy": (151, 120),
                  "coals": (153, 101.75), "fire_plate": (56, 79.5)}

    # flat-side-down rule (max bed contact, zero support-needing faces),
    # verified by face analysis: top MUST be flipped (else 11.6k mm2 of
    # overhang wants supports), legs stay as modeled (3 mm strip edge, 0
    # overhang). The tube's brim is MODELLED into the part: no slicer brim
    # flags anywhere.
    # The front assembly prints AS ONE PIECE (door on hinges, static
    # mushroom knob seated), laid on its broad face: contact 7872 mm2,
    # down 1 mm2 - the latch bridging is gone (was 52.5 mm2).
    ITEMS = {"bottom": (create_bottom, None), "top": (create_top, Rot(180, 0, 0)),
             "back": (create_back, Rot(0, 90, 0)), "left": (create_left, Rot(90, 0, 0)),
             "right": (create_right, Rot(90, 0, 0)), "leg": (create_leg, Rot(0, -90, 0)),
             "tube": (create_tube, None), "front_assy": (create_front_assembly, Rot(0, -90, 0)),
             "coals": (create_coals, None), "fire_plate": (create_fire_plate, Rot(0, -90, 0))}

    if select:
        alias = {"front": "front_assy"}
        names = [alias.get(n, n) for n in select]
        unknown = [n for n in names if n not in ITEMS]
        if unknown:
            sys.exit(f"unknown part(s) {unknown}; listed: {list(ITEMS)}")
        missing = [n for n in names if n not in SUBSET_BED]
        if missing:
            sys.exit(f"no gated subset position for {missing}; listed: {list(SUBSET_BED)}")
        ITEMS = {n: ITEMS[n] for n in names}

    orient = {}
    cache = {}
    for n, (maker, rot) in ITEMS.items():
        part = maker()
        if select:
            orient[n] = _orientation_gate(n, part, rot)
        cache[n] = _flat(part, rot)
    for n, (_, w, d, h) in cache.items():
        print(f"{n:8s} print-flat footprint {w:7.2f} x {d:7.2f}  h {h:7.2f}")
    usable = (BED - 2 * MARGIN) ** 2
    budget = sum(w * d for _, w, d, _ in cache.values())
    print(f"area budget: {budget:.0f} mm2 footprints against {usable:.0f} mm2 usable")

    if select:
        # single-part subset beds CENTER the part in the bed (standing
        # user rule); multi-part subsets keep their gated positions
        if len(ITEMS) == 1:
            n = next(iter(ITEMS))
            _, w, d, _ = cache[n]
            bed_lists = {"A4": [(n, (BED - w) / 2, (BED - d) / 2)]}
        else:
            bed_lists = {"A4": [(n, x, y) for n, (x, y) in SUBSET_BED.items() if n in ITEMS]}
    else:
        bed_lists = {
            "A": [("bottom", 8, 8), ("top", 8, 116.9),
                  ("leg", 153.8, 8), ("leg", 174.2, 8), ("leg", 194.6, 8), ("leg", 215, 8),
                  ("tube", 160, 168)],
            "B": [("back", 8, 8), ("right", 105.5, 8), ("left", 8, 105),
                  ("front_assy", 150.5, 105)],
        }

    for tag, bed in bed_lists.items():
        rects = []
        for n, x, y in bed:
            _, w, d, _ = cache[n]
            assert x + w <= LIM + 0.01 and y + d <= LIM + 0.01, (tag, n)
            rects.append((x, y, x + w, y + d, n))
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                a, b = rects[i], rects[j]
                assert not (a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]), (tag, a, b)
    print("layout checks: bounds OK, no footprint overlap")

    beds = {}
    for tag, bed in bed_lists.items():
        parts = []
        for n, x, y in bed:
            p, w, d, h = cache[n]
            parts.append(Pos(x, y, 0) * p)
            print(f"bed {tag}: {n:11s} ({x:6.1f},{y:6.1f})  {w:6.1f}x{d:6.1f}  h {h:5.2f}")
        c = Compound(label=f"bed{tag}", children=parts)
        # expected solids: every item contributes its own solid count
        # (the front assembly is one item with 2 solids: frame+door)
        expected = sum(len(cache[n][0].solids()) for n, _, _ in bed)
        assert len(c.solids()) == expected, (tag, len(c.solids()), expected)
        beds[tag] = c

    for tag in beds:
        export_stl(beds[tag], os.path.join(out, f"plate_{tag}.stl"))
    layout_file = "plate_a4_layout.json" if select else "plate_layout.json"
    json.dump({tag: [{"n": n, "x": x, "y": y} for n, x, y in bed]
               for tag, bed in bed_lists.items()},
              open(os.path.join(out, layout_file), "w"), indent=1)
    saved = ", ".join([f"plate_{t}.stl" for t in beds] + [layout_file])
    if select:
        json.dump(orient, open(os.path.join(out, "plate_a4_orient.json"), "w"), indent=1)
        saved += ", plate_a4_orient.json"
    print(f"saved {saved}")

    colors = {"bottom": "#4c6ef5", "top": "#40c057", "tube": "#fab005", "leg": "#e8590c",
              "back": "#7048e8", "left": "#0ca678", "right": "#f76707",
              "front_assy": "#20c997", "coals": "#ffd43b", "fire_plate": "#e03131"}
    k = len(bed_lists)
    fig, axs = plt.subplots(1, k, figsize=(5.6 * k, 5.6), dpi=125, squeeze=False)
    for ax, tag in zip(axs[0], bed_lists):
        bed = bed_lists[tag]
        ax.add_patch(plt.Rectangle((0, 0), BED, BED, fill=False, lw=2, ec='#333'))
        ax.add_patch(plt.Rectangle((MARGIN, MARGIN), BED - 2 * MARGIN, BED - 2 * MARGIN,
                                   fill=False, lw=1, ls=':', ec='#999'))
        for n, x, y in bed:
            _, w, d, _ = cache[n]
            ax.add_patch(plt.Rectangle((x, y), w, d, fc=colors[n], alpha=0.75, lw=1, ec='#222'))
            ax.text(x + w / 2, y + d / 2, n, ha="center", va="center", fontsize=8,
                    color="white", weight="bold")
        ax.set_xlim(-6, BED + 6); ax.set_ylim(-6, BED + 6)
        ax.set_aspect("equal")
        ax.set_title(f"bed {tag} - 250x250, usable 234x234", fontsize=10)
        ax.set_xlabel("x, mm"); ax.set_ylabel("y, mm")
    plt.tight_layout()
    layout_png = "plate_A4_layout.png" if select else "beds_layout.png"
    plt.savefig(os.path.join(out, layout_png), bbox_inches="tight")
    plt.close()
    print(f"saved {layout_png}")

    # iso + right hidden-line views of the populated beds (true projections)
    def edge_pts(e, n=80):
        return np.array([(p.X, p.Y) for p in e.positions(np.linspace(0, 1, n))])
    iso_kw = dict(viewport_origin=(280, -230, 230), viewport_up=(0, 0, 1))
    right_kw = dict(viewport_origin=(320, 0, 0), viewport_up=(0, 0, 1))
    panels = ([("iso", t, iso_kw) for t in bed_lists] +
              [("right", t, right_kw) for t in bed_lists])
    fig, axs = plt.subplots(2, k, figsize=(6 * k, 11), dpi=120, squeeze=False)
    for ax, (view, tag, kw) in zip(axs.flat, panels):
        vis, hid = beds[tag].project_to_viewport(look_at=None, **kw)
        for e in vis:
            pts = edge_pts(e); ax.plot(pts[:, 0], pts[:, 1], color='#2f333b', lw=1.3)
        for e in hid:
            pts = edge_pts(e); ax.plot(pts[:, 0], pts[:, 1], color='#a8adb5', lw=0.5, ls='--')
        ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title(f"{tag} {view}", fontsize=10)
    plt.tight_layout()
    iso_png = "plate_A4_iso_right.png" if select else "beds_iso_right.png"
    plt.savefig(os.path.join(out, iso_png), bbox_inches="tight")
    plt.close()
    print(f"saved {iso_png}")

    return beds

if __name__ == "__main__":
    build_plates(select=sys.argv[1:] or None)
