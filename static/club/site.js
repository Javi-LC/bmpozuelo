(() => {
  const button = document.getElementById('burger');
  const navigation = document.getElementById('mainnav');
  if (!button || !navigation) return;
  button.closest('header')?.classList.add('menu-ready');
  const close = () => {
    navigation.classList.remove('open');
    button.setAttribute('aria-expanded', 'false');
    button.setAttribute('aria-label', 'Abrir menú');
  };
  button.addEventListener('click', () => {
    const open = navigation.classList.toggle('open');
    button.setAttribute('aria-expanded', String(open));
    button.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && navigation.classList.contains('open')) {
      close();
      button.focus();
    }
  });
  navigation.addEventListener('click', event => {
    if (event.target.closest('a')) close();
  });
  const desktop = button.closest('[data-front-header]') ? '(min-width: 1121px)' : '(min-width: 901px)';
  window.matchMedia(desktop).addEventListener('change', event => {
    if (event.matches) close();
  });
})();
