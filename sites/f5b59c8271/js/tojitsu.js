/* tojitsu.js — 正の字212画と、「当日で削れるか」の目盛り */
(() => {
  const m = document.querySelector('.cho__m');
  if (m && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const ps = [...m.querySelectorAll('path')], num = document.querySelector('[data-cho]'); ps.forEach(p => p.classList.add('off')); num.textContent = 0;
    new IntersectionObserver((es, io) => { if (!es[0].isIntersecting) return; io.disconnect(); const s = performance.now(), f = n => { const k = Math.min(1, (n - s) / 700), c = Math.round((1 - (1 - k) ** 2) * ps.length); ps.forEach((p, i) => p.classList.toggle('off', i >= c)); num.textContent = c; if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); }, { threshold: .05 }).observe(m);
  }
  const f = document.querySelector('[data-hakaru]'); if (!f) return;
  const q = s => f.querySelector(s), rod = q('#bo'), lab = q('#bolab'), r = q('.hakaru__r'), a = r.querySelector('a');
  const up = () => {
    const d = +q('#kei').value, l = +q('#naga').value, z = q('[name=zai]:checked').value, y = q('#yaki').checked, ng = [];
    q('#keio').firstChild.data = d; q('#nagao').firstChild.data = l;
    rod.setAttribute('width', l); rod.setAttribute('height', d); rod.setAttribute('y', 180 - d / 2);
    if (d > 200) ng.push('直径が200ミリを超えています'); if (l > 400) ng.push('長さが400ミリを超えています'); if (z === 'ほかの材料') ng.push('棚に置いていない材料です'); if (y) ng.push('焼き入れがあります');
    r.classList.toggle('ok', !ng.length);
    r.querySelector('b').textContent = ng.length ? '当日では、削れません。' : '当日で削れます。';
    r.querySelector('p').textContent = ng.length ? ng.join('。') + '。日をもらえば削れるかどうかは、電話で聞いてください。' : '平日の朝10時までに現物があれば、夕方に渡します。';
    a.href = 'contact.html?type=work&naiyo=' + encodeURIComponent(`材料：${z}／直径：${d}ミリ／長さ：${l}ミリ／焼き入れ：${y ? 'あり' : 'なし'}`) + '#f';
  };
  f.addEventListener('input', up); up();
})();
