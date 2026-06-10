#!/usr/bin/env python3
"""Rebuild the main finger FPC as a rigid-island landing draft.

The script keeps the proximal 14-pin FPC connector, removes direct BNO085 SIP
and local-passive footprints from the main FPC, inserts four reusable 8-pad
rigid-island landing patterns, and regenerates the clean bus-spine route.
"""

from __future__ import annotations

from pathlib import Path
import re
import uuid


BOARD_PATH = Path(__file__).with_name("bno085_finger_flex.kicad_pcb")

FPC_PIN_NETS = [
    "3V3",
    "GND",
    "SPI_SCK",
    "SPI_MOSI",
    "SPI_MISO",
    "RST",
    "CS0",
    "CS1",
    "CS2",
    "CS3",
    "INT0",
    "INT1",
    "INT2",
    "INT3",
]

ISLANDS = [
    ("J_ISLAND0", 20.0, 6.0, "CS0", "INT0"),
    ("J_ISLAND1", 52.0, 6.0, "CS1", "INT1"),
    ("J_ISLAND2", 74.5, 6.0, "CS2", "INT2"),
    ("J_ISLAND3", 97.5, 6.0, "CS3", "INT3"),
]

PAD_Y = 5.65
PAD1_X = 4.75
PAD_PITCH = 0.50
BUS_START_X = 14.60
BUS_END_X = 118.50
BOTTOM_LANE_START_Y = 0.65
BOTTOM_LANE_PITCH = 0.36
TOP_LANES_BY_PIN = {
    11: 11.25,
    12: 10.89,
    13: 10.53,
    14: 10.17,
}
LEFT_FANOUT_OFFSETS = (4.2, 3.8, 3.4, 3.0)
RIGHT_FANOUT_OFFSETS = (3.0, 3.4, 3.8, 4.2)


def strip_top_level_blocks(text: str, names: tuple[str, ...]) -> str:
    lines = text.splitlines(keepends=True)
    result: list[str] = []
    skipping = False
    depth = 0

    for line in lines:
        stripped = line.lstrip()
        if not skipping and any(stripped.startswith(f"({name}") for name in names):
            skipping = True
            depth = line.count("(") - line.count(")")
            if depth <= 0:
                skipping = False
            continue

        if skipping:
            depth += line.count("(") - line.count(")")
            if depth <= 0:
                skipping = False
            continue

        result.append(line)

    return "".join(result)


def strip_non_connector_footprints(text: str) -> str:
    lines = text.splitlines(keepends=True)
    result: list[str] = []
    block: list[str] = []
    skipping = False
    depth = 0

    for line in lines:
        stripped = line.lstrip()
        if not skipping and stripped.startswith("(footprint"):
            skipping = True
            block = [line]
            depth = line.count("(") - line.count(")")
            if depth <= 0:
                skipping = False
                result.extend(block)
            continue

        if skipping:
            block.append(line)
            depth += line.count("(") - line.count(")")
            if depth <= 0:
                block_text = "".join(block)
                ref_match = re.search(r'\(property "Reference" "([^"]+)"', block_text)
                reference = ref_match.group(1) if ref_match else ""
                if reference == "J1":
                    result.extend(block)
                skipping = False
            continue

        result.append(line)

    return "".join(result)


def fpc_pad_x(pin: int) -> float:
    return PAD1_X + (pin - 1) * PAD_PITCH


def lane_y(pin: int) -> float:
    if pin <= 10:
        return BOTTOM_LANE_START_Y + (pin - 1) * BOTTOM_LANE_PITCH
    return TOP_LANES_BY_PIN[pin]


def segment(net: str, start: tuple[float, float], end: tuple[float, float], width: float = 0.10) -> str:
    return routed_segment(net, start, end, "F.Cu", width)


def island_route_specs() -> list[tuple[str, tuple[float, float], float, float]]:
    specs: list[tuple[str, tuple[float, float], float, float]] = []
    for _reference, cx, cy, cs_net, int_net in ISLANDS:
        left_routes = [
            ("3V3", (cx - 1.5, cy - 1.5), cx - LEFT_FANOUT_OFFSETS[0], lane_y(1)),
            ("GND", (cx - 1.5, cy - 0.5), cx - LEFT_FANOUT_OFFSETS[1], lane_y(2)),
            ("SPI_SCK", (cx - 1.5, cy + 0.5), cx - LEFT_FANOUT_OFFSETS[2], lane_y(3)),
            ("SPI_MOSI", (cx - 1.5, cy + 1.5), cx - LEFT_FANOUT_OFFSETS[3], lane_y(4)),
        ]
        right_routes = [
            ("SPI_MISO", (cx + 1.5, cy - 1.5), cx + RIGHT_FANOUT_OFFSETS[0], lane_y(5)),
            ("RST", (cx + 1.5, cy - 0.5), cx + RIGHT_FANOUT_OFFSETS[1], lane_y(6)),
            (cs_net, (cx + 1.5, cy + 0.5), cx + RIGHT_FANOUT_OFFSETS[2], lane_y(7 + int(cs_net[-1]))),
            (int_net, (cx + 1.5, cy + 1.5), cx + RIGHT_FANOUT_OFFSETS[3], TOP_LANES_BY_PIN[11 + int(int_net[-1])]),
        ]
        specs.extend(left_routes)
        specs.extend(right_routes)
    return specs


def bus_end_x(net: str) -> float:
    fanouts = [fanout_x for route_net, _pad_center, fanout_x, _bus_y in island_route_specs() if route_net == net]
    if not fanouts:
        return BUS_END_X
    return max(fanouts)


def routed_segment(
    net: str,
    start: tuple[float, float],
    end: tuple[float, float],
    layer: str,
    width: float = 0.10,
) -> str:
    return (
        "\t(segment\n"
        f"\t\t(start {start[0]:.2f} {start[1]:.2f})\n"
        f"\t\t(end {end[0]:.2f} {end[1]:.2f})\n"
        f"\t\t(width {width:.2f})\n"
        f"\t\t(layer \"{layer}\")\n"
        f"\t\t(net \"{net}\")\n"
        f"\t\t(uuid \"{uuid.uuid4()}\")\n"
        "\t)\n"
    )


def via(net: str, at: tuple[float, float], size: float = 0.35, drill: float = 0.15) -> str:
    return (
        "\t(via\n"
        f"\t\t(at {at[0]:.2f} {at[1]:.2f})\n"
        f"\t\t(size {size:.2f})\n"
        f"\t\t(drill {drill:.2f})\n"
        "\t\t(layers \"F.Cu\" \"B.Cu\")\n"
        f"\t\t(net \"{net}\")\n"
        f"\t\t(uuid \"{uuid.uuid4()}\")\n"
        "\t)\n"
    )


def build_segments() -> str:
    blocks: list[str] = []
    for pin, net in enumerate(FPC_PIN_NETS, start=1):
        pad_x = fpc_pad_x(pin)
        y = lane_y(pin)
        end_x = bus_end_x(net)
        blocks.append(segment(net, (pad_x, PAD_Y), (pad_x, y)))
        blocks.append(segment(net, (pad_x, y), (BUS_START_X, y)))
        blocks.append(segment(net, (BUS_START_X, y), (end_x, y)))
    return "".join(blocks)


def build_island_routes() -> str:
    blocks: list[str] = []
    for net, pad_center, fanout_x, bus_y in island_route_specs():
        pad_via = (fanout_x, pad_center[1])
        bus_via = (fanout_x, bus_y)
        blocks.append(routed_segment(net, pad_center, pad_via, "F.Cu"))
        blocks.append(via(net, pad_via))
        blocks.append(routed_segment(net, pad_via, bus_via, "B.Cu"))
        blocks.append(via(net, bus_via))

    return "".join(blocks)


def pad(number: int, x: float, y: float, net: str) -> str:
    return (
        f"\t\t(pad \"{number}\" smd roundrect\n"
        f"\t\t\t(at {x:.2f} {y:.2f})\n"
        "\t\t\t(size 1.10 0.45)\n"
        "\t\t\t(layers \"F.Cu\" \"F.Paste\" \"F.Mask\")\n"
        "\t\t\t(roundrect_rratio 0.15)\n"
        f"\t\t\t(net \"{net}\")\n"
        f"\t\t\t(uuid \"{uuid.uuid4()}\")\n"
        "\t\t)\n"
    )


def island_footprint(reference: str, x: float, y: float, cs_net: str, int_net: str) -> str:
    nets = ["3V3", "GND", "SPI_SCK", "SPI_MOSI", "SPI_MISO", "RST", cs_net, int_net]
    pad_positions = [
        (-1.5, -1.5),
        (-1.5, -0.5),
        (-1.5, 0.5),
        (-1.5, 1.5),
        (1.5, -1.5),
        (1.5, -0.5),
        (1.5, 0.5),
        (1.5, 1.5),
    ]
    pads = "".join(pad(i + 1, px, py, nets[i]) for i, (px, py) in enumerate(pad_positions))
    return (
        "\t(footprint \"IMUGloveFlex:Rigid_Island_8Pad_2x04_P1.00mm\"\n"
        "\t\t(layer \"F.Cu\")\n"
        f"\t\t(uuid \"{uuid.uuid4()}\")\n"
        f"\t\t(at {x:.2f} {y:.2f})\n"
        "\t\t(descr \"IMUGlove rigid BNO085 sensor island 8-pad FPC landing pattern\")\n"
        "\t\t(tags \"IMUGlove BNO085 rigid island FPC landing 8pad\")\n"
        f"\t\t(property \"Reference\" \"{reference}\"\n"
        "\t\t\t(at 0 -3 0)\n"
        "\t\t\t(layer \"F.SilkS\")\n"
        f"\t\t\t(uuid \"{uuid.uuid4()}\")\n"
        "\t\t\t(effects (font (size 0.8 0.8) (thickness 0.12)))\n"
        "\t\t)\n"
        "\t\t(property \"Value\" \"RIGID_ISLAND_8PAD\"\n"
        "\t\t\t(at 0 3 0)\n"
        "\t\t\t(layer \"F.Fab\")\n"
        f"\t\t\t(uuid \"{uuid.uuid4()}\")\n"
        "\t\t\t(effects (font (size 0.8 0.8) (thickness 0.12)))\n"
        "\t\t)\n"
        "\t\t(attr smd)\n"
        "\t\t(fp_rect (start -2.4 -2.3) (end 2.4 2.3)\n"
        "\t\t\t(stroke (width 0.08) (type solid))\n"
        "\t\t\t(fill no)\n"
        "\t\t\t(layer \"F.SilkS\")\n"
        f"\t\t\t(uuid \"{uuid.uuid4()}\")\n"
        "\t\t)\n"
        "\t\t(fp_rect (start -2.7 -2.6) (end 2.7 2.6)\n"
        "\t\t\t(stroke (width 0.05) (type solid))\n"
        "\t\t\t(fill no)\n"
        "\t\t\t(layer \"F.CrtYd\")\n"
        f"\t\t\t(uuid \"{uuid.uuid4()}\")\n"
        "\t\t)\n"
        f"{pads}"
        "\t)\n"
    )


def build_island_footprints() -> str:
    return "".join(island_footprint(*island) for island in ISLANDS)


def update_status_text(text: str) -> str:
    replacements = {
        '(rev "v0-spine-route-fanout-pending")': '(rev "v0-rigid-island-landing-draft")',
        '(comment 2 "PARTIAL ROUTING: clean FPC bus spine; BNO085 fanout pending")': '(comment 2 "HYBRID V1: FPC bus spine plus rigid island landing draft")',
        "PARTIAL ROUTING - BNO085 FANOUT PENDING - NOT FOR FABRICATION": "HYBRID V1 - RIGID ISLAND LANDING DRAFT - NOT FOR FABRICATION",
        "Next gate: choose BNO085 LGA fanout strategy, bind exact SIP pad map, route local islands, then flex DFM.": "Next gate: sync schematic, finish rigid-island PCB, then FPC/PCB DFM.",
        "Next gate: route landing pads to bus spine, draw reusable rigid-island PCB, then FPC/PCB DFM.": "Next gate: sync schematic, finish rigid-island PCB, then FPC/PCB DFM.",
    }
    for before, after in replacements.items():
        text = text.replace(before, after)
    return text


def main() -> None:
    text = BOARD_PATH.read_text(encoding="utf-8")
    text = update_status_text(text)
    text = strip_non_connector_footprints(text)
    text = strip_top_level_blocks(text, ("segment", "via", "zone"))
    insert_at = text.rfind("\n)")
    if insert_at < 0:
        raise RuntimeError("Could not find final board closing parenthesis")

    generated = "\n" + build_island_footprints() + build_segments() + build_island_routes()
    text = text[:insert_at] + generated + text[insert_at:]
    BOARD_PATH.write_text(text, encoding="utf-8")

    print(f"Rebuilt {BOARD_PATH}")
    print(f"Added {len(ISLANDS)} rigid-island landing footprints")
    print(f"Added {len(FPC_PIN_NETS) * 3} FPC spine segments")
    print(f"Added {len(ISLANDS) * 8} island branch routes")


if __name__ == "__main__":
    main()
