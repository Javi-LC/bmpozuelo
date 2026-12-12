const feed = document.getElementById('instagram-posts');
if (feed) {
  const section = feed.closest('section');
  const controls = section.querySelector('.instagram-controls');
  const [back, forward] = controls.querySelectorAll('button');
  const more = section.querySelector('[data-instagram-more]');
  const status = section.querySelector('[data-instagram-status]');
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let loading = false;

  function updateArrows() {
    const remaining = feed.scrollWidth - feed.clientWidth - feed.scrollLeft;
    controls.hidden = feed.scrollWidth <= feed.clientWidth + 2;
    back.disabled = feed.scrollLeft <= 2;
    forward.disabled = remaining <= 2;
  }

  controls.addEventListener('click', event => {
    const arrow = event.target.closest('button');
    if (!arrow) return;
    const card = feed.firstElementChild.getBoundingClientRect().width;
    const gap = parseFloat(getComputedStyle(feed).columnGap);
    feed.scrollBy({
      left: Number(arrow.dataset.instagramScroll) * (card + gap),
      behavior: motion.matches ? 'instant' : 'smooth',
    });
  });
  feed.addEventListener('scroll', updateArrows, { passive: true });
  new ResizeObserver(updateArrows).observe(feed);
  updateArrows();

  more?.addEventListener('click', async event => {
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (loading) return;
    loading = true;
    status.textContent = 'Cargando publicaciones…';
    try {
      const response = await fetch(more.href);
      if (!response.ok) throw new Error();
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const currentLinks = new Set([...feed.querySelectorAll('a')].map(link => link.getAttribute('href')));
      const cards = [...doc.querySelectorAll('#instagram-posts > article')]
        .filter(card => !currentLinks.has(card.querySelector('a').getAttribute('href')));
      feed.append(...cards);
      const next = doc.querySelector('[data-instagram-more]');
      if (next && cards.length) more.href = next.getAttribute('href');
      else more.hidden = true;
      const firstNewLink = cards[0]?.querySelector('a');
      if (firstNewLink) {
        firstNewLink.focus({ preventScroll: true });
        firstNewLink.scrollIntoView({
          block: 'nearest',
          inline: 'start',
          behavior: motion.matches ? 'instant' : 'smooth',
        });
      } else {
        feed.focus();
      }
      status.textContent = more.hidden ? 'Has llegado al final.' : `${cards.length} publicaciones más.`;
      updateArrows();
    } catch {
      status.textContent = '';
      window.location.assign(more.href);
    } finally {
      loading = false;
    }
  });
}
