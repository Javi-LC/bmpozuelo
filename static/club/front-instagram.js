const feed = document.getElementById('instagram-posts');

if (feed) {
  const section = feed.closest('section');
  const controls = section.querySelector('.instagram-controls');
  const [back, forward] = controls.querySelectorAll('button');
  const more = section.querySelector('[data-instagram-more]');
  const status = section.querySelector('[data-instagram-status]');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const story = section.querySelector('[data-instagram-story]');
  let loading = false;

  function remainingScroll() {
    return feed.scrollWidth - feed.clientWidth - feed.scrollLeft;
  }

  function updateArrows() {
    controls.hidden = feed.scrollWidth <= feed.clientWidth + 2 && (!more || more.hidden);
    back.disabled = feed.scrollLeft <= 2;
    forward.disabled = remainingScroll() <= 2 && (!more || more.hidden);
  }

  async function loadMore(moveFocus) {
    if (loading || !more || more.hidden) return;
    loading = true;
    status.textContent = 'Cargando publicaciones…';

    try {
      const response = await fetch(more.href);
      if (!response.ok) throw new Error('Instagram archive page unavailable');

      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const currentLinks = new Set(
        [...feed.querySelectorAll('[data-instagram-link]')].map(link => link.getAttribute('href')),
      );
      const cards = [...doc.querySelectorAll('#instagram-posts > article')].filter(card => {
        const link = card.querySelector('[data-instagram-link]');
        return link && !currentLinks.has(link.getAttribute('href'));
      });
      feed.append(...cards);
      const next = doc.querySelector('[data-instagram-more]');
      if (next && cards.length) more.href = next.getAttribute('href');
      else more.hidden = true;

      const firstNewLink = cards[0]?.querySelector('a');
      if (firstNewLink) {
        if (moveFocus) firstNewLink.focus({ preventScroll: true });
        firstNewLink.scrollIntoView({
          block: 'nearest',
          inline: 'start',
          behavior: motion.matches ? 'instant' : 'smooth',
        });
      } else if (moveFocus) {
        feed.focus();
      }

      status.textContent = more.hidden ? 'Has llegado al final.' : `${cards.length} publicaciones más.`;
      if (story.hidden) setupInstagramStory(feed, story, motion);
      updateArrows();
    } catch {
      status.textContent = '';
      window.location.assign(more.href);
    } finally {
      loading = false;
    }
  }

  controls.addEventListener('click', event => {
    const arrow = event.target.closest('button');
    if (!arrow) return;
    if (arrow === forward && remainingScroll() <= 2) {
      loadMore(false);
      return;
    }
    const card = feed.firstElementChild.getBoundingClientRect().width;
    const gap = Number.parseFloat(getComputedStyle(feed).columnGap) || 0;
    feed.scrollBy({
      left: Number(arrow.dataset.instagramScroll) * (card + gap),
      behavior: motion.matches ? 'instant' : 'smooth',
    });
  });
  feed.addEventListener('scroll', updateArrows, { passive: true });
  new ResizeObserver(updateArrows).observe(feed);
  more?.addEventListener('click', event => {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    loadMore(true);
  });

  setupInstagramStory(feed, story, motion);
  updateArrows();
}

function setupInstagramStory(feed, story, motion) {
  const posts = [...feed.querySelectorAll('.instagram-post-photo')].slice(0, 5);
  if (!posts.length) return;

  const link = story.querySelector('.instagram-story-link');
  const image = link.querySelector('img');
  const caption = link.querySelector('.instagram-story-title');
  const toggle = story.querySelector('.instagram-story-toggle');
  const steps = story.querySelector('.instagram-story-steps');
  const labels = posts.map(post => post.querySelector('h3')?.textContent || post.querySelector('time')?.textContent.trim());
  let active = 0;
  let playing = !motion.matches;
  let visible = false;
  let progress;

  const buttons = posts.length > 1 ? posts.map((_, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.setAttribute('aria-label', labels[index] || `Publicación ${index + 1}`);
    button.append(document.createElement('span'));
    button.addEventListener('click', () => show(index));
    steps.append(button);
    return button;
  }) : [];

  function syncProgress() {
    if (!progress) return;
    if (playing && visible && !document.hidden && !story.matches(':hover, :focus-within')) {
      progress.play();
    } else {
      progress.pause();
    }
  }

  function setPlaying(value) {
    playing = value;
    toggle.setAttribute('aria-label', playing ? 'Pausar destacados' : 'Reproducir destacados');
    toggle.querySelector('[data-pause-icon]').hidden = !playing;
    toggle.querySelector('[data-play-icon]').hidden = playing;
    syncProgress();
  }

  function show(index) {
    active = index;
    const post = posts[index];
    image.src = post.querySelector('img').src;
    link.href = post.href;
    caption.textContent = labels[index] || '';
    link.setAttribute('aria-label', post.getAttribute('aria-label') || `Ver ${labels[index]} en Instagram`);
    buttons.forEach((button, position) => button.setAttribute('aria-pressed', String(position === index)));

    if (!buttons.length) return;
    progress?.cancel();
    const animation = buttons[index].querySelector('span').animate(
      [{ transform: 'scaleX(0)' }, { transform: 'scaleX(1)' }],
      { duration: 6500, fill: 'both' },
    );
    progress = animation;
    animation.onfinish = () => {
      if (progress === animation) show((active + 1) % posts.length);
    };
    syncProgress();
  }

  show(0);
  story.hidden = false;
  if (!buttons.length) return;

  toggle.hidden = false;
  setPlaying(playing);
  toggle.addEventListener('click', () => setPlaying(!playing));
  story.addEventListener('pointerenter', syncProgress);
  story.addEventListener('pointerleave', syncProgress);
  story.addEventListener('focusin', syncProgress);
  story.addEventListener('focusout', () => requestAnimationFrame(syncProgress));
  document.addEventListener('visibilitychange', syncProgress);
  motion.addEventListener('change', event => {
    if (event.matches) setPlaying(false);
  });
  new IntersectionObserver(([entry]) => {
    visible = entry.intersectionRatio >= 0.3;
    syncProgress();
  }, { threshold: 0.3 }).observe(story);
}
