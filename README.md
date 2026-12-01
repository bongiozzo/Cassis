# Cassis – Decorative Lamp as Tent Camping Stove

## Contents

- [Goal](#goal)
- History of the modeling approach (FreeCAD era) —
  [FreeCAD](#freecad), [FreeCAD's Result](#freecads-result),
  [Remaining Questions](#remaining-questions),
  [OpenSCAD and Alternatives](#openscad-and-alternatives).
  *This story can be skipped if you only want the current state.*
- **Current build123d pipeline**: [Build123d is my approach](#seems-that-build123d-is-my-cad-modeling-approach) →
  [The lamp is just a hole in the floor](#the-lamp-is-just-a-hole-in-the-floor) →
  [The Pipeline Today](#the-pipeline-today)

## Goal

I'm new to 3D modeling, so the goal of this project is to try, feel, and understand different modeling techniques.

## Idea

As a first experience, I decided to design a decorative lamp in the form of a winter tent stove with the code name "Cassis".

![proto1](pic/proto1.png)

*These photos were used as inspiration*

![proto2](pic/proto2.png)

The design of the product is elementary and easily imagined even without modeling experience.
The bottom of the stove, to which the battery and light block are attached.
The top, which repeats the dimensions of the bottom, but differs only in the presence of a hole for the pipe.
Solid and identical side walls on the left and right.
The back wall and the most interesting front side with a door.
The pipe and 4 identical legs.

Interchangeable translucent parts are installed inside the stove to create different lighting effects.
For instance, [HueForge technology](https://shop.thehueforge.com/pages/examples) can be used for stained glass and lithophanes.

A block from another lamp will serve as the light source – sizes for the mount will be parameters of the project.
I used a block from [this lamp](https://www.ozon.ru/product/fonar-dekorativnyy-navigator-93-213-nsl-06-chernyy-plastik-steklo-na-batareykah-593821492/).

Looking ahead, this is the lamp that resulted:

*FreeCAD version of Cassis*

![cassis](pic/cassis.png)

*Printed and Assembled Cassis*

![cassis animated](pic/cassis.gif)

## FreeCAD

I must admit that the prototype was [initially built in Blender – cassis.blend](cassis.blend), but it was obvious that the tool was chosen incorrectly.
It is just a very good (almost perfect) example of open-source software in the 3D area.

Next step was about parametric CAD, and the open-source choice is obvious as well – FreeCAD.

When everything is done correctly, the solution turns out beautiful.
No repetitions – DRY (Don't Repeat Yourself).
The solution should be as simple and concise as possible – KISS (Keep It Simple, Stupid!).

Ideally, it should be possible to enter the main product parameters in an online form and get the finished parts for assembly.
Something similar to the [Gridfinity automatic model generator](https://gridfinity.perplexinglabs.com/).

> **Note.**
> FreeCAD's Python API could enable this scenario in theory.

I'd like to follow best practices of FreeCAD modeling, so I reviewed [tutorials in the Modeling Parts section](https://wiki.freecad.org/Tutorials).

I will start determining the dimensions and proportions starting from the bottom of the stove.

Where to define these parameters?

### Source

When designing information systems, it is important to ensure that all data is stored in a single source.
Obviously, the approach here should be the same.

> **Note.**
> The first thought was to use Google Sheets as a repository of reference information, where there were already sketches of product parameters.
> There is a familiar and rich functionality, and data is available through the REST API.
> However, the necessary FreeCAD integration was not found.
> Probably someone will develop such functionality later.

FreeCAD has its own [simple analogue of a spreadsheet](https://wiki.freecad.org/Spreadsheet_Workbench), in which you can write out all the parameters and link them with formulas.
I will use it, although I sorely miss the usual sorting, filtering, and basic formatting capabilities.

*Table with all parameters*

![ss](pic/ss.png)

### Approach

The most advanced modeling tool in FreeCAD is the [Part Design Workbench](https://wiki.freecad.org/PartDesign_Workbench).
I aimed to use it right away.
However, where it was sufficient to use simpler, preceding tools – I wanted to use them.

For this reason, I went through the lessons on the [Draft](https://wiki.freecad.org/Draft_Workbench) & [Part Workbench](https://wiki.freecad.org/Part_Workbench) tools.
However, when I tried to make a sketch as Draft or use modeling with the union and subtraction of primitives for this product – everything worked out, but it was clear that Sketches made it more elegant.

Therefore, I decided to do everything in the Part Design Workbench.
For each component, create a [separate body](https://wiki.freecad.org/PartDesign_Body) in the FreeCAD project structure – bottom, top, back, left, right, tube, leg.
The front component will be a [composite multi-body part](https://wiki.freecad.org/Std_Part).

### Assembly

In theory, you still need to create an [assembly](https://wiki.freecad.org/Assembly_Workbench) in which all components are combined.
Creating an assembly does not take long, although I am not sure if it will be useful here.

It will be possible to add 4 identical legs to the assembly, or somehow improve the connections of the parts in the future.

And you need to start drawing the main elements of the structure.

### Naming

From the very first sketch, it becomes clear that, despite the simplicity of the product, it will have about a hundred parameters and you need to somehow agree with yourself on the naming format of all values.
And despite the fact that FreeCAD generates names with a numeric suffix, it is better to name them yourself and meaningfully.

I decided to use the formatting format that is used in Python – all letters in the name are lowercase and "_" is used as a separator.
The prefix of each element means the used tool or the type of part:

- po_ - pocket;
- pa_ - pad;
- mt_ - multi transform;
- binder_

Next is the name of the part – door, top, tube.
And finally, a suffix with the parameter type:

- _x - value on the X axis, width
- _z - Z axis, height
- _y - Y axis, depth
- _t - thickness
- _r - radius
- _d - diameter
- _o - offset

There were about 70 parameters for the first project, and these rules were quite enough.

### Master Sketches

After completing the lesson on creating a [Sketch](https://wiki.freecad.org/Sketcher_Workbench), modeling with a reduction in the number of degrees of freedom resembles a game.
In which the inscription "Fully Constrained" means "Level Complete" :-)

> **Note.**
> I used the best practices for defining Constraints from the description, although I clearly need to thoroughly study the [80-page lecture](https://forum.freecad.org/viewtopic.php?f=36&t=30104).

*Master sketch for the bottom of the stove*

![master_bottom](pic/master_bottom.png)

### SubShapeBinder

Next, for each body, I have to create a [SubShapeBinder](https://wiki.freecad.org/PartDesign_SubShapeBinder), which, in turn, is created on the basis of the master sketch.
I hope I understood the main idea correctly.
Although I have not found from scratch a thorough and simple training lesson on the general approach to modeling products like this.

After the first transformations of the bottom, which are common with the top part, I defined the second SubShapeBinder.
In order to make a lid on its basis and without repetition.

> **Note.**
> Everything worked out, although I'm not sure if this is the optimal solution to the problem.

### Bindings, Positioning, and Displacement

Then everything went elementarily by analogy.
Until I got to drawing the hinges on the door.
Here the first difficulty arose with placing the Sketch – how is it better?
To the binder? To the face or to the plane?

I'm not happy with the way it turned out.
Created Z Attachment offset for the value of reference distance between midpoint of the front panel and door.
There were difficulties with the tool when mirroring.
And now the hinges break when you change the size of the width of the stove.
In addition, there is a persistent feeling that the drawings of the front wall and the door should be further separated.
Not sure how to do it best.

> **Note.**
> I would like to hear the opinion of experts on this matter.
> Too many parameters visually look ugly, and this should not be the case.

*Master sketch of the front wall*

![master_front](pic/master_front.png)

### Primitives

For modeling the latch, it seemed excessive to me to use the Part Design tools based on sketches.
With a cone primitive, which was subtracted from the door and added to the latch, the solution looked simpler.

> **Note.**
> Although I'm not sure and would like an outside opinion :/

## FreeCAD's Result

As a result, everything worked out.

[Cassis.FCStd](Cassis.FCStd) - FreeCAD project.

When changing the main parameter – the width of the stove, the entire project is recalculated.

This makes it possible to create such lamps in any size, for any LEDs.
Good, but..

## Remaining Questions...

- Some of the dimensions created in the table are probably not used – how to quickly check?
- Should I have increased the number of master Sketches in this case to simplify them?
- Is the use of SubShapeBinder justified in such scenarios and in such quantities?
- To temporarily hide some tool processing – I checked Suppressed (which does not work yet) and set the main parameter of the tool to 0 – is there a better way?
- Applying the Fillet tool as the final transformation step seriously slows down the work with the model.
  Seems I have to put Fillet after Tip feature.
  Can I somehow disable the calculation for drawing, but use it during export to STL?
- In the reference master drawings, which are used for external geometry in several parts, not all profiles are closed.
  But this does not correspond to best practices.
  Is this a normal exception to the rules or is it still unacceptable?
- I constantly renamed Origin to the name of the Body, so as not to get confused in the representations.
  Can I make the name of the Body coordinates use its name by default?

## What's Next?

- Answer the above questions and problems
- Try to implement the generation and export of parts using a Python script
- It would be interesting to generate a stained glass backlight pattern using AI

## OpenSCAD and Alternatives

I've solved the first problem from the questions' list above and used the [Python script](fc_unused.py) to determine unused variables.
But while I tried to answer the following questions and solve problems, I had to redraw sketches.
Very quickly these sketches became unreadable :-/

*Mess in sketches*

![fc_mess](pic/fc_mess.png)

While reading forums about similar problems, I wanted to try to model the same project using OpenSCAD.
The tutorial was very easy to understand and follow.
But even in the beginning, it is absolutely clear that:

- OpenSCAD dialect is a very narrow standard
- Kernel is quite slow and has serious limitations
- Code editor is far from being as comfortable and modern as VS Code

So, I continued to search and found the open source [Build123d framework](https://github.com/gumyr/build123d).

*Build123d – Modeling in code editor*

![build123d](pic/build123d.png)

## Seems that Build123d is my CAD modeling approach

Examples of completed modelings were impressive.
The code of Algebra mode was especially dry and beautiful to my taste.

The process of modeling from scratch after tutorials was easy.

[Resulting code is very small](build123d).
It's still not optimized, so I'm pretty sure that it can be much more elegant.
Modeling with Jupiter Notebook and OCP CAD Viewer is the best experience for me:

- It is impossible to get lost in an inconvenient user interface
- Algebra modeling mode is straightforward and simple
- Modeling can be done without a mouse, while laying on the couch with MacBook Air :-)

*Build123d in action*

![build123d animated](pic/build123d.gif)

## The lamp is just a hole in the floor

The Bambu LED Lamp Kit-001 puck (D59 x H8, 3 W, DC 5 V USB) sits in a simple
through hole in the bottom part - the part_top pattern applied to part_bottom:
base minus one circle, nothing else. The hole carries the published
0.1 mm interference, so the puck presses in with its face flush with the
interior floor and its body protruding ~1.6 mm below the plate; removal is a
push from below, and the kit's double-sided tape is the backup retention.
The cable curls down into free air under the plate - no printed channel.

Four printed prototypes taught the sequence: separate ring (v1-v3), press-fit
cup (v4), integrated socket boss (v5), and this: one subtracted circle (v6).
Every iteration was verified headless (single solid, designed-interference
fit, puck collision checks) and corrected from real printed-part feedback.

## The Pipeline Today

After two printed editions the project lives as one parametric module:
[build123d/cassis.py](build123d/cassis.py). Read top-down:
hardware constants (caliper-anchored, never scaled), master size with a
blueprint scale, tolerance as a ratio of the master size, then pure
`create_*()` builders, the assembly, and the plate layout. The FreeCAD
table became named constants with one-line source comments; every
parameter keeps the trace from what was measured to what is modeled.

Facts established by printed rounds (PETG, Anycubic Kobra S1):

- The Edition 91 walls print at 0.8 mm per the manufacturer Design Guide.
- The LED pocket CAD diameter 60.83 mm prints at 60.69 mm over a
  59.47 mm puck - hole shrink is now a named constant, calibrated on
  two caliper passes.
- The printed door latch kept snapping its small cone shoe; the front
  now closes on a static mushroom knob fused into the door face.
- Inside sits the light choreography: a red "fire plate" with a
  word-ladder engraving over the puck, plus a "coals" cover disc whose
  dome relief varies randomly-but-deterministically (seeded) between
  0.4 and 0.8 mm to dither the puck light into a flicker.
- Plates follow a show-before-print gate: orientation probes (bed
  contact vs down-facing area), bounds/overlap asserts, and a
  picture before anything is started. Reprints run a subset bed:
  `python cassis.py bottom top front`.

The measuring-and-gates discipline and the print pipeline crystallized
into two skills, published under the shared-goals org -
[`build123d-modeling`](https://github.com/shared-goals/build123d-modeling)
(constants with sources, docs-first modeling, headless verification) and
[`kobra-s1-printing`](https://github.com/shared-goals/kobra-s1-printing)
(slicing with vendor presets, gated bed layouts, printer drive) - they
carry the reusable rules so this repo stays about the lamp.

Printer control goes through [mcp-raker](https://github.com/lexfrei/mcp-raker),
a stdio MCP server over the Moonraker API: upload, start and status run
as tool calls, the watchdog is a background poll. The gcode itself is
always generated from source in this repo - no STL or gcode is stored
here, what is printed is regenerable.
