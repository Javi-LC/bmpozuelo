(() => {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Filtros de la vitrina: sin JavaScript se muestra todo el palmarés.
  const filters = document.querySelector('.trophy-filters');
  if (filters) {
    filters.hidden = false;
    const items = document.querySelectorAll('.trophy');
    filters.addEventListener('click', event => {
      const button = event.target.closest('button[data-filter]');
      if (!button) return;
      const kind = button.dataset.filter;
      filters.querySelectorAll('button').forEach(other => {
        const on = other === button;
        other.classList.toggle('on', on);
        other.setAttribute('aria-pressed', String(on));
      });
      items.forEach(item => {
        item.hidden = kind !== 'all' && item.dataset.kind !== kind;
      });
    });
  }

  if (reduced || !('IntersectionObserver' in window)) return;

  // Aparición suave de la línea temporal y las tarjetas.
  const revealed = document.querySelectorAll('[data-reveal]');
  document.documentElement.classList.add('js-reveal');
  const revealer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-visible');
      revealer.unobserve(entry.target);
    });
  }, { rootMargin: '0px 0px -10% 0px' });
  revealed.forEach(element => revealer.observe(element));

  // Contador animado de las cifras numéricas («+300», «14»...).
  const counters = document.querySelectorAll('[data-count]');
  const counter = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      counter.unobserve(entry.target);
      const match = entry.target.dataset.count.match(/^(\D*)(\d+)(\D*)$/);
      if (!match) return;
      const [, prefix, digits, suffix] = match;
      const target = Number(digits);
      const start = performance.now();
      const step = now => {
        const progress = Math.min((now - start) / 900, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        entry.target.textContent = `${prefix}${Math.round(target * eased)}${suffix}`;
        if (progress < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });
  });
  counters.forEach(element => counter.observe(element));
})();
