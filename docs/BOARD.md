# Board, power, cooling and case

![Layout](layout.svg)

Positions are in `spec/laptop.json` in millimetres from the hinge-side left corner.

## Placement

- The package sits in the middle, near the hinge. Its lid faces down, onto the vapour chamber.
- Memory modules stand two on each side of it, next to the edge their die uses. Package pinout should
  put the AGI and CPU dies on the left and BriansArch and BriansSupercompute on the right.
- Drives lie in one row in front of the package, battery and palm rest in front of them.
- Memory, drives, battery and fans are all reachable from below.

## PCIe lanes

PACKAGE.md uses all 52 lanes of every die: three x16 links and one drive. Nothing is left for a
screen, USB or Wi-Fi. The laptop therefore runs two of the links to BriansSupercompute at x8.
Those are the ones to narrow because a 3SAT job sends a small problem and returns a small answer.

| Die | Links to other dies | Drive | Laptop devices | Used of 52 |
|---|---|---|---|---|
| BriansRISCV-256 | AGI x16, Arch x16, Supercompute **x8** | x4 | I/O hub x4, Wi-Fi x1 | 49 |
| BriansAGIOptimizer | CPU x16, Arch x16, Supercompute x16 | x4 | none | 52 |
| BriansArch | CPU x16, AGI x16, Supercompute **x8** | x4 | display controller x4 | 48 |
| BriansSupercompute | AGI x16, CPU **x8**, Arch **x8** | x4 | none | 36 |

This needs a change in BriansBonerCores: those x16 ports must split into x8 or smaller, and the
freed lanes must reach package pins.

The built-in screen needs 16.2 Gbit/s at 2560 x 1600, 120 Hz and 30-bit colour, so x4 at PCIe 4.0 (about
63 Gbit/s) carries it plus one 4K 120 Hz monitor.

## Power tree

```
USB-C (either side, up to 36 V 5 A) --> charger --+--> system rail, 12-17.4 V
4-cell battery, 15.5 V nominal -------------------+        |
      +--------------+--------------+--------------+-------+------+
      |              |              |              |              |
  AGI core       CPU core       Arch core     Supercompute    5 V, 3.3 V, 1.8 V,
  5 phases       5 phases       5 phases      core, 5 ph.     memory and PHY rails
```

- Each core rail switches off completely. Each is sized for one die taking 85% of a 90 W burst: 128 A at 0.6 V.
- The embedded controller runs from an always-on 3.3 V rail and starts the CPU die first.
- Order: always-on, 5 V and 3.3 V, memory, CPU PHYs, CPU core, reset release. The CPU die then starts the
  others on demand.
- If the charger is removed under load, a hardware signal cuts package power to 60 W without waiting for software.

## Cooling

One vapour chamber covers the package and runs along the hinge edge, over the regulators, to a fin
stack at each rear corner. It does not cover the memory modules, which occupy the same height. Two 78 mm fans push
air out at the back.

| Path at 60 W, 25 C room | Temperature |
|---|---|
| Air drawn in | 28 C |
| Vapour chamber | 50 C |
| Hottest die | 60 C |
| Underside | 43 C |

Two things make this uncertain. The chamber narrows to about 19 mm along the hinge edge, where each side
carries half of the heat. Fan airflow is also assumed, and it is the assumption with the largest effect on
sustained power. Build a heater mock-up of both before the mainboard.

## Case

- Aluminium base, deck and lid, 356 x 250 mm. Base 15.2 mm, lid 4.7 mm.
- The fans set the base thickness; every other stack has 0.5 mm or more to spare.
- The battery bay is 288 x 96 x 8 mm plus 1 mm for swelling. It holds 99.5 Wh at 450 Wh/L with
  almost nothing to spare; at 400 Wh/L it would hold 88 Wh.
