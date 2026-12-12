(async () => {
  const game = document.getElementById('reto-7-metros');
  if (!game) return;

  const [{ createCourt }, physics] = await Promise.all([
    import(game.dataset.courtModule),
    import(game.dataset.physicsModule),
  ]);
  const { ThrowFlight, launch } = physics;
  const directions = ['left', 'center', 'right'];
  const directionNames = { left: 'la izquierda', center: 'el centro', right: 'la derecha' };
  const roundLength = 5;
  const court = game.querySelector('.throw-court');
  const targets = [...game.querySelectorAll('[data-aim]')];
  const next = game.querySelector('[data-next]');
  const result = game.querySelector('[data-result]');
  const attempts = game.querySelector('[data-attempts]');
  const goals = game.querySelector('[data-goals]');
  const record = game.querySelector('[data-record]');
  const keeperNames = [...game.querySelectorAll('[data-keeper-name]')];
  const keeperPortraits = [...game.querySelectorAll('[data-keeper-portrait]')];
  const renderer = createCourt(court, physics);
  const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
  let shots = 0;
  let score = 0;
  let best = 0;
  let keeperIndex = 0;
  let hint;
  let lastTarget = targets[0];

  function prepareShot() {
    hint = directions[Math.floor(Math.random() * directions.length)];
    delete court.dataset.keeper;
    delete court.dataset.outcome;
    delete court.dataset.impact;
    court.dataset.hint = hint;
    keeperNames.forEach((name, index) => {
      name.hidden = index !== keeperIndex;
      keeperPortraits[index].hidden = index !== keeperIndex;
    });
    attempts.textContent = `${shots} / ${roundLength}`;
    goals.textContent = score;
    targets.forEach(target => target.removeAttribute('aria-disabled'));
    const keeper = keeperNames[keeperIndex]?.dataset.keeperName ?? 'La portera';
    result.textContent = `Tiro ${shots + 1} de ${roundLength}. ${keeper} se prepara hacia ${directionNames[hint]}.`;
    renderer?.draw({ position: launch, angle: 0 });
  }

  function showResult(scored, keeper) {
    score += Number(scored);
    goals.textContent = score;
    const finished = shots === roundLength;
    court.dataset.outcome = scored ? 'goal' : 'save';
    const outcome = scored ? '¡Gol!' : '¡Parada!';
    if (finished) {
      best = Math.max(best, score);
      record.textContent = best;
    }
    result.textContent = finished
      ? `${outcome} Ronda terminada con ${score} de ${roundLength} goles.`
      : `${outcome} La portera ha cubierto ${directionNames[keeper]}.`;
    next.textContent = finished ? 'Volver a jugar' : 'Siguiente tiro';
    next.hidden = false;
    if (document.activeElement === lastTarget) next.focus({ preventScroll: true });
  }

  function animateShot(aim, scored, keeper) {
    const flight = new ThrowFlight(aim, !scored);
    const start = performance.now();
    const duration = 1.53;
    function tick(now) {
      const elapsed = motionPreference.matches ? duration : Math.min(duration, (now - start) / 1000);
      flight.advance(Math.max(0, elapsed - flight.age));
      if (scored && flight.impact && !court.dataset.impact) court.dataset.impact = 'goal';
      renderer?.draw(flight);
      if (elapsed < duration) {
        requestAnimationFrame(tick);
      } else {
        showResult(scored, keeper);
      }
    }
    tick(start);
  }

  targets.forEach(target => target.addEventListener('click', () => {
    if (target.getAttribute('aria-disabled') === 'true') return;

    lastTarget = target;
    const aim = target.dataset.aim;
    const otherDirections = directions.filter(direction => direction !== hint);
    const dive = Math.random();
    const keeper = dive < 0.7 ? hint : otherDirections[dive < 0.85 ? 0 : 1];
    const scored = aim !== keeper;
    shots += 1;
    court.dataset.keeper = keeper;
    attempts.textContent = `${shots} / ${roundLength}`;
    targets.forEach(control => control.setAttribute('aria-disabled', 'true'));
    result.textContent = 'Lanzamiento en juego…';
    animateShot(aim, scored, keeper);
  }));

  next.addEventListener('click', () => {
    if (keeperNames.length > 1) keeperIndex = (keeperIndex + 1) % keeperNames.length;
    if (shots === roundLength) {
      shots = 0;
      score = 0;
    }
    prepareShot();
    lastTarget.focus({ preventScroll: true });
    next.hidden = true;
  });

  game.hidden = false;
  prepareShot();
  document.querySelector('[data-challenge-link]').hidden = false;
  if (location.hash === '#reto-7-metros') game.scrollIntoView();
})();
