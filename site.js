/* shared nav: glass on scroll, gliding hover highlight, phone menu */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const nav = $('#nav'); if (!nav) return;
  const onScroll = () => nav.classList.toggle('scrolled', scrollY > 50);
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
  const links = $('.links'), hl = $('.hl');
  $$('.links a').forEach(a => a.addEventListener('mouseenter', () => {
    hl.style.width = a.offsetWidth + 'px'; hl.style.transform = `translateX(${a.offsetLeft}px)`; hl.style.opacity = 1;
  }));
  links.addEventListener('mouseleave', () => hl.style.opacity = 0);
  const mb = $('.menu-btn');
  const set = o => { nav.classList.toggle('open', o); mb.setAttribute('aria-expanded', o); };
  mb.addEventListener('click', () => set(!nav.classList.contains('open')));
  $$('.sheet a').forEach(a => a.addEventListener('click', () => set(false)));
  addEventListener('keydown', e => { if (e.key === 'Escape') set(false); });
})();
