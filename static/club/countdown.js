(() => {
  const box = document.querySelector('[data-countdown]');
  if (!box) return;
  const target = new Date(box.dataset.countdown);
  const confirmed = box.dataset.timeConfirmed === '1';
  if (Number.isNaN(target.getTime())) return;
  const units = {
    days: box.querySelector('[data-unit="days"]'),
    hours: box.querySelector('[data-unit="hours"]'),
    minutes: box.querySelector('[data-unit="minutes"]'),
  };
  const render = () => {
    const diff = target.getTime() - Date.now();
    if (diff <= 0) {
      box.hidden = true;
      return false;
    }
    const minutes = Math.floor(diff / 60000);
    units.days.textContent = Math.floor(minutes / 1440);
    // Sin horario confirmado solo tiene sentido contar los días.
    units.hours.parentElement.hidden = !confirmed;
    units.minutes.parentElement.hidden = !confirmed;
    units.hours.textContent = Math.floor((minutes % 1440) / 60);
    units.minutes.textContent = minutes % 60;
    box.hidden = false;
    return true;
  };
  if (render()) setInterval(render, 30000);
})();
