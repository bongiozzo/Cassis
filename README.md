# Cassis — a printed tent-stove lamp

A decorative winter-tent stove lamp — and a personal tutorial in 3D
modeling. The product ships a cozy glow; the real outcome is the
lesson, crystallized into two published agent skills:
[build123d-modeling](https://github.com/shared-goals/build123d-modeling)
and [kobra-s1-printing](https://github.com/shared-goals/kobra-s1-printing).

**Edition 1 — FreeCAD** (modeled by hand, the author driving every
sketch):

![printed and assembled Cassis](pic/cassis.gif)

**Edition 2 — Искра** ("spark" in Russian), a year later: modeled and
printed purely by an agent running the skills. Not one 3D program was
opened during its creation:

![Искра — the agent-built edition, printed and lit](pic/iskra.jpg)

## The idea

As a first experience, I decided to design a decorative lamp in the
form of a winter tent stove. I'm new to 3D modeling, so the goal of the
project is to try, feel, and understand different modeling techniques —
not to ship a product.

![proto1](pic/proto1.png)

*These photos were used as inspiration*

![proto2](pic/proto2.png)

The design is elementary and easily imagined even without modeling
experience: a bottom carrying the battery and light block, a matching
top with a chimney hole, solid side walls, the most interesting front
with a door, the pipe and 4 identical legs. Interchangeable translucent
parts inside create different lighting effects — stained glass and
lithophanes via [HueForge](https://shop.thehueforge.com/pages/examples),
for instance.

## Approaches tried

| # | Approach | Verdict |
|---|---|---|
| 1 | [Blender](cassis.blend) — where the prototype started | wrong tool for parametric CAD — still a very good (almost perfect) example of open-source software, just not this |
| 2 | [FreeCAD](HISTORY.md#freecad) — a full parametric build, spreadsheet-driven | worked end to end, but the techniques turned heavy: unreadable sketches and a list of open questions — [the full story in HISTORY.md](HISTORY.md#freecad) |
| 3 | [OpenSCAD](HISTORY.md#openscad-and-alternatives) — a sideshow attempt | narrow dialect, slow kernel, dated editor — passed by in an evening |
| 4 | [build123d](HISTORY.md#seems-that-build123d-is-my-cad-modeling-approach) — modeling in code | the approach that clicked: dry, beautiful algebra mode, tiny code, no UI to fight |
| 5 | **build123d + agent skills** — the current method | the agent models, the author approves each step; the discipline became the shared-goals skills this repo is the worked example of |

## The pipeline today

The project lives as one parametric module:
[build123d/cassis.py](build123d/cassis.py). Read top-down: hardware
constants (caliper-anchored, never scaled) → master size with a
blueprint scale → ratio tolerances → pure `create_*()` builders →
assembly → plate layout. The FreeCAD spreadsheet became named constants
with one-line source comments; every printed round corrected a
calibrated constant — from hole shrink to the flame-dither cover discs
that turn the LED puck light into a flicker.

The measuring-and-gates discipline and the print pipeline live in the
skills, so this repo stays about the lamp. Worked examples of both, on
real parts of this project:

- [build123d-modeling: worked example](https://github.com/shared-goals/build123d-modeling/blob/main/docs/worked-example.md)
- [kobra-s1-printing: worked example](https://github.com/shared-goals/kobra-s1-printing/blob/main/docs/worked-example.md)

Printer control goes through [mcp-raker](https://github.com/lexfrei/mcp-raker),
a stdio MCP server over the Moonraker API. No STL or gcode is stored
here — what is printed is regenerable from this source.

## History

The full chronicle — the Blender prototype, the FreeCAD era
(spreadsheet, naming, master sketches, SubShapeBinder, the open
questions list), the OpenSCAD detour and the switch to build123d —
lives in [HISTORY.md](HISTORY.md).
