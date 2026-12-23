// Revision switcher, bilingual JA/EN UI, BOM/Fab/Download renderers, and rapid-trigger demo.
import { mountHud } from './vendor/atelier-ds/js/hud.js?v=20261209d';
import { createNavigator } from './vendor/atelier-ds/js/input.js?v=20261209d';
import { applyI18n, isLang, resolveInitialLang, t } from './i18n.js?v=20261209d';
import { downloadZipFromUrls } from './zip.js?v=20261209d';
import { createHero, keyLayout } from './hero.js?v=20261209d';

const ASSET_VERSION = '20261209c';
const DEFAULT_REV = '2';
const REVS = ['0', '1', '2'];

const reducedQuery = matchMedia('(prefers-reduced-motion: reduce)');
const show = document.querySelector('.show');
const heroHint = document.getElementById('hero-hint');
const numeral = document.querySelector('.numeral');

let currentLang = resolveInitialLang();
let currentRev = DEFAULT_REV;
let showcaseData = null;
let hudHandle = null;
let motionMode = (() => {
  try {
    const m = localStorage.getItem('atelier6k_motion');
    return m === 'full' || m === 'reduced' || m === 'auto' ? m : 'auto';
  } catch { return 'auto'; }
})();
const bomFilterState = { 0: 'all', 1: 'all', 2: 'all' };
const bomOpen = { 0: false, 1: false, 2: false };

const hero = createHero({
  show,
  keysEl: document.querySelector('.hero-keys'),
  version: ASSET_VERSION,
  label: (k) => t(currentLang, 'heroKeyAria', { k }),
  title: () => t(currentLang, 'heroTitle'),
  lang: () => currentLang,
  reduced: isMotionReduced,
});

function isMotionReduced() {
  return motionMode === 'reduced' || (motionMode === 'auto' && reducedQuery.matches);
}

function applyMotionState() {
  const red = isMotionReduced();
  document.documentElement.dataset.motion = red ? 'reduced' : 'full';
  for (const btn of document.querySelectorAll('[data-set-motion]')) {
    btn.setAttribute('aria-pressed', String(btn.dataset.setMotion === motionMode));
  }
  hero.sync();
  for (const f of document.querySelectorAll('iframe.case-view')) {
    if (f.getAttribute('src')) f.contentWindow?.postMessage({ type: 'set-motion', reduced: red }, '*');
  }
}

function setMotionMode(mode) {
  motionMode = mode === 'full' || mode === 'reduced' ? mode : 'auto';
  try { localStorage.setItem('atelier6k_motion', motionMode); } catch { /* ignore */ }
  applyMotionState();
}

reducedQuery.addEventListener?.('change', applyMotionState);

function escHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function withParams(src, lang, red) {
  const url = new URL(src, location.href);
  url.searchParams.set('lang', lang);
  if (red) url.searchParams.set('reduced', '1');
  else url.searchParams.delete('reduced');
  return `${src.split('?')[0]}?${url.searchParams.toString()}`;
}

let kiCanvasPromise = null;
function ensureKiCanvas() {
  if (!kiCanvasPromise) kiCanvasPromise = import(`./vendor/kicanvas.js?v=${ASSET_VERSION}`);
  return kiCanvasPromise;
}

function syncIframeWindow(win) {
  if (!win) return;
  win.postMessage({ type: 'set-lang', lang: currentLang }, '*');
  win.postMessage({ type: 'set-motion', reduced: isMotionReduced() }, '*');
}

function mountIframe(f) {
  if (!f?.dataset.src) return;
  if (!f.dataset.syncBound) {
    f.dataset.syncBound = '1';
    f.addEventListener('load', () => syncIframeWindow(f.contentWindow));
  }
  f.src = withParams(f.dataset.src, currentLang, isMotionReduced());
  f.removeAttribute('data-src');
}

window.addEventListener('message', (e) => {
  if (e.data?.type === 'case-ready') syncIframeWindow(e.source);
});

function mountKiCanvas(k) {
  if (!k?.dataset.sources || k.dataset.waking === '1') return;
  k.dataset.waking = '1';
  const sources = k.dataset.sources.split(' ');
  const cls = k.className;
  ensureKiCanvas().then(() => {
    if (!k.isConnected) return;
    const fresh = document.createElement('kicanvas-embed');
    fresh.className = cls;
    fresh.setAttribute('controls', 'full');
    fresh.setAttribute('theme', 'kicad');
    for (const src of sources) {
      const s = document.createElement('kicanvas-source');
      s.setAttribute('src', src);
      fresh.appendChild(s);
    }
    k.replaceWith(fresh);
  }).catch((err) => {
    delete k.dataset.waking;
    console.error('Failed to load KiCanvas:', err);
  });
}

function mountEmbed(el) {
  if (!el) return;
  if (el.matches('iframe[data-src]')) mountIframe(el);
  else if (el.matches('div[data-sources]')) mountKiCanvas(el);
  for (const f of el.querySelectorAll('iframe[data-src]')) mountIframe(f);
  for (const k of el.querySelectorAll('div[data-sources]')) mountKiCanvas(k);
}

const embedObserver = typeof IntersectionObserver === 'function'
  ? new IntersectionObserver((entries, obs) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        obs.unobserve(entry.target);
        mountEmbed(entry.target);
      }
    }, { rootMargin: '500px 0px' })
  : null;

function wake(article) {
  for (const el of article.querySelectorAll('iframe[data-src], div[data-sources]')) {
    if (embedObserver) embedObserver.observe(el);
    else mountEmbed(el);
  }
}

function select(rev, animate) {
  if (!REVS.includes(rev)) rev = DEFAULT_REV;
  currentRev = rev;
  document.body.dataset.rev = rev;
  numeral.textContent = rev;
  for (const a of document.querySelectorAll('.menu a')) a.setAttribute('aria-current', String(a.dataset.rev === rev));
  for (const tr of document.querySelectorAll('.ov-table tbody tr')) {
    tr.classList.toggle('is-active', tr.dataset.ovRev === rev);
  }
  for (const art of document.querySelectorAll('article.rev')) {
    const on = art.dataset.rev === rev;
    art.hidden = !on;
    if (on) wake(art);
  }
  hero.select(rev);
  updateHeroHint();
  if (animate && !isMotionReduced()) {
    show.classList.remove('wipe');
    void show.offsetWidth;
    show.classList.add('wipe');
  }
}

function updateHeroHint() {
  heroHint.textContent = t(currentLang, `heroHint${keyLayout(currentRev).length}`);
}

/** The parts list starts folded; links to #bom-revN unfold it. */
function openBom(rev) {
  bomOpen[rev] = true;
  const details = document.querySelector(`[data-bom-mount="${rev}"] details`);
  if (details) details.open = true;
}

function parseHash() {
  const h = location.hash || '';
  const m = h.match(/^#(?:[a-z]+-)?rev([0-2])$/);
  return { rev: m ? m[1] : DEFAULT_REV, anchor: h && !/^#rev[0-2]$/.test(h) ? h.slice(1) : null };
}

function handleHash(animate) {
  const { rev, anchor } = parseHash();
  select(rev, animate);
  if (anchor) {
    if (anchor.startsWith('bom-')) openBom(rev);
    const target = document.getElementById(anchor);
    mountEmbed(target);
    requestAnimationFrame(() => {
      target?.scrollIntoView({ behavior: animate && !isMotionReduced() ? 'smooth' : 'instant', block: 'start' });
    });
  }
}

addEventListener('hashchange', () => handleHash(true));
// Clicking a BOM link again after folding the list fires no hashchange.
document.addEventListener('click', (e) => {
  const rev = e.target.closest?.('a[href^="#bom-rev"]')?.getAttribute('href').slice(-1);
  if (rev) openBom(rev);
  // The comparison table sits at the end of the page, far from the pad it previews.
  if (e.target.closest?.('.ov-actions a[href^="#rev"]')) {
    scrollTo({ top: 0, behavior: isMotionReduced() ? 'instant' : 'smooth' });
  }
});

// ------------------------------------------------------------ Dynamic renderers
function renderDownloadSection(revId) {
  const mount = document.querySelector(`[data-dl-mount="${revId}"]`);
  if (!mount || !showcaseData) return;
  const rev = showcaseData.revisions[revId];
  const p = rev.downloadPacks;
  const subKey = `dlSub${revId}`;
  const packDescKey = `dlPackDesc${revId}`;
  const gerberDescKey = `dlGerberDesc${revId}`;
  const zipPrefix = revId === '2' ? 'atelier6k-he-rev2' : `atelier6k-rev${revId}`;

  const directLinks = [
    { href: p.kicadSch, label: t(currentLang, 'dlLinkSch') },
    { href: p.kicadPcb, label: t(currentLang, 'dlLinkPcb') },
  ];
  if (p.jlcpcbBom) directLinks.push({ href: p.jlcpcbBom, label: t(currentLang, 'dlLinkJlcpcbBom') });
  if (p.jlcpcbCpl) directLinks.push({ href: p.jlcpcbCpl, label: t(currentLang, 'dlLinkJlcpcbCpl') });
  if (p.handParts) directLinks.push({ href: p.handParts, label: t(currentLang, 'dlLinkHandParts') });
  if (p.readme) directLinks.push({ href: p.readme, label: t(currentLang, 'dlLinkReadme') });

  mount.innerHTML = `
    <h2>${escHtml(t(currentLang, 'dlHeading'))}</h2>
    <p class="sub">${escHtml(t(currentLang, subKey))}</p>
    <div class="dl-grid">
      <div class="dl-card dl-card-primary">
        <h3>${escHtml(t(currentLang, 'dlPackTitle'))}</h3>
        <p>${escHtml(t(currentLang, packDescKey))}</p>
        <button type="button" class="btn-primary" data-zip-pack="full" data-zip-rev="${revId}">${escHtml(t(currentLang, 'dlPackBtn'))}</button>
      </div>
      <div class="dl-card">
        <h3>${escHtml(t(currentLang, 'dlGerberTitle'))}</h3>
        <p>${escHtml(t(currentLang, gerberDescKey))}</p>
        <button type="button" class="btn-secondary" data-zip-pack="gerbers" data-zip-rev="${revId}">${escHtml(t(currentLang, 'dlGerberBtn'))}</button>
      </div>
      <div class="dl-card">
        <h3>${escHtml(t(currentLang, 'dlBomTitle'))}</h3>
        <p>${escHtml(t(currentLang, 'dlBomDesc'))}</p>
        <a class="btn-secondary" href="${escHtml(p.bomCsv)}" download>${escHtml(t(currentLang, 'dlBomBtn'))}</a>
      </div>
    </div>
    <p class="dl-status" aria-live="polite"></p>
    <p class="links dl-direct">
      <span class="dl-direct-lbl">${escHtml(t(currentLang, 'dlDirectLabel'))}</span>
      ${directLinks.map((l) => `<a href="${escHtml(l.href)}" download>${escHtml(l.label)}</a>`).join(' ')}
      <a href="https://github.com/AtelierMizumi/atelier-keypad/releases" target="_blank" rel="noopener">${escHtml(t(currentLang, 'dlLinkReleases'))}</a>
    </p>
  `;

  const statusEl = mount.querySelector('.dl-status');
  for (const btn of mount.querySelectorAll('[data-zip-pack]')) {
    btn.addEventListener('click', async () => {
      const kind = btn.dataset.zipPack;
      const entries = kind === 'full' ? p.fullPack : p.gerbersPack;
      const zipName = kind === 'full' ? `${zipPrefix}-design-pack.zip` : `${zipPrefix}-gerbers.zip`;
      btn.disabled = true;
      try {
        await downloadZipFromUrls(zipName, entries, (i, n, file) => {
          statusEl.textContent = t(currentLang, 'dlPackingProgress', { i, n, file });
        });
        statusEl.textContent = t(currentLang, 'dlPackingDone', { n: entries.length });
      } catch (err) {
        statusEl.textContent = t(currentLang, 'dlPackingError', { msg: err.message });
      } finally {
        btn.disabled = false;
      }
    });
  }
}

function renderBomSection(revId) {
  const mount = document.querySelector(`[data-bom-mount="${revId}"]`);
  if (!mount || !showcaseData) return;
  const rev = showcaseData.revisions[revId];
  const filter = bomFilterState[revId] || 'all';
  const rows = filter === 'all' ? rev.bom : rev.bom.filter((r) => r.category === filter);
  const noticeTag = revId === '0' ? 'bomNoticeWarnTag' : 'bomNoticeTag';
  const noticeBadgeClass = revId === '0' ? 'badge badge-warn' : 'badge badge-good';

  const filters = [
    ['all', 'bomFilterAll'],
    ['ic', 'bomFilterIc'],
    ['passive', 'bomFilterPassive'],
    ['mech', 'bomFilterMech'],
  ];

  mount.innerHTML = `
    <h2>${escHtml(t(currentLang, 'bomHeading'))}</h2>
    <div class="bom-notice${revId === '0' ? ' is-warn' : ''}">
      <span class="${noticeBadgeClass}">${escHtml(t(currentLang, noticeTag))}</span>
      <span>${escHtml(t(currentLang, `bomNotice${revId}`))}</span>
    </div>
    <details class="bom-details"${bomOpen[revId] ? ' open' : ''}>
    <summary>${escHtml(t(currentLang, 'bomToggle', { n: rev.bom.length }))}</summary>
    <div class="bom-toolbar">
      <div class="bom-filters" role="group" aria-label="BOM category filter">
        ${filters.map(([k, lbl]) => `<button type="button" class="pill-btn" data-bom-cat="${k}" aria-pressed="${String(filter === k)}">${escHtml(t(currentLang, lbl))}</button>`).join('')}
      </div>
      <div class="bom-actions">
        <span class="bom-count">${escHtml(t(currentLang, 'bomItemsShown', { n: rows.length }))}</span>
        <button type="button" class="btn-secondary btn-sm" data-copy-bom="${revId}">${escHtml(t(currentLang, 'bomCopyBtn'))}</button>
      </div>
    </div>
    <div class="table-wrap">
      <table class="data-table bom-table">
        <thead>
          <tr>
            <th>${escHtml(t(currentLang, 'bomColPart'))}</th>
            <th>${escHtml(t(currentLang, 'bomColDesignators'))}</th>
            <th>${escHtml(t(currentLang, 'bomColPackage'))}</th>
            <th>${escHtml(t(currentLang, 'bomColLcsc'))}</th>
            <th class="num">${escHtml(t(currentLang, 'bomColUsed'))}</th>
            <th class="num">${escHtml(t(currentLang, 'bomColOrder'))}</th>
            <th>${escHtml(t(currentLang, 'bomColRole'))}</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map((r) => `
            <tr>
              <td><strong>${escHtml(r.part)}</strong></td>
              <td class="mono">${escHtml(r.designators)}</td>
              <td class="mono">${escHtml(r.package)}</td>
              <td class="mono">${escHtml(r.lcsc)}</td>
              <td class="num mono">${r.qtyUsed}</td>
              <td class="num mono">${r.qtyOrder}</td>
              <td>
                <div class="bom-role">${escHtml(r.role[currentLang] || r.role.en)}</div>
                <div class="bom-note">${escHtml(r.note[currentLang] || r.note.en)}</div>
              </td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
    </details>
  `;

  const details = mount.querySelector('details');
  details.addEventListener('toggle', () => { bomOpen[revId] = details.open; });
  for (const btn of mount.querySelectorAll('[data-bom-cat]')) {
    btn.addEventListener('click', () => {
      bomFilterState[revId] = btn.dataset.bomCat;
      renderBomSection(revId);
    });
  }

  const copyBtn = mount.querySelector('[data-copy-bom]');
  copyBtn?.addEventListener('click', async () => {
    const lines = [
      `=== ${rev.name[currentLang] || rev.name.en} BOM ===`,
      ...rev.bom.map((r) => `- ${r.part} | ${r.package} | LCSC: ${r.lcsc} | Used: ${r.qtyUsed} (Rec: ${r.qtyOrder}) | ${r.role[currentLang] || r.role.en}`),
    ];
    try {
      await navigator.clipboard.writeText(lines.join('\n'));
      copyBtn.textContent = t(currentLang, 'bomCopied');
      setTimeout(() => { copyBtn.textContent = t(currentLang, 'bomCopyBtn'); }, 1800);
    } catch { /* clipboard denied */ }
  });
}

function renderFabSection(revId) {
  const mount = document.querySelector(`[data-fab-mount="${revId}"]`);
  if (!mount || !showcaseData) return;
  const fab = showcaseData.revisions[revId].fabSpecs;
  const renderRows = (items) => items.map((it) => `
    <div class="spec-row${it.highlight ? ' is-highlight' : ''}">
      <dt>${escHtml(it.label[currentLang] || it.label.en)}</dt>
      <dd>${escHtml(it.value[currentLang] || it.value.en)}</dd>
    </div>
  `).join('');

  mount.innerHTML = `
    <h2>${escHtml(t(currentLang, 'fabHeading'))}</h2>
    <div class="spec-cards">
      <div class="spec-card">
        <h3>${escHtml(t(currentLang, 'fabPcbTitle'))}</h3>
        <dl class="spec-list">${renderRows(fab.pcb)}</dl>
      </div>
      <div class="spec-card">
        <h3>${escHtml(t(currentLang, 'fabCaseTitle'))}</h3>
        <dl class="spec-list">${renderRows(fab.case)}</dl>
      </div>
    </div>
  `;
}

function renderVerifySection() {
  const mount = document.querySelector('[data-verify-mount="2"]');
  if (!mount || !showcaseData) return;
  const rows = showcaseData.revisions['2'].bringup || [];
  mount.innerHTML = `
    <h2>${escHtml(t(currentLang, 'r2VerifyTitle'))}</h2>
    <p class="sub">${escHtml(t(currentLang, 'r2VerifySub'))}</p>
    <div class="table-wrap">
      <table class="data-table bringup-table">
        <thead>
          <tr>
            <th>${escHtml(t(currentLang, 'r2VerifyColStage'))}</th>
            <th>${escHtml(t(currentLang, 'r2VerifyColParts'))}</th>
            <th>${escHtml(t(currentLang, 'r2VerifyColCheck'))}</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map((r) => `
            <tr>
              <td><strong>${escHtml(r.stage[currentLang] || r.stage.en)}</strong></td>
              <td class="mono">${escHtml(r.parts)}</td>
              <td>${escHtml(r.check[currentLang] || r.check.en)}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `;
}

function renderDynamicSections() {
  if (!showcaseData) return;
  for (const revId of ['0', '1', '2']) {
    renderDownloadSection(revId);
    renderBomSection(revId);
    renderFabSection(revId);
  }
  renderVerifySection();
}

// ------------------------------------------------------------ Language control
function setLanguage(lang, updateUrl = true) {
  currentLang = isLang(lang) ? lang : 'en';
  try { localStorage.setItem('atelier6k_lang', currentLang); } catch { /* ignore */ }
  if (updateUrl) {
    const url = new URL(location.href);
    url.searchParams.set('lang', currentLang);
    history.replaceState(null, '', url.toString());
  }
  applyI18n(currentLang);
  if (hudHandle) hudHandle.stop();
  hudHandle = mountHud(document.querySelector('.hud'), { locale: currentLang, tick: 60000 });

  hero.sync();
  updateHeroHint();
  renderDynamicSections();
  drawRapidTriggerGrid();
  drawRapidTrigger();

  // Sync language to all case 3D iframes (both loaded and deferred)
  for (const f of document.querySelectorAll('iframe.case-view')) {
    if (f.getAttribute('src')) {
      f.contentWindow?.postMessage({ type: 'set-lang', lang: currentLang }, '*');
    }
  }
}

for (const btn of document.querySelectorAll('[data-set-lang]')) {
  btn.addEventListener('click', () => setLanguage(btn.dataset.setLang, true));
}
for (const btn of document.querySelectorAll('[data-set-motion]')) {
  btn.addEventListener('click', () => setMotionMode(btn.dataset.setMotion));
}
applyMotionState();

const shareBtn = document.getElementById('share-btn');
shareBtn?.addEventListener('click', async () => {
  const url = new URL(location.href);
  url.searchParams.set('lang', currentLang);
  if (!url.hash) url.hash = `#rev${currentRev}`;
  try {
    await navigator.clipboard.writeText(url.toString());
    shareBtn.textContent = t(currentLang, 'shareCopied');
    setTimeout(() => { shareBtn.textContent = t(currentLang, 'shareBtn'); }, 1800);
  } catch { /* clipboard unavailable */ }
});

// ------------------------------------------------------------ keyboard + gamepad
const menuLinks = [...document.querySelectorAll('.menu a')];
const nav = createNavigator({
  items: menuLinks,
  scope: document.querySelector('.menu'),
  hoverSelects: false,
  onSelect: () => {},
  onConfirm: (i) => { location.hash = `#rev${menuLinks[i].dataset.rev}`; },
  onBack: () => document.querySelector('.menu a[aria-current="true"]')?.focus(),
});

// ------------------------------------------------------------ rapid trigger
const svg = document.querySelector('#rt svg');
const depthIn = document.getElementById('rt-depth');
const sensIn = document.getElementById('rt-sens');
const out = document.getElementById('rt-read');
const W = 640, H = 220, L = 44, R = 10, T = 14, B = 26, MAX = 4, N = 160;
const FIX_ON = 2.0, FIX_OFF = 1.8;
const x = (i) => L + (i / (N - 1)) * (W - L - R);
const y = (d) => T + (d / MAX) * (H - T - B);
const NS = 'http://www.w3.org/2000/svg';
const el = (name, attrs, text) => {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text) e.textContent = text;
  return e;
};

const trace = [];
const ease = (a, b, n) => { for (let i = 1; i <= n; i++) trace.push(a + (b - a) * (1 - Math.cos(Math.PI * i / n)) / 2); };
trace.push(0); ease(0, 3.6, 10);
for (const up of [2.3, 2.5, 2.2, 2.6]) { ease(3.6, up, 8); ease(up, 3.6, 8); }
ease(3.6, 0, 14);
while (trace.length < N) trace.unshift(0);
trace.splice(0, trace.length - N);

function drawRapidTriggerGrid() {
  const grid = svg.querySelector('.rt-grid');
  grid.replaceChildren();
  for (let d = 0; d <= MAX; d++) {
    grid.append(el('line', { x1: L, x2: W - R, y1: y(d), y2: y(d) }));
    grid.append(el('text', { x: 6, y: y(d) + 4 }, `${d} mm`));
  }
  grid.append(el('line', { x1: L, x2: W - R, y1: y(FIX_ON), y2: y(FIX_ON), style: 'stroke: var(--warn); stroke-opacity:.5' }));
  grid.append(el('text', { x: L + 6, y: y(FIX_ON) - 6, style: 'fill: var(--warn)' }, t(currentLang, 'r2RtSvgFixed')));
}

function replay(sens) {
  const ev = [];
  let fixed = false, rapid = false, peak = 0, valley = 0;
  trace.forEach((d, i) => {
    if (!fixed && d >= FIX_ON) { fixed = true; ev.push({ i, kind: 'fixed', on: true }); }
    else if (fixed && d <= FIX_OFF) { fixed = false; ev.push({ i, kind: 'fixed', on: false }); }
    if (!rapid) {
      valley = Math.min(valley, d);
      if (d - valley >= sens && d > 0.1) { rapid = true; peak = d; ev.push({ i, kind: 'rapid', on: true }); }
    } else {
      peak = Math.max(peak, d);
      if (peak - d >= sens || d <= 0.05) { rapid = false; valley = d; ev.push({ i, kind: 'rapid', on: false }); }
    }
  });
  return { ev, fixed, rapid };
}

function drawRapidTrigger() {
  const sens = parseFloat(sensIn.value);
  svg.querySelector('.rt-travel').setAttribute('d', trace.map((d, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(d).toFixed(1)}`).join(''));
  const marks = svg.querySelector('.rt-marks');
  marks.replaceChildren();
  const { ev, fixed, rapid } = replay(sens);
  const presses = { fixed: 0, rapid: 0 };
  for (const e of ev) {
    if (e.on) presses[e.kind]++;
    const off = e.kind === 'fixed' ? 0 : 6;
    marks.append(el('line', { class: e.kind, x1: x(e.i), x2: x(e.i), y1: T + off, y2: H - B }));
    if (e.on) marks.append(el('text', { x: x(e.i) + 3, y: e.kind === 'fixed' ? H - B + 16 : T + 10, style: `fill: var(--${e.kind === 'fixed' ? 'warn' : 'cyan'})` }, '▼'));
  }
  out.textContent = t(currentLang, 'r2RtReadout', {
    rCount: presses.rapid,
    rWord: t(currentLang, presses.rapid === 1 ? 'r2RtPress1' : 'r2RtPressN'),
    rState: t(currentLang, rapid ? 'r2RtDown' : 'r2RtUp'),
    fCount: presses.fixed,
    fWord: t(currentLang, presses.fixed === 1 ? 'r2RtPress1' : 'r2RtPressN'),
    fState: t(currentLang, fixed ? 'r2RtDown' : 'r2RtUp'),
  });
}

let live = null;
depthIn.addEventListener('input', () => {
  if (live) return;
  live = setInterval(() => {
    trace.push(parseFloat(depthIn.value));
    trace.shift();
    drawRapidTrigger();
  }, 40);
});
sensIn.addEventListener('change', drawRapidTrigger);

// ------------------------------------------------------------ Init
// File sections and web fonts change heights after load, so land on a deep link again
// each time, until the visitor starts moving around on their own.
let visitorMoved = false;
for (const type of ['wheel', 'touchmove', 'keydown', 'pointerdown', 'hashchange']) {
  addEventListener(type, () => { visitorMoved = true; }, { once: true, passive: true });
}
function settleDeepLink() {
  const { anchor } = parseHash();
  if (anchor && !visitorMoved) document.getElementById(anchor)?.scrollIntoView({ block: 'start', behavior: 'instant' });
}
setLanguage(currentLang, false);
handleHash(false);
nav.select(Math.max(0, menuLinks.findIndex((a) => a.dataset.rev === currentRev)), false);

fetch(`data/showcase-data.json?v=${ASSET_VERSION}`)
  .then((r) => r.json())
  .then((data) => {
    showcaseData = data;
    renderDynamicSections();
    settleDeepLink();
    document.fonts?.ready.then(settleDeepLink);
  })
  .catch((err) => {
    console.error('Failed to load showcase-data.json:', err);
  });
