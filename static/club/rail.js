(() => {
  document.querySelectorAll('.rail:not([data-rail-ready])').forEach(rail => {
    rail.dataset.railReady = '1';
    const section = rail.closest('section');
    const arrows = section.querySelectorAll('[data-rail]');
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    const update = () => {
      const scrollable = rail.scrollWidth > rail.clientWidth + 2;
      rail.toggleAttribute('data-rail-more', rail.scrollLeft + rail.clientWidth < rail.scrollWidth - 2);
      arrows.forEach(arrow => {
        arrow.hidden = !scrollable;
        const back = arrow.dataset.rail === '-1';
        arrow.disabled = back
          ? rail.scrollLeft <= 2
          : rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2;
      });
    };
    arrows.forEach(arrow => arrow.addEventListener('click', () => {
      const card = rail.querySelector('.rail-item');
      const gap = Number.parseFloat(getComputedStyle(rail).columnGap) || 0;
      const step = card ? card.getBoundingClientRect().width + gap : rail.clientWidth * 0.8;
      rail.scrollBy({ left: Number(arrow.dataset.rail) * step, behavior: reduced.matches ? 'auto' : 'smooth' });
    }));
    rail.addEventListener('scroll', update, { passive: true });
    new ResizeObserver(update).observe(rail);
    update();
  });
})();
