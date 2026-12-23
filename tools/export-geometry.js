// Injected by tools/export-geometry.py at the end of design/mock/index.html's script block, in the
// scope of the mock's own functions (digit, raw, slant, HH, base, DEF), and run in headless Chrome.
// It writes the export as JSON into a pre element whose id is export, for Chrome's --dump-dom.
//
// For each design: every digit's elements (its bar and its dots), each as closed polygons in
// design units, placed and leaned exactly as the mock draws them, with the role the font tool
// needs to place them on whole pixels: "bar", or "dot" with its row (0 top, 1 middle, 2 bottom)
// and side (-1 left of the bar, 1 right, 0 for 0 and 8, which have no bar).
(() => {
  const DESIGNS = __DESIGNS__;
  // Curves are flattened at FLAT steps a segment, then simplified to within EPS design units:
  // a digit, 92 units high, is at most 130 px on a watch, so 0.01 units is under 0.02 px.
  const FLAT = 12, EPS = 0.01, DIGITS = 3;
  const round = v => +v.toFixed(DIGITS);
  // An SVG path of M, L, C and Z into closed subpaths of points.
  const flatten = d => {
    const t = d.match(/[MLCZ]|-?[\d.]+(?:e-?\d+)?/g), out = [];
    let cur = null, i = 0, p = [0, 0];
    const num = () => +t[i++];
    while (i < t.length) {
      const c = t[i++];
      if (c === 'M') { p = [num(), num()]; cur = [p]; out.push(cur); }
      else if (c === 'L') { p = [num(), num()]; cur.push(p); }
      else if (c === 'C') {
        const a = [num(), num()], b = [num(), num()], e = [num(), num()];
        for (let k = 1; k <= FLAT; k++) {
          const s = k / FLAT, u = 1 - s;
          cur.push([u * u * u * p[0] + 3 * u * u * s * a[0] + 3 * u * s * s * b[0] + s * s * s * e[0],
                    u * u * u * p[1] + 3 * u * u * s * a[1] + 3 * u * s * s * b[1] + s * s * s * e[1]]);
        }
        p = e;
      }
      else if (c === 'Z') { /* closed implicitly */ }
      else { i--; p = [num(), num()]; cur.push(p); }
    }
    return out.map(q => {
      const l = q.length;
      if (l > 1 && Math.hypot(q[0][0] - q[l - 1][0], q[0][1] - q[l - 1][1]) < 1e-9) q.pop();
      return q;
    });
  };
  const apply = (m, q) => [m[0] * q[0] + m[2] * q[1] + m[4], m[1] * q[0] + m[3] * q[1] + m[5]];
  // Douglas-Peucker on a closed ring, split at the point farthest from the first.
  const simplify = (pts, eps) => {
    const seg = (a, b, c) => {
      const dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy;
      if (!l) return Math.hypot(c[0] - a[0], c[1] - a[1]);
      const s = Math.max(0, Math.min(1, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / l));
      return Math.hypot(c[0] - a[0] - s * dx, c[1] - a[1] - s * dy);
    };
    if (pts.length < 4) return pts;
    // The ring with its first point again at the end, so that the closing edge is simplified too.
    const ring = [...pts, pts[0]];
    const rec = (a, b) => {
      let m = -1, mi = -1;
      for (let i = a + 1; i < b; i++) { const v = seg(ring[a], ring[b], ring[i]); if (v > m) { m = v; mi = i; } }
      return m > eps ? [...rec(a, mi).slice(0, -1), ...rec(mi, b)] : [ring[a], ring[b]];
    };
    let far = 0, fd = 0;
    pts.forEach((q, i) => { const v = Math.hypot(q[0] - pts[0][0], q[1] - pts[0][1]); if (v > fd) { fd = v; far = i; } });
    return [...rec(0, far).slice(0, -1), ...rec(far, ring.length - 1).slice(0, -1)];
  };
  const res = { HH, designs: {} };
  for (const [slug, saved] of Object.entries(DESIGNS)) {
    // As the mock wears a saved design: the base, the defaults, the keys added after it was saved.
    const S = { ...base, ...DEF, turn: 'no', mirror: 'no', corner: 50, ...saved.settings };
    const mono = S.space === 'mono', sl = Math.tan(slant(S) * Math.PI / 180);
    // The mock's general slant (upright designs only) shears about the middle of the height.
    const global = q => [q[0] - sl * (q[1] - HH / 2), q[1]];
    const digits = [];
    for (let n = 0; n < 10; n++) {
      const [els, W] = digit(n, 0, S, mono);
      const roles = raw(n, S, mono)[0];
      if (roles.length !== els.length) throw new Error(`${slug} ${n}: ${roles.length} roles, ${els.length} elements`);
      const barX = roles.find(e => e.bar) ? els.findIndex((e, i) => roles[i].bar) : -1;
      const elements = els.map((e, i) => {
        const role = roles[i];
        const polys = flatten(e.d).map(r => simplify(r.map(q => global(apply(e.m, q))), EPS)
          .map(q => [round(q[0]), round(q[1])]));
        if (role.bar) return { role: 'bar', polygons: polys };
        const side = barX < 0 ? 0 : (i < barX ? -1 : 1);
        return { role: 'dot', row: role.k, side, polygons: polys };
      });
      digits.push({ digit: n, width: round(W), elements });
    }
    const keep = ['dot', 'bar', 'd', 'w', 'g', 's', 'space', 'stand', 'even', 'slant', 'lay', 'ch', 'cm', 'cb'];
    res.designs[slug] = { name: saved.name, settings: Object.fromEntries(keep.map(k => [k, S[k]])), digits };
  }
  const pre = document.createElement('pre');
  pre.id = 'export';
  pre.textContent = JSON.stringify(res);
  document.body.appendChild(pre);
})();
