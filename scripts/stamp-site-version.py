#!/usr/bin/env python3
"""Stamp a uniform ?v=<version> cache-busting token across all static assets in site/.

Used locally (manual bumps) and automatically in GitHub Pages CI using ${GITHUB_SHA::8}
so Cloudflare's 4-hour asset cache (max-age=14400) never serves stale CSS/JS/images
against updated HTML. Strictly leaves KiCanvas `.kicad_pcb`/`.kicad_sch` URLs untouched.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def _stamp_case_url(url: str, ver: str) -> str:
    parts = urlsplit(url)
    params = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "v"]
    params.append(("v", ver))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(params), parts.fragment))


def stamp_site(ver: str, site_dir: Path = SITE) -> list[Path]:
    """Update static asset version tokens across HTML and JS entrypoints; return modified paths."""
    if not re.fullmatch(r"[A-Za-z0-9._-]+", ver):
        raise ValueError(f"Invalid version token: {ver!r}")

    changed: list[Path] = []

    # 1. site/index.html
    index_path = site_dir / "index.html"
    index_src = index_path.read_text(encoding="utf-8")
    index_new = re.sub(
        r'(vendor/atelier-ds/atelier-ds\.css|style\.css|app\.js)(?:\?v=[A-Za-z0-9._-]+)?',
        rf'\1?v={ver}',
        index_src,
    )
    index_new = re.sub(
        r'(assets/[A-Za-z0-9._/-]+\.(?:png|svg|glb|webp))(?:\?v=[A-Za-z0-9._-]+)?',
        rf'\1?v={ver}',
        index_new,
    )
    index_new = re.sub(
        r'data-src="(case\.html(?:\?[^"]*)?)"',
        lambda m: f'data-src="{_stamp_case_url(m.group(1), ver)}"',
        index_new,
    )
    if index_new != index_src:
        index_path.write_text(index_new, encoding="utf-8")
        changed.append(index_path)

    # 2. site/case.html
    case_html_path = site_dir / "case.html"
    case_html_src = case_html_path.read_text(encoding="utf-8")
    case_html_new = re.sub(
        r'(case\.js)(?:\?v=[A-Za-z0-9._-]+)?',
        rf'\1?v={ver}',
        case_html_src,
    )
    if case_html_new != case_html_src:
        case_html_path.write_text(case_html_new, encoding="utf-8")
        changed.append(case_html_path)

    # 3. site/app.js
    app_js_path = site_dir / "app.js"
    app_js_src = app_js_path.read_text(encoding="utf-8")
    app_js_new = re.sub(
        r"(const ASSET_VERSION = ')[^']+(';)",
        rf"\g<1>{ver}\2",
        app_js_src,
        count=1,
    )
    app_js_new = re.sub(
        r"(\./(?:vendor/atelier-ds/js/(?:hud|input)|i18n|zip|hero|rapid|case-panel)\.js)(?:\?v=[A-Za-z0-9._-]+)?",
        rf"\1?v={ver}",
        app_js_new,
    )
    if app_js_new != app_js_src:
        app_js_path.write_text(app_js_new, encoding="utf-8")
        changed.append(app_js_path)

    # 4. site/case.js
    case_js_path = site_dir / "case.js"
    case_js_src = case_js_path.read_text(encoding="utf-8")
    case_js_new = re.sub(
        r"(const MODEL_VERSION = ')[^']+(';)",
        rf"\g<1>{ver}\2",
        case_js_src,
        count=1,
    )
    case_js_new = re.sub(r"(\./case-labels\.js)(?:\?v=[A-Za-z0-9._-]+)?", rf"\1?v={ver}", case_js_new)
    if case_js_new != case_js_src:
        case_js_path.write_text(case_js_new, encoding="utf-8")
        changed.append(case_js_path)

    return changed


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: stamp-site-version.py <version>")
    changed = stamp_site(sys.argv[1])
    print(f"Stamped {len(changed)} files with version={sys.argv[1]}")


if __name__ == "__main__":
    main()
