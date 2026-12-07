// (b) Step 3 of "How it works": the noise as a band across the columns. The
// column whose top is inside the band is sage, within the noise; the one that
// stops below it is terracotta, worse. Small, so it does not move.
import { brick, boxIso } from '../bricks.js';
import { SAGE, TERRACOTTA, TILES, SMALL, grid, floorOf, column } from './common.js';

const G = grid(109, 88);
const F = floorOf(G);
const items = [];
for (let i = -1; i <= 4; i++) {
  for (let j = -1; j <= 1; j++) {
    items.push({ ...brick(i, j, 0, TILES[(i + j + 2) % 2], F), order: -1000 + i + j });
  }
}
items.push(...column(0, 0, 4, SAGE, G, 0));
items.push(...column(2, 0, 2, TERRACOTTA, G, 2));
// the band: half-way up the columns, drawn over them, see-through. Flush with
// the columns' front faces (y = 1) and from z 3.5, so in the drawing it stays
// clear of the terracotta top, which is below it in space too.
items.push({ ...boxIso(G, -0.5, -0.5, 3.5, 1, 3.5, 4.7, SAGE), order: 10000, opacity: 0.22 });

export default {
  name: 'noise-band',
  label: 'A see-through band across two columns of bricks: the sage column ends inside the band, within the noise; the terracotta column stops below it, worse.',
  viewBox: SMALL,
  animated: false,
  items,
};
