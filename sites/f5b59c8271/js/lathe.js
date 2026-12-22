/* lathe.js — スクロールに合わせて、朝10時から夕方まで、丸棒が削られて軸になる。空の色も一緒に変わる */
(() => {
  const sec = document.querySelector('[data-lathe]'); if (!sec) return;
  const cv = sec.querySelector('canvas'), x = cv.getContext('2d'), out = sec.querySelector('[data-dia]'), txt = [...sec.querySelectorAll('.lathe__t')];
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const cl = v => Math.min(1, Math.max(0, v)), RAW = 50;
  // 仕上がりの形：左から [右端の位置, 直径mm]
  const F = [[.13, 50], [.34, 40], [.37, 36], [.63, 32], [.66, 28], [.94, 24.985], [1, 22]];
  const fin = u => { for (const [e, d] of F) if (u <= e) { if (e === 1) return 24.985 - (u - .94) / .06 * 2.4; return d; } return 22; };
  const PASS = [44, 38, 32, 27, 0]; // 1回ごとに残す直径。最後が仕上げ
  const at = (u, k) => k < 0 ? RAW : Math.max(fin(u), PASS[k]);
  // 円柱の照り返し
  const tex = document.createElement('canvas'); tex.width = 1; tex.height = 256;
  { const t = tex.getContext('2d'), g = t.createLinearGradient(0, 0, 0, 256); [[0, '#17191b'], [.07, '#4b5054'], [.2, '#c9cdd0'], [.27, '#ffffff'], [.35, '#b3b8bb'], [.52, '#5d6266'], [.72, '#2b2e31'], [.86, '#6a5546'], [.93, '#4a3a30'], [1, '#0f1011']].forEach(a => g.addColorStop(...a)); t.fillStyle = g; t.fillRect(0, 0, 1, 256); }
  const SKY = [[234, 239, 240], [246, 236, 214], [238, 140, 84]], sky = v => { const i = v < .5 ? 0 : 1, f = v * 2 - i; return 'rgb(' + SKY[i].map((c, j) => Math.round(c + (SKY[i + 1][j] - c) * f)) + ')'; };
  let W = 0, H = 0, D = 1, p = still ? 1 : 0, on = false, chips = [], last = 0;
  const size = () => { D = Math.min(2, devicePixelRatio || 1); W = cv.clientWidth; H = cv.clientHeight; cv.width = W * D; cv.height = H * D; };
  const draw = now => {
    const sm = W < 768, L = W * (sm ? .12 : .16), R = W * (sm ? .97 : .84), len = R - L, cy = H * (sm ? .43 : .41), mm = Math.min(H * (sm ? .30 : .44), len * .62) / RAW;
    const cut = cl((p - .1) / .68) * PASS.length, k = Math.min(PASS.length - 1, Math.floor(cut)), f = cut >= PASS.length ? 1 : cut - k;
    const uT = 1.03 - f * .9, run = cut > 0 && cut < PASS.length;
    x.setTransform(D, 0, 0, D, 0, 0); x.clearRect(0, 0, W, H);
    // つかむ側（チャック）と、支える側
    const a = still ? .4 : now / 1000 * (run || p < .1 ? 5 : 1.2), cR = RAW * mm * .7;
    x.drawImage(tex, 0, 0, 1, 256, -4, cy - cR, L + 4, cR * 2); x.fillStyle = 'rgba(10,11,12,.35)'; x.fillRect(-4, cy - cR, L + 4, cR * 2);
    for (let i = 0; i < 3; i++) { const t = a + i * 2.094, y = Math.sin(t) * cR * .8, z = Math.cos(t); if (z < -.2) continue; const h = cR * .34 * (.45 + .55 * Math.max(0, z)); x.drawImage(tex, 0, 30, 1, 190, L - len * .07, cy + y - h / 2, len * .1, h); x.strokeStyle = '#0a0b0c'; x.lineWidth = 1.5; x.strokeRect(L - len * .07, cy + y - h / 2, len * .1, h); }
    // 棒
    let prev = 0;
    for (let i = 0; i < len; i += 1) {
      const u = i / len, d = u > uT ? at(u, k) : at(u, k - 1), r = d * mm / 2, fine = u > uT && k === PASS.length - 1;
      x.drawImage(tex, 0, 0, 1, 256, L + i, cy - r, 1.6, r * 2);
      const n = fine ? (i % 2 ? .03 : 0) : d >= RAW ? ((i * 7919) % 13) / 90 : (i % 6) / 26;
      if (n) { x.fillStyle = `rgba(8,9,10,${n})`; x.fillRect(L + i, cy - r, 1, r * 2); }
      if (i && Math.abs(r - prev) > 1.2) { const m = Math.max(r, prev); x.fillStyle = 'rgba(8,9,10,.7)'; x.fillRect(L + i - 1, cy - m, 2.2, m * 2); }
      prev = r;
    }
    // 刃物
    if (run) {
      const u = cl(uT), tx = L + uT * len, r = (uT > 1 ? RAW * .55 : at(u, k)) * mm / 2, ty = cy + r, s = Math.max(16, H * .035);
      x.fillStyle = '#3a3e41'; x.beginPath(); x.moveTo(tx + s * .5, ty + s * 1.1); x.lineTo(tx + s * 2.2, ty + s * .9); x.lineTo(tx + s * 3.6, H); x.lineTo(tx + s * 1.1, H); x.closePath(); x.fill();
      x.fillStyle = '#6f757a'; x.beginPath(); x.moveTo(tx + s * .5, ty + s * 1.1); x.lineTo(tx + s * 1, ty + s * 1.05); x.lineTo(tx + s * 1.9, H); x.lineTo(tx + s * 1.1, H); x.closePath(); x.fill();
      x.fillStyle = '#c2341a'; x.beginPath(); x.moveTo(tx, ty); x.lineTo(tx + s * 1.5, ty + s * .35); x.lineTo(tx + s * 1.6, ty + s * 1.7); x.lineTo(tx + s * .35, ty + s * 1.45); x.closePath(); x.fill();
      if (uT < 1 && uT > .13) for (let i = 0; i < 2; i++) chips.push({ x: tx, y: ty, vx: 1.5 + Math.random() * 5, vy: -1 + Math.random() * 3.5, l: 1, r: 2 + Math.random() * 5, a: Math.random() * 6 });
    }
    { const a = H * (sm ? .58 : .66), b = H * (sm ? .66 : .74), g = x.createLinearGradient(0, a, 0, b); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, '#000'); x.globalCompositeOperation = 'destination-out'; x.fillStyle = g; x.fillRect(0, a, W, H); x.globalCompositeOperation = 'source-over'; } // 下の文章に刃物を重ねない
    chips = chips.filter(c => (c.l -= .02) > 0).slice(-120);
    for (const c of chips) { c.x += c.vx; c.y += c.vy; c.vy += .16; c.a += .25; x.strokeStyle = `rgba(${c.r > 5 ? '194,52,26' : '70,78,83'},${c.l})`; x.lineWidth = 1.6; x.beginPath(); x.arc(c.x, c.y, c.r, c.a, c.a + 4); x.stroke(); }
    // 時計：10時に始まり、削り終わると夕方。10分きざみ
    const m = 600 + Math.round(cl((p - .1) / .7) * 38) * 10, eve = p > .82;
    const label = eve ? '夕方' : Math.floor(m / 60) + ':' + String(m % 60).padStart(2, '0');
    if (out.textContent !== label) { out.textContent = label; out.classList.toggle('yu', eve); }
    if (!still) sec.style.backgroundColor = sky(cl((p - .1) / .74));
    const n = p < .12 ? 0 : p < .6 ? 1 : p < .82 ? 2 : 3; txt.forEach((t, i) => t.classList.toggle('is-on', i === n));
  };
  size(); addEventListener('resize', () => { size(); still && draw(0); });
  if (still) { p = 1; draw(0); return; }
  draw(0); // 最初の1枚は待たずに描く（空の画面を見せない）
  const loop = n => { if (!on) return; if (n - last > 14) { last = n; const b = sec.getBoundingClientRect(), t = cl(-b.top / (b.height - innerHeight)); p += (t - p) * .16; draw(n); } requestAnimationFrame(loop); };
  new IntersectionObserver(([e]) => { const w = on; on = e.isIntersecting; if (on && !w) requestAnimationFrame(loop); }).observe(sec);
})();
