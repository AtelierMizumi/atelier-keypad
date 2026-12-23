// The controls beside each exploded case: one button and the list of layers. The 3D view
// (case.html?embed=1) sends the layer names once its model is built.
export function createCasePanels({ text, reduced }) {
  const panels = [...document.querySelectorAll('.case-panel')].map((el) => {
    const frame = el.closest('.split').querySelector('iframe.case-view');
    return { el, frame, toggle: el.querySelector('.case-toggle'), list: el.querySelector('.case-layers'),
      detail: el.querySelector('.case-detail'), parts: [], apart: false, pinned: null };
  });
  const post = (p, msg) => p.frame.contentWindow?.postMessage(msg, location.origin);

  function focus(p, name) {
    const part = p.parts.find((x) => x.name === name);
    for (const b of p.list.querySelectorAll('button')) {
      b.classList.toggle('is-lit', b.dataset.part === name);
      b.setAttribute('aria-pressed', String(b.dataset.part === p.pinned));
    }
    p.detail.textContent = part ? part.sub : text('caseHint');
    post(p, { type: 'case-focus', name: part ? name : null });
  }

  function label(p) { p.toggle.textContent = text(p.apart ? 'caseClose' : 'caseOpen'); }

  function render(p) {
    p.list.replaceChildren(...p.parts.map(({ name, title }) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.part = name;
      b.textContent = title;
      return b;
    }));
    p.el.classList.add('is-ready');
    label(p);
    focus(p, p.pinned);
  }

  for (const p of panels) {
    const name = (e) => e.target.closest('button')?.dataset.part;
    p.list.addEventListener('pointerover', (e) => { if (e.pointerType === 'mouse' && name(e)) focus(p, name(e)); });
    p.list.addEventListener('pointerleave', () => focus(p, p.pinned));
    p.list.addEventListener('focusin', (e) => { if (e.target.matches(':focus-visible')) focus(p, name(e)); });
    p.list.addEventListener('focusout', () => focus(p, p.pinned));
    p.list.addEventListener('click', (e) => {
      if (!name(e)) return;
      p.pinned = p.pinned === name(e) ? null : name(e);
      focus(p, p.pinned);
    });
    p.toggle.addEventListener('click', () => post(p, { type: 'case-explode', apart: !p.apart, reduced: reduced() }));
  }

  addEventListener('message', (e) => {
    const p = panels.find((x) => x.frame.contentWindow === e.source);
    if (!p || !e.data) return;
    if (e.data.type === 'case-parts') { p.parts = e.data.parts; render(p); }
    if (e.data.type === 'case-state') { p.apart = e.data.apart; label(p); }
  });

  return { sync() { for (const p of panels) { label(p); focus(p, p.pinned); } } };
}
