# Changes

## v0.6: the graphics die as a whole, at its slow corner

| | v0.5 | v0.6 |
|---|---|---|
| What was timed | three blocks, each alone | the whole GPU: those blocks, a stand-in memory and the rest, placed together |
| Typical corner | 573 MHz (slowest block) | 539 MHz (541 needed) |
| Slow corner, regular cells | not measured | 375 MHz: the built-in screen at about 83 Hz |
| Sizes, battery life, power | | unchanged |

Lessons:

- **v0.5's "6% spare" was at a typical corner.** The slow corner is 1.44 times slower. The spec now quotes the slow corner.
- **The whole is slower than its parts.** Blocks that met the clock alone were late on reset and settings that cross a millimetre;
  each now keeps its own copy.
- **Where things sit matters as much as what they are.** Moving the shader cores under the memory's pins recovered 0.24 ns.

## v0.5: the graphics die's clock, with wires

| | v0.4 | v0.5 |
|---|---|---|
| BWGFGPU's highest clock | 671 MHz, cell delays only | 573 MHz, placed and globally routed (541 needed) |
| Spare | 19% for everything not counted | 6% for detailed routing, wires between blocks, slow corner |
| Clocks to draw, against the GPU before rework | 8-19% more | 21-43% more |
| External screen | 4K at 60 Hz | 2560 x 1440 at 60 Hz or 4K at 30 Hz for now: 4K at 60 Hz needs 594 MHz |
| Sizes, battery life, power | | unchanged |

Lessons:

- **Cells-only timing was wrong by a third to a half.** With wires the rasteriser and ray tracer missed by 0.5-0.7 ns. The 19%
  v0.4 allowed for wires was not enough; the blocks had to be reworked.
- **The worst paths were control, not arithmetic.** One start wire to 5,800 registers cost more than any multiplier.
- **A pass within the noise is not a pass.** The same block moved 200 ps between runs; it was reworked until the margin was larger.

## v0.4: the graphics die can reach its screen clock

| | v0.3 | v0.4 |
|---|---|---|
| BWGFGPU's highest clock, cell delays only | 8 MHz | 671 MHz (541 needed) |
| BWGFGPU logic | 0.49 mm2 | 0.11 mm2: 86 large dividers became small ones that take many clocks |
| BriansOmnibus | `pipelined-fpu` | `omnibus-linux-pmp-timing`: memory protection, shorter paths; slowest block now its interrupt controller, 487 MHz |
| Package 2 dies, battery life, power | | unchanged: the dies are nearly all interfaces |

Lessons:

- **Keep a bit-exact record before rewriting arithmetic.** 27 pictures from the old rasteriser were stored as checksums; the new
  one matches all of them, and a deliberately wrong step changed 25.
- **A test can pass because the design checks too little.** The newest BriansOmnibus enforces memory protection; a test that
  turned paging on without granting memory had passed on the older core and failed on this one.
- **A clean merge is not a correct one.** The new BriansOmnibus blocks assumed 4 GB of memory where these dies have 32 GB. Nothing
  conflicted; the assumption had to be looked for.
- **Count multipliers in timing.** The v0.3 estimate left them out and made the shader cores look faster (170 MHz) than they were (150).

## v0.3: package link on the CPU die, package 2 measured

| | v0.2 | v0.3 |
|---|---|---|
| Package link ends at | BriansArch | BriansRISCV-256 |
| Dies awake for a web page | 4 | 3 |
| Package 2 dies, total | 220-540 mm2, guessed | 60-151 mm2, from synthesis |
| Each graphics die drawing | 12 W, guessed | 0.3 W: 0.05 W from synthesis, and room for screen output and uncounted switching |
| Web and documents | 9.8 h | 11.3 h: 0.4 h from the move, the rest from replacing guesses |
| 3D graphics | 1.8 h | 5.1 h |

Lessons:

- **Low power here means little graphics.** BWGFGPU has eight small shader cores, so it draws little power because it does
  little work: at most tens of billions of operations a second, where laptop graphics today do trillions. The power budget
  has room for a far larger one.
- **Four small dies are mostly interfaces.** Each package 2 die is about 24 mm2, of which its processor is about 1 mm2 or less. Joining
  them into fewer dies would save most of the silicon.
- **Synthesise early.** Every simulation passed while the rasteriser was about 70 times too slow for its screen. One synthesis run showed it.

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
