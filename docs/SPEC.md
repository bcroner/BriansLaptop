# BriansLaptop specification v0.1

Calculated values come from [RESULTS.md](RESULTS.md). Source numbers (S1 and so on) are listed at the end.

## 1. Processor

One BriansBonerCores mobile package, as defined in
[PACKAGE.md](https://github.com/bcroner/BriansBonerCores/blob/main/docs/PACKAGE.md).

| Die | Job in the laptop | When it is on |
|---|---|---|
| BriansRISCV-256 | Boots Linux, runs applications | Always; normally 8 of 256 cores |
| BriansArch, 256 groups | Draws the desktop, plays video, runs AGSI programs | Whenever the screen is on |
| BriansAGIOptimizer | Assistant (RZNAI_AGI) | On request |
| BriansSupercompute | 3SAT solving | On request |

Package power is 60 W sustained, the top of the 30-60 W range PACKAGE.md gives laptops, and 90 W in
bursts. That figure covers the dies, their links and the memory.

**The four dies cannot all run flat out.** Moving data at full speed over all six links and all four
memory modules would use about 65 W by itself, more than the whole budget. So:

1. The power manager gives one die at a time the large share, up to 85% of a burst.
2. Links sleep (PCIe L1) when idle and train only as wide and as fast as the traffic needs.
3. L3 is powered in slices. Web use keeps 256 MiB on; the assistant turns on the AGI die's full 2.5 GiB.

## 2. Memory

Four LPCAMM2 modules, one per die, 64 GB each. An LPCAMM2 module is four LPDDR5X packages on a
128-bit bus (S2), and a 64 GB module is therefore exactly the "4 x 16 GB per die" in PACKAGE.md.
Compared with soldering 16 packages, the modules can be replaced and upgraded.

At 8,533 MT/s (S1) each die gets 137 GB/s. Faster 9,600 MT/s modules exist; the longest route here,
to the outer modules, needs signal simulation before promising that.

## 3. Storage

Four M.2 2280 NVMe drives, 4 TB each, PCIe 4.0 x4, one wired to each die. M.2 is used instead of
soldered BGA drives because the BGA parts found stop at 1 TB (S8). Drives must idle at 5 mW in L1.2 (S7):
four that idle at 1 W would cut web-use battery life by about a third.

## 4. Display

16.0 inch, 16:10, 2560 x 1600, 48-120 Hz variable refresh, 500 nits, IPS. IPS was chosen over OLED for battery
life: one 2026 16-inch laptop tested with both ran 26.6 hours with IPS and 10.3 with OLED (S9).

## 5. Battery and charging

- 99.5 Wh, 4 cells in series. Airlines accept up to 100 Wh without approval (S4).
- Charges at up to 65 W while the laptop runs at full load, which takes a 180 W USB PD 3.1 charger at
  36 V, 5 A (S6). Smaller USB-C chargers work; the laptop then charges slower or limits its speed.
- Charging stops at 80% by default to extend battery life; the owner can turn this off.

## 6. Ports and radios

| Left | Right |
|---|---|
| USB4 (USB-C) with charging and DisplayPort | USB4 (USB-C) with charging and DisplayPort |
| USB-A 10 Gbit/s | USB-A 10 Gbit/s |
| 3.5 mm audio | SD card |

Wi-Fi and Bluetooth on one soldered M.2 1216 module, chosen for a driver already in mainline Linux.
Camera with a physical shutter; a hardware switch cuts the microphones.

## 7. Heat limits

- Underside at or below 48 C, the IEC 62368-1 limit for contact longer than a minute (S5).
- Any die at or below 95 C.

The underside reaches its limit first. Full power is available up to about 29 C room temperature;
above that the laptop slows down (about 40 W at 35 C). The embedded controller enforces this from a
sensor on the bottom shell, without relying on Linux.

## 8. Software

- Linux on the BriansRISCV-256 die; the other three appear as PCIe devices, as PACKAGE.md describes.
- A normal desktop with keyboard and touchpad. A command line is always available.
- Boot chain: boot ROM, OpenSBI, boot loader, Linux. Boot keys belong to the owner and can be replaced.
- Embedded-controller firmware is published in this repository once written.

## 9. Repair

Bottom shell on standard screws. Memory, drives, fans, battery, keyboard and port boards each come out without
removing the mainboard. The battery is screwed, not glued.

## Sources

| | |
|---|---|
| S1 | [64 GB LPCAMM2 at 8,533 MT/s](https://www.innodisk.com/products/dram-modules/ddr5/lpcamm2) |
| S2 | [LPCAMM2 module design, IEEE](https://ieeexplore.ieee.org/document/10875178) |
| S3 | [Micron LPDDR5X CAMM2 brief](https://smtnet.com/library/files/upload/lpddr5x-camm2-technical-brief.pdf) |
| S4 | [FAA: airline passengers and batteries](https://www.faa.gov/hazmat/packsafe/airline-passengers-and-batteries) |
| S5 | [UL brief on IEC 62368-1 touch temperatures](https://japan.ul.com/wp-content/uploads/sites/27/2014/06/1_techbrief_touchtemp.pdf) (2010; check the current edition) |
| S6 | [USB-IF: USB Power Delivery](https://usb.org/node/261) |
| S7 | [Dell 4 TB M.2 2280 drive power](https://www.manualslib.com/manual/3080590/Dell-P154g.html?page=29) |
| S8 | [BIWIN BGA NVMe drive](https://en.biwin.com.cn/product/detail/45) |
| S9 | [Notebookcheck: XPS 16 IPS and OLED](https://www.notebookcheck.net/Dell-XPS-16-OLED-configuration-brings-some-interesting-advantages-and-disadvantages.1272153.0.html) |
| S10 | [16-inch MacBook Pro, for size comparison](https://support.apple.com/111901): 355.7 x 248.1 x 16.8 mm, 100 Wh |
