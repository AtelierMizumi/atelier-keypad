"""The AT32F405CBT7 build (128 KB flash): build.sh --chip cbt7.

    cd firmware/he && uv run --no-project --with pytest --with pyelftools pytest -q tests/test_variant.py

libhmk sizes flash from the driver's sector count and puts the wear-leveling store at
its top, so a CBT7 image must be built for 64 sectors, not just be small. The ELF check
needs build/fw/atelier-he-cbt7.elf; it skips without it unless FW_REQUIRED=1 (CI sets it).
"""
import os
import sys
from pathlib import Path

import pytest

HE = Path(__file__).resolve().parents[1]
ROOT = HE.parents[1]
sys.path.insert(0, str(HE))

import variant  # noqa: E402

DRIVERS = HE / "libhmk" / "scripts" / "drivers.py"
ELF = ROOT / "build" / "fw" / "atelier-he-cbt7.elf"
needs_elf = pytest.mark.skipif(not ELF.exists() and os.environ.get("FW_REQUIRED") != "1",
                               reason="build.sh --chip cbt7 not run")

WL_BACKING = 8192 + 65536   # libhmk make.py defaults: WL virtual size + write log


def at32_block(text):
    start = text.index("AT32F405XX = Driver(")
    return text[start:text.index("\n)\n", start)]


def elf_symbols(path):
    from elftools.elf.elffile import ELFFile
    with open(path, "rb") as f:
        return {s.name: s["st_value"] for s in ELFFile(f).get_section_by_name(".symtab").iter_symbols()}


def test_cct7_leaves_drivers_unchanged():
    t = DRIVERS.read_text()
    assert variant.patch_drivers(t, "cct7") == t


def test_cbt7_halves_only_the_at32f405_flash():
    t = DRIVERS.read_text()
    p = variant.patch_drivers(t, "cbt7")
    assert "num_sectors=64" in at32_block(p)
    assert "num_sectors=128" not in at32_block(p)
    assert p.replace("num_sectors=64", "num_sectors=128", 1) == t


def test_unknown_chip_raises():
    with pytest.raises(ValueError):
        variant.patch_drivers(DRIVERS.read_text(), "rct7")


def test_missing_anchor_raises():
    with pytest.raises(ValueError):
        variant.patch_drivers("AT32F405XX = Driver(\n)\n", "cbt7")


@needs_elf
def test_cbt7_elf_fits_128k():
    sym = elf_symbols(ELF)
    assert sym["FLASH_SIZE"] == 128 * 1024
    assert sym["WL_BASE_ADDRESS"] + WL_BACKING <= 128 * 1024
    assert ELF.with_suffix(".bin").stat().st_size <= sym["WL_BASE_ADDRESS"]
