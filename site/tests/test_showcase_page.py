"""Page-level behaviour of the showcase: hero, story-first order, collapsed BOM, visual fixes."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parent


def read(name: str) -> str:
    return (SITE / name).read_text(encoding="utf-8")


def node(script: str):
    res = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT,
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def rule(css: str, selector: str) -> str:
    m = re.search(rf"(?m)^{re.escape(selector)}\s*\{{([^}}]*)\}}", css)
    assert m, f"no rule for {selector}"
    return m.group(1)


def article(rev: int) -> str:
    html = read("index.html")
    return html.split(f'id="page-rev{rev}"', 1)[1].split("</article>", 1)[0]


def test_body_does_not_paint_over_the_sea_layer():
    # .sea sits at z-index -1, so any body background hides it.
    assert "background" not in rule(read("style.css"), "body")


def test_moon_has_fills_and_is_not_skewed():
    css = read("style.css")
    assert "fill" in rule(css, ".moon-lit") and "fill" in rule(css, ".moon-dark")
    assert "skewX(calc(-1 * var(--lean)))" in rule(css, ".moon")


def test_table_cells_keep_table_layout():
    assert not re.search(r"<td[^>]*class=\"ov-actions\"", read("index.html"))


def test_hero_maps_keys_like_the_pad():
    r = node("""
import { keyLayout, keyIndex } from './site/hero.js';
console.log(JSON.stringify({
  three: keyLayout('2'), six: keyLayout('0'), rev1: keyLayout('1'),
  x: keyIndex('X', '2'), q3: keyIndex('q', '2'), q6: keyIndex('q', '1'), z6: keyIndex('z', '1'),
}));
""")
    assert r["three"] == ["z", "x", "c"]
    assert r["six"] == r["rev1"] == ["q", "w", "e", "z", "x", "c"]
    assert (r["x"], r["q3"], r["q6"], r["z6"]) == (1, -1, 0, 3)


def test_hero_key_count_matches_case_geometry():
    for rev, name in (("0", "case"), ("1", "case-rev1"), ("2", "case-he")):
        switches = json.loads(read(f"assets/{name}.json"))["switches"]
        keys = node(f"import {{ keyLayout }} from './site/hero.js'; console.log(JSON.stringify(keyLayout('{rev}')))")
        assert len(keys) == len(switches)


def test_hero_has_a_still_for_every_revision_and_says_it_is_a_render():
    for rev in (0, 1, 2):
        assert (SITE / "assets" / f"hero-rev{rev}.webp").is_file()
    assert 'data-i18n="heroRender"' in read("index.html")


def test_story_comes_before_build_files():
    for rev in (0, 1, 2):
        body = article(rev)
        build = body.index(f'id="build-rev{rev}"')
        assert body.index(f'id="case-rev{rev}"') < build
        for part in ("dl", "bom", "fab"):
            assert body.index(f'id="{part}-rev{rev}"') > build
    rev2 = article(2)
    order = [rev2.index(f'id="{i}-rev2"') for i in ("case", "rt", "ki", "key", "art", "build", "verify")]
    assert order == sorted(order)


def test_jump_bar_follows_page_order():
    for rev in (0, 1, 2):
        body = article(rev)
        links = re.findall(r'href="#([a-z]+-rev[0-2])"', body.split("<nav", 1)[1].split("</nav>", 1)[0])
        at = [body.index(f'id="{i}"') for i in links]
        assert at == sorted(at), links


def test_every_demo_uses_the_shared_split_frame():
    for rev, ids in ((0, ["case"]), (1, ["case"]), (2, ["case", "rt", "key", "art"])):
        for i in ids:
            assert re.search(rf'<section class="split" id="{i}-rev{rev}"', article(rev)), (rev, i)


def test_blocks_do_not_pick_their_own_width():
    css = read("style.css")
    for selector in (".art", ".rt", ".findings", ".specs", ".rev-head"):
        for body in re.findall(rf"(?m)^{re.escape(selector)}\s*\{{([^}}]*)\}}", css):
            assert "max-width" not in body, selector


def test_case_demo_has_no_slider_or_checkboxes_on_the_page():
    html = read("index.html")
    frames = re.findall(r'data-src="(case\.html[^"]*)"', html)
    assert len(frames) == 3 and all("embed=1" in f for f in frames)
    assert 'type="range"' not in html
    assert len(re.findall(r'class="case-layers"', html)) == 3


def test_rapid_trigger_shows_what_sensitivity_does():
    r = node("""
import { BURST, simulate } from './site/rapid.js';
const count = (s) => simulate(BURST, s);
console.log(JSON.stringify([0.1, 0.2, 0.5].map((s) => count(s))));
""")
    rapid = [x["rapid"] for x in r]
    assert rapid[0] > rapid[1] > rapid[2] > 1
    assert [x["fixed"] for x in r] == [1, 1, 1]


def test_rapid_trigger_releases_on_the_way_up_and_fixed_does_not():
    r = node("""
import { createSwitches } from './site/rapid.js';
const s = createSwitches(0.2);
const out = [0, 1, 2.5, 3.6, 3.3, 3.6, 1.7, 0].map((d) => { const { fixed, rapid } = s.step(d); return [fixed, rapid]; });
console.log(JSON.stringify(out));
""")
    assert r == [[False, False], [False, True], [True, True], [True, True],
                 [True, False], [True, True], [False, False], [False, False]]


def test_new_scripts_are_cache_stamped():
    app = read("app.js")
    stamp = (ROOT / "scripts" / "stamp-site-version.py").read_text(encoding="utf-8")
    names = re.search(r"\(\?:vendor/atelier-ds/js/\(\?:hud\|input\)\|([a-z0-9|-]+)\)", stamp).group(1).split("|")
    for mod in re.findall(r"from '\./([a-z0-9-]+)\.js", app):
        assert mod in names, mod


def test_jump_links_resolve():
    html = read("index.html")
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    for target in re.findall(r'href="#([a-z]+-rev[0-2])"', html):
        assert target in ids, target


def test_bom_is_collapsed_and_opened_by_deep_link():
    app = read("app.js")
    assert '<details class="bom-details"' in app
    assert "openBom(" in app


def test_case_labels_count_the_real_switches():
    case_js = read("case.js")
    vi = case_js.split("\n  vi: {", 1)[1].split("\n  ja: {", 1)[0]
    assert "6 cái" not in vi
    r = node("""
import { viPartText } from './site/case-labels.js';
console.log(JSON.stringify([
  viPartText({ name: 'switches', count: 3, isHe: true }),
  viPartText({ name: 'switches', count: 6 }),
  viPartText({ name: 'pcb', isHe: true, pcbThickness: 1.2 }),
  viPartText({ name: 'screws', screwMeta: { size: 'M3 nylon', length: 14 } }),
]));
""")
    assert r[0] == ["Switch từ", "3 × Gateron Magnetic Jade, gắn thẳng lên mạch"]
    assert r[1] == ["Switch MX", "6 cái, 5 chân, hot-swap"]
    assert r[2][1].startswith("1.2 mm") and "cảm biến" in r[2][1]
    assert r[3] == ["Vít M3 nylon × 14", "4 con, vặn từ mặt trên"]


def test_vietnamese_has_every_key():
    r = node("""
import { I18N } from './site/i18n.js';
console.log(JSON.stringify(Object.keys(I18N.en).filter((k) => !I18N.vi[k])));
""")
    assert r == []
