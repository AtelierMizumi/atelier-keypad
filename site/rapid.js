// Rapid-trigger demo: one finger motion drives a fixed-point switch and a rapid-trigger
// switch side by side. The switch logic is pure, so the tests run it in node.
const MAX_MM = 4;
const FIX_ON = 2.0, FIX_OFF = 1.8;

/** Two switches fed by the same key depth in mm; step() returns whether each is registered. */
export function createSwitches(sensitivity) {
  let fixed = false, rapid = false, peak = 0, valley = 0;
  return {
    step(d) {
      if (!fixed && d >= FIX_ON) fixed = true;
      else if (fixed && d <= FIX_OFF) fixed = false;
      if (!rapid) {
        valley = Math.min(valley, d);
        if (d - valley >= sensitivity && d > 0.1) { rapid = true; peak = d; }
      } else {
        peak = Math.max(peak, d);
        if (peak - d >= sensitivity || d <= 0.05) { rapid = false; valley = d; }
      }
      return { fixed, rapid };
    },
  };
}

/** A stream burst, one depth per 1/60 s. The finger never rises past the fixed reset point, and
 *  the lifts range from 1.4 mm down to 0.15 mm, so each sensitivity catches a different number. */
export const BURST = (() => {
  const out = [0];
  const ease = (a, b, n) => { for (let i = 1; i <= n; i++) out.push(a + (b - a) * (1 - Math.cos(Math.PI * i / n)) / 2); };
  ease(0, 3.6, 12);
  for (const up of [2.4, 2.9, 3.25, 2.2, 3.45, 2.6]) { ease(3.6, up, 13); ease(up, 3.6, 13); }
  ease(3.6, 0, 18);
  for (let i = 0; i < 8; i++) out.push(0);
  return out;
})();

/** Presses each switch registers over a whole trace. */
export function simulate(trace, sensitivity) {
  const sw = createSwitches(sensitivity);
  const n = { fixed: 0, rapid: 0 }, was = { fixed: false, rapid: false };
  for (const d of trace) {
    const now = sw.step(d);
    for (const k of ['fixed', 'rapid']) { if (now[k] && !was[k]) n[k]++; was[k] = now[k]; }
  }
  return n;
}

const WINDOW = BURST.length;
const HOLD = 100; // samples to keep the finished burst on screen before it runs again
const CAP_TRAVEL = 16; // SVG units per mm

export function createRapidDemo({ root, controls, reduced }) {
  const pad = root.querySelector('.rt-keys');
  const travel = root.querySelector('.rt-travel');
  const lanes = { fixed: root.querySelector('.rt-lane[data-kind="fixed"] path'), rapid: root.querySelector('.rt-lane[data-kind="rapid"] path') };
  const keyEls = { fixed: root.querySelector('.rt-key[data-kind="fixed"]'), rapid: root.querySelector('.rt-key[data-kind="rapid"]') };
  let sens = 0.2, sw, log, counts, depth = 0, target = 0;
  let mode = 'auto'; // auto | manual
  let at = 0, idle = 0, visible = false, raf = 0, last = 0, acc = 0, drag = null;

  function reset() {
    sw = createSwitches(sens);
    log = [];
    counts = { fixed: 0, rapid: 0 };
    at = 0;
  }

  function push(d) {
    depth = d;
    const now = sw.step(d);
    const was = log.at(-1) || { fixed: false, rapid: false };
    for (const k of ['fixed', 'rapid']) if (now[k] && !was[k]) counts[k]++;
    log.push({ d, ...now });
    if (log.length > WINDOW) log.shift();
  }

  function draw() {
    travel.setAttribute('d', log.map((s, i) => `${i ? 'L' : 'M'}${i} ${(s.d / MAX_MM * 100).toFixed(1)}`).join(''));
    const now = log.at(-1) || { fixed: false, rapid: false };
    for (const k of ['fixed', 'rapid']) {
      let d = '', from = -1;
      log.forEach((s, i) => {
        if (s[k] && from < 0) from = i;
        if (from >= 0 && (!s[k] || i === log.length - 1)) { d += `M${from} 0H${i}V10H${from}z`; from = -1; }
      });
      lanes[k].setAttribute('d', d);
      keyEls[k].classList.toggle('is-on', now[k]);
      keyEls[k].querySelector('.rt-count b').textContent = String(counts[k]);
      keyEls[k].querySelector('.rt-moving').setAttribute('transform', `translate(0 ${(depth * CAP_TRAVEL).toFixed(1)})`);
    }
    pad.setAttribute('aria-valuenow', depth.toFixed(1));
    pad.setAttribute('aria-valuetext', `${depth.toFixed(1)} mm`);
  }

  function showFinished() {
    reset();
    for (const d of BURST) push(d);
    draw();
  }

  function sample() {
    if (mode === 'auto') {
      if (at < BURST.length) push(BURST[at]);
      else if (at > BURST.length + HOLD) { reset(); return; }
      at++;
      return;
    }
    const next = depth + (target - depth) * (drag ? 0.6 : 0.35);
    push(Math.abs(next - target) < 0.01 ? target : next);
    idle = drag || target > 0 ? 0 : idle + 1;
    if (idle > 180 && !reduced()) { mode = 'auto'; reset(); }
  }

  const running = () => visible && !document.hidden && (mode === 'manual' ? idle <= 180 : !reduced());
  function tick(now) {
    raf = 0;
    if (!running()) { last = 0; return; }
    acc = Math.min(acc + (last ? now - last : 0), 100);
    last = now;
    for (; acc >= 1000 / 60; acc -= 1000 / 60) sample();
    draw();
    wake();
  }
  function wake() { if (!raf && running()) raf = requestAnimationFrame(tick); }

  function takeOver() {
    if (mode !== 'manual') { mode = 'manual'; target = 0; depth = 0; reset(); }
    idle = 0;
    wake();
  }

  for (const svg of root.querySelectorAll('.rt-key svg')) {
    svg.addEventListener('pointerdown', (e) => {
      if (e.button) return;
      e.preventDefault();
      pad.focus({ preventScroll: true });
      svg.setPointerCapture(e.pointerId);
      takeOver();
      // Pressing already sinks the key past the actuation point; dragging sets the depth.
      drag = { y: e.clientY, from: 2.8, scale: svg.getBoundingClientRect().height / svg.viewBox.baseVal.height * CAP_TRAVEL };
      target = drag.from;
    });
    svg.addEventListener('pointermove', (e) => {
      if (drag) target = Math.max(0, Math.min(3.6, drag.from + (e.clientY - drag.y) / drag.scale));
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      svg.addEventListener(type, () => { if (drag) { drag = null; target = 0; } });
    }
  }
  pad.addEventListener('keydown', (e) => {
    const step = { ArrowDown: 0.2, ArrowRight: 0.2, ArrowUp: -0.2, ArrowLeft: -0.2, PageDown: 1, PageUp: -1 }[e.key];
    const next = e.key === 'Home' ? 0 : e.key === 'End' ? 3.6 : step === undefined ? null : target + step;
    if (next === null) return;
    e.preventDefault();
    const base = mode === 'manual' ? next : Math.max(0, step || next);
    takeOver();
    target = Math.max(0, Math.min(3.6, base));
  });
  pad.addEventListener('blur', () => { if (!drag) target = 0; });

  controls.addEventListener('change', (e) => {
    sens = parseFloat(e.target.value);
    if (mode === 'auto' && reduced()) { showFinished(); return; }
    mode = 'auto';
    reset();
    wake();
  });

  new IntersectionObserver(([e]) => { visible = e.isIntersecting; last = 0; wake(); }, { threshold: 0.2 }).observe(root);
  document.addEventListener('visibilitychange', () => { last = 0; wake(); });

  function sync() {
    if (mode === 'auto' && reduced()) showFinished();
    else wake();
  }
  showFinished();
  if (!reduced()) at = BURST.length; // start from the finished picture, then loop
  return { sync };
}
