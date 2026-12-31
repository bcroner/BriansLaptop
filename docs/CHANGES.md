# Changes

## v0.2: two packages, eight dies

| | v0.1 | v0.2 |
|---|---|---|
| Processor | 1 package, 4 dies | 2 packages, 8 dies |
| Memory | 4 modules of 64 GB | 8 modules of 32 GB, same 256 GB, twice the bandwidth |
| Screens driven by | a display controller nobody makes | the two BWGFGPU dies, through HDMI-class bridge chips |
| Built-in screen | 30-bit colour | 24-bit colour, what BWGFGPU puts out |
| Power budget | 60 W sustained | the same 60 W, shared by both packages |
| Web and documents | 10.8 h | 9.8 h |
| Size | 356 x 250 x 19.9 mm, 2.47 kg | 356 x 279 x 19.9 mm, 2.71 kg |

Lessons:

- **A feature's place in the chip decides what must stay awake.** Moving the screen to package 2 closed v0.1's
  biggest missing part, but puts two dies in the path of every pixel update.
- **More dies do not mean more speed at a fixed power.** Every full-speed link and module together would now need 111 W of a 60 W budget
  (65 W in v0.1). What the second package adds is graphics, not headroom.
- **Eight modules fit only by making the base deeper.** There was no unused area in v0.1: fans, modules and battery already touched.
- **Check the screen against the output that drives it.** BWGFGPU sends one pixel per clock, so refresh rate is capped
  by its pixel clock. 165 Hz at this resolution would not fit; a design rule now checks it.

## v0.1: first specification

One BriansBonerCores mobile package in a 16-inch case.
