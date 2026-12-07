// The bricks of digline.dev: every scene in scene/*.mjs, written as an SVG into
// docs/assets/bricks/. The SVGs are committed, so the MkDocs build never needs
// Node; tools/check-bricks.py runs this into a scratch folder and fails when a
// committed SVG is not what its scene draws today.
//
//   node tools/bricks/build.mjs [out-dir]     (default: docs/assets/bricks)
//
// bricks.js is Euretik's geometry, copied without changes. The grammar it is
// drawn in — the grid, the three tones, the order, the floor — is on /style/
// (docs/style.md); a scene is a module whose default export is
//   { name, label, viewBox, animated, items: [{ order, faces, cls?, delay?, opacity? }] }
// and this file turns it into markup, the same way for every scene.
import { mkdirSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const out = path.resolve(process.argv[2] ?? path.join(here, '..', '..', 'docs', 'assets', 'bricks'));

// The edge Euretik draws round every face, and, for a scene that moves, its
// 9-second cycle: each brick drops in, stays, and goes, staggered by its delay.
// With prefers-reduced-motion the bricks simply stand.
const EDGE = 'polygon{stroke:rgba(28,39,50,.5);stroke-width:.5;stroke-linejoin:round}';
const MOTION = [
  '.b{animation:9s linear infinite backwards}',
  '.drop{animation-name:drop}',
  '@keyframes drop{0%{opacity:0;transform:translateY(-16px)}4%{opacity:1;transform:translateY(0)}84%{opacity:1;transform:translateY(0)}88%,100%{opacity:0;transform:translateY(0)}}',
  '@media (prefers-reduced-motion:reduce){.b{animation:none}}',
].join('');

const escape = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');

export function render(scene) {
  if (!scene.label) throw new Error(`scene ${scene.name}: no label, and every SVG carries an aria-label`);
  const items = [...scene.items].sort((p, q) => p.order - q.order);   // back to front
  const groups = items.map((it) => {
    const attrs = [];
    if (scene.animated && it.cls) attrs.push(`class="${it.cls}"`);
    if (scene.animated && it.delay !== undefined) attrs.push(`style="animation-delay:${it.delay.toFixed(2)}s"`);
    if (it.opacity !== undefined) attrs.push(`fill-opacity="${it.opacity}"`);
    const polys = it.faces.map((f) => `<polygon points="${f.p}" fill="${f.f}"/>`).join('');
    return `<g${attrs.length ? ' ' + attrs.join(' ') : ''}>${polys}</g>`;
  });
  const style = scene.animated ? EDGE + MOTION : EDGE;
  return (
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${scene.viewBox}" role="img" aria-label="${escape(scene.label)}">\n` +
    `<style>${style}</style>\n` +
    groups.join('\n') +
    '\n</svg>\n'
  );
}

const sceneDir = path.join(here, 'scene');
mkdirSync(out, { recursive: true });
for (const file of readdirSync(sceneDir).filter((f) => f.endsWith('.mjs')).sort()) {
  const scene = (await import(pathToFileURL(path.join(sceneDir, file)).href)).default;
  if (scene.name !== path.basename(file, '.mjs')) {
    throw new Error(`scene/${file} names itself ${scene.name}: a scene is written to <its file's name>.svg`);
  }
  writeFileSync(path.join(out, `${scene.name}.svg`), render(scene));
  process.stdout.write(`${path.relative(process.cwd(), path.join(out, scene.name + '.svg'))}\n`);
}
