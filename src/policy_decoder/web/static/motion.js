/* Staggered reveal (on load and on scroll), count-up numbers. Respects prefers-reduced-motion. */
(function () {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const io = 'IntersectionObserver' in window && !still ? new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
  }), {threshold: 0.12}) : null;

  window.reveal = function (root, step) {
    (root || document).querySelectorAll('.reveal:not(.in):not([data-seen])').forEach((n, i) => {
      n.dataset.seen = '1'; n.style.setProperty('--d', (i * (step || 60)) + 'ms');
      const visible = n.getBoundingClientRect().top < innerHeight * 0.95;
      if (io && !visible) io.observe(n); else n.classList.add('in');  // above the fold: reveal now, no observer latency
    });
  };
  window.countUp = function (node, to, opts) {
    opts = opts || {}; const fmt = opts.fmt || (v => Math.round(v).toString());
    if (still || !isFinite(to)) { node.textContent = fmt(to); return; }
    const t0 = performance.now(), dur = opts.ms || 900;
    (function tick(t) {
      const p = Math.min((t - t0) / dur, 1), e = 1 - Math.pow(1 - p, 3);
      node.textContent = fmt(to * e); if (p < 1) requestAnimationFrame(tick); else node.textContent = fmt(to);
    })(t0);
  };
  document.addEventListener('DOMContentLoaded', () => {
    window.reveal(document);
    document.querySelectorAll('[data-count]').forEach(n => window.countUp(n, parseFloat(n.dataset.count), {fmt: v => Math.round(v) + (n.dataset.suffix || '')}));
  });
})();
