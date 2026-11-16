#!/usr/bin/env bash
# Builds the Atelier rev 2.0 firmware from the pinned libhmk submodule.
#   firmware/he/build.sh                -> build/fw/atelier-he.bin       (AT32F405CCT7, 256 KB)
#   firmware/he/build.sh --chip cbt7    -> build/fw/atelier-he-cbt7.bin  (AT32F405CBT7, 128 KB) + .elf
# PLATFORMIO_CORE_DIR may point at a roomy disk (the toolchain is a few hundred MB).
set -euo pipefail

chip=cct7
while [[ $# -gt 0 ]]; do
  case "$1" in
    --chip) chip="${2:-}"; shift 2 ;;
    *) echo "usage: $0 [--chip cct7|cbt7]" >&2; exit 2 ;;
  esac
done
case "$chip" in cct7) name=atelier-he ;; cbt7) name=atelier-he-cbt7 ;;
  *) echo "unknown chip: $chip (expected cct7 or cbt7)" >&2; exit 2 ;; esac

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../.." && pwd)"
out="$root/build/fw"
src="$out/src"

[[ -f "$here/libhmk/setup.py" ]] || git -C "$root" submodule update --init firmware/he/libhmk

# Fresh copy of the pinned library, only ever inside build/fw.
case "$src" in "$root"/build/fw/src) rm -rf -- "$src" ;; *) echo "refusing to clean $src" >&2; exit 1 ;; esac
mkdir -p "$src"
(cd "$here/libhmk" && git archive HEAD) | tar -x -C "$src"
cp -r "$here/keyboards/atelier-he" "$src/keyboards/"
# Esc and Retry as keys (issue #12): our module plus a small patch to libhmk's matrix.c
cp "$here"/ext/include/*.h "$src/include/"
cp "$here"/ext/src/*.c "$src/src/"
patch -p1 --forward --silent -d "$src" < "$here/ext/libhmk-digital-keys.patch"
# Flash size for the chip (libhmk puts the settings store at the top of flash)
python3 "$here/variant.py" "$src" "$chip"

pio=(pio)
# libhmk's build scripts import pydantic inside PlatformIO's own Python
command -v pio >/dev/null || pio=(uvx --from "platformio==6.1.18" --with "pydantic~=2.11" pio)
cd "$src"
uv run --quiet --no-project --with "pydantic~=2.11" python setup.py -k atelier-he
"${pio[@]}" run -e atelier-he
cp ".pio/build/atelier-he/firmware.bin" "$out/$name.bin"
if [[ "$chip" != cct7 ]]; then cp ".pio/build/atelier-he/firmware.elf" "$out/$name.elf"; fi
echo "built $out/$name.bin"
