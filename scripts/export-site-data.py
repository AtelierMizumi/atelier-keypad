#!/usr/bin/env python3
"""Generate site/data/showcase-data.json and stage plain-text design files under site/files/.

Single source of truth:
- Rev 2.0 (Atelier6K HE): hardware/he/circuit.py, hardware/he/bom.csv, docs/reports/he-{erc,drc}.json,
  build/fab/rev2.0/, case/dxf-he/
- Rev 1 (Atelier6K Rev 1): hardware/rev1/circuit.py, docs/reports/rev1-{erc,drc}.json,
  build/fab/rev1/, case/dxf-rev1/
- Rev 0 (Atelier6K Original): hardware/bom.csv, docs/reports/{erc,drc}.json,
  hardware/gerbers/rev0/, case/dxf/

Never stages binary archive formats (.zip, .rar, .7z, .pdf, .docx, .xlsx, .pptx).
"""
from __future__ import annotations

import csv
import importlib
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
FILES_DIR = SITE / "files"
DATA_DIR = SITE / "data"

ALLOWED_GERBER_EXTS = {
    ".gbr", ".gtl", ".gbl", ".gts", ".gbs", ".gto", ".gbo",
    ".gtp", ".gbp", ".gm1", ".drl", ".gbrjob", ".rpt",
}


def _ref_key(ref: str) -> tuple[str, int]:
    head = ref.rstrip("0123456789")
    return head, int(ref[len(head):] or 0)


def _load_circuit(subdir: str):
    path = str(ROOT / "hardware" / subdir)
    if path not in sys.path:
        sys.path.insert(0, path)
    if "circuit" in sys.modules:
        del sys.modules["circuit"]
    return importlib.import_module("circuit")


def _erc_drc_counts(erc_path: Path, drc_path: Path) -> dict[str, int]:
    erc = json.loads(erc_path.read_text(encoding="utf-8"))
    drc = json.loads(drc_path.read_text(encoding="utf-8"))
    erc_viols = [v for s in erc.get("sheets", []) for v in s.get("violations", [])]
    drc_viols = drc.get("violations", [])
    return {
        "ercErrors": sum(1 for v in erc_viols if v.get("severity") == "error"),
        "ercWarnings": sum(1 for v in erc_viols if v.get("severity") == "warning"),
        "drcErrors": sum(1 for v in drc_viols if v.get("severity") == "error"),
        "drcWarnings": sum(1 for v in drc_viols if v.get("severity") == "warning"),
        "unconnected": len(drc.get("unconnected_items", [])),
        "schematicParity": len(drc.get("schematic_parity", [])),
    }


def _stage_tree(src_dir: Path, dst_dir: Path, exts: set[str] | None = None) -> list[Path]:
    dst_dir.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    for src in sorted(src_dir.iterdir()):
        if not src.is_file():
            continue
        if exts is not None and src.suffix.lower() not in exts:
            continue
        dst = dst_dir / src.name
        shutil.copy2(src, dst)
        copied.append(dst)
    return copied


def _write_bom_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([
            "Category", "Part/MPN", "Designators", "Package", "LCSC",
            "QtyUsed", "QtyRecommended", "Role_EN", "Role_JA", "Note_EN", "Note_JA",
        ])
        for r in rows:
            w.writerow([
                r["category"],
                r["part"],
                r["designators"],
                r["package"],
                r["lcsc"],
                r["qtyUsed"],
                r["qtyOrder"],
                r["role"]["en"],
                r["role"]["ja"],
                r["note"]["en"],
                r["note"]["ja"],
            ])


# ------------------------------------------------------------------ Metadata maps
REV2_PART_META = {
    ("AT32F405CCT7", "LQFP-48_7x7mm_P0.5mm"): {
        "category": "ic",
        "part": "Artery AT32F405CCT7 (or AT32F405CBT7)",
        "package": "LQFP-48 (7×7 mm, 0.5 mm pitch)",
        "qtyOrder": 2,
        "role": {"en": "MCU (USB HS 8 kHz + 12-bit ADC)", "ja": "MCU（USB HS 8 kHz + 12bit ADC内蔵）"},
        "note": {
            "en": "256 KB (CCT7) or 128 KB (AT32F405CBT7, separate firmware-cbt7.bin). Bare chip or harvested from WeAct Core Board.",
            "ja": "256 KB版（CCT7）または128 KB版（AT32F405CBT7、専用ファームウェアあり）。単体品またはWeActコアボードから実装。",
        },
    },
    ("DRV5056A4", "SOT-23"): {
        "category": "ic",
        "part": "TI DRV5056A4QDBZR",
        "package": "SOT-23-3",
        "qtyOrder": 4,
        "role": {"en": "Linear Hall-effect sensor (1.2 mm under-PCB)", "ja": "リニアホールセンサー（1.2 mm基板裏面実装）"},
        "note": {
            "en": "Must be QDBZR (SOT-23). Reads north-down magnet through 1.2 mm PCB; fallback DRV5055A4 if south-down.",
            "ja": "QDBZR（SOT-23）指定。1.2 mm厚基板越しにN極下向き磁石を検出。S極下向きの場合はDRV5055A4で代替可。",
        },
    },
    ("LP5907MFX-3.3", "SOT-23-5"): {
        "category": "ic",
        "part": "TI LP5907MFX-3.3",
        "package": "SOT-23-5",
        "qtyOrder": 2,
        "role": {"en": "3.3 V low-noise LDO regulator", "ja": "3.3 V 低ノイズLDOレギュレータ"},
        "note": {
            "en": "Supplies MCU + analog VDDA rail (via 600 Ω ferrite bead).",
            "ja": "MCUおよびアナログ電源VDDA（600 Ωフェライトビーズ経由）を供給。",
        },
    },
    ("USBLC6-2SC6", "SOT-23-6"): {
        "category": "ic",
        "part": "ST USBLC6-2SC6",
        "package": "SOT-23-6",
        "qtyOrder": 2,
        "role": {"en": "USB 2.0 HS ESD protection array", "ja": "USB 2.0 HS ESD保護アレイ"},
        "note": {
            "en": "Low-capacitance ESD protection placed beside USB-C port.",
            "ja": "USB-Cポート直近に配置する低容量ESD保護素子。",
        },
    },
    ("74AHCT1G125", "SOT-23-5"): {
        "category": "ic",
        "part": "74AHCT1G125GW/DBVR",
        "package": "SOT-23-5",
        "qtyOrder": 2,
        "role": {"en": "3.3 V → 5 V LED data level shifter", "ja": "3.3 V → 5 V LED信号レベルシフタ"},
        "note": {
            "en": "Buffers PB0 PWM/DMA data up to 5 V logic for SK6812MINI-E.",
            "ja": "PB0からのLEDデータ信号をSK6812MINI-E用の5 Vロジックへ変換。",
        },
    },
    ("SK6812MINI-E", "LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount"): {
        "category": "ic",
        "part": "SK6812MINI-E (reverse-mount RGB)",
        "package": "3.2×2.8 mm reverse-mount",
        "qtyOrder": 10,
        "role": {"en": "3 key LEDs (bottom) + 4 underglow LEDs (top)", "ja": "キー照明×3（裏面）＋アンダーグロー×4（表面）"},
        "note": {
            "en": "Pinout verified corner-by-corner against datasheet bottom view.",
            "ja": "データシート底面図と各角のピン配置・面取り方向を実照合済み。",
        },
    },
    ("12MHz", "Crystal_SMD_3225-4Pin_3.2x2.5mm"): {
        "category": "ic",
        "part": "12.000 MHz Crystal (YXC X322512MSB4SI)",
        "package": "SMD 3225 (3.2×2.5 mm)",
        "qtyOrder": 2,
        "role": {"en": "HSE 12 MHz clock for USB HS PHY", "ja": "USB HS PHY用 12 MHz水晶振動子"},
        "note": {
            "en": "20 pF load capacitance; required 12 MHz for AT32F405 OTGHS PHY.",
            "ja": "負荷容量20 pF。AT32F405のOTGHS PHY動作に12 MHz指定が必須。",
        },
    },
    ("USB-C", "USB_C_Receptacle_HRO_TYPE-C-31-M-12"): {
        "category": "ic",
        "part": "HRO TYPE-C-31-M-12 (16-pin USB-C)",
        "package": "SMD 16-pin mid/top-mount",
        "qtyOrder": 2,
        "role": {"en": "USB Type-C receptacle", "ja": "USB Type-C レセプタクル"},
        "note": {
            "en": "USB 2.0 High Speed (480 Mbps) with 5.1 kΩ CC pulldowns.",
            "ja": "USB 2.0 High Speed（480 Mbps）対応・CCピン5.1 kΩプルダウン。",
        },
    },
    ("500mA", "Fuse_1206_3216Metric_Pad1.42x1.75mm_HandSolder"): {
        "category": "passive",
        "part": "Polyfuse 500 mA (PTC resettable)",
        "package": "1206",
        "qtyOrder": 2,
        "role": {"en": "VBUS over-current protection", "ja": "VBUS 過電流保護ポリフューズ"},
        "note": {
            "en": "Protects host USB port against shorts or full-white LED surge.",
            "ja": "短絡やLED全点灯時の過電流からホストUSBポートを保護。",
        },
    },
    ("600R@100MHz", "L_0603_1608Metric"): {
        "category": "passive",
        "part": "Ferrite Bead 600 Ω @ 100 MHz",
        "package": "0603",
        "qtyOrder": 2,
        "role": {"en": "Analog rail filter (+3V3 → +3V3A)", "ja": "アナログ電源フィルタ（+3V3 → +3V3A）"},
        "note": {
            "en": "Isolates Hall sensors & MCU VDDA from digital switching noise.",
            "ja": "ホールセンサーおよびVDDAをデジタルノイズから分離。",
        },
    },
    ("100nF", "C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 100 nF (X7R/X5R, ≥16 V)",
        "package": "0603",
        "qtyOrder": 25,
        "role": {"en": "Decoupling (MCU, sensors, every LED)", "ja": "デカップリングコンデンサ（MCU・センサー・全LED）"},
        "note": {"en": "Includes spares for hot-air assembly.", "ja": "手実装・リワーク用の予備数量を含む。"},
    },
    ("1uF", "C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 1 µF (X7R/X5R, ≥16 V)",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "LDO & MCU supply decoupling", "ja": "LDO・MCU電源用デカップリング"},
        "note": {"en": "Standard 0603 ceramic capacitor.", "ja": "標準0603積層セラミックコンデンサ。"},
    },
    ("4.7uF", "C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 4.7 µF (X5R/X7R, ≥16 V)",
        "package": "0805",
        "qtyOrder": 5,
        "role": {"en": "VBUS / +5V bulk decoupling", "ja": "VBUS / +5V バルクコンデンサ"},
        "note": {"en": "Bulk capacitance at USB input & LED rail.", "ja": "USB入力およびLED電源ラインの安定化用。"},
    },
    ("47nF", "C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 47 nF (C0G/X7R, ≥16 V)",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "Hall RC low-pass filter (fc ≈ 3.4 kHz)", "ja": "ホール信号RCローパスフィルタ（fc ≈ 3.4 kHz）"},
        "note": {"en": "Paired with 1 kΩ (R10–R12) before ADC1_IN0..2.", "ja": "1 kΩ（R10–R12）と組んでADC入力ノイズを低減。"},
    },
    ("33pF", "C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 33 pF (C0G/NP0, ±5 %)",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "12 MHz crystal load capacitors", "ja": "12 MHz水晶用負荷容量コンデンサ"},
        "note": {"en": "Sized for 20 pF CL with ~4 pF PCB stray.", "ja": "浮遊容量約4 pFを考慮し負荷容量20 pFに整合。"},
    },
    ("4.7nF", "C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 4.7 nF (≥50 V)",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "USB shield RC drain", "ja": "USBシールドRC接地用"},
        "note": {"en": "Parallel with 1 MΩ (R3) to ground.", "ja": "1 MΩ（R3）と並列でUSBシールドを接地。"},
    },
    ("1k", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "Resistor 1 kΩ (±1 % / ±5 %)",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "Hall RC filter series resistor", "ja": "ホール信号RCフィルタ直列抵抗"},
        "note": {"en": "Paired with 47 nF (C4–C6).", "ja": "47 nF（C4–C6）とRCフィルタを構成。"},
    },
    ("5.1k", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "Resistor 5.1 kΩ (±1 %)",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "USB-C CC2 pull-down", "ja": "USB-C CC2 プルダウン抵抗"},
        "note": {"en": "Note: CC1 uses 0402 (R1) while CC2 uses 0603 (R2).", "ja": "注意：CC1（R1）は0402サイズ、CC2（R2）は0603サイズ。"},
    },
    ("5.1k", "R_0402_1005Metric"): {
        "category": "passive",
        "part": "Resistor 5.1 kΩ (±1 %)",
        "package": "0402",
        "qtyOrder": 5,
        "role": {"en": "USB-C CC1 pull-down (under pad)", "ja": "USB-C CC1 プルダウン抵抗（パッド直下）"},
        "note": {"en": "0402 package required to clear USB differential pair.", "ja": "USB差動ペアとの配線クリアランス確保のため0402指定。"},
    },
    ("12k 1%", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "Resistor 12 kΩ (±1 % precision)",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "AT32F405 OTGHS_R reference resistor", "ja": "AT32F405 OTGHS_R 基準抵抗（精度1%必須）"},
        "note": {"en": "1 % tolerance required for USB High Speed PHY.", "ja": "USB High Speed PHY動作のため許容差1%必須。"},
    },
    ("10k", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "Resistor 10 kΩ",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "BOOT0 pull-down", "ja": "BOOT0 プルダウン抵抗"},
        "note": {"en": "Keeps MCU in normal boot unless SW3 is held.", "ja": "通常起動時にBOOT0をLOWへ固定。"},
    },
    ("1M", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "Resistor 1 MΩ",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "USB shield bleed resistor", "ja": "USBシールド静電気逃がし抵抗"},
        "note": {"en": "Parallel with 4.7 nF (C30).", "ja": "4.7 nF（C30）と並列接続。"},
    },
    ("330", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "Resistor 330 Ω",
        "package": "0603",
        "qtyOrder": 5,
        "role": {"en": "LED data series damping resistor", "ja": "LED信号ライン直列ダンピング抵抗"},
        "note": {"en": "Protects DIN of first SK6812MINI-E.", "ja": "1個目のSK6812MINI-E DIN端子保護用。"},
    },
    ("Esc", "SW_PUSH_6mm_H7.3mm"): {
        "category": "mech",
        "part": "Tact Switch 6×6 mm THT (H = 7.3 mm)",
        "package": "THT 6×6 mm H7.3 mm",
        "qtyOrder": 2,
        "role": {"en": "Esc / Retry side buttons (SW1 & SW2)", "ja": "Esc / Retry サイドボタン（SW1・SW2）"},
        "note": {"en": "Combined Esc (SW1) + Retry (SW2) = 2 pcs used.", "ja": "Esc（SW1）とRetry（SW2）で計2個使用。"},
    },
    ("BOOT", "SW_SPST_TL3342"): {
        "category": "mech",
        "part": "Tact Switch TL3342 SMD (BOOT0)",
        "package": "SMD 5.2×5.2 mm",
        "qtyOrder": 2,
        "role": {"en": "DFU bootloader button (bottom access)", "ja": "DFU書込用BOOTボタン（底面アクセス）"},
        "note": {"en": "Accessible through hole in acrylic base.", "ja": "ベース板の穴からピン等で押下可能。"},
    },
}

REV2_EXTRA_MECH = [
    {
        "category": "mech",
        "part": "Gateron Magnetic Jade (PCB-mount, no center post)",
        "designators": "K1,K2,K3",
        "designatorsList": ["K1", "K2", "K3"],
        "package": "PCB-mount HE switch",
        "lcsc": "Switch shop",
        "qtyUsed": 3,
        "qtyOrder": 4,
        "onPcb": False,
        "role": {"en": "Magnetic linear switches (north-down magnet)", "ja": "磁気リニアスイッチ（N極下向き・センターポスト無し）"},
        "note": {
            "en": "3 used + 1 spare. Must be PCB-mount with NO center plastic peg.",
            "ja": "3個使用＋予備1個。基板穴干渉防止のためセンターピン無しのPCBマウント品を使用。",
        },
    },
    {
        "category": "mech",
        "part": "1u MX-stem Keycaps (DSA / Cherry / OEM)",
        "designators": "KEY1–KEY3",
        "designatorsList": [],
        "package": "1u MX stem",
        "lcsc": "General",
        "qtyUsed": 3,
        "qtyOrder": 4,
        "onPcb": False,
        "role": {"en": "Keycaps for the 3 magnetic keys", "ja": "磁気キー用 1u キーキャップ"},
        "note": {"en": "Any standard 1u MX-compatible keycap.", "ja": "標準MX軸互換の1uキーキャップが使用可能。"},
    },
    {
        "category": "mech",
        "part": "Laser-cut Acrylic Case (5 layers, DXF in pack)",
        "designators": "CASE",
        "designatorsList": [],
        "package": "3 mm clear + 5/2/2/2 mm blue",
        "lcsc": "Laser cut",
        "qtyUsed": 1,
        "qtyOrder": 1,
        "onPcb": False,
        "role": {"en": "Sealed stacked acrylic enclosure", "ja": "密閉型積層アクリルケース（5層）"},
        "note": {
            "en": "DXFs in mm with 50 mm scale bar: 3 mm clear base; 5/2/2/2 mm translucent blue.",
            "ja": "50 mmスケールバー付きmm単位DXF付属。透明3 mmベース＋青半透明5/2/2/2 mm。",
        },
    },
    {
        "category": "mech",
        "part": "Nylon M3 × 14 mm Screws & M3 Nuts",
        "designators": "H1–H4",
        "designatorsList": [],
        "package": "M3 × 14 mm (Nylon)",
        "lcsc": "Hardware",
        "qtyUsed": 4,
        "qtyOrder": 8,
        "onPcb": False,
        "role": {"en": "Non-magnetic case fasteners", "ja": "ケース固定用ナイロンねじ・ナット（非磁性）"},
        "note": {
            "en": "Nylon chosen to avoid distorting Hall magnetic fields and insulate ESD.",
            "ja": "ホールセンサーへの磁気干渉防止および静電絶縁のためナイロン製を使用。",
        },
    },
    {
        "category": "mech",
        "part": "EVA Foam (0.5 mm & 1.0 mm) + 1.5 mm Silicone Grip Pad",
        "designators": "GASKET,PAD",
        "designatorsList": [],
        "package": "Sheet / DXF cut",
        "lcsc": "Hardware",
        "qtyUsed": 1,
        "qtyOrder": 1,
        "onPcb": False,
        "role": {"en": "Cover gasket, PCB cushion strips, full underside grip", "ja": "防塵ガスケット・基板クッション・全面シリコングリップ"},
        "note": {
            "en": "Silicone pad cut to atelier-he-pad-1.5mm-silicone.dxf keeps pad flat without rocking.",
            "ja": "底面全面を1.5 mmシリコンパッドで覆い、手首の横押しでもガタつかない設計。",
        },
    },
]


REV1_PART_META = {
    ("RP2040-Zero", "RP2040-Zero_Flush"): {
        "category": "ic",
        "part": "Waveshare RP2040-Zero (castellated module)",
        "package": "Castellated module (23.5×18 mm)",
        "lcsc": "C5350143",
        "qtyOrder": 1,
        "role": {"en": "MCU module (USB-C, 1000 Hz QMK/VIA)", "ja": "MCUモジュール（USB-C内蔵・1000 Hz QMK/VIA対応）"},
        "note": {"en": "Hand-soldered flush under PCB; notch cut in PCB.", "ja": "基板裏面に面付け手はんだ実装（基板側に切り欠きあり）。"},
    },
    ("74AHCT1G125", "SOT-23-5_HandSoldering"): {
        "category": "ic",
        "part": "74AHCT1G125GW/DBVR",
        "package": "SOT-23-5",
        "qtyOrder": 2,
        "role": {"en": "3.3 V → 5 V LED data level shifter", "ja": "3.3 V → 5 V LED信号レベルシフタ"},
        "note": {"en": "Drives SK6812MINI-E chain from GP3.", "ja": "GP3のLED信号を5 Vロジックへ変換。"},
    },
    ("SK6812MINI-E", "LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount"): {
        "category": "ic",
        "part": "SK6812MINI-E (reverse-mount RGB)",
        "package": "3.2×2.8 mm reverse-mount",
        "qtyOrder": 12,
        "role": {"en": "6 per-key LEDs (bottom) + 4 underglow LEDs (top)", "ja": "キー照明×6（裏面）＋アンダーグロー×4（表面）"},
        "note": {"en": "Pinout checked corner-by-corner against datasheet.", "ja": "データシート底面図に基づきピン配置検証済み。"},
    },
    ("500mA", "Fuse_1206_3216Metric_Pad1.42x1.75mm_HandSolder"): {
        "category": "passive",
        "part": "Polyfuse 500 mA",
        "package": "1206",
        "qtyOrder": 2,
        "role": {"en": "VBUS over-current protection", "ja": "VBUS 過電流保護ポリフューズ"},
        "note": {"en": "Added in Rev 1 to fix Rev 0 fuse omission.", "ja": "Rev 0の保護欠如を修正するため追加。"},
    },
    ("4.7uF", "C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 4.7 µF",
        "package": "0805",
        "qtyOrder": 3,
        "role": {"en": "+5V rail bulk capacitor", "ja": "+5Vライン用バルクコンデンサ"},
        "note": {"en": "Standard 0805 MLCC.", "ja": "標準0805積層セラミックコンデンサ。"},
    },
    ("100nF", "C_0603_1608Metric_Pad1.08x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "MLCC 100 nF",
        "package": "0603",
        "qtyOrder": 15,
        "role": {"en": "Per-LED & buffer decoupling", "ja": "全LED・バッファ用デカップリング"},
        "note": {"en": "1 capacitor dedicated to each of 10 LEDs + U2.", "ja": "LED 10個すべてとU2に個別配置。"},
    },
    ("330", "R_0603_1608Metric_Pad0.98x0.95mm_HandSolder"): {
        "category": "passive",
        "part": "Resistor 330 Ω",
        "package": "0603",
        "qtyOrder": 3,
        "role": {"en": "LED data series resistor", "ja": "LED信号ライン直列抵抗"},
        "note": {"en": "Between 74AHCT1G125 output and D1 DIN.", "ja": "レベルシフタ出力とD1の間に挿入。"},
    },
    ("MX hot-swap", "MXOnly-1U-Hotswap"): {
        "category": "mech",
        "part": "Kailh MX Hot-Swap Socket",
        "package": "SMD Kailh MX",
        "lcsc": "C2803347 / shop",
        "qtyOrder": 8,
        "role": {"en": "6 hot-swap mechanical switch sockets", "ja": "6キー用ホットスワップソケット"},
        "note": {"en": "Hand-soldered on bottom side.", "ja": "基板裏面に手はんだ実装。"},
    },
    ("6x6 tact", "SW_PUSH_6mm_H13mm"): {
        "category": "mech",
        "part": "Tact Switch 6×6 mm THT (H = 13 mm)",
        "package": "THT 6×6 mm H13 mm",
        "lcsc": "Local / LCSC",
        "qtyOrder": 4,
        "role": {"en": "3 side macro/function buttons", "ja": "側面ファンクションボタン×3"},
        "note": {"en": "Direct GPIO pins GP5–GP7.", "ja": "GP5–GP7へダイレクト配線。"},
    },
}

REV1_EXTRA_MECH = [
    {
        "category": "mech",
        "part": "Cherry MX / compatible 5-pin Mechanical Switches",
        "designators": "MX1–MX6",
        "designatorsList": [],
        "package": "MX 5-pin",
        "lcsc": "Switch shop",
        "qtyUsed": 6,
        "qtyOrder": 6,
        "onPcb": False,
        "role": {"en": "6 mechanical key switches", "ja": "メカニカルキースイッチ×6"},
        "note": {"en": "Any standard 3-pin or 5-pin MX switch.", "ja": "標準3ピン／5ピンMXスイッチ対応。"},
    },
    {
        "category": "mech",
        "part": "1u MX Keycaps",
        "designators": "KEY1–KEY6",
        "designatorsList": [],
        "package": "1u MX stem",
        "lcsc": "General",
        "qtyUsed": 6,
        "qtyOrder": 6,
        "onPcb": False,
        "role": {"en": "Keycaps for 6 main keys", "ja": "メインキー用 1uキーキャップ×6"},
        "note": {"en": "Standard MX stem.", "ja": "標準MX軸対応。"},
    },
    {
        "category": "mech",
        "part": "1.6 mm FR4 Switch Plate + 3 Acrylic Case Layers + M3×14 Screws",
        "designators": "PLATE,CASE",
        "designatorsList": [],
        "package": "FR4 + Acrylic + M3",
        "lcsc": "PCB + Laser",
        "qtyUsed": 1,
        "qtyOrder": 1,
        "onPcb": False,
        "role": {"en": "Switch plate (plate-gerbers/) & stacked acrylic case", "ja": "FR4スイッチプレート＋積層アクリルケース＋M3ねじ"},
        "note": {
            "en": "Base has BOOT/RESET holes for RP2040-Zero.",
            "ja": "ベース板にRP2040-ZeroのBOOT/RESET操作用穴あり。",
        },
    },
]


def build_rev2_bom(he_circuit) -> list[dict]:
    groups = defaultdict(list)
    for p in he_circuit.parts():
        if p.ref.startswith("TP"):
            continue
        fp = p.footprint.split(":")[-1]
        # Combine Esc and Retry (identical SW_PUSH_6mm_H7.3mm, LCSC C493231)
        key_val = "Esc" if p.value in ("Esc", "Retry") else p.value
        groups[(key_val, fp, he_circuit.lcsc(p))].append(p.ref)

    rows: list[dict] = []
    for (val, fp, lcsc_code), refs in sorted(groups.items(), key=lambda g: _ref_key(min(g[1], key=_ref_key))):
        refs_sorted = sorted(refs, key=_ref_key)
        meta = REV2_PART_META[(val, fp)]
        rows.append({
            "category": meta["category"],
            "part": meta["part"],
            "designators": ",".join(refs_sorted),
            "designatorsList": refs_sorted,
            "package": meta["package"],
            "lcsc": lcsc_code or "N/A (WeAct / agency)",
            "qtyUsed": len(refs_sorted),
            "qtyOrder": meta["qtyOrder"],
            "onPcb": True,
            "role": meta["role"],
            "note": meta["note"],
        })
    rows.extend(REV2_EXTRA_MECH)
    return rows


def build_rev1_bom(r1_circuit) -> list[dict]:
    groups = defaultdict(list)
    for p in r1_circuit.parts():
        if p.ref.startswith("TP"):
            continue
        fp = p.footprint.split(":")[-1]
        groups[(p.value, fp, r1_circuit.lcsc(p))].append(p.ref)

    rows: list[dict] = []
    for (val, fp, lcsc_code), refs in sorted(groups.items(), key=lambda g: _ref_key(min(g[1], key=_ref_key))):
        refs_sorted = sorted(refs, key=_ref_key)
        meta = REV1_PART_META[(val, fp)]
        rows.append({
            "category": meta["category"],
            "part": meta["part"],
            "designators": ",".join(refs_sorted),
            "designatorsList": refs_sorted,
            "package": meta["package"],
            "lcsc": meta.get("lcsc") or lcsc_code or "General",
            "qtyUsed": len(refs_sorted),
            "qtyOrder": meta["qtyOrder"],
            "onPcb": True,
            "role": meta["role"],
            "note": meta["note"],
        })
    rows.extend(REV1_EXTRA_MECH)
    return rows


def build_rev0_bom() -> list[dict]:
    rows: list[dict] = []
    with open(ROOT / "hardware" / "bom.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            val = r["Value"]
            if val == "MountingHole":
                continue
            refs = [x.strip() for x in r["Refs"].split(",") if x.strip()]
            qty = int(r["Qty"])
            fp = r["Footprint"].split(":")[-1]
            cat = "ic" if any(k in val for k in ("ATmega", "PRTR", "USB", "16Mhz", "SK6812")) else (
                "mech" if any(k in val for k in ("Cherry", "SW_DPST", "RESET")) else "passive"
            )
            rows.append({
                "category": cat,
                "part": val.replace("{slash}", "/"),
                "designators": ",".join(refs),
                "designatorsList": refs,
                "package": fp,
                "lcsc": "2022 archive",
                "qtyUsed": qty,
                "qtyOrder": qty,
                "onPcb": True,
                "role": {"en": "Original 2022 schematic part", "ja": "2022年オリジナル設計部品"},
                "note": {
                    "en": "Historical record only (do not order Rev 0 directly; use Rev 1 or Rev 2.0).",
                    "ja": "記録用アーカイブ（直接製造非推奨：製造にはRev 1またはRev 2.0をご使用ください）。",
                },
            })
    return rows


def main() -> None:
    if FILES_DIR.exists():
        shutil.rmtree(FILES_DIR)
    FILES_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------ Stage files
    # Rev 2.0
    r2_gerbers = _stage_tree(ROOT / "build/fab/rev2.0/gerbers", FILES_DIR / "rev2/gerbers", ALLOWED_GERBER_EXTS)
    r2_dxf = _stage_tree(ROOT / "case/dxf-he", FILES_DIR / "rev2/case-dxf", {".dxf"})
    for fname in ("bom-jlcpcb.csv", "cpl-jlcpcb.csv", "README.txt"):
        shutil.copy2(ROOT / "build/fab/rev2.0" / fname, FILES_DIR / "rev2" / fname)

    # Rev 1
    r1_gerbers = _stage_tree(ROOT / "build/fab/rev1/gerbers", FILES_DIR / "rev1/gerbers", ALLOWED_GERBER_EXTS)
    r1_plate = _stage_tree(ROOT / "build/fab/rev1/plate-gerbers", FILES_DIR / "rev1/plate-gerbers", ALLOWED_GERBER_EXTS)
    r1_dxf = _stage_tree(ROOT / "case/dxf-rev1", FILES_DIR / "rev1/case-dxf", {".dxf"})
    for fname in ("bom-jlcpcb.csv", "cpl-jlcpcb.csv", "hand-parts.csv", "README.txt"):
        shutil.copy2(ROOT / "build/fab/rev1" / fname, FILES_DIR / "rev1" / fname)

    # Rev 0
    r0_gerbers = _stage_tree(ROOT / "hardware/gerbers/rev0", FILES_DIR / "rev0/gerbers", ALLOWED_GERBER_EXTS)
    r0_dxf = _stage_tree(ROOT / "case/dxf", FILES_DIR / "rev0/case-dxf", {".dxf"})

    # ------------------------------------------------------------ Build BOMs
    he_circuit = _load_circuit("he")
    r1_circuit = _load_circuit("rev1")

    rev2_bom = build_rev2_bom(he_circuit)
    rev1_bom = build_rev1_bom(r1_circuit)
    rev0_bom = build_rev0_bom()

    _write_bom_csv(FILES_DIR / "rev2/atelier6k-he-rev2-bom.csv", rev2_bom)
    _write_bom_csv(FILES_DIR / "rev1/atelier6k-rev1-bom.csv", rev1_bom)
    _write_bom_csv(FILES_DIR / "rev0/atelier6k-rev0-bom.csv", rev0_bom)

    def rel(p: Path) -> str:
        return p.relative_to(SITE).as_posix()

    # ------------------------------------------------------------ JSON payload
    payload = {
        "revisions": {
            "2": {
                "id": "2",
                "name": {"en": "Atelier6K HE (Rev 2.0)", "ja": "Atelier6K HE（Rev 2.0）"},
                "statusBadge": {"en": "Recommended Build Target", "ja": "製作推奨・主力モデル"},
                "checks": {
                    **_erc_drc_counts(ROOT / "docs/reports/he-erc.json", ROOT / "docs/reports/he-drc.json"),
                    "nets": 34,
                    "pins": 178,
                    "trackSegments": 635,
                    "vias": 328,
                    "hardwareTests": 47,
                    "caseTests": 15,
                    "firmwareTests": 6,
                },
                "fabSpecs": {
                    "pcb": [
                        {"label": {"en": "Dimensions & Layers", "ja": "基板サイズ・層数"}, "value": {"en": "76 × 70 mm · 2-layer FR-4", "ja": "76 × 70 mm · 2層 FR-4"}},
                        {"label": {"en": "Board Thickness (CRITICAL)", "ja": "板厚（指定必須）"}, "value": {"en": "1.2 mm required (Hall sensor magnetic flux range)", "ja": "1.2 mm 必須（裏面のホールセンサー磁束検出距離に整合）"}, "highlight": True},
                        {"label": {"en": "Copper & Surface Finish", "ja": "銅厚・表面処理"}, "value": {"en": "1 oz copper · ENIG gold (recommended for palm art; HASL turns gold silver) · Black mask, White silk", "ja": "1 oz銅 · ENIG金メッキ（基板アート推奨・HASLは銀色化）· 黒レジスト・白シルク"}},
                        {"label": {"en": "Drill & Routing", "ja": "穴径・配線実績"}, "value": {"en": "1.75 mm & 3.2 mm NPTH · 635 segments, 328 vias, USB pair <15 mm", "ja": "1.75 mm / 3.2 mm NPTH穴 · 635配線・328ビア・USB差動<15 mm"}},
                        {"label": {"en": "Assembly & Firmware", "ja": "実装・ファームウェア"}, "value": {"en": "2-sided SMD (PCBA or hot air for LQFP-48) · libhmk v1.8.1 (CCT7 256 KB / CBT7 128 KB)", "ja": "両面実装（PCBA または LQFP-48対応リワーク）· libhmk v1.8.1（CCT7/CBT7両対応）"}},
                    ],
                    "case": [
                        {"label": {"en": "Enclosure Stack", "ja": "ケース積層構造"}, "value": {"en": "3 mm Clear Base + 5 mm Lower Wall + 2 mm Board Ring + 2 mm Spacer + 2 mm Cover", "ja": "透明ベース3 mm＋下壁5 mm＋基板リング2 mm＋スペーサー2 mm＋カバー2 mm"}},
                        {"label": {"en": "Sealing & Grip", "ja": "防塵・滑り止め"}, "value": {"en": "0.5 mm EVA cover gasket + 1.0 mm PCB strips + 1.5 mm full-underside silicone pad", "ja": "0.5 mm EVAガスケット＋1.0 mm緩衝材＋底面全面1.5 mmシリコンパッド"}},
                        {"label": {"en": "Fasteners & Scale Check", "ja": "ねじ・加工検証"}, "value": {"en": "4 × M3 × 14 mm Nylon screws/nuts · Every DXF in mm with 50 mm verification bar", "ja": "M3×14 mm ナイロンねじ×4 · 全DXFに50 mmスケール確認バー付き"}},
                    ],
                },
                "bom": rev2_bom,
                "bringup": [
                    {
                        "stage": {"en": "0. Magnet Polarity", "ja": "0. 磁石極性確認"},
                        "parts": "Gateron Magnetic Jade × 4",
                        "check": {"en": "Compass south end swings to switch bottom (north-down). If reversed, swap DRV5056A4 → DRV5055A4.", "ja": "方位磁石のS極がスイッチ底面に引かれること（N極下向き）。逆の場合はDRV5055A4を使用。"},
                    },
                    {
                        "stage": {"en": "1. Power Rail", "ja": "1. 電源部実装"},
                        "parts": "J1, F1, U3, R1/R2, U2, FB1, C30/R3",
                        "check": {"en": "USB idle < 5 mA; +3V3 = 3.30 V ± 3 %; analog rail +3V3A within 20 mV.", "ja": "USB待機電流 5 mA未満、+3V3 = 3.30 V ± 3%、+3V3A差 20 mV以内。"},
                    },
                    {
                        "stage": {"en": "2. MCU & Clock", "ja": "2. MCU・クロック"},
                        "parts": "U1, Y1 (12 MHz), C28/C29 (33 pF), R4 (12 k 1%)",
                        "check": {"en": "No-FW current < 60 mA; DFU enumerates; after flash lsusb shows 480M High Speed.", "ja": "書込前電流 60 mA未満、DFU認識、書込後にUSB High Speed（480M）で認識。"},
                    },
                    {
                        "stage": {"en": "3. Hall Sensors", "ja": "3. ホールセンサー"},
                        "parts": "U10–U12 (DRV5056A4), R10–R12, C1–C6",
                        "check": {"en": "Rest ADC 700–775, bottom-out 1,900–2,350, rest noise ≈ ±2 counts in hmkconf.", "ja": "hmkconfで静止時 700–775、底打ち時 1,900–2,350、ノイズ ±2カウント程度。"},
                    },
                    {
                        "stage": {"en": "4. LEDs, Buttons & RT", "ja": "4. LED・ボタン・RT試験"},
                        "parts": "U4, R6, D1–D7, SW1–SW3 + Sealed Case",
                        "check": {"en": "20/20 taps at 0.05 mm RT with zero chatter; Esc/Retry 20/20; no board rattle in case.", "ja": "RT 0.05 mmで20/20チャタリング無し、Esc/Retry正常、ケース内ガタつき無し。"},
                    },
                ],
                "downloadPacks": {
                    "bomCsv": "files/rev2/atelier6k-he-rev2-bom.csv",
                    "kicadSch": "kicad/atelier-he.kicad_sch",
                    "kicadPcb": "kicad/atelier-he.kicad_pcb",
                    "jlcpcbBom": "files/rev2/bom-jlcpcb.csv",
                    "jlcpcbCpl": "files/rev2/cpl-jlcpcb.csv",
                    "readme": "files/rev2/README.txt",
                    "gerbersPack": [{"path": rel(p), "zipPath": p.name} for p in r2_gerbers],
                    "fullPack": (
                        [
                            {"path": "kicad/atelier-he.kicad_sch", "zipPath": "kicad/atelier-he.kicad_sch"},
                            {"path": "kicad/atelier-he.kicad_pcb", "zipPath": "kicad/atelier-he.kicad_pcb"},
                            {"path": "files/rev2/atelier6k-he-rev2-bom.csv", "zipPath": "atelier6k-he-rev2-bom.csv"},
                            {"path": "files/rev2/bom-jlcpcb.csv", "zipPath": "bom-jlcpcb.csv"},
                            {"path": "files/rev2/cpl-jlcpcb.csv", "zipPath": "cpl-jlcpcb.csv"},
                            {"path": "files/rev2/README.txt", "zipPath": "README.txt"},
                        ]
                        + [{"path": rel(p), "zipPath": f"gerbers/{p.name}"} for p in r2_gerbers]
                        + [{"path": rel(p), "zipPath": f"case-dxf/{p.name}"} for p in r2_dxf]
                    ),
                },
            },
            "1": {
                "id": "1",
                "name": {"en": "Atelier6K Rev 1 (Mechanical)", "ja": "Atelier6K Rev 1（メカニカル6キー）"},
                "statusBadge": {"en": "Ready to Prototype (6-Key Mechanical)", "ja": "試作データ完備（6キー・メカニカル版）"},
                "checks": {
                    **_erc_drc_counts(ROOT / "docs/reports/rev1-erc.json", ROOT / "docs/reports/rev1-drc.json"),
                    "nets": 24,
                    "pins": 102,
                    "hardwareTests": 15,
                    "caseTests": 18,
                },
                "fabSpecs": {
                    "pcb": [
                        {"label": {"en": "Dimensions & Thickness", "ja": "基板サイズ・板厚"}, "value": {"en": "81.28 × 73.66 mm · 2-layer FR-4 · 1.6 mm", "ja": "81.28 × 73.66 mm · 2層 FR-4 · 1.6 mm厚"}},
                        {"label": {"en": "Switch Plate", "ja": "スイッチプレート"}, "value": {"en": "Separate 1.6 mm FR-4 board (plate-gerbers/, no copper)", "ja": "別基板 1.6 mm FR4プレート（plate-gerbers/、銅箔なし）"}},
                        {"label": {"en": "MCU & Firmware", "ja": "MCU・ファームウェア"}, "value": {"en": "RP2040-Zero castellated module · QMK / VIA 1000 Hz", "ja": "RP2040-Zeroモジュール手実装 · QMK / VIA 1000 Hz"}},
                        {"label": {"en": "Checks", "ja": "自動検証結果"}, "value": {"en": "ERC 0 errors · DRC 0 errors · 24 nets / 102 pins verified", "ja": "ERC 0エラー · DRC 0エラー · 24ネット / 102ピン整合"}},
                    ],
                    "case": [
                        {"label": {"en": "Enclosure Stack", "ja": "ケース構成"}, "value": {"en": "3 mm Clear Base (BOOT/RESET holes) + 5 mm Frosted Frame + 3 mm Top Frame + 1.6 mm FR4 Plate", "ja": "透明ベース3 mm＋すりガラス風枠5 mm＋上枠3 mm＋FR4プレート1.6 mm"}},
                        {"label": {"en": "Fasteners", "ja": "ねじ仕様"}, "value": {"en": "4 × M3 × 14 mm screws & captive M3 nuts", "ja": "M3×14 mmねじ×4・埋め込みナット"}},
                    ],
                },
                "bom": rev1_bom,
                "downloadPacks": {
                    "bomCsv": "files/rev1/atelier6k-rev1-bom.csv",
                    "kicadSch": "kicad/atelier6k-rev1.kicad_sch",
                    "kicadPcb": "kicad/atelier6k-rev1.kicad_pcb",
                    "jlcpcbBom": "files/rev1/bom-jlcpcb.csv",
                    "jlcpcbCpl": "files/rev1/cpl-jlcpcb.csv",
                    "handParts": "files/rev1/hand-parts.csv",
                    "readme": "files/rev1/README.txt",
                    "gerbersPack": [{"path": rel(p), "zipPath": p.name} for p in r1_gerbers],
                    "fullPack": (
                        [
                            {"path": "kicad/atelier6k-rev1.kicad_sch", "zipPath": "kicad/atelier6k-rev1.kicad_sch"},
                            {"path": "kicad/atelier6k-rev1.kicad_pcb", "zipPath": "kicad/atelier6k-rev1.kicad_pcb"},
                            {"path": "files/rev1/atelier6k-rev1-bom.csv", "zipPath": "atelier6k-rev1-bom.csv"},
                            {"path": "files/rev1/bom-jlcpcb.csv", "zipPath": "bom-jlcpcb.csv"},
                            {"path": "files/rev1/cpl-jlcpcb.csv", "zipPath": "cpl-jlcpcb.csv"},
                            {"path": "files/rev1/hand-parts.csv", "zipPath": "hand-parts.csv"},
                            {"path": "files/rev1/README.txt", "zipPath": "README.txt"},
                        ]
                        + [{"path": rel(p), "zipPath": f"gerbers/{p.name}"} for p in r1_gerbers]
                        + [{"path": rel(p), "zipPath": f"plate-gerbers/{p.name}"} for p in r1_plate]
                        + [{"path": rel(p), "zipPath": f"case-dxf/{p.name}"} for p in r1_dxf]
                    ),
                },
            },
            "0": {
                "id": "0",
                "name": {"en": "Atelier6K (2022 Original)", "ja": "Atelier6K（2022年 初代モデル）"},
                "statusBadge": {"en": "2022 CV Original (Archive Record)", "ja": "2022年 CV記載モデル（記録用）"},
                "checks": {
                    **_erc_drc_counts(ROOT / "docs/reports/erc.json", ROOT / "docs/reports/drc.json"),
                },
                "fabSpecs": {
                    "pcb": [
                        {"label": {"en": "Dimensions & Layers", "ja": "基板サイズ・層数"}, "value": {"en": "81.28 × 73.66 mm · 2-layer FR-4 (KiCad 6)", "ja": "81.28 × 73.66 mm · 2層 FR-4（KiCad 6手描き）"}},
                        {"label": {"en": "MCU & Matrix", "ja": "MCU・マトリクス"}, "value": {"en": "ATmega32U4 (16 MHz) · 3×3 diode matrix · QMK/VIA", "ja": "ATmega32U4（16 MHz）· 3×3ダイオードマトリクス · QMK/VIA"}},
                        {"label": {"en": "Review Outcome", "ja": "2026年検証結果"}, "value": {"en": "ERC 7 / DRC 240 errors (no VBUS fuse, PWM LED pin conflict) → fixed in Rev 1", "ja": "ERC 7 / DRC 240エラー（ヒューズ未搭載・LEDピン競合）→ Rev 1で全修正"}},
                    ],
                    "case": [
                        {"label": {"en": "Enclosure Stack", "ja": "ケース構成"}, "value": {"en": "5 stacked acrylic layers (3 mm base, 5 mm bottom, 2 mm top, 3 mm plate) + M3×14 screws", "ja": "アクリル5層積層（3 mmベース・5 mm下枠・2 mm上枠・3 mmプレート）＋M3×14ねじ"}},
                    ],
                },
                "bom": rev0_bom,
                "downloadPacks": {
                    "bomCsv": "files/rev0/atelier6k-rev0-bom.csv",
                    "kicadSch": "kicad/atelier6k.kicad_sch",
                    "kicadPcb": "kicad/atelier6k.kicad_pcb",
                    "gerbersPack": [{"path": rel(p), "zipPath": p.name} for p in r0_gerbers],
                    "fullPack": (
                        [
                            {"path": "kicad/atelier6k.kicad_sch", "zipPath": "kicad/atelier6k.kicad_sch"},
                            {"path": "kicad/atelier6k.kicad_pcb", "zipPath": "kicad/atelier6k.kicad_pcb"},
                            {"path": "files/rev0/atelier6k-rev0-bom.csv", "zipPath": "atelier6k-rev0-bom.csv"},
                        ]
                        + [{"path": rel(p), "zipPath": f"gerbers/{p.name}"} for p in r0_gerbers]
                        + [{"path": rel(p), "zipPath": f"case-dxf/{p.name}"} for p in r0_dxf]
                    ),
                },
            },
        }
    }

    (DATA_DIR / "showcase-data.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("Exported site/data/showcase-data.json and staged site/files/ successfully.")


if __name__ == "__main__":
    main()
