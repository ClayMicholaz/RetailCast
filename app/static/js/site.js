const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const hasGSAP = Boolean(window.gsap);

if (hasGSAP && !reducedMotion) {
  document.documentElement.classList.add('js-motion');
  gsap.registerPlugin(ScrollTrigger);
  document.querySelectorAll('.reveal').forEach((element) => {
    gsap.to(element, { opacity: 1, y: 0, duration: 0.75, ease: 'power2.out',
      scrollTrigger: { trigger: element, start: 'top 88%', once: true } });
  });
  document.querySelectorAll('.reveal-group').forEach((group) => {
    gsap.to(group.children, { opacity: 1, y: 0, duration: 0.55, stagger: 0.075, ease: 'power2.out',
      scrollTrigger: { trigger: group, start: 'top 88%', once: true } });
  });
  gsap.fromTo('#main-content', { opacity: 0, y: 8 }, { opacity: 1, y: 0, duration: 0.55, ease: 'power2.out' });
}

const header = document.querySelector('.site-header');
const progressBar = document.getElementById('scroll-progress-bar');
function updateScrollState() {
  const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
  if (progressBar) progressBar.style.width = `${maxScroll > 0 ? (window.scrollY / maxScroll) * 100 : 0}%`;
  header?.classList.toggle('is-scrolled', window.scrollY > 8);
}
window.addEventListener('scroll', updateScrollState, { passive: true });
updateScrollState();

const menuButton = document.getElementById('menu-toggle');
const navLinks = document.getElementById('nav-links');
const navIndicator = document.getElementById('nav-indicator');
const activeNavLink = navLinks?.querySelector('.nav-link.is-active');
function moveNavIndicator(link, animate = true) {
  if (!link || !navIndicator || window.innerWidth <= 760) return;
  const navRect = navLinks.getBoundingClientRect();
  const linkRect = link.getBoundingClientRect();
  const x = linkRect.left - navRect.left + 15;
  const width = Math.max(0, linkRect.width - 30);
  navIndicator.style.opacity = '1';
  if (animate && hasGSAP && !reducedMotion) gsap.to(navIndicator, { x, width, duration: 0.32, ease: 'power2.out' });
  else { navIndicator.style.transform = `translateX(${x}px)`; navIndicator.style.width = `${width}px`; }
}
moveNavIndicator(activeNavLink, false);
navLinks?.querySelectorAll('.nav-link').forEach((link) => link.addEventListener('mouseenter', () => moveNavIndicator(link)));
navLinks?.addEventListener('mouseleave', () => moveNavIndicator(activeNavLink));
window.addEventListener('resize', () => moveNavIndicator(activeNavLink, false));

menuButton?.addEventListener('click', () => {
  const open = menuButton.getAttribute('aria-expanded') !== 'true';
  menuButton.setAttribute('aria-expanded', String(open));
  navLinks?.classList.toggle('is-open', open);
  if (open && hasGSAP && !reducedMotion) gsap.fromTo(navLinks.children, { opacity: 0, y: -5 }, { opacity: 1, y: 0, stagger: 0.04, duration: 0.2 });
});
navLinks?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => {
  navLinks.classList.remove('is-open');
  menuButton?.setAttribute('aria-expanded', 'false');
}));

document.querySelectorAll('a[href^="/"]').forEach((link) => link.addEventListener('click', (event) => {
  if (!hasGSAP || reducedMotion || event.defaultPrevented || link.target === '_blank') return;
  const target = new URL(link.href, window.location.href);
  if (target.origin !== window.location.origin || target.pathname === window.location.pathname) return;
  event.preventDefault();
  gsap.to('#main-content', { opacity: 0, y: -6, duration: 0.18, ease: 'power1.in', onComplete: () => window.location.assign(target.href) });
}));

if (window.Lenis && !reducedMotion) {
  const lenis = new Lenis({ duration: 1.05, smoothWheel: true, wheelMultiplier: 0.85 });
  if (hasGSAP) lenis.on('scroll', ScrollTrigger.update);
  const frame = (time) => { lenis.raf(time); requestAnimationFrame(frame); };
  requestAnimationFrame(frame);
}

document.querySelectorAll('.benefit-card,.team-card').forEach((card) => {
  card.addEventListener('pointermove', (event) => {
    if (reducedMotion || window.innerWidth < 760) return;
    const rect = card.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width - 0.5;
    const y = (event.clientY - rect.top) / rect.height - 0.5;
    card.style.transform = `perspective(900px) rotateX(${-y * 2.1}deg) rotateY(${x * 2.1}deg) translateY(-3px)`;
  });
  card.addEventListener('pointerleave', () => { card.style.transform = ''; });
});

document.querySelectorAll('[data-count]').forEach((element) => {
  const target = Number(element.dataset.count);
  if (!Number.isFinite(target)) return;
  const decimals = Number(element.dataset.decimals || 0);
  const render = (value) => {
    element.textContent = value.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  };
  if (window.anime && !reducedMotion) {
    const state = { value: 0 };
    anime({ targets: state, value: target, round: decimals ? 10 ** decimals : 1, duration: 1350,
      easing: 'easeOutExpo', update: () => render(state.value) });
  } else render(target);
});

