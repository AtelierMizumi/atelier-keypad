// Hero: the assembled pad (case.html?hero=1 in an iframe) plus an osu!-style key overlay.
// This page owns the key state; the 3D view only reports input and draws what it is told.
const ROWS = { 3: ['z', 'x', 'c'], 6: ['q', 'w', 'e', 'z', 'x', 'c'] };
const KEY_COUNT = { 0: 6, 1: 6, 2: 3 };

/** Keyboard letters for a revision, in the same order as `switches` in its case JSON. */
export function keyLayout(rev) { return ROWS[KEY_COUNT[rev]]; }

/** Index of the pad key a keyboard key plays on this revision, or -1. */
export function keyIndex(key, rev) { return keyLayout(rev).indexOf(String(key).toLowerCase()); }

const isTyping = (node) => !!node?.closest?.('input, select, textarea, [contenteditable="true"]');

export function createHero({ show, keysEl, version, label, title, lang, reduced }) {
  const poster = show.querySelector('.hero-poster');
  const slot = show.querySelector('.hero-slot');
  let rev = null, frame = null, buttons = [], counts = [], held = new Set();

  const post = (msg) => frame?.contentWindow?.postMessage(msg, location.origin);

  function press(index, down) {
    const btn = buttons[index];
    if (!btn || held.has(index) === down) return;
    if (down) {
      held.add(index);
      btn.querySelector('.hero-count').textContent = String(++counts[index]);
    } else held.delete(index);
    btn.classList.toggle('is-down', down);
    post({ type: 'hero-press', index, down });
  }
  const releaseAll = () => { for (const i of [...held]) press(i, false); };

  function onKey(key, down) {
    const index = keyIndex(key, rev);
    if (index >= 0) press(index, down);
  }

  function renderKeys() {
    keysEl.replaceChildren();
    counts = keyLayout(rev).map(() => 0);
    buttons = keyLayout(rev).map((key, index) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'hero-key';
      btn.setAttribute('aria-label', label(key.toUpperCase()));
      const cap = document.createElement('b'); cap.textContent = key.toUpperCase();
      const count = document.createElement('span'); count.className = 'hero-count'; count.textContent = '0';
      btn.append(cap, count);
      btn.addEventListener('pointerdown', (e) => { btn.setPointerCapture(e.pointerId); press(index, true); });
      for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) btn.addEventListener(type, () => press(index, false));
      btn.addEventListener('keydown', (e) => { if (!e.repeat && (e.key === 'Enter' || e.key === ' ')) press(index, true); });
      btn.addEventListener('keyup', (e) => { if (e.key === 'Enter' || e.key === ' ') press(index, false); });
      btn.addEventListener('blur', () => press(index, false));
      keysEl.append(btn);
      return btn;
    });
  }

  addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || isTyping(e.target) || keyIndex(e.key, rev) < 0) return;
    e.stopPropagation(); // the revision menu also listens for W; pad keys win
    if (!e.repeat) onKey(e.key, true);
  }, { capture: true });
  addEventListener('keyup', (e) => onKey(e.key, false));
  // Focus moving into the 3D frame also blurs this window; the frame reports from then on.
  addEventListener('blur', () => { if (document.activeElement !== frame) releaseAll(); });
  addEventListener('message', (e) => {
    if (!frame || e.source !== frame.contentWindow) return;
    const m = e.data || {};
    if (m.type === 'hero-ready') { show.classList.add('is-live'); sync(); }
    if (m.type === 'hero-key') onKey(m.key, m.down);
    if (m.type === 'hero-tap') press(m.index, m.down);
    if (m.type === 'hero-blur') releaseAll();
  });

  function sync() {
    if (!frame) return;
    post({ type: 'set-lang', lang: lang() });
    post({ type: 'set-motion', reduced: reduced() });
    frame.title = title();
    buttons.forEach((b, i) => b.setAttribute('aria-label', label(keyLayout(rev)[i].toUpperCase())));
  }

  function select(next) {
    if (next === rev) return;
    releaseAll();
    rev = next;
    show.classList.remove('is-live');
    poster.src = `assets/hero-rev${rev}.webp?v=${version}`;
    renderKeys();
    // A new element instead of a new src: changing src would add a Back-button step.
    frame = document.createElement('iframe');
    frame.className = 'hero-view';
    frame.title = title();
    const params = new URLSearchParams({ hero: '1', rev, lang: lang(), v: version });
    if (reduced()) params.set('reduced', '1');
    frame.src = `case.html?${params}`;
    slot.replaceChildren(frame);
  }

  return { select, sync };
}
