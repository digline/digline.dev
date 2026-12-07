// (a) The home's hero: a row of columns, each a measurement. Four within the
// noise, one low that got worse, one suspended. The same scene as Euretik's
// scena-esempio.mjs, with its 9-second drop.
import { brick } from '../bricks.js';
import { SAGE, TERRACOTTA, STEEL, TILES, SMALL, grid, floorOf, column } from './common.js';

const G = grid(65, 104);
const F = floorOf(G);
const items = [];
// the floor: three staggered rows of tiles
for (let r = -1; r <= 1; r++) {
  for (let m = -1; m <= 11; m++) {
    if ((m + r + 2) % 2) continue;
    items.push({ ...brick((r + m) / 2, (r - m) / 2, 0, TILES[(m + 4) % 2], F), order: -1000 + r });
  }
}
const columns = [[4, SAGE], [5, SAGE], [4, SAGE], [5, SAGE], [2, TERRACOTTA], [3, STEEL]];
columns.forEach(([h, top], k) => {
  items.push(...column(k, -k, h, top, G, k, (z) => ({ cls: 'b drop', delay: k * 0.35 + z * 0.08 })));
});

export default {
  name: 'hero',
  label: 'Six columns of bricks: four end in sage, within the noise; one is low and terracotta, worse; one ends in grey, suspended.',
  viewBox: SMALL,
  animated: true,
  items,
};
