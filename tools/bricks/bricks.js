// Mattoncini in assonometria: piccoli cubi a tre facce con tre toni. Stessa resa della scena in home.
export const shade = (hex, f) => {
  const n = parseInt(hex.slice(1), 16);
  const ch = (v) => Math.max(0, Math.min(255, Math.round(v * f)));
  return `rgb(${ch(n >> 16)},${ch((n >> 8) & 255)},${ch(n & 255)})`;
};

// g = { cx, oy, a, b, c }: origine, mezzo lato in x e in y, altezza del mattoncino
export const brick = (x, y, z, col, g) => {
  const sx = g.cx + (x - y) * g.a;
  const sy = g.oy + (x + y) * g.b - (z + 1) * g.c;
  const T = [sx, sy], R = [sx + g.a, sy + g.b], B = [sx, sy + 2 * g.b], L = [sx - g.a, sy + g.b];
  const d = (p) => [p[0], p[1] + g.c];
  const pts = (arr) => arr.map((p) => p.map((v) => +v.toFixed(1)).join(',')).join(' ');
  return {
    order: z * 100 + x + y,
    faces: [
      { p: pts([L, B, d(B), d(L)]), f: shade(col, 0.82) },
      { p: pts([R, B, d(B), d(R)]), f: shade(col, 0.62) },
      { p: pts([T, R, B, L]), f: col },
    ],
  };
};

// Punto dello spazio (in celle) proiettato sullo schermo.
export const proj = (g, x, y, z) => [g.cx + (x - y) * g.a, g.oy + (x + y) * g.b - z * g.c];

// Parallelepipedo qualsiasi, da (x0,y0,z0) a (x1,y1,z1): le stesse tre facce di brick().
export const boxIso = (g, x0, y0, x1, y1, z0, z1, col) => {
  const P = (x, y, z) => proj(g, x, y, z).map((v) => +v.toFixed(1)).join(',');
  return {
    order: z0 * 100 + x0 + y0,
    faces: [
      { p: [P(x0, y1, z1), P(x1, y1, z1), P(x1, y1, z0), P(x0, y1, z0)].join(' '), f: shade(col, 0.82) },
      { p: [P(x1, y0, z1), P(x1, y1, z1), P(x1, y1, z0), P(x1, y0, z0)].join(' '), f: shade(col, 0.62) },
      { p: [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)].join(' '), f: col },
    ],
  };
};
