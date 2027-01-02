# BriansLaptop specification v0.6

Calculated values come from [RESULTS.md](RESULTS.md). Source numbers (S1 and so on) are listed at the end.

## 1. Processor

Two packages of four dies. Each die links to the other three in its package, and one link joins the packages.

| Package | Die | Job in the laptop | When it is on |
|---|---|---|---|
| 1 | BriansRISCV-256 | Boots Linux, runs applications; holds the link to package 2 | Always; normally 8 of 256 cores |
| 1 | BriansArch, 256 groups | All general GPU computing, video decoding (AGSI programs) | On request |
| 1 | BriansAGIOptimizer | Assistant (RZNAI_AGI) | On request |
| 1 | BriansSupercompute | 3SAT solving | On request |
| 2 | BriansOmnibus 0 | Drives the graphics dies; passes messages between the packages | Whenever a screen is on |
| 2 | BriansOmnibus 1 | Second graphics driver | 3D graphics |
| 2 | BWGFGPU 0 | Draws and shows the built-in screen | Whenever it is on |
| 2 | BWGFGPU 1 | Second half of 3D frames; external screen | On request |

Package 1 is defined in BriansBonerCores
([PACKAGE.md](https://github.com/bcroner/BriansBonerCores/blob/eight-dies/docs/PACKAGE.md)), package 2 in BriansChip
([PACKAGE2.md](https://github.com/bcroner/BriansChip/blob/second-package/docs/PACKAGE2.md)).

The two packages share **60 W sustained and 90 W in bursts**, which covers dies, links and memory. That is what
the case can cool; adding a second package does not add any.

**The eight dies cannot all run flat out.** Moving data at full speed over every link and memory module
would use about 108 W by itself. So:

1. The power manager gives one package 1 die at a time the large share, up to 85% of a burst. A package 2 die is
   capped at 10 W, its memory and links included.
2. Links sleep (PCIe L1) when idle and train only as wide and as fast as the traffic needs.
3. L3 is powered in slices. Web use keeps 256 MiB on; the assistant turns on the AGI die's full 2.5 GiB.

## 2. Memory

Eight LPCAMM2 modules, one per die, 32 GB each: 256 GB, the same total as v0.1's four 64 GB modules. An LPCAMM2
module is four LPDDR5X packages on a 128-bit bus (S2), so a 32 GB module is "4 x 8 GB per die". The modules can be replaced
and upgraded; 64 GB ones fit the same bays.

At 8,533 MT/s (S1) each die gets 137 GB/s, and the laptop twice v0.1's total. The longest routes here, to the outer modules
of package 1, need signal simulation before promising more.

## 3. Storage

Four M.2 2280 NVMe drives, 4 TB each, PCIe 4.0 x4, one wired to each package 1 die. Package 2 has none: the CPU die
loads its programs over the links. M.2 is used instead of soldered BGA drives because the BGA parts found stop at
1 TB (S8). Drives must idle at 5 mW in L1.2 (S7): four that idle at 1 W would cut web-use battery life by about a third.

## 4. Display

16.0 inch, 16:10, 2560 x 1600, 48-120 Hz variable refresh, 500 nits, IPS. IPS was chosen over OLED for battery
life: one 2026 16-inch laptop tested with both ran 26.6 hours with IPS and 10.3 with OLED (S9).

- Only the two BWGFGPU dies drive screens: BWGFGPU 0 the built-in one, BWGFGPU 1 an external one through either USB-C port.
- BWGFGPU sends DVI-style TMDS, one 24-bit pixel per clock. The built-in screen needs a 541 MHz pixel clock, inside the
  600 MHz that HDMI 2.0 parts accept (S11), so an HDMI-to-eDP bridge chip can sit between them. At this resolution
  120 Hz is close to the most one output can do.
- The external screen is meant to reach 4K at 60 Hz, which needs 594 MHz. BWGFGPU does not reach that yet (next line), so for now
  it is limited to 2560 x 1440 at 60 Hz or 4K at 30 Hz.
- Placed whole on an open 7 nm library, BWGFGPU reaches about 539 MHz at a typical corner against the 541 needed, and 375 MHz at its
  slow corner with regular cells: 2560 x 1600 at about 83 Hz, not 120
  ([TIMING.md](https://github.com/bcroner/BWGFGPU/blob/multi-cycle-raster/docs/TIMING.md)). The panel is still specified at 120 Hz.
- Frames are drawn in windows of up to 128 x 128 pixels, 260 for a full screen. The driver splits them between
  the two GPUs in 3D use.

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

- Linux on the BriansRISCV-256 die; the other package 1 dies appear as PCIe devices, as PACKAGE.md describes.
- Package 2 runs its own graphics firmware. Linux reaches its memory and the BWGFGPU registers through a window on the CPU
  die. BriansOmnibus can now boot Linux too, which this design does not use.
- A normal desktop with keyboard and touchpad. A command line is always available.
- Boot chain: boot ROM, OpenSBI, boot loader, Linux. Boot keys belong to the owner and can be replaced.
- Embedded-controller firmware is published in this repository once written.

## 9. Repair

Bottom shell on standard screws. Memory, drives, fans, battery, keyboard and port boards each come out without
removing the mainboard. The battery is screwed, not glued.

## Sources

| | |
|---|---|
| S1 | [32 GB and 64 GB LPCAMM2 at 8,533 MT/s](https://www.innodisk.com/products/dram-modules/ddr5/lpcamm2) |
| S2 | [LPCAMM2 module design, IEEE](https://ieeexplore.ieee.org/document/10875178) |
| S3 | [Micron LPDDR5X CAMM2 brief](https://smtnet.com/library/files/upload/lpddr5x-camm2-technical-brief.pdf) |
| S4 | [FAA: airline passengers and batteries](https://www.faa.gov/hazmat/packsafe/airline-passengers-and-batteries) |
| S5 | [UL brief on IEC 62368-1 touch temperatures](https://japan.ul.com/wp-content/uploads/sites/27/2014/06/1_techbrief_touchtemp.pdf) (2010; check the current edition) |
| S6 | [USB-IF: USB Power Delivery](https://usb.org/node/261) |
| S7 | [Dell 4 TB M.2 2280 drive power](https://www.manualslib.com/manual/3080590/Dell-P154g.html?page=29) |
| S8 | [BIWIN BGA NVMe drive](https://en.biwin.com.cn/product/detail/45) |
| S9 | [Notebookcheck: XPS 16 IPS and OLED](https://www.notebookcheck.net/Dell-XPS-16-OLED-configuration-brings-some-interesting-advantages-and-disadvantages.1272153.0.html) |
| S10 | [16-inch MacBook Pro, for size comparison](https://support.apple.com/111901): 355.7 x 248.1 x 16.8 mm, 100 Wh |
| S11 | [TI TMDS181 HDMI 2.0a retimer](https://ti.com/document-viewer/lit/html/SLASE75) |
| S12 | [Alienware 16 Area-51, for size comparison](https://www.notebookcheck.net/Alienware-16-Area-51-laptop-review-Dell-s-best-flagship-gaming-laptop-yet.1027688.0.html): 365 x 290 x 28.5 mm, 96 Wh |
