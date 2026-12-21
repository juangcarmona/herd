// Original Herd artwork. Rebuild the SVG variants with: node ui/brand/build.mjs
// No font, network, package or image-generator dependency.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const root = new URL('./', import.meta.url);
const ink = '#26394b', cream = '#fffaf0';
const outline = 'M15 12H23Q28 12 28 17V31H36V17Q36 12 41 12H49Q54 12 54 17V49Q54 54 49 54H41Q36 54 36 49V41H28V49Q28 54 23 54H15Q10 54 10 49V17Q10 12 15 12Z';
const face = (color) => `<g fill="${color}" stroke="none"><circle cx="16" cy="23" r="1.4"/><circle cx="22" cy="23" r="1.4"/><circle cx="42" cy="23" r="1.4"/><circle cx="48" cy="23" r="1.4"/></g><g fill="none" stroke="${color}" stroke-width="1.6" stroke-linecap="round"><path d="M16.5 28q2.5 3 5 0M42.5 28q2.5 3 5 0"/></g>`;
const colorMark = (border) => `<g stroke="${border}" stroke-width="2" stroke-linejoin="round"><path d="M24 31h16v10H24Z" fill="#ffd166"/><rect x="10" y="12" width="18" height="42" rx="5" fill="#71c5e8"/><rect x="36" y="12" width="18" height="42" rx="5" fill="#85cda5"/></g>${face(ink)}`;
const monoMark = (color) => `<path d="${outline}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/>${face(color)}`;
// Bespoke outlined lettering, drawn for Herd. These paths contain no font glyphs.
const wordmark = (color) => `<g fill="none" stroke="${color}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"><path d="M78 16v34m0-14c0-14 20-14 20-1v15M112 37h22c0-16-24-16-24 1 0 14 17 17 24 8M148 50V27m0 9q1-12 13-9M195 16v34m0-13c0-17-24-17-24 0s24 17 24 0"/></g>`;
const svg = (name, body, width = 64) => `<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="64" viewBox="0 0 ${width} 64" fill="none">\n  <title>${name}</title>\n  <desc>Original Herd artwork: two friendly peers form an H. Colour and outline language follows the existing Herd animal portraits.</desc>\n  ${body}\n</svg>\n`;
const variants = {
  'herd-mark.svg': svg('Herd', colorMark(ink)),
  'herd-mark-dark.svg': svg('Herd', colorMark(cream)),
  'herd-mark-mono.svg': svg('Herd', monoMark(ink)),
  'herd-mark-reverse.svg': svg('Herd', monoMark(cream)),
  'herd-logo.svg': svg('herd', colorMark(ink) + wordmark(ink), 208),
  'herd-logo-dark.svg': svg('herd', colorMark(cream) + wordmark(cream), 208),
  'herd-logo-mono.svg': svg('herd', monoMark(ink) + wordmark(ink), 208),
  'herd-logo-reverse.svg': svg('herd', monoMark(cream) + wordmark(cream), 208),
  'herd-mark-small.svg': svg('Herd', `<path d="${outline}" fill="${ink}"/>`),
  'herd-mark-small-reverse.svg': svg('Herd', `<path d="${outline}" fill="${cream}"/>`),
  'favicon.svg': svg('Herd', `<path fill="${cream}" d="M0 0h64v64H0Z"/><path d="${outline}" fill="${ink}"/>`),
};
for (const [name, content] of Object.entries(variants)) writeFileSync(new URL(name, root), content);
console.log(`Built ${Object.keys(variants).length} Herd SVG assets in ${fileURLToPath(root)}`);

// A self-contained presentation sheet embeds the unchanged animal artwork.
const animals = ['suricata', 'hawk', 'spider', 'shepherd', 'cricket', 'dolphin', 'owl', 'beaver'];
const labels = ['Suricata', 'Hawk', 'Spider', 'Shepherd', 'Cricket', 'Dolphin', 'Owl', 'Castor'];
const portraits = animals.map((name, i) => {
  const source = readFileSync(new URL(`../animal-icons/${name}.svg`, root), 'utf8');
  const inner = source.slice(source.indexOf('>') + 1, source.lastIndexOf('</svg>'));
  return `<g transform="translate(${64 + i * 78} 286)"><svg width="56" height="56" viewBox="0 0 64 64" fill="none" stroke="${ink}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${inner}</svg><text x="28" y="76" text-anchor="middle" font-size="12">${labels[i]}</text></g>`;
}).join('');
const sample = (x, y, label, dark, body) => `<g transform="translate(${x} ${y})"><path d="M0 0h492v152H0Z" fill="${dark ? ink : cream}"/><text x="24" y="32" font-size="14" fill="${dark ? cream : ink}">${label}</text><g transform="translate(24 56) scale(1.05)">${body}</g></g>`;
const sizes = [16, 24, 32, 48, 64].map((size, i) => `<g transform="translate(${64 + i * 112} ${880 - size}) scale(${size / 64})">${size < 32 ? `<path d="${outline}" fill="${ink}"/>` : colorMark(ink)}</g><text x="${64 + i * 112 + size / 2}" y="906" text-anchor="middle" font-size="12">${size} px</text>`).join('');
const palette = [ink, '#71c5e8', '#85cda5', '#ffd166', cream].map((color, i) => `<g transform="translate(${64 + i * 204} 958)"><path d="M0 0h24v24H0Z" fill="${color}" stroke="${ink}"/><text x="34" y="17" font-size="13">${color.toUpperCase()}</text></g>`).join('');
const board = `<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="1016" viewBox="0 0 1120 1016"><title>Herd brand kit</title><desc>Herd module logo, existing animal portraits, four logo variants, small sizes and shared colours.</desc><path fill="#f5f6f4" d="M0 0h1120v1016H0Z"/><g fill="${ink}" font-family="sans-serif"><text x="64" y="48" font-size="14" letter-spacing="1.5">HERD / MODULE IDENTITY</text><g transform="translate(40 72) scale(3.2)">${colorMark(ink)}${wordmark(ink)}</g>${portraits}<path d="M64 384h992" stroke="#d5dde1"/>${sample(56, 410, 'Colour / light', false, colorMark(ink) + wordmark(ink))}${sample(572, 410, 'Colour / dark', true, colorMark(cream) + wordmark(cream))}${sample(56, 582, 'One colour', false, monoMark(ink) + wordmark(ink))}${sample(572, 582, 'Reverse', true, monoMark(cream) + wordmark(cream))}<text x="64" y="786" font-size="14">ONE SILHOUETTE / FEWER DETAILS BELOW 32 PX</text>${sizes}${palette}</g></svg>\n`;
writeFileSync(new URL('brand-board.svg', root), board);
console.log('Built the self-contained brand presentation sheet.');
