(() => {
  // Los datos de iSquad solo se cargan cuando el visitante lo pide (servicio de terceros).
  document.querySelectorAll('[data-isquad]').forEach(box => {
    const button = box.querySelector('[data-isquad-load]');
    if (!button) return;
    let url;
    try {
      url = new URL(box.dataset.isquad);
    } catch {
      return;
    }
    if (url.protocol !== 'https:' || url.hostname !== 'resultadosbalonmano.isquad.es') return;
    button.addEventListener('click', () => {
      const frame = document.createElement('iframe');
      frame.src = url.href;
      frame.title = 'Clasificación y resultados oficiales de la RFEBM';
      frame.loading = 'lazy';
      frame.referrerPolicy = 'strict-origin-when-cross-origin';
      frame.className = 'isquad-iframe';
      box.replaceChildren(frame);
      frame.focus();
    });
  });
})();
