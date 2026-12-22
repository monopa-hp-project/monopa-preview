/* main.js — ヘッダー・メニュー・スマホ固定CTA・入場の動き。依存なし */
(() => {
  const root = document.documentElement;
  root.classList.remove('no-js');

  // ヘッダー：スクロールで背景を付ける
  const header = document.querySelector('.site-header');
  const fixedCta = document.querySelector('.fixed-cta');
  const hero = document.querySelector('.hero, .page-head');
  if (document.querySelector('.hero:not(.hero--split):not(.hero--type):not(.hero--frame)')) document.body.classList.add('on-hero');
  const onScroll = () => {
    const y = window.scrollY;
    header && header.classList.toggle('is-scrolled', y > 24);
    if (fixedCta) {
      const passed = hero ? y > hero.offsetHeight * 0.6 : y > 400;
      const nearEnd = window.innerHeight + y > document.body.scrollHeight - 320;
      fixedCta.classList.toggle('is-visible', passed && !nearEnd);
    }
  };
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (fixedCta) document.body.classList.add('has-fixed-cta');

  // メニュー
  const menuBtn = document.querySelector('.menu-btn');
  const drawer = document.querySelector('.drawer');
  const setMenu = (open) => {
    document.body.classList.toggle('is-menu-open', open);
    menuBtn && menuBtn.setAttribute('aria-expanded', String(open));
    drawer && drawer.setAttribute('aria-hidden', String(!open));
    // メニューを開いている間は、裏のページを動かさない（なめらかスクロールは overflow:hidden を無視する）
    if (window.__lenis) open ? window.__lenis.stop() : window.__lenis.start();
  };
  drawer && drawer.setAttribute('data-lenis-prevent', ''); // メニューの中は普通にスクロールさせる
  menuBtn && menuBtn.addEventListener('click', () => setMenu(!document.body.classList.contains('is-menu-open')));
  drawer && drawer.querySelectorAll('a').forEach(a => a.addEventListener('click', () => setMenu(false)));
  document.addEventListener('keydown', e => { if (e.key === 'Escape') setMenu(false); });

  // 入場の動き（一度だけ）
  // ファーストビューは監視を待たずに出す（読み込みのタイミングで見えないままになるのを防ぐ）
  const items = [...document.querySelectorAll('.reveal')].filter(el => {
    if (el.closest('.hero') || el.getBoundingClientRect().top < window.innerHeight) {
      requestAnimationFrame(() => el.classList.add('is-in'));
      return false;
    }
    return true;
  });
  if ('IntersectionObserver' in window && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach(en => { if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -10% 0px' });
    items.forEach(el => io.observe(el));
  } else {
    items.forEach(el => el.classList.add('is-in'));
  }
})();
