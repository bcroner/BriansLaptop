# Board, power, cooling and case

![Layout](layout.svg)

Positions are in `spec/laptop.json` in millimetres from the hinge-side left corner.

## Placement

- Package 1 sits in the middle, near the back edge, and package 2 right in front of it, 4 mm away, so the link between them is
  short. Both lids face down, onto one vapour chamber.
- Package 1's memory modules stand two on each side of it. Package pinout should
  put the AGI and CPU dies on the left and BriansArch and BriansSupercompute on the right.
- Package 2's modules lie two on each side: BriansOmnibus on the left, BWGFGPU on the right, next to the screen bridges.
- Drives lie in one row in front of package 2, battery and palm rest in front of them.
- Memory, drives, battery and fans are all reachable from below.

## PCIe lanes

PACKAGE.md uses all 52 lanes of every package 1 die: three x16 links and one drive. Nothing is left for
package 2, USB or Wi-Fi. The laptop therefore runs three links at x8: the CPU die's to BriansSupercompute and to BriansArch,
and the one between those two. A 3SAT job sends a small problem and returns a small answer, and BriansArch keeps its
full link to the AGI die. On the CPU die the freed lanes become the link to package 2, the I/O hub and Wi-Fi. Package 2 dies get 32 lanes each, a choice made here.

| Die | Links to other dies | Drive | Laptop devices | Lanes used |
|---|---|---|---|---|
| BriansRISCV-256 | AGI x16, Arch **x8**, Supercompute **x8**, package 2 **x8** | x4 | I/O hub x4, Wi-Fi x1 | 49 |
| BriansAGIOptimizer | CPU x16, Arch x16, Supercompute x16 | x4 | none | 52 |
| BriansArch | CPU **x8**, AGI x16, Supercompute **x8** | x4 | none | 36 |
| BriansSupercompute | AGI x16, CPU **x8**, Arch **x8** | x4 | none | 36 |
| BriansOmnibus 0 | 3 x8 in package 2, package 1 **x8** | none | none | 32 |
| BriansOmnibus 1 | 3 x8 in package 2 | none | none | 24 |
| BWGFGPU 0 | 3 x8 in package 2 | none | built-in screen (TMDS, not PCIe) | 24 |
| BWGFGPU 1 | 3 x8 in package 2 | none | external screen (TMDS, not PCIe) | 24 |

This needs a change in BriansBonerCores: those x16 ports must split into x8 or smaller, and the
freed lanes must reach package pins.

The x8 link between packages carries about 60 GB/s each way. A full-screen frame is 16 MB, so sending every frame of video
from BriansArch to BWGFGPU at 120 Hz takes about 2 GB/s of it.

## Power tree

```
USB-C (either side, up to 36 V 5 A) --> charger --+--> system rail, 12-17.4 V
4-cell battery, 15.5 V nominal -------------------+        |
      +--------------+--------------+--------------+-------+------+
      |              |              |              |              |
  AGI core       CPU core       Arch core     Supercompute    5 V, 3.3 V, 1.8 V,
  5 phases       5 phases       5 phases      core, 5 ph.     memory and PHY rails
```

- Package 2 adds four rails of 1 phase, in two strips beside it.
- Each core rail switches off completely. A package 1 rail is sized for one die taking 85% of a 90 W burst: 128 A at 0.6 V.
  A package 2 rail is sized for 10 W: 17 A.
- The embedded controller runs from an always-on 3.3 V rail and starts the CPU die first.
- Order: always-on, 5 V and 3.3 V, memory, CPU PHYs, CPU core, reset release. The CPU die then starts the
  others on demand; BriansOmnibus 0 and BWGFGPU 0 come first, because the screen needs them.
- If the charger is removed under load, a hardware signal cuts the packages to 60 W without waiting for software.

## Cooling

One vapour chamber covers both packages and runs along the hinge edge, over package 1's regulators, to a fin
stack at each rear corner. It does not cover the memory modules, which occupy the same height. Two 78 mm fans push
air out at the back.

| Path at 60 W, 25 C room | Temperature |
|---|---|
| Air drawn in | 28 C |
| Vapour chamber | 50 C |
| Hottest die (a 14 mm2 BriansOmnibus at its 10 W cap) | 74 C |
| Underside | 43 C |

Three things make this uncertain. Package 2's heat must cross package 1's to reach the fins. The chamber narrows to about 19 mm along the hinge edge, where each side
carries half of the heat. Fan airflow is also assumed, and it is the assumption with the largest effect on
sustained power. Build a heater mock-up of all three before the mainboard.

## Case

- Aluminium base, deck and lid, 356 x 279 mm. Base 15.2 mm, lid 4.7 mm. The hinge sits 29 mm in from the
  back edge, over the fins and fans, so the lid stays 356 x 250 mm.
- Smaller than a current 16-inch gaming laptop, the Alienware 16 Area-51 at 365 x 290 x 28.5 mm (S12).
- The fans set the base thickness; every other stack has 0.5 mm or more to spare.
- The battery bay is 288 x 96 x 8 mm plus 1 mm for swelling. It holds 99.5 Wh at 450 Wh/L with
  almost nothing to spare; at 400 Wh/L it would hold 88 Wh.
