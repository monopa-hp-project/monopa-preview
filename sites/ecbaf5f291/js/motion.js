/* =========================================================
   motion.js — 受賞クラスの動き（GSAP + ScrollTrigger + Lenis）
   HTML の data 属性で指定する。references/award.md の「動きの決まり」を参照。

   [data-loader]            初回だけのオープニング（中に .loader__word）
   [data-split]             行ごとに下から立ち上がる（<br> で行を決める。"chars" で文字ごと）
   [data-reveal="clip"]     写真が幕のように開き、中の写真が少し縮む（中に img）
   [data-fade]              下から浮かぶ（値に遅延秒）
   [data-parallax="0.15"]   スクロールに合わせて写真が動く（中に img）
   [data-count]             数字が数え上がる（中身が目標値。data-count-from で始まりの値）
   [data-marquee]           横に流れる帯（中に .marquee__track）。値は秒数。data-marquee-reverse で逆向き
   [data-horizontal]        縦スクロールで横に進む区画（中に .h-track。PCのみ）。data-wave="5" でカードが波のように上下
   [data-stack]             積み重なるカード（中に .stack__card）。暗くしない。data-stack-dim="0.85" で覆われた後だけ暗く
   [data-magnetic]          指に吸い付くボタン（PCのみ）
   [data-cursor="VIEW"]     専用カーソルにラベルを出す（PCのみ）
   [data-scrub-text]        スクロールで文字が濃くなる文章
   .progress                ページ上部の読み進みバー
   ========================================================= */
(() => {
  const root = document.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(pointer: fine)').matches;
  const showAll = () => { root.classList.remove('motion-ready'); root.classList.add('motion-off'); };

  if (reduce || !window.gsap || !window.ScrollTrigger) {
    showAll();
    document.querySelectorAll('[data-loader]').forEach(el => el.remove());
    document.querySelectorAll('[data-count]').forEach(el => el.textContent = el.dataset.countTo || el.textContent);
    return;
  }
  root.classList.add('motion-started');
  gsap.registerPlugin(ScrollTrigger);
  const EASE = 'expo.out';
  gsap.defaults({ ease: EASE, duration: 1.2 });

  /* ---------- なめらかなスクロール ---------- */
  let lenis = null;
  // 見出しの位置（固定区画の中にあるときは、固定が始まる位置）。固定中は要素の位置が動くため直接測らない
  const yOf = el => {
    const pinned = ScrollTrigger.getAll().find(t => t.pin && (t.pin === el || t.pin.contains(el)));
    if (pinned) return pinned.start;
    return (el.closest('.pin-spacer') || el).getBoundingClientRect().top + scrollY - 72;
  };
  if (window.Lenis) {
    lenis = new Lenis({ lerp: 0.1, smoothWheel: true });
    window.__lenis = lenis;
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add(t => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
    document.querySelectorAll('a[href^="#"]').forEach(a => a.addEventListener('click', e => {
      const id = a.getAttribute('href');
      if (id.length < 2) return;
      const t = document.querySelector(id);
      if (!t) return;
      e.preventDefault();
      lenis.scrollTo(yOf(t), { duration: 1.4 });
    }));
  }

  /* ---------- 文字を行・文字に分ける（和文は <br> で行を決める） ---------- */
  const isSP = () => innerWidth < 768;
  function split(el) {
    if (el.dataset.splitDone) return el.querySelectorAll(el.dataset.split === 'chars' ? '.m-ch' : '.m-in');
    const mode = el.dataset.split || 'lines';
    el.setAttribute('aria-label', el.textContent.replace(/\s+/g, ' ').trim());
    // 画面幅で効かない <br class="pc"> / <br class="sp"> を考える
    const parts = el.innerHTML.split(/<br\b([^>]*)>/i);
    const lines = [''];
    for (let i = 0; i < parts.length; i++) {
      if (i % 2 === 0) { lines[lines.length - 1] += parts[i]; continue; }
      const attrs = parts[i];
      const active = /class="[^"]*\bpc\b/.test(attrs) ? !isSP() : /class="[^"]*\bsp\b/.test(attrs) ? isSP() : true;
      if (active) lines.push('');
    }
    el.innerHTML = lines.map(html => {
      let inner = html.trim();
      if (mode === 'chars') {
        // 文字ごとに包む（<span class="accent"> などの中の装飾は残す）
        const tmp = document.createElement('span'); tmp.innerHTML = inner;
        const wrap = node => [...node.childNodes].forEach(n => {
          if (n.nodeType === 3) {
            const frag = document.createDocumentFragment();
            [...n.textContent].forEach(c => {
              if (c === ' ' || c === '\n') { frag.appendChild(document.createTextNode(' ')); return; }
              const s = document.createElement('span'); s.className = 'm-ch'; s.textContent = c; frag.appendChild(s);
            });
            n.replaceWith(frag);
          } else if (n.nodeType === 1) wrap(n);
        });
        wrap(tmp);
        inner = tmp.innerHTML;
        return `<span class="m-line" aria-hidden="true"><span class="m-in m-in--chars">${inner}</span></span>`;
      }
      return `<span class="m-line" aria-hidden="true"><span class="m-in">${inner}</span></span>`;
    }).join('');
    el.dataset.splitDone = '1';
    return mode === 'chars' ? el.querySelectorAll('.m-ch') : el.querySelectorAll('.m-in');
  }

  /* ---------- 各部品の動き ---------- */
  function splitIn(el, delay = 0) {
    const targets = split(el);
    const chars = el.dataset.split === 'chars';
    return gsap.fromTo(targets, { yPercent: 115, rotate: chars ? 0 : 2 },
      { yPercent: 0, rotate: 0, duration: chars ? 1.1 : 1.3, stagger: chars ? 0.035 : 0.09, delay });
  }
  function clipIn(el, delay = 0) {
    const img = el.querySelector('img, video, .ph');
    const tl = gsap.timeline({ delay });
    tl.fromTo(el, { clipPath: 'inset(100% 0% 0% 0%)' }, { clipPath: 'inset(0% 0% 0% 0%)', duration: 1.5, ease: 'expo.inOut' });
    if (img) tl.fromTo(img, { scale: 1.3 }, { scale: 1, duration: 1.8, ease: EASE }, 0);
    return tl;
  }
  const fadeIn = (el, delay = 0) => gsap.fromTo(el, { y: 40, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 1.2, delay });

  const heroEls = [...document.querySelectorAll('.hero [data-split], .hero [data-reveal], .hero [data-fade]')];
  const inHero = el => heroEls.includes(el);

  // スクロールで出るもの
  document.querySelectorAll('[data-split]').forEach(el => {
    if (inHero(el)) return;
    split(el);
    ScrollTrigger.create({ trigger: el, start: 'top 88%', once: true, onEnter: () => splitIn(el, +(el.dataset.delay || 0)) });
  });
  document.querySelectorAll('[data-reveal="clip"]').forEach(el => {
    if (inHero(el)) return;
    ScrollTrigger.create({ trigger: el, start: 'top 85%', once: true, onEnter: () => clipIn(el, +(el.dataset.delay || 0)) });
  });
  document.querySelectorAll('[data-fade]').forEach(el => {
    if (inHero(el)) return;
    ScrollTrigger.create({ trigger: el, start: 'top 90%', once: true, onEnter: () => fadeIn(el, +(el.dataset.fade || 0)) });
  });

  // 視差
  document.querySelectorAll('[data-parallax]').forEach(el => {
    const amt = parseFloat(el.dataset.parallax || '0.15');
    const img = el.querySelector('img, .ph') || el;
    gsap.fromTo(img, { yPercent: -amt * 50 }, { yPercent: amt * 50, ease: 'none',
      scrollTrigger: { trigger: el, start: 'top bottom', end: 'bottom top', scrub: true } });
  });

  // 数え上がる数字
  document.querySelectorAll('[data-count]').forEach(el => {
    const to = parseFloat(el.dataset.countTo || el.textContent);
    const dec = (String(to).split('.')[1] || '').length;
    el.dataset.countTo = to;
    const from = parseFloat(el.dataset.countFrom || '0');  // 年など0から数えると不自然なもの用
    const o = { v: from };
    el.textContent = from.toFixed(dec);
    ScrollTrigger.create({ trigger: el, start: 'top bottom-=24', once: true, onEnter: () =>
      gsap.to(o, { v: to, duration: 2, ease: 'power3.out', onUpdate: () => el.textContent = o.v.toFixed(dec) }) });
  });

  // 横に流れる帯（スクロールの向き・速さで加速・反転）
  document.querySelectorAll('[data-marquee]').forEach(el => {
    const track = el.querySelector('.marquee__track');
    if (!track) return;
    track.innerHTML += track.innerHTML; // 継ぎ目なしにする
    const rev = el.hasAttribute('data-marquee-reverse'); // 逆向きに流す
    const tw = gsap.fromTo(track, { xPercent: rev ? -50 : 0 }, { xPercent: rev ? 0 : -50, ease: 'none', repeat: -1, duration: parseFloat(el.dataset.marquee || '30') });
    if (lenis) lenis.on('scroll', ({ velocity }) => {
      const s = gsap.utils.clamp(-4, 4, 1 + velocity * 0.15);
      gsap.to(tw, { timeScale: s === 0 ? 1 : s, duration: 0.4, overwrite: true });
    });
  });

  // 横に進む区画（PCのみ）
  const mm = gsap.matchMedia();
  mm.add('(min-width: 1024px)', () => {
    const cleanups = [];
    document.querySelectorAll('[data-horizontal]').forEach(sec => {
      const track = sec.querySelector('.h-track');
      if (!track) return;
      // 最後のカードの右に、左と同じ余白を残して止まる
      // （scrollWidth は右の padding を数えないため、最後のカードの位置から測る）
      const dist = () => {
        const last = track.lastElementChild;
        const pad = parseFloat(getComputedStyle(track).paddingLeft) || 0;
        return Math.max(0, last.offsetLeft + last.offsetWidth + pad - innerWidth);
      };
      const hold = () => innerHeight * 0.1; // 最後のカードでほんの少し止まってから次へ（0.35は長すぎた 2026-12-18）
      const tl = gsap.timeline({ scrollTrigger: { trigger: sec, start: 'top top', end: () => '+=' + (dist() + hold()), pin: true, scrub: 1, invalidateOnRefresh: true } });
      tl.to(track, { x: () => -dist(), ease: 'none', duration: () => dist() })
        .to({}, { duration: () => hold() });

      // data-wave="5"：横に進む間、カードが画面の位置に応じて波のように上下する（値は振れ幅 svh）
      if (sec.dataset.wave) {
        const items = [...track.children].slice(1);  // 先頭（見出し）は動かさない
        const sets = items.map(el => ({ el, y: gsap.quickSetter(el, 'y', 'px'), r: gsap.quickSetter(el, 'rotate', 'deg') }));
        const wave = () => {
          const a = innerHeight * parseFloat(sec.dataset.wave) / 100, W = innerWidth, tx = gsap.getProperty(track, 'x');
          sets.forEach(({ el, y, r }, i) => {
            const cx = el.offsetLeft + el.offsetWidth / 2 + tx;          // 画面上の中心（transform の影響を受けない測り方）
            const ph = (cx / W) * Math.PI * 1.6 + i * Math.PI * 0.9;
            y(Math.sin(ph) * a);
            r(Math.cos(ph) * 1.2);
          });
        };
        wave();
        // 画面に入っている間だけ動かす
        const st = ScrollTrigger.create({ trigger: sec, start: 'top bottom', end: 'bottom top',
          onToggle: self => self.isActive ? gsap.ticker.add(wave) : gsap.ticker.remove(wave) });
        cleanups.push(() => { st.kill(); gsap.ticker.remove(wave); items.forEach(el => gsap.set(el, { clearProps: 'transform' })); });
      }
    });
    return () => cleanups.forEach(f => f());
  });

  // 積み重なるカード
  // 下のカードは、次のカードに覆われる間だけ少し縮む。暗くはしない
  // （暗くすると、上に戻ったときに見えている札が暗いまま残って見える。2026-12-18 指摘）
  // 暗くしたいときだけ data-stack-dim="0.85" を付ける。完全に覆われてから暗くなる
  document.querySelectorAll('[data-stack]').forEach(stack => {
    const cards = [...stack.querySelectorAll('.stack__card')];
    const dim = stack.dataset.stackDim ? parseFloat(stack.dataset.stackDim) : null;
    cards.forEach((card, i) => {
      if (i === cards.length - 1) return;
      const next = cards[i + 1];
      gsap.fromTo(card, { scale: 1 }, { scale: 0.95, ease: 'none',
        scrollTrigger: { trigger: next, start: 'top 85%', end: 'top top+=120', scrub: 0.4, invalidateOnRefresh: true } });
      if (dim !== null) gsap.fromTo(card, { filter: 'brightness(1)' }, { filter: `brightness(${dim})`, ease: 'none',
        scrollTrigger: { trigger: next, start: 'top top+=200', end: 'top top+=120', scrub: 0.4, invalidateOnRefresh: true } });
    });
  });

  // スクロールで濃くなる文章
  document.querySelectorAll('[data-scrub-text]').forEach(el => {
    el.setAttribute('aria-label', el.textContent.trim());
    el.innerHTML = [...el.textContent.trim()].map(c => `<span class="m-sc" aria-hidden="true">${c}</span>`).join('');
    gsap.fromTo(el.querySelectorAll('.m-sc'), { opacity: 0.15 }, { opacity: 1, stagger: 0.02, ease: 'none',
      scrollTrigger: { trigger: el, start: 'top 80%', end: 'bottom 45%', scrub: true } });
  });

  // 読み進みバー
  const bar = document.querySelector('.progress');
  if (bar) gsap.to(bar, { scaleX: 1, ease: 'none', scrollTrigger: { start: 0, end: 'max', scrub: 0.3 } });

  // ヘッダー：下で隠れ、上で出る
  const header = document.querySelector('.site-header');
  if (header && header.hasAttribute('data-autohide')) {
    ScrollTrigger.create({ start: 200, end: 'max', onUpdate: s => header.classList.toggle('is-hidden', s.direction === 1) });
  }

  /* ---------- 指の動きに反応（PCのみ） ---------- */
  if (fine) {
    document.querySelectorAll('[data-magnetic]').forEach(el => {
      const k = parseFloat(el.dataset.magnetic || '0.35');
      el.addEventListener('mousemove', e => {
        const r = el.getBoundingClientRect();
        gsap.to(el, { x: (e.clientX - r.left - r.width / 2) * k, y: (e.clientY - r.top - r.height / 2) * k, duration: 0.6, ease: 'power3.out' });
      });
      el.addEventListener('mouseleave', () => gsap.to(el, { x: 0, y: 0, duration: 1, ease: 'elastic.out(1, .4)' }));
    });

    if (document.querySelector('[data-cursor]') || root.hasAttribute('data-custom-cursor')) {
      const c = document.createElement('div');
      c.className = 'cursor'; c.innerHTML = '<span class="cursor__label"></span>';
      document.body.appendChild(c); root.classList.add('has-cursor');
      const xTo = gsap.quickTo(c, 'x', { duration: 0.5, ease: 'power3' });
      const yTo = gsap.quickTo(c, 'y', { duration: 0.5, ease: 'power3' });
      addEventListener('mousemove', e => { xTo(e.clientX); yTo(e.clientY); });
      document.querySelectorAll('a, button, [data-cursor]').forEach(el => {
        el.addEventListener('mouseenter', () => {
          c.classList.add(el.dataset.cursor ? 'is-label' : 'is-link');
          c.querySelector('.cursor__label').textContent = el.dataset.cursor || '';
        });
        el.addEventListener('mouseleave', () => c.classList.remove('is-label', 'is-link'));
      });
    }
  }

  /* ---------- 読み込み時：オープニング → ヒーロー ---------- */
  function heroIntro(delay = 0) {
    const tl = gsap.timeline({ delay });
    document.querySelectorAll('.hero [data-reveal="clip"]').forEach(el => tl.add(clipIn(el), 0));
    document.querySelectorAll('.hero [data-split]').forEach((el, i) => { split(el); tl.add(splitIn(el), 0.35 + i * 0.15); });
    document.querySelectorAll('.hero [data-fade]').forEach(el => tl.add(fadeIn(el), 0.9 + (+el.dataset.fade || 0)));
    return tl;
  }
  const loader = document.querySelector('[data-loader]');
  const seen = sessionStorage.getItem('loaderSeen');
  root.classList.remove('motion-ready');   // 以降は GSAP が状態を持つ
  // 隠しておくべき要素の初期状態を GSAP 側で与える
  heroEls.forEach(el => { if (el.matches('[data-fade]')) gsap.set(el, { autoAlpha: 0 }); });
  document.querySelectorAll('[data-fade]').forEach(el => !inHero(el) && gsap.set(el, { autoAlpha: 0 }));
  document.querySelectorAll('[data-reveal="clip"]').forEach(el => gsap.set(el, { clipPath: 'inset(100% 0% 0% 0%)' }));
  document.querySelectorAll('[data-split]').forEach(el => gsap.set(split(el), { yPercent: 115 }));

  if (self !== top) {   // 案内ページの額の中では、登場の動きを省いて出来上がりを見せる
    sessionStorage.setItem('loaderSeen', '1');
    loader && loader.remove();
    heroIntro().progress(1);
  } else if (loader && !seen) {
    sessionStorage.setItem('loaderSeen', '1');
    lenis && lenis.stop();
    const words = loader.querySelectorAll('.loader__word');
    const tl = gsap.timeline({ onComplete: () => { loader.remove(); lenis && lenis.start(); } });
    tl.fromTo(words, { yPercent: 110 }, { yPercent: 0, duration: 0.8, stagger: 0.08 })
      .to(words, { yPercent: -110, duration: 0.6, ease: 'expo.in', stagger: 0.05 }, '+=0.15')
      .to(loader, { yPercent: -100, duration: 1, ease: 'expo.inOut' }, '-=0.2')
      .add(heroIntro(), '-=0.55');
  } else {
    loader && loader.remove();
    heroIntro(0.1);
  }

  // 再読み込みで「前の位置」に戻すと、固定区画の長さが決まる前に戻るため位置がずれる。
  // 自前で戻す：URLに #見出し があればそこへ、無ければ先頭から。
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  addEventListener('load', () => {
    ScrollTrigger.refresh();
    const id = decodeURIComponent(location.hash.slice(1));
    const target = id && document.getElementById(id);
    if (target) {
      const go = () => { ScrollTrigger.refresh(); lenis ? lenis.scrollTo(yOf(target), { immediate: true, force: true }) : scrollTo(0, yOf(target)); };
      requestAnimationFrame(() => requestAnimationFrame(go));
    } else {
      lenis ? lenis.scrollTo(0, { immediate: true, force: true }) : scrollTo(0, 0);
    }
  });
})();
