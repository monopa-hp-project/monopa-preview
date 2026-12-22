/* jiku.js — 最初の画面。朝の光の中で、軸が折れる（data-jiku="oreta"）。当日で削れる一番大きい棒（data-jiku="max"） */
(() => {
  const cv = document.querySelector('[data-jiku]'); if (!cv) return;
  const x = cv.getContext('2d'), kind = cv.dataset.jiku, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const F = [[.13, 50], [.34, 40], [.37, 36], [.63, 32], [.66, 28], [.94, 25], [1, 22]], fin = u => (F.find(a => u <= a[0]) || F[6])[1];
  const tex = document.createElement('canvas'); tex.width = 1; tex.height = 256;
  { const t = tex.getContext('2d'), g = t.createLinearGradient(0, 0, 0, 256); [[0, '#2b3236'], [.06, '#6d777c'], [.18, '#dfe5e7'], [.27, '#ffffff'], [.36, '#c2cacd'], [.55, '#6c767b'], [.76, '#2d3438'], [.9, '#59646a'], [.96, '#434d52'], [1, '#1b2023']].forEach(a => g.addColorStop(...a)); t.fillStyle = g; t.fillRect(0, 0, 1, 256); }
  const jag = v => Math.sin(v * 5.1 + .6) * .16 + Math.sin(v * 13.7) * .07 + Math.sin(v * 31 + 2) * .035 + Math.sin(v * 67) * .015; // 折れ口のぎざぎざ（半径に対する割合）
  let W = 0, H = 0, t = still ? 1 : 0; const kake = [];
  const body = (a, b, len, mm, cy) => { let p = 0; for (let i = a; i < b; i++) { const r = fin(i / len) * mm / 2; x.drawImage(tex, 0, 0, 1, 256, i, cy - r, 1.6, r * 2); const n = (i % 5) / 60; x.fillStyle = `rgba(10,12,14,${n})`; x.fillRect(i, cy - r, 1, r * 2); if (p && Math.abs(r - p) > 1.2) { const m = Math.max(r, p); x.fillStyle = 'rgba(10,12,14,.6)'; x.fillRect(i - 1, cy - m, 2, m * 2); } p = r; } };
  const edge = (X, R, cy, side, bulge) => { x.beginPath(); for (let i = 0; i <= 60; i++) { const v = i / 30 - 1; x.lineTo(X + jag(v) * R + side * bulge * Math.sqrt(1 - v * v) * R, cy + v * R); } };
  const kage = (X, w, y, h, a) => { x.save(); x.translate(X, y); x.scale(1, h / w); const g = x.createRadialGradient(0, 0, 0, 0, 0, w); g.addColorStop(0, `rgba(40,54,62,${a})`); g.addColorStop(1, 'rgba(40,54,62,0)'); x.fillStyle = g; x.fillRect(-w, -w, w * 2, w * 2); x.restore(); };
  const oreta = () => {
    const sm = W < 768, len = W * (sm ? 1.25 : 1.04), cy = H * (sm ? .31 : .275), mm = Math.min(H * (sm ? .23 : .325), len * .3) / 50, uB = sm ? .44 : .5, X = uB * len, R = fin(uB) * mm / 2, e = 1 - (1 - t) ** 3;
    kage(X, len * .62, cy + 50 * mm * .66, 50 * mm * .14, .26);
    for (const s of [-1, 1]) {
      x.save(); const px = s < 0 ? 0 : len; x.translate(px, cy); x.rotate(-s * .05 * e); x.translate(-px + s * R * .3 * e, -cy);
      if (t > 0 && s < 0) { edge(X, R, cy, s, .0); for (let i = 60; i >= 0; i--) { const v = i / 30 - 1; x.lineTo(X + jag(v) * R + .2 * Math.sqrt(1 - v * v) * R, cy + v * R); } x.fillStyle = '#7d878c'; x.fill(); x.save(); x.clip(); for (let i = 0; i < 260; i++) { const a = (i * 7919 % 997) / 997, b = (i * 104729 % 991) / 991; x.fillStyle = i % 3 ? 'rgba(30,36,40,.55)' : 'rgba(255,255,255,.7)'; x.fillRect(X - R * .3 + a * R * .7, cy - R + b * R * 2, 2, 2); } x.restore(); }
      x.save(); edge(X, R, cy, s, 0); x.lineTo(s < 0 ? -9 : len + 9, cy + H); x.lineTo(s < 0 ? -9 : len + 9, cy - H); x.closePath(); x.clip();
      s < 0 ? body(0, Math.ceil(X + R * .4), len, mm, cy) : body(Math.floor(X - R * .4), Math.ceil(len), len, mm, cy); x.restore();
      if (t > 0) { edge(X, R, cy, s, 0); x.strokeStyle = s < 0 ? 'rgba(255,255,255,.75)' : 'rgba(12,15,17,.9)'; x.lineWidth = 2; x.stroke(); }
      x.restore();
    }
    for (const k of kake) { x.save(); x.translate(k.x, k.y); x.rotate(k.a); x.fillStyle = k.c; x.beginPath(); x.moveTo(-k.r, 0); x.lineTo(0, -k.r * .7); x.lineTo(k.r, k.r * .3); x.lineTo(-k.r * .2, k.r * .6); x.fill(); x.restore(); }
  };
  const max = () => {
    const sm = W < 1024, L = sm ? W * .1 : W * .52, len = Math.min(sm ? W * .64 : W * .38, H * (sm ? .56 : .9)), h = len / 2, cy = H * (sm ? .385 : .42), e = 1 - (1 - t) ** 3, l = len * e;
    kage(L + l / 2, len * .62, cy + h * .62, h * .1, .4);
    x.drawImage(tex, 0, 0, 1, 256, L, cy - h / 2, l, h); for (let i = 0; i < l; i += 5) { x.fillStyle = 'rgba(10,12,14,.07)'; x.fillRect(L + i, cy - h / 2, 1, h); }
    const rx = h * .11; x.fillStyle = '#a8b1b5'; x.beginPath(); x.ellipse(L + l, cy, rx, h / 2, 0, 0, 7); x.fill(); x.strokeStyle = 'rgba(21,25,28,.35)'; for (let i = 1; i < 7; i++) { x.beginPath(); x.ellipse(L + l, cy, rx * i / 7, h / 2 * i / 7, 0, 0, 7); x.stroke(); }
    if (t < .7) return; // 寸法は、伸びたあとに
    x.globalAlpha = Math.min(1, (t - .7) / .3);
    x.strokeStyle = x.fillStyle = '#c2341a'; x.lineWidth = 2; const y = cy - h / 2 - 22, X = L + l + rx + 20; x.beginPath(); x.moveTo(L, y); x.lineTo(L + l, y); x.moveTo(L, y - 7); x.lineTo(L, y + 7); x.moveTo(L + l, y - 7); x.lineTo(L + l, y + 7); x.moveTo(X, cy - h / 2); x.lineTo(X, cy + h / 2); x.moveTo(X - 7, cy - h / 2); x.lineTo(X + 7, cy - h / 2); x.moveTo(X - 7, cy + h / 2); x.lineTo(X + 7, cy + h / 2); x.stroke();
    x.font = `800 ${sm ? 18 : 26}px Archivo,sans-serif`; x.textAlign = 'center'; x.fillText('400mm', L + l / 2, y - 12); x.save(); x.translate(X + (sm ? 20 : 30), cy); x.rotate(Math.PI / 2); x.fillText('⌀200mm', 0, 0); x.restore(); x.globalAlpha = 1;
  };
  const draw = () => { const D = Math.min(2, devicePixelRatio || 1); W = cv.clientWidth; H = cv.clientHeight; if (cv.width !== Math.round(W * D) || cv.height !== Math.round(H * D)) { cv.width = Math.round(W * D); cv.height = Math.round(H * D); } x.setTransform(D, 0, 0, D, 0, 0); x.clearRect(0, 0, W, H); kind === 'max' ? max() : oreta(); };
  draw(); addEventListener('resize', draw); document.fonts && document.fonts.ready.then(draw); if (still) return;
  const go = () => {
    const sm = W < 768, X = W * (sm ? .55 : .52), Y = H * .28, g = H * .0006, fl = H * (sm ? .43 : .5);
    if (kind !== 'max') for (let i = 0; i < 16; i++) kake.push({ x: X, y: Y + (Math.random() - .5) * H * .1, vx: (Math.random() - .5) * W * .009, vy: -Math.random() * H * .008, r: 2 + Math.random() * 7, a: Math.random() * 6, w: (Math.random() - .5) * .3, c: i % 3 ? '#4f595e' : '#a9b3b7' });
    const s = performance.now(); const run = () => { const ms = performance.now() - s; t = Math.min(1, ms / (kind === 'max' ? 900 : 420)); for (const k of kake) if (k.y < fl || k.vy < 0) { k.vy += g; k.x += k.vx; k.y += k.vy; k.a += k.w; } draw(); if (ms < 2200) requestAnimationFrame(run); }; run();
  };
  setTimeout(go, sessionStorage.getItem('jiku') ? 900 : 2400); sessionStorage.setItem('jiku', '1');
})();
