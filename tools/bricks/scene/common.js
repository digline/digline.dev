// What the scenes share: the grid, the floor, the colours. Values from
// Euretik's grammar (bricks.js and its LEGGIMI), the meaning digline's (/style/).
import { brick } from '../bricks.js';

export const SAGE = '#3D6B57';        // within the noise
export const TERRACOTTA = '#C2452D';  // got worse, and nothing else
export const STEEL = '#4B5B6B';       // suspended
export const LIGHT = ['#E8ECEF', '#DCE2E7', '#F3F5F7'];   // the body of a column
export const TILES = ['#D5DBE1', '#E2E7EB'];              // the floor
export const SMALL = '30 20 180 112.5';                   // the viewBox of every scene

export const grid = (cx, oy) => ({ cx, oy, a: 11, b: 5.5, c: 9 });
export const floorOf = (G) => ({ ...G, oy: G.oy + 3, c: 3 });

// A column at (x, y): h bricks, the body in the three light greys and the top
// in the colour that carries the meaning; a column that got worse is that
// colour all the way down, as on euretik.com.
export function column(x, y, h, top, G, k, extra = () => ({})) {
  const out = [];
  for (let z = 0; z < h; z++) {
    const col = top === TERRACOTTA || z === h - 1 ? top : LIGHT[(k + z) % 3];
    out.push({ ...brick(x, y, z, col, G), ...extra(z) });
  }
  return out;
}
