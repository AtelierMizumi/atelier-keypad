"""Chip variants of the AT32F405 LQFP-48 that the rev 2.0 board takes.

libhmk sizes flash from the driver's sector count (2 KB sectors) and puts the
wear-leveling store at the top. build.sh patches the copied libhmk tree, never
the submodule:

    python3 variant.py <build/fw/src> <chip>
"""
import sys
from pathlib import Path

CHIPS = {"cct7": 128, "cbt7": 64}   # 2 KB sectors: 256 KB, 128 KB

_BLOCK = "AT32F405XX = Driver("
_ANCHOR = f"num_sectors={CHIPS['cct7']}"


def patch_drivers(text: str, chip: str) -> str:
    """drivers.py text with the AT32F405XX flash sized for `chip`."""
    if chip not in CHIPS:
        raise ValueError(f"unknown chip {chip!r} (expected one of {', '.join(CHIPS)})")
    start = text.find(_BLOCK)
    end = text.find("\n)\n", start)
    if start < 0 or end < 0:
        raise ValueError(f"{_BLOCK!r} block not found in drivers.py")
    block = text[start:end]
    if block.count(_ANCHOR) != 1:
        raise ValueError(f"expected exactly one {_ANCHOR!r} in the AT32F405XX block; libhmk changed?")
    if chip == "cct7":
        return text
    return text[:start] + block.replace(_ANCHOR, f"num_sectors={CHIPS[chip]}") + text[end:]


def main(argv: list[str]) -> int:
    src, chip = Path(argv[1]), argv[2]
    path = src / "scripts" / "drivers.py"
    path.write_text(patch_drivers(path.read_text(), chip))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
