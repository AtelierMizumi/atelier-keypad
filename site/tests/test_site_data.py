"""Tests for the bilingual Atelier6K showcase data, BOM reconciliation, i18n, and ZIP builder."""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
DATA_JSON = SITE / "data" / "showcase-data.json"
FORBIDDEN_SUFFIXES = {".zip", ".rar", ".7z", ".pdf", ".docx", ".xlsx", ".pptx"}


def _load_circuit(subdir: str):
    path = str(ROOT / "hardware" / subdir)
    if path not in sys.path:
        sys.path.insert(0, path)
    import importlib
    if "circuit" in sys.modules:
        del sys.modules["circuit"]
    return importlib.import_module("circuit")


def test_export_site_data_matches_circuits():
    assert DATA_JSON.exists(), "site/data/showcase-data.json must exist (run scripts/export-site-data.py)"
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    assert set(data["revisions"].keys()) == {"0", "1", "2"}

    # Rev 2.0 BOM electronics reconciliation with hardware/he/circuit.py
    he_circuit = _load_circuit("he")
    he_parts = [p for p in he_circuit.parts() if not p.ref.startswith("TP")]
    rev2 = data["revisions"]["2"]
    rev2_pcb_rows = [r for r in rev2["bom"] if r.get("onPcb", False)]
    assert sum(r["qtyUsed"] for r in rev2_pcb_rows) == len(he_parts)

    # Check LCSC and key part quantities in Rev 2.0
    he_by_ref = {p.ref: p for p in he_parts}
    seen_refs = set()
    for row in rev2_pcb_rows:
        for ref in row["designatorsList"]:
            seen_refs.add(ref)
            expected_lcsc = he_circuit.lcsc(he_by_ref[ref]) or "N/A (WeAct / agency)"
            assert expected_lcsc == row["lcsc"], f"LCSC mismatch on {ref}"
    assert seen_refs == set(he_by_ref.keys())

    hall_row = next(r for r in rev2["bom"] if "DRV5056A4" in r["part"])
    assert hall_row["qtyUsed"] == 3 and hall_row["qtyOrder"] == 4
    led_row = next(r for r in rev2["bom"] if "SK6812MINI-E" in r["part"])
    assert led_row["qtyUsed"] == 7 and led_row["qtyOrder"] == 10
    mcu_row = next(r for r in rev2["bom"] if "AT32F405CCT7" in r["part"])
    assert "AT32F405CBT7" in mcu_row["note"]["en"]

    # Rev 1 BOM electronics reconciliation with hardware/rev1/circuit.py
    r1_circuit = _load_circuit("rev1")
    r1_parts = [p for p in r1_circuit.parts() if not p.ref.startswith("TP")]
    rev1 = data["revisions"]["1"]
    rev1_pcb_rows = [r for r in rev1["bom"] if r.get("onPcb", False)]
    assert sum(r["qtyUsed"] for r in rev1_pcb_rows) == len(r1_parts)
    assert next(r for r in rev1_pcb_rows if "RP2040-Zero" in r["part"])["qtyUsed"] == 1
    assert next(r for r in rev1_pcb_rows if "SK6812MINI-E" in r["part"])["qtyUsed"] == 10
    assert next(r for r in rev1_pcb_rows if "MX Hot-Swap" in r["part"])["qtyUsed"] == 6
    assert next(r for r in rev1_pcb_rows if "74AHCT1G125" in r["part"])["qtyUsed"] == 1
    assert next(r for r in rev1_pcb_rows if "500 mA" in r["part"])["qtyUsed"] == 1

    # Rev 0 BOM reconciliation with hardware/bom.csv
    rev0 = data["revisions"]["0"]
    with open(ROOT / "hardware" / "bom.csv", newline="", encoding="utf-8") as f:
        r0_csv = list(csv.DictReader(f))
    expected_r0_qty = sum(int(r["Qty"]) for r in r0_csv if r["Value"] != "MountingHole")
    rev0_pcb_rows = [r for r in rev0["bom"] if r.get("onPcb", False)]
    assert sum(r["qtyUsed"] for r in rev0_pcb_rows) == expected_r0_qty
    assert any("ATmega32U4" in r["part"] for r in rev0_pcb_rows)

    # ERC/DRC numbers match docs/reports/*.json
    assert rev2["checks"]["ercErrors"] == 0
    assert rev2["checks"]["drcErrors"] == 0
    assert rev1["checks"]["ercErrors"] == 0
    assert rev1["checks"]["drcErrors"] == 0
    assert rev0["checks"]["ercErrors"] == 7
    assert rev0["checks"]["drcErrors"] == 240

    # All download pack files exist and none have forbidden binary extensions
    for rev_id, rev_obj in data["revisions"].items():
        packs = rev_obj["downloadPacks"]
        for key in ("bomCsv", "kicadSch", "kicadPcb"):
            rel = packs[key]
            target = SITE / rel
            assert target.is_file(), f"Missing file for rev {rev_id} {key}: {rel}"
            assert target.suffix.lower() not in FORBIDDEN_SUFFIXES
        for pack_name in ("fullPack", "gerbersPack"):
            entries = packs[pack_name]
            assert len(entries) > 0, f"Empty {pack_name} for rev {rev_id}"
            for item in entries:
                target = SITE / item["path"]
                assert target.is_file(), f"Missing pack file: {item['path']}"
                assert target.suffix.lower() not in FORBIDDEN_SUFFIXES


def test_bom_csv_files_have_utf8_bom_and_headers():
    expected_files = [
        SITE / "files" / "rev2" / "atelier6k-he-rev2-bom.csv",
        SITE / "files" / "rev1" / "atelier6k-rev1-bom.csv",
        SITE / "files" / "rev0" / "atelier6k-rev0-bom.csv",
    ]
    for path in expected_files:
        assert path.is_file(), f"Missing BOM CSV: {path}"
        raw = path.read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf"), f"Missing UTF-8 BOM in {path}"
        text = raw.decode("utf-8-sig")
        rows = list(csv.reader(text.splitlines()))
        assert rows[0] == [
            "Category", "Part/MPN", "Designators", "Package", "LCSC",
            "QtyUsed", "QtyRecommended", "Role_EN", "Role_JA", "Note_EN", "Note_JA",
        ]
        assert len(rows) > 5


def test_i18n_key_parity_and_html_coverage():
    i18n_js = SITE / "i18n.js"
    assert i18n_js.is_file(), "site/i18n.js must exist"
    index_html = SITE / "index.html"
    script = """
import fs from 'node:fs';
import { I18N } from './site/i18n.js';
const en = Object.keys(I18N.en).sort();
const ja = Object.keys(I18N.ja).sort();
const html = fs.readFileSync('./site/index.html', 'utf8');
const htmlKeys = new Set();
for (const m of html.matchAll(/data-i18n="([^"]+)"/g)) htmlKeys.add(m[1]);
for (const m of html.matchAll(/data-i18n-attr="[^:]+:([^"]+)"/g)) htmlKeys.add(m[1]);
console.log(JSON.stringify({
  enOnly: en.filter(k => !I18N.ja[k] && !(k in I18N.ja)),
  jaOnly: ja.filter(k => !(k in I18N.en)),
  emptyEn: en.filter(k => typeof I18N.en[k] !== 'string' || !I18N.en[k].trim() || /\\b(TODO|TBD)\\b/.test(I18N.en[k])),
  emptyJa: ja.filter(k => typeof I18N.ja[k] !== 'string' || !I18N.ja[k].trim() || /\\b(TODO|TBD)\\b/.test(I18N.ja[k])),
  missingInEn: [...htmlKeys].filter(k => !(k in I18N.en)),
  missingInJa: [...htmlKeys].filter(k => !(k in I18N.ja)),
  totalKeys: en.length,
  htmlKeyCount: htmlKeys.size,
}));
"""
    res = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    report = json.loads(res.stdout)
    assert report["enOnly"] == []
    assert report["jaOnly"] == []
    assert report["emptyEn"] == []
    assert report["emptyJa"] == []
    assert report["missingInEn"] == []
    assert report["missingInJa"] == []
    assert report["htmlKeyCount"] > 20


def test_client_zip_builder_produces_valid_archive(tmp_path: Path):
    zip_js = SITE / "zip.js"
    assert zip_js.is_file(), "site/zip.js must exist"
    out_zip = tmp_path / "test.zip"
    script = f"""
import fs from 'node:fs';
import {{ buildZip }} from './site/zip.js';
const enc = new TextEncoder();
const bytes = buildZip([
  {{ name: 'README.txt', data: enc.encode('Atelier6K HE') }},
  {{ name: 'docs/部品表.txt', data: enc.encode('部品表テスト\\nAT32F405CCT7') }},
]);
fs.writeFileSync({json.dumps(str(out_zip))}, bytes);
"""
    subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT, check=True)
    with zipfile.ZipFile(out_zip, "r") as zf:
        assert zf.testzip() is None
        assert set(zf.namelist()) == {"README.txt", "docs/部品表.txt"}
        assert zf.read("README.txt").decode("utf-8") == "Atelier6K HE"
        assert zf.read("docs/部品表.txt").decode("utf-8") == "部品表テスト\nAT32F405CCT7"


def test_no_forbidden_binaries_in_site():
    bad = [
        str(p.relative_to(ROOT))
        for p in SITE.rglob("*")
        if p.is_file() and p.suffix.lower() in FORBIDDEN_SUFFIXES
    ]
    assert bad == [], f"Forbidden binary files found in site/: {bad}"


def _rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = _rel_luminance(fg), _rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def test_wcag_contrast_pairs_in_theme():
    pairs = [
        ("#F7FBFF", "#030B26"),  # paper on void
        ("#F7FBFF", "#061541"),  # paper on navy
        ("#CFE4FF", "#030B26"),  # mist on void
        ("#CFE4FF", "#061541"),  # mist on navy
        ("#9DB8DB", "#030B26"),  # muted on void
        ("#9DB8DB", "#061541"),  # muted on navy
        ("#38D6FF", "#030B26"),  # cyan on void
        ("#38D6FF", "#061541"),  # cyan on navy
        ("#05060F", "#F7FBFF"),  # ink on paper
        ("#05060F", "#38D6FF"),  # ink on cyan
        ("#05060F", "#5FF2C4"),  # ink on good
        ("#05060F", "#FFD65A"),  # ink on warn
        ("#05060F", "#FF5F87"),  # ink on bad
    ]
    for fg, bg in pairs:
        ratio = _contrast_ratio(fg, bg)
        assert ratio >= 4.5, f"WCAG AA contrast failed for {fg} on {bg}: {ratio:.2f}"

    css = (SITE / "style.css").read_text(encoding="utf-8")
    assert "rgb(95 242 196 /" not in css, "Avoid muddy translucent good status fills in style.css"
    assert "rgb(255 214 90 /" not in css, "Avoid muddy translucent warn status fills in style.css"
    assert 'html[data-motion="reduced"]' in css, "style.css must define html[data-motion=\"reduced\"] rules"


def test_static_assets_are_versioned_and_kicanvas_clean(tmp_path):
    """Static CSS/JS/images carry ?v= to prevent stale Cloudflare cache, while KiCanvas sources stay raw."""
    import re
    import shutil

    index_html = (SITE / "index.html").read_text(encoding="utf-8")
    case_html = (SITE / "case.html").read_text(encoding="utf-8")
    app_js = (SITE / "app.js").read_text(encoding="utf-8")
    case_js = (SITE / "case.js").read_text(encoding="utf-8")

    head = index_html.split("</head>", 1)[0]
    assert "vendor/kicanvas.js" not in head, "KiCanvas must be lazy-loaded, not in <head>"

    for pattern in (
        r'vendor/atelier-ds/atelier-ds\.css\?v=[A-Za-z0-9._-]+',
        r'style\.css\?v=[A-Za-z0-9._-]+',
        r'vendor/model-viewer\.min\.js\?v=[A-Za-z0-9._-]+',
        r'app\.js\?v=[A-Za-z0-9._-]+',
        r'poster="assets/rev2-pcb-top\.png\?v=[A-Za-z0-9._-]+"',
        r'src="assets/rev2-art-preview\.png\?v=[A-Za-z0-9._-]+"',
    ):
        assert re.search(pattern, index_html), f"Missing versioned reference matching {pattern} in index.html"

    for m in re.finditer(r'data-sources="([^"]+)"', index_html):
        assert "?v=" not in m.group(1), f"KiCanvas data-sources must NOT contain ?v=: {m.group(1)}"

    assert re.search(r'case\.js\?v=[A-Za-z0-9._-]+', case_html)
    assert re.search(r"assets/case\$\{TAG\}\.json\?v=\$\{MODEL_VERSION\}", case_js)
    assert re.search(r"assets/atelier6k\$\{TAG\}\.glb\?v=\$\{MODEL_VERSION\}", case_js)
    assert re.search(r"data/showcase-data\.json\?v=\$\{ASSET_VERSION\}", app_js)

    # Verify stamp-site-version.py works cleanly and is idempotent
    sys.path.insert(0, str(ROOT / "scripts"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("stamp_site_version", ROOT / "scripts" / "stamp-site-version.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tmp_site = tmp_path / "site"
    tmp_site.mkdir()
    for name in ("index.html", "case.html", "app.js", "case.js"):
        shutil.copy2(SITE / name, tmp_site / name)
    changed_1 = mod.stamp_site("deadbeef", tmp_site)
    assert len(changed_1) == 4
    changed_2 = mod.stamp_site("deadbeef", tmp_site)
    assert changed_2 == []


def test_case_iframe_syncs_lang_and_motion_without_native_lazy_race():
    """Case 3D iframes use JS IntersectionObserver only and sync lang/motion with parent."""
    import re

    index_html = (SITE / "index.html").read_text(encoding="utf-8")
    app_js = (SITE / "app.js").read_text(encoding="utf-8")
    case_js = (SITE / "case.js").read_text(encoding="utf-8")

    case_iframes = re.findall(r'<iframe[^>]*class="case-view"[^>]*>', index_html)
    assert len(case_iframes) == 3, "Expected 3 case-view iframes (rev 0, 1, 2)"
    for tag in case_iframes:
        assert 'loading="lazy"' not in tag, f"Remove native loading=\"lazy\" race from {tag}"

    assert "case-ready" in app_js, "app.js must answer child 'case-ready' handshake"
    assert "addEventListener('load'" in app_js or 'addEventListener("load"' in app_js, (
        "app.js must sync lang/motion when case iframe finishes loading"
    )

    assert "window.parent.document" in case_js, (
        "case.js must read parent lang/motion when embedded"
    )
    assert "case-ready" in case_js, "case.js must post 'case-ready' to parent"
