(async () => {
  const game = document.getElementById('reto-7-metros');
  if (!game) return;

  const [{ createCourt }, physics] = await Promise.all([
    import(game.dataset.courtModule),
    import(game.dataset.physicsModule),
  ]);
  const { ThrowFlight, launch } = physics;
  const directions = ['left', 'center', 'right'];
  const roundLength = 5;
  const court = game.querySelector('.throw-court');
  const targets = [...game.querySelectorAll('[data-aim]')];
  const result = game.querySelector('[data-result]');
  const attempts = game.querySelector('[data-attempts]');
  const goals = game.querySelector('[data-goals]');
  const shotDots = [...game.querySelectorAll('.throw-shot-dots i')];
  const ranking = createRanking(game);
  const keeperNames = [...game.querySelectorAll('[data-keeper-name]')];
  const keeperPortraits = [...game.querySelectorAll('[data-keeper-portrait]')];
  const renderer = createCourt(court, physics);
  const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
  const avatar = court.querySelector('.spartan');
  let spartan;
  const observer = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    observer.disconnect();
    import(avatar.dataset.module)
      .then(module => module.createKeeper(game, motionPreference))
      .then(keeper => { spartan = keeper; })
      .catch(() => { /* Keep the original goalkeeper when 3D is unavailable. */ });
  }, { rootMargin: '400px' });
  observer.observe(court);
  let shots = 0;
  let score = 0;
  let keeperIndex = -1;
  let hint;

  function updateScore() {
    attempts.textContent = `${shots}/${roundLength}`;
    goals.textContent = String(score).padStart(2, '0');
  }

  function prepareShot(previous = '') {
    if (keeperNames.length) keeperIndex = (keeperIndex + 1) % keeperNames.length;
    hint = directions[Math.floor(Math.random() * directions.length)];
    delete court.dataset.keeper;
    delete court.dataset.outcome;
    delete court.dataset.impact;
    court.dataset.hint = hint;
    spartan?.reset();
    keeperNames.forEach((name, index) => {
      name.hidden = index !== keeperIndex;
      keeperPortraits[index].hidden = index !== keeperIndex;
    });
    targets.forEach(target => target.removeAttribute('aria-disabled'));
    result.textContent = `${previous}Tiro ${shots + 1} de ${roundLength}.`;
    renderer?.draw({ position: launch, angle: 0 });
  }

  function showResult(scored) {
    score += Number(scored);
    shotDots[shots - 1].dataset.shot = scored ? 'goal' : 'save';
    updateScore();
    const outcome = scored ? '¡Gol!' : '¡Parada!';
    if (shots < roundLength) {
      prepareShot(`${outcome} `);
      return;
    }
    court.dataset.outcome = scored ? 'goal' : 'save';
    delete court.dataset.impact;
    ranking.add(score);
    result.textContent = `${outcome} ${score} de ${roundLength} goles. Elige una diana para iniciar otra ronda.`;
    targets.forEach(target => target.removeAttribute('aria-disabled'));
  }

  function animateShot(aim, scored) {
    const flight = new ThrowFlight(aim, !scored);
    const start = performance.now();
    const duration = 1.53;
    function tick(now) {
      const elapsed = motionPreference.matches ? duration : Math.min(duration, (now - start) / 1000);
      flight.advance(Math.max(0, elapsed - flight.age));
      if (flight.impact && !court.dataset.impact) court.dataset.impact = scored ? 'goal' : 'save';
      spartan?.move(elapsed, flight.saved);
      renderer?.draw(flight);
      if (elapsed < duration) {
        requestAnimationFrame(tick);
      } else {
        showResult(scored);
      }
    }
    tick(start);
  }

  targets.forEach(target => target.addEventListener('click', () => {
    if (target.getAttribute('aria-disabled') === 'true') return;

    if (shots === roundLength) {
      shots = 0;
      score = 0;
      shotDots.forEach(dot => delete dot.dataset.shot);
      prepareShot();
    }

    const aim = target.dataset.aim;
    const otherDirections = directions.filter(direction => direction !== hint);
    const dive = Math.random();
    const keeper = dive < 0.7 ? hint : otherDirections[dive < 0.85 ? 0 : 1];
    const scored = aim !== keeper;
    shots += 1;
    court.dataset.keeper = keeper;
    updateScore();
    shotDots[shots - 1].dataset.shot = 'pending';
    targets.forEach(control => control.setAttribute('aria-disabled', 'true'));
    result.textContent = 'Lanzamiento en juego…';
    animateShot(aim, scored);
  }));

  game.hidden = false;
  prepareShot();
  if (location.hash === '#reto-7-metros') game.scrollIntoView();
})();

function createRanking(game) {
  const storageKey = 'bmpozuelo-7m-rounds';
  const monthSelect = game.querySelector('[data-ranking-month]');
  const list = game.querySelector('[data-ranking-list]');
  const position = game.querySelector('[data-ranking-position]');
  const rowTemplate = game.querySelector('[data-ranking-row]');
  const monthLabel = new Intl.DateTimeFormat('es', { month: 'long', year: 'numeric' });
  const shortMonthLabel = new Intl.DateTimeFormat('es', { month: 'long' });
  const monthKey = date => `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
  const examples = [
    { name: 'Espartano07', score: 5 },
    { name: 'MartaBM', score: 4 },
    { name: 'JaviLC', score: 3 },
    { name: 'Pozuelo10', score: 2 },
    { name: 'AlbaBM', score: 1 },
  ];
  let rounds = [];
  let canStore = true;

  function readRounds() {
    if (!canStore) return rounds;
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      if (Array.isArray(saved)) {
        return saved.filter(round => round && /^\d{4}-(0[1-9]|1[0-2])$/.test(round.month)
          && Number.isInteger(round.score) && round.score >= 0 && round.score <= 5);
      }
    } catch { /* Continue with the rounds played on this page. */ }
    return rounds;
  }

  function render() {
    const monthly = rounds.filter(round => round.month === monthSelect.value);
    const personal = monthly.map((round, index) => ({ name: `Tu ronda ${index + 1}`, score: round.score }));
    const ordered = [...personal, ...examples].sort((a, b) => b.score - a.score);
    list.replaceChildren(...ordered.slice(0, 5).map((entry, index) => {
      const row = rowTemplate.content.firstElementChild.cloneNode(true);
      row.querySelector('[data-rank]').textContent = index + 1;
      row.querySelector('[data-round]').textContent = entry.name;
      row.querySelector('[data-example]').hidden = !examples.includes(entry);
      row.querySelector('[data-points]').textContent = String(entry.score).padStart(2, '0');
      return row;
    }));
    const rank = ordered.indexOf(personal.at(-1)) + 1;
    position.textContent = rank ? `${rank}.º puesto` : '—';
  }

  function showMonth(month) {
    const months = [...new Set([month, ...rounds.map(round => round.month)])].sort().reverse();
    monthSelect.replaceChildren(...months.map(key => {
      const [year, monthNumber] = key.split('-').map(Number);
      const formatter = year === new Date().getFullYear() ? shortMonthLabel : monthLabel;
      const label = formatter.format(new Date(year, monthNumber - 1, 1));
      return new Option(label[0].toUpperCase() + label.slice(1), key);
    }));
    monthSelect.value = month;
    render();
  }

  rounds = readRounds();
  showMonth(monthKey(new Date()));
  monthSelect.addEventListener('change', render);
  return {
    add(score) {
      const latest = { month: monthKey(new Date()), score };
      rounds = [...readRounds(), latest];
      try {
        localStorage.setItem(storageKey, JSON.stringify(rounds));
      } catch {
        canStore = false;
      }
      showMonth(latest.month);
    },
  };
}
