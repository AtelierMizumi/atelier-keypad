// Exploded view of the Atelier6K acrylic case.
//
// Geometry comes from assets/case.json (written by case/generate.py) and the
// PCB model from assets/atelier6k.glb (exported by KiCad). Model space is in
// millimetres: origin at the board centre, PCB top surface at z = 0, +z up.
//
// URL parameters, used for the static renders in docs/images:
//   explode=0..1  az=deg  el=deg  dist=mm  caps=0|1  labels=0|1  ui=0  theme=light
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const q = new URLSearchParams(location.search);
// ?rev=1 shows the rev 1 board and its case (FR4 plate, MCU module under the PCB).
const TAG = { 1: '-rev1', 2: '-he' }[q.get('rev')] || '';
// Bump when the GLB files change, so browsers do not keep the old ones.
const MODEL_VERSION = '20261209c';
const num = (k, d) => (q.has(k) ? parseFloat(q.get(k)) : d);
const flag = (k, d) => (q.has(k) ? q.get(k) !== '0' : d);
function resolveCaseLang() {
  try {
    if (window.parent && window.parent !== window) {
      const parentLang = window.parent.document?.documentElement?.lang;
      if (parentLang === 'ja' || parentLang === 'vi' || parentLang === 'en') return parentLang;
    }
  } catch { /* cross-origin parent */ }
  const ql = q.get('lang');
  return ql === 'ja' || ql === 'vi' ? ql : 'en';
}
let currentLang = resolveCaseLang();
if (q.get('theme') === 'light') document.body.classList.add('light');
if (!flag('ui', true)) document.body.classList.add('bare');

const CASE_I18N = {
  en: {
    loading: 'Loading model…',
    explode: 'Explode',
    caps: 'Switches & keycaps',
    labels: 'Labels',
    error: 'Could not load the model: ',
    parts: {
      pad: ['Grip pad', '1.5 mm silicone sheet, full underside'],
      base: ['Base', null],
      'lower-wall': ['Lower wall', '5 mm blue acrylic; ledge carries the board'],
      'pcb-ring': ['Board ring', '2 mm blue acrylic around the board edge'],
      spacer: ['Spacer', '2 mm blue acrylic; ledge clamps the board'],
      gasket: ['Gasket', '0.5 mm EVA foam, seals the cover'],
      cover: ['Cover', '2 mm translucent blue; only top surface'],
      'bottom-frame': ['Bottom frame', null],
      'top-frame': ['Top frame', null],
      plate: ['Switch plate', null],
      pcb: ['PCB', null],
      feet: ['Rubber feet', null],
      nuts: ['M3 nuts', '4 ×, captive in the base'],
      washers: ['M3 washers', null],
      switches: ['MX switches', '6 ×, 5-pin, hot-swap'],
      keycaps: ['Keycaps', null],
      screws: ['M3 screws', null],
    },
  },
  vi: {
    loading: 'Đang tải mô hình…',
    explode: 'Tách lớp',
    caps: 'Switch & keycap',
    labels: 'Nhãn',
    error: 'Không tải được mô hình: ',
    parts: {
      pad: ['Miếng đệm cầm', 'Silicone 1.5 mm, phủ kín mặt dưới'],
      base: ['Đế', null],
      'lower-wall': ['Thành dưới', 'Acrylic xanh 5 mm; bậc đỡ mạch'],
      'pcb-ring': ['Vòng mạch', 'Acrylic xanh 2 mm quanh mép mạch'],
      spacer: ['Miếng đệm', 'Acrylic xanh 2 mm; bậc kẹp mạch'],
      gasket: ['Gasket', 'Mút EVA 0.5 mm, làm kín nắp'],
      cover: ['Nắp', 'Xanh mờ 2 mm; là bề mặt trên duy nhất'],
      'bottom-frame': ['Khung đáy', null],
      'top-frame': ['Khung trên', null],
      plate: ['Tấm switch', null],
      pcb: ['Mạch PCB', null],
      feet: ['Chân cao su', null],
      nuts: ['Đai ốc M3', '4 cái, giữ cố định trong đế'],
      washers: ['Long đen M3', null],
      switches: ['Switch MX', '6 cái, 5 chân, hot-swap'],
      keycaps: ['Keycap', null],
      screws: ['Vít M3', null],
    },
  },
  ja: {
    loading: '3Dモデルを読み込み中…',
    explode: '分解',
    caps: 'スイッチ＆キーキャップ',
    labels: 'ラベル表示',
    error: 'モデルを読み込めませんでした: ',
    parts: {
      pad: ['グリップパッド', '1.5 mm シリコンシート（底面全面）'],
      base: ['ベース底板', '3 mm 透明アクリル'],
      'lower-wall': ['下側壁', '5 mm 青アクリル（段差で基板を支持）'],
      'pcb-ring': ['基板リング', '2 mm 青アクリル（基板外周枠）'],
      spacer: ['スペーサー', '2 mm 青アクリル（上から基板を固定）'],
      gasket: ['ガスケット', '0.5 mm EVAフォーム（カバー密閉）'],
      cover: ['トップカバー', '2 mm 青半透明アクリル（天面保護）'],
      'bottom-frame': ['ボトムフレーム', '5 mm すりガラス風アクリル'],
      'top-frame': ['トップフレーム', '透明アクリル枠'],
      plate: ['スイッチプレート', 'スイッチ固定プレート'],
      pcb: ['PCB基板', '実装基板'],
      feet: ['ゴム足', '4 × Ø8 mm（ナット穴カバー）'],
      nuts: ['M3 ナット', '4個・ベース埋込固定'],
      washers: ['M3 ワッシャー', '4個・プレート高さ調整'],
      switches: ['キースイッチ', 'キースイッチ'],
      keycaps: ['キーキャップ', '1u キーキャップ'],
      screws: ['M3 ねじ', '4本・上面より締結'],
    },
  },
};

function applyCaseUiLang(lang) {
  currentLang = lang === 'ja' || lang === 'vi' ? lang : 'en';
  document.documentElement.lang = currentLang;
  const dict = CASE_I18N[currentLang];
  const le = document.getElementById('lbl-explode');
  const lc = document.getElementById('lbl-caps');
  const lt = document.getElementById('lbl-tags');
  if (le) le.textContent = dict.explode;
  if (lc) lc.textContent = dict.caps;
  if (lt) lt.textContent = dict.labels;
  if (statusEl && statusEl.parentNode) statusEl.textContent = dict.loading;
  for (const p of parts) {
    if (!p.el) continue;
    const [title, sub] = getPartText(p);
    p.el.querySelector('b').textContent = title;
    p.el.querySelector('span').textContent = sub;
  }
}

function getPartText(part) {
  if (currentLang === 'vi') {
    const entry = CASE_I18N.vi.parts[part.name];
    if (entry) return [entry[0], entry[1] ?? part.subEn ?? ''];
  }
  if (currentLang === 'ja') {
    const entry = CASE_I18N.ja.parts[part.name];
    if (entry) {
      let title = entry[0];
      let sub = entry[1] || part.subEn || '';
      if (part.name === 'switches' && part.count) sub = `${part.count} × キースイッチ`;
      if (part.name === 'keycaps' && part.count) sub = `${part.count} × 1u`;
      if (part.name === 'screws' && part.screwMeta) {
        const isNylon = String(part.screwMeta.size).toLowerCase().includes('nylon');
        title = `${part.screwMeta.size.replace('nylon', 'ナイロン')} × ${part.screwMeta.length}`;
        sub = isNylon ? '4本・上面締結（非磁性）' : '4本・上面より締結';
      }
      if (part.name === 'pcb' && part.pcbThickness) {
        sub = `${part.pcbThickness} mm 厚` + (part.isHe ? '（裏面にホールセンサー配置）' : '');
      }
      if (part.name === 'plate' && part.layerMat === 'fr4') sub = `${part.layerThick} mm FR4（基板として製造）`;
      else if (part.layerMat) {
        const matMap = {
          clear: '透明アクリル',
          frosted: 'すりガラス風アクリル',
          blue: '青半透明アクリル',
          eva: 'EVAフォーム',
          silicone: 'シリコンシート',
        };
        sub = `${part.layerThick} mm ${matMap[part.layerMat] || part.layerMat}`;
      }
      if (part.name === 'base' && part.isHe) sub = '3 mm 透明アクリル（ナット穴・BOOT穴）';
      return [title, sub];
    }
  }
  return [part.labelEn, part.subEn];
}

const stage = document.getElementById('stage');
const labelsEl = document.getElementById('labels');
const statusEl = document.getElementById('status');
const slider = document.getElementById('explode');
const capsBox = document.getElementById('caps');
const tagsBox = document.getElementById('tags');
slider.value = num('explode', 1);
capsBox.checked = flag('caps', true);
tagsBox.checked = flag('labels', true);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setClearColor(0x000000, 0);
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
stage.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
const key = new THREE.DirectionalLight(0xffffff, 1.6);
key.position.set(80, 160, 120);
scene.add(key);

const camera = new THREE.PerspectiveCamera(28, 1, 1, 4000);
const controls = new OrbitControls(camera, renderer.domElement);
function resolveCaseMotionReduced() {
  try {
    if (window.parent && window.parent !== window) {
      const pm = window.parent.document?.documentElement?.dataset?.motion;
      if (pm === 'reduced' || pm === 'full') return pm === 'reduced';
    }
  } catch { /* cross-origin parent */ }
  return q.get('reduced') === '1' || window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}
let motionReduced = resolveCaseMotionReduced();
controls.enableDamping = !motionReduced;
controls.dampingFactor = 0.08;
if (motionReduced) document.body.classList.add('reduced-motion');

// Everything is built z-up, then tipped over into three's y-up world.
const world = new THREE.Group();
world.rotation.x = -Math.PI / 2;
scene.add(world);
const tiltGroup = new THREE.Group(); // tilts a case whose JSON asks for it (rev 2 is flat now)
world.add(tiltGroup);

const EXPLODE_STEP = 15; // mm between neighbouring parts at full explode
const parts = [];        // { group, order, label, sub, anchorZ, optional }

function addPart(name, order, label, sub, anchorZ, optional = false, meta = {}) {
  const group = new THREE.Group();
  group.name = name;
  tiltGroup.add(group);
  const part = { group, name, order, labelEn: label, subEn: sub, anchorZ, optional, el: null, ...meta };
  if (label) {
    part.el = document.createElement('div');
    part.el.className = 'label';
    const [tLabel, tSub] = getPartText(part);
    const b = document.createElement('b'); b.textContent = tLabel;
    const span = document.createElement('span'); span.textContent = tSub;
    part.el.append(b, span);
    labelsEl.appendChild(part.el);
  }
  parts.push(part);
  return group;
}

const ACRYLIC = {
  clear: { color: 0xbfe6ff, opacity: 0.22, roughness: 0.06, edge: 0xdff4ff },
  frosted: { color: 0xf4f7f9, opacity: 0.62, roughness: 0.75, edge: 0xffffff },
  blue: { color: 0x2f6fe0, opacity: 0.42, roughness: 0.1, edge: 0x9fd8ff },
  eva: { color: 0x15161a, opacity: 0.92, roughness: 0.95, edge: 0x3a3d44 },
  silicone: { color: 0x0e0f12, opacity: 0.97, roughness: 1.0, edge: 0x4a4e57 },
  fr4: { color: 0x2f7d4a, opacity: 0.93, roughness: 0.55, edge: 0xbfe8c8 },
};

function shapeFrom(outer, holes) {
  const shape = new THREE.Shape(outer.map(([x, y]) => new THREE.Vector2(x, y)));
  for (const h of holes) shape.holes.push(new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))));
  return shape;
}

function acrylicLayer(layer, renderOrder) {
  const style = ACRYLIC[layer.material] || ACRYLIC.clear;
  const geom = new THREE.ExtrudeGeometry(shapeFrom(layer.outer, layer.holes),
    { depth: layer.thickness, bevelEnabled: false, curveSegments: 1 });
  const mat = new THREE.MeshPhysicalMaterial({
    color: style.color, transparent: true, opacity: style.opacity, roughness: style.roughness,
    metalness: 0, clearcoat: layer.material === 'clear' ? 1 : 0, clearcoatRoughness: 0.05,
    side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 1.2,
  });
  const mesh = new THREE.Mesh(geom, mat);
  mesh.renderOrder = renderOrder;
  // Laser-cut edges catch the light; drawing them keeps each layer readable.
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geom, 35),
    new THREE.LineBasicMaterial({ color: style.edge, transparent: true, opacity: 0.85 }));
  edges.renderOrder = renderOrder + 0.5;
  const g = new THREE.Group();
  g.add(mesh, edges);
  g.position.z = layer.z0;
  return g;
}

const std = (color, roughness = 0.5, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness });

function box(w, d, h, mat) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, d, h), mat);
  m.position.z = h / 2;
  return m;
}

function cyl(rTop, rBottom, h, segs, mat) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBottom, h, segs), mat);
  m.rotation.x = Math.PI / 2; // cylinder axis along z
  m.position.z = h / 2;
  return m;
}

function mxSwitch() {
  // Simplified Cherry MX: 14 mm lower housing through the plate, upper housing, stem.
  const g = new THREE.Group();
  const lower = box(13.9, 13.9, 5.0, std(0x23272b, 0.55));
  const upper = cyl(11.2 / Math.SQRT2, 15.4 / Math.SQRT2, 6.4, 4, std(0x2c3136, 0.45));
  upper.rotation.y = Math.PI / 4;
  upper.position.z = 5.0 + 3.2;
  const stem = box(5.6, 4.2, 3.6, std(0xc0392b, 0.4));
  stem.position.z = 11.4 + 1.8;
  g.add(lower, upper, stem);
  return g;
}

function keycap() {
  const cap = cyl(12.6 / Math.SQRT2, 18.0 / Math.SQRT2, 8.0, 4, std(0xf2efe6, 0.6));
  cap.rotation.y = Math.PI / 4;
  cap.position.z = 10.0 + 4.0;
  const g = new THREE.Group();
  g.add(cap);
  return g;
}

function screw(length) {
  const g = new THREE.Group();
  const steel = std(0x1c1c1e, 0.35, 0.9);
  const shank = cyl(1.5, 1.5, length, 20, steel);
  shank.position.z = -length / 2;
  const head = new THREE.Mesh(new THREE.SphereGeometry(2.85, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), steel);
  head.rotation.x = Math.PI / 2;
  head.scale.z = 1; head.scale.y = 0.58;
  g.add(shank, head);
  return g;
}

function nut(thickness) {
  return cyl(5.5 / Math.sqrt(3), 5.5 / Math.sqrt(3), thickness, 6, std(0xb8bcc2, 0.3, 1.0));
}

async function buildGeneric(data) {
  // Rev 2: the stack is described by the JSON itself (labels, order, feet, tilt).
  const mm = (l) => l.sub;
  const base = data.layers[0];
  const top = data.layers.at(-1).z0 + data.layers.at(-1).thickness;
  const feetData = data.feet || [];
  const feet = feetData.length ? addPart('feet', -4, 'Rubber feet', '', base.z0 - 1) : new THREE.Group();
  for (const [x, y, h] of feetData) {
    const f = cyl(4, 4, h, 24, std(0x111111, 0.9));
    f.position.set(x, y, base.z0 - h);
    feet.add(f);
  }
  data.layers.forEach((l, i) => {
    addPart(l.name, l.order, l.label, mm(l), l.z0 + l.thickness / 2, false, {
      isHe: true, layerMat: l.material, layerThick: l.thickness,
    }).add(acrylicLayer(l, i + 1));
  });
  const pcb = addPart('pcb', data.pcb.order, data.pcb.label, data.pcb.sub, -data.pcb.thickness / 2, false, {
    isHe: true, pcbThickness: data.pcb.thickness,
  });
  const [swLabel, swSub] = data.switch_label;
  const switches = addPart('switches', 5.2, swLabel, swSub, 7, true, { count: data.switches.length });
  const caps = addPart('keycaps', 6.2, 'Keycaps', `${data.switches.length} × 1u`, 14, true, { count: data.switches.length });
  for (const [x, y] of data.switches) {
    const s = mxSwitch(); s.position.set(x, y, 0); switches.add(s);
    const c = keycap(); c.position.set(x, y, 0); caps.add(c);
  }
  const screws = addPart('screws', 8.6, `${data.screw.size} × ${data.screw.length}`, '4 ×, from the top', top - 4, false, {
    screwMeta: data.screw,
  });
  for (const [x, y] of data.screws) {
    const s = screw(data.screw.length); s.position.set(x, y, top); screws.add(s);
  }
  return { pcb, tilt: data.tilt_deg || 0 };
}

async function build() {
  const data = await (await fetch(`assets/case${TAG}.json?v=${MODEL_VERSION}`)).json();
  const xs = data.pcb.outline.map((p) => p[0]), ys = data.pcb.outline.map((p) => p[1]);
  CORNERS = [[Math.max(...xs), Math.max(...ys)], [Math.max(...xs), Math.min(...ys)],
             [Math.min(...xs), Math.max(...ys)], [Math.min(...xs), Math.min(...ys)]];
  if (data.generic) {
    const { pcb, tilt } = await buildGeneric(data);
    await addBoard(data, pcb);
    tiltGroup.rotation.x = THREE.MathUtils.degToRad(tilt);
    statusEl.remove();
    return data;
  }
  const L = Object.fromEntries(data.layers.map((l) => [l.name, l]));
  const top = L['plate'].z0 + L['plate'].thickness;
  const baseTop = L['base'].z0 + L['base'].thickness;
  const mm = (l) => (l.material === 'fr4' ? `${l.thickness} mm FR4, ordered as a PCB` : `${l.thickness} mm ${l.material} acrylic`);

  const feet = addPart('feet', -4, 'Rubber feet', '4 × Ø8 mm, cover the nut pockets', L['base'].z0 - 1);
  for (const [x, y] of data.screws) {
    const f = cyl(4, 4, 2, 24, std(0x111111, 0.9));
    f.position.set(x, y, L['base'].z0 - 2 + 1);
    feet.add(f);
  }

  addPart('base', -3, 'Base', mm(L['base']), L['base'].z0 + 1.5, false, {
    layerMat: L['base'].material, layerThick: L['base'].thickness,
  }).add(acrylicLayer(L['base'], 1));

  const nuts = addPart('nuts', -2, 'M3 nuts', '4 ×, captive in the base', baseTop - 1.2);
  for (const [x, y] of data.screws) {
    const n = nut(data.screw.nut_thickness);
    n.position.set(x, y, baseTop - data.screw.nut_thickness / 2);
    nuts.add(n);
  }

  addPart('bottom-frame', -1, 'Bottom frame', mm(L['bottom-frame']), L['bottom-frame'].z0 + 2.5, false, {
    layerMat: L['bottom-frame'].material, layerThick: L['bottom-frame'].thickness,
  }).add(acrylicLayer(L['bottom-frame'], 2));

  const pcb = addPart('pcb', 0, 'PCB', `${data.pcb.thickness} mm, hot-swap sockets underneath`, -data.pcb.thickness / 2, false, {
    pcbThickness: data.pcb.thickness,
  });

  addPart('top-frame', 1, 'Top frame', mm(L['top-frame']), 1, false, {
    layerMat: L['top-frame'].material, layerThick: L['top-frame'].thickness,
  }).add(acrylicLayer(L['top-frame'], 3));
  if (data.washer) {
    const washers = addPart('washers', 1.5, 'M3 washers', `4 ×, ${data.washer} mm, set the plate height`, L['plate'].z0);
    for (const [x, y] of data.screws) {
      const w = cyl(3.5, 3.5, data.washer, 24, std(0xc9ccd1, 0.35));
      w.position.set(x, y, L['plate'].z0 - data.washer / 2);
      washers.add(w);
    }
  }
  addPart('plate', 2, 'Switch plate', mm(L['plate']), L['plate'].z0 + 1.5, false, {
    layerMat: L['plate'].material, layerThick: L['plate'].thickness,
  }).add(acrylicLayer(L['plate'], 4));

  const switches = addPart('switches', 3, 'MX switches', '6 ×, 5-pin, hot-swap', 7, true, { count: data.switches.length });
  const caps = addPart('keycaps', 3.7, 'Keycaps', '6 × 1u', 14, true, { count: data.switches.length });
  for (const [x, y] of data.switches) {
    const s = mxSwitch(); s.position.set(x, y, 0); switches.add(s);
    const c = keycap(); c.position.set(x, y, 0); caps.add(c);
  }

  const screws = addPart('screws', 5.8, `M3 × ${data.screw.length} screws`, '4 ×, button head, from the top', top - 4, false, {
    screwMeta: data.screw,
  });
  for (const [x, y] of data.screws) {
    const s = screw(data.screw.length); s.position.set(x, y, top); screws.add(s);
  }

  await addBoard(data, pcb);

  if (data.module) {
    // The KiCad model has no 3D body for the MCU module: draw a stand-in under the board.
    const [mx, my] = data.module;
    const under = -data.pcb.thickness;
    const body = new THREE.Mesh(new THREE.BoxGeometry(18, 23.5, 1), std(0x1b3a6b, 0.6));
    body.position.set(mx, my - 11.75, under - 0.5);
    const usb = new THREE.Mesh(new THREE.BoxGeometry(8.94, 7.35, 3.2), std(0xc9ccd1, 0.3));
    usb.position.set(mx, my - 3.2, under - 1 - 1.6);
    pcb.add(body, usb);
  }

  statusEl.remove();
  return data;
}

async function addBoard(data, pcb) {
  // KiCad exports the board in metres, y-up, with its bottom face on the origin plane.
  const gltf = await new GLTFLoader().loadAsync(`assets/atelier6k${TAG}.glb?v=${MODEL_VERSION}`);
  const board = gltf.scene;
  board.scale.setScalar(1000);
  const holder = new THREE.Group();
  holder.rotation.x = Math.PI / 2; // undo the world tilt: glTF is already y-up
  holder.add(board);
  holder.position.z = num('pcbz', -data.pcb.thickness);
  pcb.add(holder);
  window.__pcbBox = new THREE.Box3().setFromObject(board);
}

function applyExplode(t) {
  for (const p of parts) p.group.position.z = p.order * EXPLODE_STEP * t;
}

function frame(data, t) {
  // Aim at the middle of the (possibly exploded) stack.
  const zs = parts.filter((p) => p.group.visible).map((p) => p.anchorZ + p.order * EXPLODE_STEP * t);
  const zMid = (Math.min(...zs) + Math.max(...zs)) / 2;
  const span = Math.max(...zs) - Math.min(...zs);
  controls.target.set(num('tx', 0), zMid, 0);
  const az = THREE.MathUtils.degToRad(num('az', -32));
  const el = THREE.MathUtils.degToRad(num('el', 24));
  const dist = num('dist', 0) || 215 + span * 1.75;
  camera.position.set(
    dist * Math.cos(el) * Math.sin(az),
    zMid + dist * Math.sin(el),
    dist * Math.cos(el) * Math.cos(az));
  controls.update();
}

const _v = new THREE.Vector3();
const _best = { x: -Infinity, y: 0 };
let stageW = 1, stageH = 1;
let CORNERS = [[40.64, 36.83], [40.64, -36.83], [-40.64, 36.83], [-40.64, -36.83]];
function placeLabels(t) {
  const show = tagsBox.checked && t > 0.35;
  const shift = num('labelx', 0);
  for (const p of parts) {
    if (!p.el) continue;
    // Anchor on whichever outline corner is furthest right on screen (zero per-frame alloc).
    const z = p.anchorZ + p.group.position.z;
    _best.x = -Infinity;
    _best.y = 0;
    for (const [cx, cy] of CORNERS) {
      _v.set(cx, cy, z).applyMatrix4(tiltGroup.matrixWorld).project(camera);
      if (_v.x > _best.x) {
        _best.x = _v.x;
        _best.y = _v.y;
      }
    }
    p.el.style.left = `${(_best.x * 0.5 + 0.5) * stageW + 12 + shift}px`;
    p.el.style.top = `${(-_best.y * 0.5 + 0.5) * stageH}px`;
    p.el.classList.toggle('on', show && p.group.visible);
  }
}

function resize() {
  stageW = stage.clientWidth || 1;
  stageH = stage.clientHeight || 1;
  renderer.setSize(stageW, stageH, false);
  camera.aspect = stageW / stageH;
  camera.updateProjectionMatrix();
}

function applyMotionMode(reduced) {
  motionReduced = Boolean(reduced);
  controls.enableDamping = !motionReduced;
  document.body.classList.toggle('reduced-motion', motionReduced);
}

applyCaseUiLang(currentLang);
window.addEventListener('message', (e) => {
  if (!e.data) return;
  if (e.data.type === 'set-lang') applyCaseUiLang(e.data.lang);
  if (e.data.type === 'set-motion') applyMotionMode(e.data.reduced);
});
if (window.parent && window.parent !== window) {
  window.parent.postMessage({ type: 'case-ready' }, '*');
}

build().then((data) => {
  const setVisible = () => {
    for (const p of parts) if (p.optional) p.group.visible = capsBox.checked;
  };
  const update = (reframe) => {
    const t = parseFloat(slider.value);
    applyExplode(t);
    if (reframe) frame(data, t);
  };
  setVisible();
  resize();
  update(true);

  // Draw only when something changed: an idle view costs nothing, which
  // matters when this page sits in an iframe next to another 3D view.
  let frames = 0, pending = false;
  const tick = () => {
    pending = false;
    const moving = controls.update(); // true while damping is still settling
    world.updateMatrixWorld(true);
    renderer.render(scene, camera);
    placeLabels(parseFloat(slider.value));
    if (++frames === 5) window.__ready = true;
    if (moving || frames < 5) requestRender();
  };
  const requestRender = () => {
    if (!pending) { pending = true; requestAnimationFrame(tick); }
  };

  controls.addEventListener('change', requestRender);
  slider.addEventListener('input', () => { update(true); requestRender(); });
  capsBox.addEventListener('change', () => { setVisible(); update(true); requestRender(); });
  tagsBox.addEventListener('change', requestRender);
  window.addEventListener('resize', () => { resize(); requestRender(); });
  requestRender();
}).catch((err) => {
  statusEl.textContent = `${CASE_I18N[currentLang].error}${err.message}`;
  console.error(err);
});
