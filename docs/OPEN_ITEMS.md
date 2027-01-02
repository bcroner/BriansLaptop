# Open items

Ordered by what blocks the most.

## Blocks the whole laptop

1. **The processors do not exist.** The eight dies are RTL and specifications at different stages. Package 1's are
   2,320-2,888 mm2 of N2-class silicon by the die repositories' own estimates, two of them near the largest size a
   single exposure can make. This is data-centre-class silicon, and will cost accordingly. Package 2's dies have
   been through synthesis: about 24 mm2 each, nearly all of it memory and PCIe interfaces.
   *Next step:* synthesise package 1's dies the same way.
2. **At its slow corner the graphics die drives the built-in screen at about 83 Hz, not 120.** Placed whole on an open 7 nm
   library, BWGFGPU reaches 539 MHz at a typical corner (541 needed: on target, nothing spare) and 375 MHz at the slow corner
   with regular cells. The shader core rebuilt in the fastest cells matched its typical speed at the slow corner; the rasteriser
   and ray tracer were not tried, and those cells leak far more. Not in these numbers: a real 2 MB memory (a stand-in was used),
   global and detailed routing of the whole GPU, and its paths to the outside, two of which miss.
   An external 4K screen at 60 Hz needs 594 MHz: 2560 x 1440 at 60 Hz or 4K at 30 Hz until BWGFGPU reaches that.
   *Next step, one of:* the fastest cells in the two large blocks (and their leakage into the battery figures); a second clock for
   memory reads and deeper steps in the ray tracer; or a 90 Hz panel.
   *Closed since v0.5:* the GPU as one piece and the slow corner, both measured.
   *Closed since v0.2:* the package link moved to the CPU die, so a screen keeps three dies awake, not four.
3. **No USB or low-speed I/O.** None of the chip repositories contains USB, I2C or SPI. The laptop assumes a separate
   I/O hub over PCIe. *Closed since v0.1:* BWGFGPU drives the screens, so no display controller has to be found.
4. **PCIe lanes.** Package 1 must let two x16 links split into x8 and bring the freed lanes out (see
   [BOARD.md](BOARD.md)). *Next step:* change PACKAGE.md in BriansBonerCores.
5. **Real links between dies.** In RTL each link is a delay line standing in for PCIe or UCIe, and package 2's dies wait for each
   request to be answered before sending the next. That is far below what x8 can carry.
6. **LPDDR5X and power gating.** The mobile tier needs LPDDR5X controllers and on/off control for each
   die, core cluster and L3 slice. The CPU die document describes the memory port for either type; the controller itself is not there.
7. **Linux.** *Mostly closed since v0.1:* the CPU die now has floating point and compressed instructions (RV64GC), and
   BriansBonerCores boots multi-core Linux on its RTL to a shell. Linux still needs drivers for the BWGFGPU displays
   and the link to package 2.

## Can start now, without the processor

8. **Cooling mock-up.** Heater blocks in place of both packages, real chamber, fins and fans. Measure airflow, underside
   temperature and noise. Noise has not been estimated.
9. **Battery sample.** Confirm 99.5 Wh fits the bay, which has almost no spare room.
10. **Power board.** USB-C input, charger and battery on a bench board.
11. **Embedded-controller firmware**, on a development board.
12. **Case CAD**, from the positions in `spec/laptop.json`.

## Needed before selling one

13. Electrical safety (IEC 62368-1), battery safety (IEC 62133-2) and transport (UN 38.3), radio and
    emissions approval (FCC and CE), and USB-IF certification. Use a test laboratory.
14. Cost. The parts list has no prices, because the processor has none and memory prices move quickly.

## Weakest numbers

Package 2's logic power is now measured activity on synthesised gates, scaled to N2. It does not count the extra switching inside
long unpipelined paths, and assumes the clock problem above is fixed.

For package 1, the per-use watts in `spec/laptop.json` (for example 1.8 W for eight active CPU cores) are targets with nothing
measured behind them, and battery life follows directly from them.
