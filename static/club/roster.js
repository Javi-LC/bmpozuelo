(() => {
  const filters = document.querySelector('.roster-filters');
  if (!filters) return;
  const cards = document.querySelectorAll('.pcard');
  const present = new Set([...cards].map(card => card.dataset.position).filter(Boolean));
  filters.querySelectorAll('button[data-position]').forEach(button => {
    if (button.dataset.position !== 'all' && !present.has(button.dataset.position)) button.remove();
  });
  filters.hidden = false;
  filters.addEventListener('click', event => {
    const button = event.target.closest('button[data-position]');
    if (!button) return;
    const group = button.dataset.position;
    filters.querySelectorAll('button').forEach(other => {
      other.classList.toggle('on', other === button);
      other.setAttribute('aria-pressed', String(other === button));
    });
    cards.forEach(card => {
      card.hidden = group !== 'all' && card.dataset.position !== group;
    });
  });
})();
