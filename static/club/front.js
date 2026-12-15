(() => {
  const carousel = document.querySelector('[data-front-hero]');
  const slides = carousel?.querySelector('[data-front-slides]');
  if (slides) {
    const buttons = [...slides.querySelectorAll('button')];
    const panels = [...carousel.querySelectorAll('[data-front-panel]')];
    slides.hidden = false;
    slides.addEventListener('click', event => {
      const current = event.target.closest('button');
      if (!current) return;
      buttons.forEach(button => button.setAttribute('aria-pressed', String(button === current)));
      panels.forEach(panel => {
        panel.hidden = panel.id !== current.getAttribute('aria-controls');
      });
    });
  }

  const ticker = document.querySelector('[data-front-news]');
  const controls = ticker?.querySelector('[data-front-news-controls]');
  if (!controls) return;

  const list = ticker.querySelector('.front-news-items');
  const items = [...list.children];
  const toggle = controls.querySelector('[data-news-toggle]');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let playing = !motion.matches;
  let index = 0;

  const setPlaying = value => {
    playing = value;
    toggle.setAttribute('aria-label', playing ? 'Pausar titulares' : 'Reproducir titulares');
    toggle.querySelector('[data-news-pause]').hidden = !playing;
    toggle.querySelector('[data-news-play]').hidden = playing;
  };

  const move = direction => {
    const edge = list.scrollWidth - list.clientWidth;
    const offsets = items.map(item => item.offsetLeft - items[0].offsetLeft);
    do {
      index = (index + direction + items.length) % items.length;
    } while (Math.abs(Math.min(edge, offsets[index]) - list.scrollLeft) < 2 && index !== 0);

    list.scrollTo({
      left: Math.min(edge, offsets[index]),
      behavior: motion.matches ? 'instant' : 'smooth',
    });
  };

  setPlaying(playing);
  controls.querySelector('[data-news-prev]').addEventListener('click', () => move(-1));
  controls.querySelector('[data-news-next]').addEventListener('click', () => move(1));
  toggle.addEventListener('click', () => setPlaying(!playing));
  motion.addEventListener('change', event => {
    if (event.matches) setPlaying(false);
  });

  const updateControls = () => {
    controls.hidden = false;
    controls.hidden = list.scrollWidth <= list.clientWidth + 1;
  };

  new ResizeObserver(updateControls).observe(ticker);
  document.fonts.ready.then(updateControls);
  window.setInterval(() => {
    if (playing && !controls.hidden && !document.hidden && !ticker.matches(':hover, :focus-within')) {
      move(1);
    }
  }, 5200);
})();
