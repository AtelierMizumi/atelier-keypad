# Atelier6K / Atelier6K HE

An open-hardware **osu!** keypad across three revisions — from a self-taught 2022 high-school hobby board (**Rev 0**) to two AI-assisted, Python-generated, CI-verified 2026 designs: **Rev 1** (6-key mechanical on RP2040-Zero) and **Atelier6K HE — Rev 2.0** (3-key 8 kHz Hall-effect rapid-trigger keypad on AT32F405).

![Atelier6K HE Rev 2.0 PCB, top side](docs/images/rev2-pcb-top.png)

## Live Bilingual Showcase & Downloads (EN / 日本語)

| Resource | Link | Notes |
|---|---|---|
| **Interactive 3D & BOM Showcase (EN)** | https://minhthuan.dev/atelier-keypad/ | Playable 3D hero (type on the pad), case explode demo, two-key rapid-trigger demo, KiCanvas schematic/layout, client-side ZIP & BOM CSV |
| **日本語ショーケース（HDK様・企業向け）** | https://minhthuan.dev/atelier-keypad/?lang=ja#rev2 | 日本語UI・3Dケース分解ビュー・部品表（BOM）・ガーバー／DXF直接ダウンロード |
| **Prebuilt Design & Firmware Releases** | https://github.com/AtelierMizumi/atelier-keypad/releases | Ready-to-order Gerbers, Case DXFs, JLCPCB BOM/CPL, and compiled firmware (`.bin` / `.uf2`) |

> **日本語概要 / Japanese Summary:**
> 本リポジトリは、2022年に独学・趣味の個人プロジェクトとして設計した初代モデル（**Rev 0**・履歴書記載）から、2026年にAIの支援も活用してPython自動生成・CI検証を導入した **Rev 1（6キー・メカニカル）** および主力モデルの **Atelier6K HE（Rev 2.0・8 kHzアナログ磁気スイッチ／ラピッドトリガー対応）** までを収録しています。部品の混同を防ぐため、各リビジョンの部品表（BOM）および製造データは完全に分離されています。

---

## Revision Comparison

| Revision | Role & Status | MCU & Firmware | Keys & Switch | PCB & Automated Checks | BOM (UTF-8 CSV) & Docs |
|---|---|---|---|---|---|
| **Rev 2.0 · Atelier6K HE** | **Recommended Build Target** · AI-assisted · Order files, firmware & CI ready (not yet assembled) | `AT32F405CCT7` (256 KB) or `AT32F405CBT7` (128 KB) · `libhmk` v1.8.1, **8 kHz USB HS** | 3 × Gateron Magnetic Jade (TI `DRV5056A4`) + 2 × tact buttons | 76 × 70 mm, **1.2 mm FR-4 required** · **ERC 0 / DRC 0** · 40 HW + 15 case + 21 FW tests | [Rev 2.0 BOM](site/files/rev2/atelier6k-he-rev2-bom.csv) · [Board](docs/rev2-board.md) · [Ordering](docs/build/ordering.md) · [Bring-up](docs/rev2-bringup.md) |
| **Rev 1 · Atelier6K Rev 1** | **Mechanical Option** · AI-assisted · Ready to prototype (6-key layout from CV) | Waveshare `RP2040-Zero` · QMK/VIA, 1000 Hz, runtime debounce | 6 × MX hot-swap + 3 × tact buttons (9 direct pins) | 81.28 × 73.66 mm, 1.6 mm FR-4 + 1.6 mm FR-4 plate · **ERC 0 / DRC 0** | [Rev 1 BOM](site/files/rev1/atelier6k-rev1-bom.csv) · [Board](docs/rev1-board.md) · [Assessment](docs/rev1-assessment.md) |
| **Rev 0 · Atelier6K (2022)** | **Historical Record** · Self-taught 2022 CV original (kept unmodified; do not fabricate) | `ATmega32U4` (16 MHz) · QMK/VIA | 6 × MX hot-swap + 3 × tact buttons (3 × 3 diode matrix) | 81.28 × 73.66 mm, KiCad 6 · ERC 7 / DRC 240 errors | [Rev 0 BOM](site/files/rev0/atelier6k-rev0-bom.csv) · [Review](docs/rev0-review.md) · [Defects](docs/design-review.md) |

> [!IMPORTANT]
> **BOM Isolation:** Rev 2.0 (`Atelier6K HE`, Hall-effect) and Rev 1 / Rev 0 (mechanical MX) use completely different MCUs, switches, sensors, and PCBs. Always order strictly from one revision's BOM and fabrication package.

---

## Atelier6K HE — Rev 2.0 (Hall Effect, 8 kHz)

- **True 8 kHz USB High Speed & Direct ADC:** Uses the Artery `AT32F405` internal USB HS PHY (`12 MHz` HSE crystal + `12 kΩ 1%` `OTGHS_R`) and 3 dedicated ADC1 channels (`PA2/PA1/PA0`, 32× oversampling per key in 48 µs of every 125 µs frame). Supports both **AT32F405CCT7 (256 KB)** and **AT32F405CBT7 (128 KB)** via `firmware/he/build.sh --chip cbt7`.
- **Under-PCB Analog Sensing (1.2 mm FR-4):** TI `DRV5056A4QDBZR` linear Hall sensors sit on the underside of a **1.2 mm** PCB, matching Gateron's magnetic flux measurement distance (`~0.025 mm` modeled rapid-trigger floor) with `1 kΩ / 47 nF` RC filtering and a `600 Ω` ferrite-isolated `+3V3A` rail.
- **Flat Sealed Case & Grip:** 5-layer stacked acrylic enclosure (`3 mm` clear base + `5/2/2/2 mm` translucent blue) with `0.5 mm` EVA cover gasket, `M3 × 14 mm` non-magnetic **nylon** fasteners, conformal coating allowance, and a full-underside `1.5 mm` silicone grip pad (`50 mm` scale bar included in every DXF).
- **Automated Verification & Bring-up:** All schematic, layout, netlist parity, case geometry, and firmware variant checks run in CI ([docs/rev2-board.md](docs/rev2-board.md)); physical assembly follows a 5-stage isolated verification plan ([docs/rev2-bringup.md](docs/rev2-bringup.md), tracked in [docs/build/rev2-build-log.md](docs/build/rev2-build-log.md) and [docs/build/order-plan.md](docs/build/order-plan.md)).

| Rev 2.0 Top (Art & Switches) | Rev 2.0 Bottom (AT32F405 & Hall Sensors) |
|---|---|
| ![Rev 2.0 PCB top](docs/images/rev2-pcb-top.png) | ![Rev 2.0 PCB bottom](docs/images/rev2-pcb-bottom.png) |

---

## Rev 1 (Mechanical 6-Key, RP2040-Zero) & Rev 0 (2022 Original)

`hardware/rev1/` preserves the original 6-key + 3-button layout while fixing every electrical issue identified in the 2026 desk review of Rev 0: adds a `500 mA` VBUS polyfuse, `74AHCT1G125` 3.3 V → 5 V LED buffer, per-LED `100 nF` decoupling, and a separate `1.6 mm` FR-4 switch plate (`plate-gerbers/`). See [docs/rev1-board.md](docs/rev1-board.md) and [docs/rev1-assessment.md](docs/rev1-assessment.md).

> [!WARNING]
> **Rev 0 (2022) is an unverified archive.** A [design review](docs/design-review.md) found missing VBUS over-current protection and an LED pin conflict. Treat `hardware/atelier6k/` and tag `rev0-kicad6` as a historical reference; fabricate **Rev 1** or **Rev 2.0** instead.

| Rev 0 Top (2022) | Rev 1 Top (2026) | Rev 0 Case Exploded |
|---|---|---|
| ![Rev 0 PCB top](docs/images/pcb-top.png) | ![Rev 1 PCB top](docs/images/rev1-pcb-top.png) | ![Rev 0 case exploded](docs/images/case-exploded.png) |

---

## Repository Layout

| Path | Contents |
|---|---|
| `hardware/he/` | Rev 2.0 (`Atelier6K HE`) Python circuit/PCB/router generators, KiCad 10 project, `bom.csv`, and `tests/` |
| `hardware/rev1/` | Rev 1 (`RP2040-Zero`) Python circuit/PCB/router generators, KiCad 10 project, `fab.py`, and `tests/` |
| `hardware/atelier6k/` | Rev 0 (`ATmega32U4`, 2022) original KiCad 6 project and `hardware/bom.csv` |
| `hardware/libs/` | KiCad footprint/symbol libraries (submodules) and local verified footprints |
| `firmware/he/` | Rev 2.0 `libhmk` v1.8.1 config, Esc/Retry digital-key extension, `AT32F405CCT7`/`CBT7` builds, and tests |
| `firmware/atelier6k/` | Rev 1 QMK + VIA firmware (`RP2040-Zero`, 1000 Hz, runtime release debounce) and tests |
| `firmware/legacy-2022/` | Original 2022 Rev 0 QMK firmware archive |
| `case/` | Parametric DXF & Three.js JSON generators (`generate.py`, `generate_he.py`, `plate_pcb.py`) and tests |
| `tools/he_model/`, `tools/pcb_art/`, `tools/glb/` | Magnetic field & budget model, four-tone PCB art generator, and GLB quantization helpers |
| `site/` | Bilingual EN/JA P3R-styled 3D showcase (`minhthuan.dev/atelier-keypad/`) with client-side ZIP packager |
| `scripts/` | `he.sh`, `rev1.sh`, `fab.sh`, `export.sh`, `export-site-data.py`, `check-assets.sh` |
| `docs/` | Board specs, bring-up procedure, ordering & sourcing guides, ERC/DRC reports, and renders |

Clone with submodules:

```sh
git clone --recurse-submodules https://github.com/AtelierMizumi/atelier-keypad.git
```

Regenerate site BOM/design-pack data, verify assets, and run tests:

```sh
python3 scripts/export-site-data.py
./scripts/check-assets.sh
uv run --no-project --with pytest pytest -q site/tests/test_site_data.py
```

---

## License

- **Hardware (`hardware/`, `case/`):** [CERN-OHL-P v2](LICENSES/CERN-OHL-P-2.0.txt)
- **Rev 0 / Rev 1 Firmware (`firmware/atelier6k/`, `firmware/legacy-2022/`):** [GPL-2.0-or-later](LICENSES/GPL-2.0-or-later.txt) (QMK)
- **Rev 2.0 Firmware (`firmware/he/`):** GPL-3.0 (`libhmk` v1.8.1 — see [firmware/he/README.md](firmware/he/README.md))
- Third-party libraries under `hardware/libs/` retain their respective licenses.
