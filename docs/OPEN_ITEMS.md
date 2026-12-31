# Open items

Ordered by what blocks the most.

## Blocks the whole laptop

1. **The processor does not exist.** The four dies are RTL and specifications at different stages. Together they
   are 2,320-2,888 mm2 of N2-class silicon by the die repositories' own estimates, two of them near the largest size a
   single exposure can make. This is data-centre-class silicon, and will cost accordingly.
   *Next step:* synthesise each die and replace the power assumptions here with real ones.
2. **No screen, USB or low-speed I/O.** None of the BriansBonerCores, BriansArch, BriansSupercompute or
   BriansChip repositories contains a display output, USB, I2C or SPI. The laptop assumes a separate display
   controller and I/O hub over PCIe, and no suitable display part has been identified.
   *Next step:* decide between a small companion chip and adding a display engine to BriansArch.
3. **PCIe lanes.** The package must let two x16 links split into x8 and bring the freed lanes out (see
   [BOARD.md](BOARD.md)). *Next step:* change PACKAGE.md in BriansBonerCores.
4. **LPDDR5X and power gating.** The mobile tier needs LPDDR5X controllers and on/off control for each
   die, core cluster and L3 slice. The CPU die document describes the memory port for either type; the controller itself is not there.
5. **Linux on the 256-core die.** The BriansBonerCores device tree describes an `rv64ima` core. Desktop Linux
   distributions for RISC-V expect floating point and compressed instructions (RV64GC). The BriansRISCV
   repository has them; they need to be carried into the 256-core die.

## Can start now, without the processor

6. **Cooling mock-up.** Heater block in place of the package, real chamber, fins and fans. Measure airflow, underside
   temperature and noise. Noise has not been estimated.
7. **Battery sample.** Confirm 99.5 Wh fits the bay, which has almost no spare room.
8. **Power board.** USB-C input, charger and battery on a bench board.
9. **Embedded-controller firmware**, on a development board.
10. **Case CAD**, from the positions in `spec/laptop.json`.

## Needed before selling one

11. Electrical safety (IEC 62368-1), battery safety (IEC 62133-2) and transport (UN 38.3), radio and
    emissions approval (FCC and CE), and USB-IF certification. Use a test laboratory.
12. Cost. The parts list has no prices, because the processor has none and memory prices move quickly.

## Weakest numbers

The per-use watts in `spec/laptop.json` (for example 1.8 W for eight active CPU cores) are targets with nothing
measured behind them, and battery life follows directly from them.
