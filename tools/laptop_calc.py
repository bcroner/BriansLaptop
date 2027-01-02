#!/usr/bin/env python3
"""BriansLaptop design calculator. Standard library only, Python 3.8+.

  python3 tools/laptop_calc.py            print the results
  python3 tools/laptop_calc.py --write    regenerate docs/RESULTS.md and docs/layout.svg
  python3 tools/laptop_calc.py --check    fail if a design rule is broken or the docs are stale

All inputs are in spec/laptop.json. Nothing here is measured: it is a steady-state
estimate, only as good as the inputs marked "assumed".
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GIB_BITS = 8 * 2**30
AIR_RHO, AIR_CP, AIR_K = 1.15, 1007.0, 0.027
PD_TIERS = [(100, 20), (140, 28), (180, 36), (240, 48)]


def load():
    return json.loads((ROOT / "spec" / "laptop.json").read_text(encoding="utf-8"))


def values(spec):
    return {k: p["value"] for k, p in spec["params"].items()}


# ---------------------------------------------------------------- bandwidth, power
def mem_bandwidth_gbs(v):
    return v["mem_mts"] * v["mem_bus_bits"] / 8 / 1000


def mem_w(v, gbs):
    return gbs * 8 * (v["mem_dram_pj_bit"] + v["mem_phy_pj_bit"]) / 1000


def link_w(v, gbs):
    return gbs * 8 * v["link_pj_bit"] / 1000


def l3_w(v, gib):
    return gib * GIB_BITS * v["sram_on_pw_bit"] * 1e-12


def dies_in(spec, package):
    return {k: d for k, d in spec["dies"].items() if d["package"] == package}


def drive_count(spec):
    return sum(d["name"] == "NVMe drive" for d in spec["lanes"]["devices"])


def full_link_gbs(spec, v):
    """Every link as wired, both directions."""
    return sum(k["width"] for k in spec["lanes"]["links"]) / 16 * 2 * v["link_gbs_each_way"]


def mode_power(spec, v, name):
    m = spec["modes"][name]
    awake = len(m["awake"])
    memory = (mem_w(v, m["mem_gbs"]) + awake * v["mem_awake_w"]
              + (len(spec["dies"]) - awake) * v["mem_selfrefresh_w"])
    links = link_w(v, m["link_gbs"]) + m["links_on"] * v["link_on_w"]
    l3 = l3_w(v, m["l3_gib"])
    if m["logic"] == "fill":
        logic = max(0.0, v["package_sustained_w"] - memory - links - l3)
    else:
        logic = sum(m["logic"].values())
    n = drive_count(spec)
    drives = n * (m["drives"] * v["drive_active_w"] + (1 - m["drives"]) * v["drive_idle_w"])
    package = logic + l3 + memory + links
    load = package + drives + m["display"] + m["other"]
    wall = load / v["conversion_eff"]
    return dict(logic=logic, l3=l3, memory=memory, links=links, package=package, drives=drives,
                display=m["display"], other=m["other"], load=load, supply=wall,
                hours=v["battery_wh"] * v["battery_usable"] / wall)


# ---------------------------------------------------------------- heat
def fin_resistance(v, flow_l_s):
    """Fins to air, K/W: laminar channel flow with the effectiveness-NTU method."""
    gap = (v["fin_pitch_mm"] - v["fin_thick_mm"]) / 1000
    height, depth = v["fin_height_mm"] / 1000, v["fin_depth_mm"] / 1000
    channels = v["fin_stack_w_mm"] / v["fin_pitch_mm"] * v["fin_stack_count"]
    dh = 2 * gap * height / (gap + height)
    h = 7.0 * AIR_K / dh  # Nusselt number about 7 for narrow laminar channels
    ua = h * channels * 2 * height * depth * v["fin_eff"]
    cap = AIR_RHO * AIR_CP * flow_l_s / 1000
    return 1 / ((1 - math.exp(-ua / cap)) * cap)


def heatsink_c(v, watts, ambient, flow):
    return ambient + v["inlet_rise_k"] + watts * fin_resistance(v, flow)


def skin_c(v, heatsink, ambient):
    """Bottom shell right under the chamber, ignoring sideways spreading (pessimistic)."""
    inner = AIR_K / (v["bottom_gap_mm"] / 1000)
    outer = v["shell_h_w_m2k"]
    return (inner * heatsink + outer * ambient) / (inner + outer)


def junction_c(spec, v, watts, hot_die_w, heatsink):
    """Worst case: hot_die_w on the smallest package 1 die, or a package 2 die at its cap."""
    rise = 0.0
    for package, die_w in ((1, hot_die_w), (2, min(hot_die_w, v["p2_die_max_w"]))):
        area_cm2 = min(d["area_mm2"][0] for d in dies_in(spec, package).values()) / 100
        rise = max(rise, die_w * v["die_k_cm2_w"] / area_cm2)
    return heatsink + watts * v["vc_k_w"] + rise


def thermal(spec, v, watts, ambient, flow, hot_share=0.6):
    hs = heatsink_c(v, watts, ambient, flow)
    return dict(heatsink=hs, skin=skin_c(v, hs, ambient),
                junction=junction_c(spec, v, watts, watts * hot_share, hs))


def max_package_w(spec, v, ambient, flow):
    """Largest steady package power that keeps both skin and junction in limits."""
    lo, hi = 0.0, 400.0
    for _ in range(60):
        mid = (lo + hi) / 2
        t = thermal(spec, v, mid, ambient, flow)
        ok = t["skin"] <= v["ts_max_c"] and t["junction"] <= v["tj_max_c"]
        lo, hi = (mid, hi) if ok else (lo, mid)
    return lo


def burst_seconds(spec, v, start_w, ambient, flow):
    """Time at burst power until the skin limit; infinity if it is never reached."""
    r = fin_resistance(v, flow)
    t0 = heatsink_c(v, start_w, ambient, flow)
    t_end = heatsink_c(v, v["package_burst_w"], ambient, flow)
    inner, outer = AIR_K / (v["bottom_gap_mm"] / 1000), v["shell_h_w_m2k"]
    limit = (v["ts_max_c"] * (inner + outer) - outer * ambient) / inner
    if limit >= t_end:
        return math.inf
    if limit <= t0:
        return 0.0
    return r * v["heatsink_j_k"] * math.log((t_end - t0) / (t_end - limit))


# ---------------------------------------------------------------- electrical, lanes
def electrical(spec, v):
    full = mode_power(spec, v, "Everything, 60 W")["supply"]
    adapter = full + v["charge_w"]
    tier = next(((w, volts) for w, volts in PD_TIERS if w >= adapter), None)
    pack_v = v["battery_series"] * v["battery_cell_v"]
    rail_a = v["package_burst_w"] * v["rail_peak_fraction"] / v["core_v"]
    return dict(full=full, adapter=adapter, tier=tier, pack_v=pack_v,
                pack_ah=v["battery_wh"] / pack_v,
                c_rate=full / v["battery_wh"], rail_a=rail_a,
                phases=math.ceil(rail_a / v["phase_a"]),
                p2_rail_a=v["p2_die_max_w"] / v["core_v"],
                p2_phases=math.ceil(v["p2_die_max_w"] / v["core_v"] / v["phase_a"]))


def lanes_used(spec):
    used = {d: 0 for d in spec["dies"]}
    for link in spec["lanes"]["links"]:
        used[link["a"]] += link["width"]
        used[link["b"]] += link["width"]
    for dev in spec["lanes"]["devices"]:
        used[dev["die"]] += dev["width"]
    return used


def pixel_clock_mhz(v):
    """BWGFGPU sends one pixel per clock, 8 bits per colour."""
    w, h = v["display_px"]
    return w * h * v["display_hz"] * v["blanking"] / 1e6


# ---------------------------------------------------------------- mechanical
def overlaps(spec):
    bad, parts = [], spec["parts"]
    width, depth = spec["interior_mm"]
    for i, p in enumerate(parts):
        if p["x"] < 0 or p["y"] < 0 or p["x"] + p["w"] > width or p["y"] + p["h"] > depth:
            bad.append((p["name"], "outside the case"))
        for q in parts[i + 1:]:
            if (p["x"] < q["x"] + q["w"] and q["x"] < p["x"] + p["w"]
                    and p["y"] < q["y"] + q["h"] and q["y"] < p["y"] + p["h"]):
                bad.append((p["name"], q["name"]))
    return bad


def part(spec, name):
    return next(p for p in spec["parts"] if p["name"] == name)


def mechanical(spec, v):
    cols = {k: sum(t for _, t in s) for k, s in spec["stack"].items()}
    base = max(t for k, t in cols.items() if k != "Lid")
    batt = part(spec, "Battery")
    batt_h = dict(spec["stack"]["Battery column"])["Battery pack"]
    room_wh = batt["w"] * batt["h"] * batt_h / 1e6 * v["battery_wh_l"]
    mass = sum(g for _, g in spec["mass_g"]) + v["battery_wh"] / v["battery_wh_kg"] * 1000
    return dict(columns=cols, base=base, total=base + cols["Lid"], battery_room_wh=room_wh,
                mass_g=mass, die_area={p: [sum(d["area_mm2"][i] for d in dies_in(spec, p).values()) for i in (0, 1)] for p in (1, 2)})


# ---------------------------------------------------------------- design rules
def checks(spec, v):
    e, m = electrical(spec, v), mechanical(spec, v)
    t = thermal(spec, v, v["package_sustained_w"], 25, v["air_flow_max_l_s"])
    lanes = lanes_used(spec)
    pkg = {p: part(spec, f"Package {p}") for p in (1, 2)}
    limit = {d: v["die_lanes"] if x["package"] == 1 else v["p2_die_lanes"] for d, x in spec["dies"].items()}
    pixel = pixel_clock_mhz(v)
    mods = [p for p in spec["parts"] if p["group"] == "mem"]
    light = mode_power(spec, v, "Web and documents")
    bat = v["battery_wh"]
    return [
        ("Battery within the 100 Wh airline limit", bat <= 100, f"{bat} Wh"),
        ("Battery fits its bay", m["battery_room_wh"] >= bat, f"room for {m['battery_room_wh']:.0f} Wh"),
        ("No parts overlap or leave the case", not overlaps(spec), f"{len(spec['parts'])} parts placed"),
        ("Memory bays match the module size",
         len(mods) == len(spec["dies"]) and all(sorted([p["w"], p["h"]]) == sorted(v["module_mm"]) for p in mods),
         f"{len(mods)} bays"),
        ("Memory is still 256 GB in all", v["memory_per_die_gb"] * len(spec["dies"]) == 256,
         f"{len(spec['dies'])} x {v['memory_per_die_gb']} GB"),
        ("Each package holds its four dies",
         all(m["die_area"][p][1] <= 0.6 * k["w"] * k["h"] for p, k in pkg.items()),
         "; ".join(f"{m['die_area'][p][0]:,}-{m['die_area'][p][1]:,} mm2 on {k['w'] * k['h']:,.0f} mm2" for p, k in pkg.items())),
        ("No die uses more PCIe lanes than it has", all(n <= limit[d] for d, n in lanes.items()),
         ", ".join(f"{d} {n}/{limit[d]}" for d, n in lanes.items())),
        ("Only BWGFGPU dies drive screens",
         all(spec["dies"][o["die"]]["name"].startswith("BWGFGPU") for o in spec["screens"]),
         ", ".join(f"{o['name']}: {o['die']}" for o in spec["screens"])),
        ("Built-in screen fits BWGFGPU's one-pixel-per-clock output", pixel <= v["tmds_max_mhz"],
         f"{pixel:.0f} of {v['tmds_max_mhz']} MHz"),
        ("60 W sustained at 25 C: chip below 95 C", t["junction"] <= v["tj_max_c"], f"{t['junction']:.0f} C"),
        ("60 W sustained at 25 C: underside at or below 48 C", t["skin"] <= v["ts_max_c"], f"{t['skin']:.1f} C"),
        ("One USB-C charger runs and charges it", e["tier"] is not None,
         f"needs {e['adapter']:.0f} W, so {e['tier'][0]} W" if e["tier"] else f"{e['adapter']:.0f} W"),
        ("Battery can carry full load below 1.2C", e["c_rate"] <= 1.2, f"{e['c_rate']:.2f}C"),
        ("Web and documents: 8 hours or more", light["hours"] >= 8, f"{light['hours']:.1f} h"),
        ("Closed thickness 20 mm or less", m["total"] <= 20.0, f"{m['total']:.1f} mm"),
    ]


EXTERNAL_4K60_MHZ = 594      # the standard 4K timing at 60 Hz


def open_problems(spec, v):
    """Things the design needs that its parts cannot do yet. Listed, not failed: the fix is in another repository."""
    need = pixel_clock_mhz(v)
    out = []
    if v["gfx_clock_mhz"] < EXTERNAL_4K60_MHZ:
        out.append(f"An external 4K screen at 60 Hz needs {EXTERNAL_4K60_MHZ} MHz; BWGFGPU reaches {v['gfx_clock_mhz']}. "
                   "Until it does, an external screen is limited to 2560 x 1440 at 60 Hz or 4K at 30 Hz.")
    if v["gfx_clock_mhz"] < need:
        hz = v["display_hz"] * v["gfx_clock_mhz"] / need
        out.append(f"The built-in screen needs BWGFGPU at {need:.0f} MHz for {v['display_hz']} Hz. Placed whole on an open 7 nm library it reaches "
                   f"{v['gfx_clock_mhz']} MHz at its slow corner with regular cells: about {hz:.0f} Hz. At a typical corner it reaches 539 MHz, "
                   "and the one block tried in the fastest cells made up the difference, at the price of leakage.")
    elif v["gfx_clock_mhz"] < 1.2 * need:
        out.append(f"BWGFGPU's three large blocks reach {v['gfx_clock_mhz']} MHz placed and globally routed, each by itself at a typical corner. "
                   f"The built-in screen needs {need:.0f} MHz, which leaves {100 - 100 * need / v['gfx_clock_mhz']:.0f}% for detailed routing, "
                   "the wires between blocks and a slow corner. A signoff usually wants more.")
    return out


# ---------------------------------------------------------------- sensitivity
def sensitivity(spec):
    base = values(spec)

    def outputs(v):
        return (mode_power(spec, v, "Web and documents")["hours"],
                max_package_w(spec, v, 25, v["air_flow_max_l_s"]))
    rows = []
    for key, p in spec["params"].items():
        if p["basis"] == "assumed":
            lo = outputs(dict(base, **{key: p["low"]}))
            hi = outputs(dict(base, **{key: p["high"]}))
            rows.append((key, p, lo, hi))
    corners = []
    for idx in (0, 1):
        worst, best = dict(base), dict(base)
        for key, p, lo, hi in rows:
            worst[key], best[key] = ((p["low"], p["high"]) if lo[idx] < hi[idx] else (p["high"], p["low"]))
        corners.append((outputs(worst)[idx], outputs(best)[idx]))
    return outputs(base), rows, corners


# ---------------------------------------------------------------- documents
def report(spec):
    v = values(spec)
    e, m = electrical(spec, v), mechanical(spec, v)
    L = ["# Calculated results", "",
         "Generated by `python3 tools/laptop_calc.py --write`; do not edit by hand. These are estimates,",
         "not measurements: none of the eight dies has been manufactured.", "", "## Design rules", "",
         "| Rule | Result | Value |", "|---|---|---|"]
    L += [f"| {n} | {'pass' if ok else '**FAIL**'} | {d} |" for n, ok, d in checks(spec, v)]
    L += ["", "## Not proven yet", ""] + [f"- {x}" for x in open_problems(spec, v)]
    L += ["", "## Power and battery life", "",
          "Watts. \"From battery\" includes conversion loss.", "",
          "| Use | Logic | L3 | Memory | Links | Drives | Screen | Other | From battery | Battery life |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for name in spec["modes"]:
        p = mode_power(spec, v, name)
        life = f"{p['hours'] / 24:.0f} days" if p["hours"] > 72 else f"{p['hours']:.1f} h"
        L.append(f"| {name} | " + " | ".join(f"{p[k]:.1f}" for k in
                 ("logic", "l3", "memory", "links", "drives", "display", "other", "supply")) + f" | {life} |")
    n_die, link_gbs = len(spec["dies"]), full_link_gbs(spec, v)
    full_links = link_w(v, link_gbs)
    full_mem = n_die * mem_w(v, mem_bandwidth_gbs(v))
    L += ["", "## What full-speed I/O would cost", "",
          "| | Bandwidth | Power |", "|---|---|---|",
          f"| All {len(spec['lanes']['links'])} links between dies as wired, both ways | {link_gbs:,.0f} GB/s | {full_links:.0f} W |",
          f"| All {n_die} memory modules | {n_die * mem_bandwidth_gbs(v):,.0f} GB/s ({mem_bandwidth_gbs(v):.0f} per die) | {full_mem:.0f} W |",
          f"| Together | | **{full_links + full_mem:.0f} W** of a {v['package_sustained_w']} W budget |",
          "", "## Heat", "",
          "Largest power, both packages together, that can run forever, by room temperature:", "",
          "| Room | Fans full | Fans quiet |", "|---|---|---|"]
    for amb in (20, 25, 30, 35):
        L.append(f"| {amb} C | {max_package_w(spec, v, amb, v['air_flow_max_l_s']):.0f} W "
                 f"| {max_package_w(spec, v, amb, v['air_flow_quiet_l_s']):.0f} W |")
    t = thermal(spec, v, v["package_sustained_w"], 25, v["air_flow_max_l_s"])
    b = burst_seconds(spec, v, 30, 25, v["air_flow_max_l_s"])
    L += ["", f"At {v['package_sustained_w']} W and 25 C: vapour chamber {t['heatsink']:.0f} C, "
              f"hottest chip {t['junction']:.0f} C, underside {t['skin']:.1f} C. The underside, not the chip, sets the limit.",
          f"A {v['package_burst_w']} W burst starting from 30 W "
          + ("never reaches the limit." if math.isinf(b) else f"lasts about {b:.0f} s before the underside reaches {v['ts_max_c']} C."),
          "", "## Electrical", "",
          f"- Battery: {v['battery_series']} cells in series, {e['pack_v']:.1f} V, {e['pack_ah']:.2f} Ah.",
          f"- Full load plus {v['charge_w']} W of charging: {e['adapter']:.0f} W, so a {e['tier'][0]} W USB-C charger ({e['tier'][1]} V, 5 A).",
          f"- Core supply: one die in a burst can draw {e['rail_a']:.0f} A, which needs {e['phases']} regulator phases. Package 1's four rails: {4 * e['phases']} phases.",
          f"- A package 2 die draws at most {e['p2_rail_a']:.0f} A: {e['p2_phases']} phase{'s' if e['p2_phases'] > 1 else ''}, {4 * e['p2_phases']} for the four.",
          f"- Built-in screen: {pixel_clock_mhz(v):.0f} MHz pixel clock, 24-bit colour.",
          "", "## Size and weight", "",
          f"- {v['base_w_mm']} x {v['base_d_mm']} x {m['total']:.1f} mm closed (base {m['base']:.1f}, lid {m['columns']['Lid']:.1f}, lid depth {v['lid_d_mm']}).",
          f"- About {m['mass_g'] / 1000:.2f} kg.", "",
          "| Height stack | mm |", "|---|---|"]
    L += [f"| {k} | {h:.1f} |" for k, h in m["columns"].items()]
    base, rows, corners = sensitivity(spec)
    L += ["", "## Which assumptions matter most", "",
          f"Baseline: {base[0]:.1f} h of web use and {base[1]:.0f} W sustained at 25 C. Each row moves one assumption across its range.",
          "", "| Assumption | Range | Web use, h | Sustained, W |", "|---|---|---|---|"]
    shown = [r for r in rows if abs(r[2][0] - r[3][0]) >= 0.05 or abs(r[2][1] - r[3][1]) >= 0.5]
    shown.sort(key=lambda r: -max(abs(r[2][0] - r[3][0]) / base[0], abs(r[2][1] - r[3][1]) / base[1]))
    for key, p, lo, hi in shown:
        L.append(f"| `{key}` | {p['low']}-{p['high']} {p['unit']} | {lo[0]:.1f} to {hi[0]:.1f} | {lo[1]:.0f} to {hi[1]:.0f} |")
    L += ["", f"With every assumption at its worst or best end at once: {corners[0][0]:.1f} to {corners[0][1]:.1f} h, "
              f"and {corners[1][0]:.0f} to {corners[1][1]:.0f} W.",
          "", "The per-use logic, screen and \"other\" watts in `spec/laptop.json` are also assumptions, and are not varied here.", ""]
    return "\n".join(L)


COLOURS = dict(cool="#9fc5e8", power="#f6b26b", chip="#e06666", mem="#93c47d", disk="#b4a7d6",
               io="#ffe599", audio="#cccccc", battery="#d9ead3")


def layout_svg(spec):
    s, pad = 3, 20
    w, d = spec["interior_mm"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w * s + 2 * pad} {d * s + 2 * pad + 24}" font-family="sans-serif">',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           f'<text x="{pad}" y="26" font-size="16" fill="#222">Hinge side (air out). Seen from above, through the keyboard. Interior {w} x {d} mm.</text>',
           f'<g transform="translate({pad},{pad + 18})">',
           f'<rect width="{w * s}" height="{d * s}" fill="#f7f7f7" stroke="#222" stroke-width="2"/>']
    for p in spec["parts"]:
        x, y, pw, ph = p["x"] * s, p["y"] * s, p["w"] * s, p["h"] * s
        cx, cy = x + pw / 2, y + ph / 2
        tall = ph > pw * 1.4
        size = min(14, 1.7 * (ph if tall else pw) / len(p["name"]))
        turn = f' transform="rotate(-90 {cx:.1f} {cy:.1f})"' if tall else ""
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{pw:.1f}" height="{ph:.1f}" fill="{COLOURS[p["group"]]}" stroke="#444"/>'
                   f'<text x="{cx:.1f}" y="{cy + size / 3:.1f}" font-size="{size:.1f}" text-anchor="middle" fill="#111"{turn}>{p["name"]}</text>')
    return "\n".join(out + ["</g>", "</svg>", ""])


def main(argv):
    spec = load()
    docs = {ROOT / "docs" / "RESULTS.md": report(spec), ROOT / "docs" / "layout.svg": layout_svg(spec)}
    failed = [n for n, ok, _ in checks(spec, values(spec)) if not ok]
    if "--write" in argv:
        for path, text in docs.items():
            path.write_text(text, encoding="utf-8")
            print("wrote", path.relative_to(ROOT))
    elif "--check" in argv:
        failed += [f"{p.relative_to(ROOT)} is stale; run --write" for p, text in docs.items()
                   if not p.exists() or p.read_text(encoding="utf-8") != text]
    else:
        print(report(spec))
    for f in failed:
        print("FAIL:", f, file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
