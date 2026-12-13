(() => {
  // Galería del producto.
  const gallery = document.querySelector('[data-gallery]');
  const stage = gallery?.querySelector('[data-stage]');
  gallery?.querySelectorAll('.product-thumbs button').forEach(button => {
    button.addEventListener('click', () => {
      if (!stage) return;
      stage.src = button.dataset.src;
      stage.alt = button.dataset.alt || '';
      stage.removeAttribute('width');
      stage.removeAttribute('height');
      gallery.querySelectorAll('.product-thumbs button').forEach(b => b.classList.toggle('on', b === button));
    });
  });

  // Guía de tallas en un diálogo nativo.
  const guide = document.getElementById('size-guide');
  document.querySelectorAll('[data-open-guide]').forEach(button => {
    button.addEventListener('click', () => guide?.showModal());
  });
  guide?.querySelector('[data-close-guide]')?.addEventListener('click', () => guide.close());
  guide?.addEventListener('click', event => {
    if (event.target === guide) guide.close();
  });

  // Importes rápidos para donaciones.
  document.querySelectorAll('[data-amounts] button').forEach(button => {
    button.addEventListener('click', () => {
      const input = button.closest('.field')?.querySelector('input');
      if (input) input.value = button.dataset.amount;
    });
  });

  // Entrega: muestra la dirección solo para envíos y avisa con códigos de la provincia.
  const form = document.querySelector('[data-checkout]');
  if (!form) return;
  const shipping = form.querySelector('[data-shipping]');
  const pickupNote = form.querySelector('[data-pickup-note]');
  const postal = form.querySelector('input[name="postal_code"]');
  const warning = form.querySelector('[data-local-warning]');
  const cost = document.querySelector('[data-shipping-cost]');
  const prefix = form.dataset.localPrefix;
  const update = () => {
    const choice = form.querySelector('input[name="delivery"]:checked')?.value;
    const ship = choice === 'shipping';
    if (shipping) shipping.hidden = !ship;
    if (pickupNote) pickupNote.hidden = ship;
    const local = ship && postal && prefix && postal.value.startsWith(prefix);
    if (warning) warning.hidden = !local;
    if (cost) {
      cost.textContent = ship
        ? `${Number(cost.dataset.cost.replace(',', '.')).toFixed(2).replace('.', ',')} €`
        : 'Recogida gratis';
    }
  };
  form.addEventListener('change', update);
  postal?.addEventListener('input', update);
  update();
})();
