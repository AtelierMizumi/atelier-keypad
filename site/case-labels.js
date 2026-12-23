// Vietnamese labels for the exploded case. Counts and materials come from the case data,
// so a 3-key Hall-effect pad is never described with the 6-key MX text.
const TITLES = {
  pad: 'Miếng đệm cầm', base: 'Đế', 'lower-wall': 'Thành dưới', 'pcb-ring': 'Vòng mạch',
  spacer: 'Miếng đệm', gasket: 'Gasket', cover: 'Nắp', 'bottom-frame': 'Khung đáy',
  'top-frame': 'Khung trên', plate: 'Tấm switch', pcb: 'Mạch PCB', feet: 'Chân cao su',
  nuts: 'Đai ốc M3', washers: 'Long đen M3', switches: 'Switch MX', keycaps: 'Keycap', screws: 'Vít M3',
};
const SUBS = {
  pad: 'Silicone 1.5 mm, phủ kín mặt dưới',
  'lower-wall': 'Acrylic xanh 5 mm; bậc đỡ mạch',
  'pcb-ring': 'Acrylic xanh 2 mm quanh mép mạch',
  spacer: 'Acrylic xanh 2 mm; bậc kẹp mạch',
  gasket: 'Mút EVA 0.5 mm, làm kín nắp',
  cover: 'Xanh mờ 2 mm; là bề mặt trên duy nhất',
  nuts: '4 cái, giữ cố định trong đế',
  feet: '4 miếng, che hốc đai ốc',
  washers: '4 cái, chỉnh độ cao tấm switch',
  screws: '4 con, vặn từ mặt trên',
};
const MATERIALS = { clear: 'acrylic trong', frosted: 'acrylic mờ', blue: 'acrylic xanh', eva: 'mút EVA', silicone: 'silicone' };

/** [title, subtitle] for one part, or null when the part has no Vietnamese text. */
export function viPartText(part) {
  const title = TITLES[part.name];
  if (!title) return null;
  if (part.name === 'switches') {
    return part.isHe
      ? ['Switch từ', `${part.count} × Gateron Magnetic Jade, gắn thẳng lên mạch`]
      : [title, `${part.count} cái, 5 chân, hot-swap`];
  }
  if (part.name === 'screws' && part.screwMeta) {
    const { size, length } = part.screwMeta;
    return [`Vít ${size.startsWith('M') ? size : `M${size}`} × ${length}`, SUBS.screws];
  }
  if (part.name === 'keycaps') return [title, `${part.count} × 1u`];
  if (part.name === 'pcb') {
    const under = part.isHe ? 'cảm biến Hall ở mặt dưới, dưới từng switch' : 'socket hot-swap ở mặt dưới';
    return [title, `${part.pcbThickness} mm; ${under}`];
  }
  if (part.name === 'base' && part.isHe) return [title, 'Acrylic trong 3 mm; hốc đai ốc, lỗ BOOT'];
  if (part.name === 'plate' && part.layerMat === 'fr4') return [title, `FR4 ${part.layerThick} mm, đặt như một mạch PCB`];
  if (SUBS[part.name]) return [title, SUBS[part.name]];
  if (part.layerMat) return [title, `${part.layerThick} mm ${MATERIALS[part.layerMat] || part.layerMat}`];
  return [title, part.subEn || ''];
}
