(() => {
  const masthead = document.querySelector('[data-front-masthead]');
  const headlineStrip = document.querySelector('[data-front-news]');
  if (masthead) {
    const syncHeights = () => {
      document.body.style.setProperty('--masthead-height', `${masthead.offsetHeight}px`);
      document.body.style.setProperty('--headline-strip-height', `${headlineStrip?.offsetHeight ?? 0}px`);
    };
    syncHeights();
    const observer = new ResizeObserver(syncHeights);
    observer.observe(masthead);
    if (headlineStrip) observer.observe(headlineStrip);
  }

  const feature = document.querySelector('[data-current-carousel]');
  const controls = feature?.querySelector('[data-current-controls]');
  if (!controls) return;

  const area = feature.querySelector('.current-carousel');
  const indicators = feature.querySelector('[data-current-indicators]');
  const buttons = [...indicators.querySelectorAll('button')];
  const slides = [...feature.querySelectorAll('[data-current-slide]')];
  const summaries = [...feature.querySelectorAll('[data-current-summary]')];
  const toggle = controls.querySelector('[data-current-toggle]');
  const status = feature.querySelector('[data-current-status]');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const slideDuration = 6500;
  let active = 0;
  let playing = !motion.matches;
  let visible = false;
  let progress;
  let transition;

  function syncProgress() {
    if (playing && visible && !document.hidden && !feature.matches(':hover, :focus-within')) {
      progress.play();
    } else {
      progress.pause();
    }
  }

  function prepareNextPhoto() {
    const photo = slides[(active + 1) % slides.length].querySelector('img');
    if (photo) photo.loading = 'eager';
  }

  function startProgress() {
    progress?.cancel();
    const animation = buttons[active].querySelector('span').animate(
      [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }],
      { duration: slideDuration, fill: 'both' },
    );
    progress = animation;
    animation.onfinish = () => {
      if (progress === animation) show(active + 1);
    };
    syncProgress();
  }

  function setPlaying(value) {
    playing = value;
    toggle.setAttribute('aria-label', playing ? 'Pausar noticias destacadas' : 'Reproducir noticias destacadas');
    toggle.querySelector('[data-current-pause]').hidden = !playing;
    toggle.querySelector('[data-current-play]').hidden = playing;
    syncProgress();
  }

  function show(index, announce = false) {
    const previous = slides[active];
    transition?.cancel();
    transition = undefined;
    active = (index + slides.length) % slides.length;
    slides.forEach((slide, position) => {
      const current = position === active;
      slide.classList.remove('is-leaving');
      slide.hidden = !current;
      slide.inert = !current;
      summaries[position].hidden = current;
      buttons[position].setAttribute('aria-pressed', String(current));
    });
    const incoming = slides[active];
    if (previous !== incoming && !motion.matches) {
      previous.classList.add('is-leaving');
      previous.hidden = false;
      const fade = incoming.animate([{ opacity: 0 }, { opacity: 1 }], {
        duration: 360,
        easing: 'ease-out',
      });
      transition = fade;
      fade.onfinish = () => {
        if (transition !== fade) return;
        previous.hidden = true;
        previous.classList.remove('is-leaving');
        transition = undefined;
      };
    }
    if (announce) status.textContent = incoming.querySelector('h3').textContent;
    if (visible) prepareNextPhoto();
    startProgress();
  }

  startProgress();
  setPlaying(playing);
  controls.hidden = false;
  indicators.hidden = false;
  controls.querySelector('[data-current-prev]').addEventListener('click', () => show(active - 1, true));
  controls.querySelector('[data-current-next]').addEventListener('click', () => show(active + 1, true));
  buttons.forEach((button, index) => {
    button.addEventListener('click', () => show(index, true));
  });
  toggle.addEventListener('click', () => setPlaying(!playing));
  motion.addEventListener('change', event => {
    if (event.matches) {
      transition?.finish();
      setPlaying(false);
    }
  });

  new IntersectionObserver(([entry]) => {
    visible = entry.intersectionRatio >= 0.3;
    if (visible) prepareNextPhoto();
    syncProgress();
  }, { threshold: 0.3 }).observe(area);
  feature.addEventListener('pointerenter', syncProgress);
  feature.addEventListener('pointerleave', syncProgress);
  feature.addEventListener('focusin', syncProgress);
  feature.addEventListener('focusout', () => requestAnimationFrame(syncProgress));
  document.addEventListener('visibilitychange', syncProgress);
})();
