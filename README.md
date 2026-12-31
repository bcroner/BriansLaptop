# BriansLaptop

A 16-inch laptop with eight processor dies in two packages: the low-power (mobile) tier of
[BriansBonerCores](https://github.com/bcroner/BriansBonerCores), and the CPU and graphics package from
[BriansChip](https://github.com/bcroner/BriansChip). 256 GB of memory and 16 TB of storage, every module of it replaceable.

**Status: hardware specification v0.3.** The design closes on paper, and the eight dies work together in
simulation. It cannot be built yet: none of them has been manufactured, and the graphics die's design is still far too
slow to drive the screen. [Open items](docs/OPEN_ITEMS.md) lists what is missing.

| | |
|---|---|
| Package 1 | BriansRISCV-256, BriansAGIOptimizer, BriansSupercompute and BriansArch |
| Package 2 | 2 BriansOmnibus CPUs and 2 BWGFGPU graphics dies, the only ones that drive screens |
| Memory | 256 GB LPDDR5X: one 32 GB LPCAMM2 module per die, eight in all |
| Storage | 16 TB: one 4 TB M.2 2280 drive per package 1 die |
| Power, both packages | 60 W sustained, 90 W in bursts |
| Display | 16.0 in, 2560 x 1600, 120 Hz IPS |
| Battery | 99.5 Wh, legal to fly with |
| Battery life (estimated) | 11.3 h web and documents, 5.1 h 3D graphics, 1.9 h 3SAT solving |
| Charging | USB-C, 180 W |
| Size (estimated) | 356 x 279 x 19.9 mm, about 2.7 kg |

![Board layout](docs/layout.svg)

## Contents

- [docs/SPEC.md](docs/SPEC.md): the specification
- [docs/BOARD.md](docs/BOARD.md): board, power tree, PCIe lanes, cooling and case
- [docs/RESULTS.md](docs/RESULTS.md): calculated power, heat, battery life and margins (generated)
- [docs/CHANGES.md](docs/CHANGES.md): what changed from v0.1, and what was learned
- [docs/OPEN_ITEMS.md](docs/OPEN_ITEMS.md): what has to happen before one can be built
- [spec/laptop.json](spec/laptop.json): every number the design uses, and where it came from
- [spec/bom.csv](spec/bom.csv): parts list

## Changing the design

Python 3.8 or later, nothing to install. Edit `spec/laptop.json`, then:

```bash
python3 tools/laptop_calc.py --write   # recalculate, redraw the layout
python3 tools/laptop_calc.py --check   # fails if a design rule is broken
python3 -m unittest discover tests
```

Each input is marked `package-spec` (from the chip repositories), `design` (chosen here), `cited`
(has a source) or `assumed` (an estimate with a low and high value). Replace the assumed values
first as measurements arrive.

## License

GNU AGPL v3.0; see [LICENSE](LICENSE).
