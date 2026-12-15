const $ = (selector) => document.querySelector(selector);
const url = new URL(location.href);
const now = () => Math.floor(Date.now() / 1000);
const pad = (n) => String(n).padStart(2, '0');
const requested = Number(url.searchParams.get('inicio'));
const start =
  Number.isSafeInteger(requested) && requested > 0 && requested <= now()
    ? requested
    : now() - 42 * 60 - 13;
const kickoff = now() + 4980;

// A shared start instant keeps the simulated feed independent of browser storage.
function updateScore() {
  const seconds = Math.min(3600, now() - start);
  const home = Math.floor((seconds * 31) / 3600);
  const away = Math.floor((seconds * 27) / 3600);
  $('#goals').textContent = home + ' – ' + away;
  $('#period').textContent =
    seconds >= 3600 ? 'Final' : seconds < 1800 ? '1ª parte' : '2ª parte';
  $('#clock').textContent =
    pad(Math.floor(seconds / 60)) + ':' + pad(seconds % 60);
}

function tick() {
  if (!$('#score').hidden) updateScore();
  if (document.body.dataset.state === 'prepartido') {
    const left = Math.max(0, kickoff - now());
    $('#countdown').textContent = [
      Math.floor(left / 3600),
      Math.floor(left / 60) % 60,
      left % 60,
    ]
      .map(pad)
      .join(':');
  }
}

const motion = matchMedia('(prefers-reduced-motion: reduce)');
let paused = motion.matches;
let state;
let keeper;
let simulation = false;
let ballFrame;
const seenKey = 'bmpozuelo.experiencia.demo.victoria.v1';
let expires = 0;
try {
  expires = Number(localStorage.getItem(seenKey));
} catch {}

function celebrate(reset = false) {
  if (!reset && expires > Date.now()) return;
  expires = Date.now() + 72 * 3600000;
  try {
    localStorage.setItem(seenKey, String(expires));
  } catch {}
  entrance();
}

function entrance() {
  const main = $('main');
  if (paused) return;
  main.classList.remove('enter');
  void main.offsetWidth;
  main.classList.add('enter');
  if (state === 'victoria') {
    for (const piece of document.querySelectorAll('#burst i')) {
      const direction = Math.random() * Math.PI * 2;
      const x = Math.cos(direction) * 65;
      const y = Math.sin(direction) * 58;
      piece.animate(
        [
          { transform: 'translate(0,0)', opacity: 0 },
          {
            transform: `translate(${x / 2}vw,${y / 2}vh) rotate(190deg)`,
            opacity: 1,
            offset: 0.28,
          },
          {
            transform: `translate(${x}vw,${y + 28}vh) rotate(710deg)`,
            opacity: 0,
          },
        ],
        { duration: 1800, delay: 480, easing: 'ease-out', fill: 'none' },
      );
    }
  }
}

function effects(stop) {
  paused = stop;
  document.body.classList.toggle('still', stop);
  $('#motion').textContent = stop ? 'Activar efectos' : 'Pausar efectos';
  $('#motion').disabled = motion.matches;
  $('#replay').disabled = stop;
  if (stop) $('main').classList.remove('enter');
  if (keeper) {
    if (stop || !simulation) keeper.move(0, false);
    else keeper.reset();
  }
  ballFrame?.();
}

async function setupBall() {
  const canvas = $('.ball canvas');
  const gl = canvas.getContext('webgl2', { alpha: true, antialias: true });
  if (!gl) return;
  const map = new Image();
  map.src = canvas.dataset.map;
  const [module] = await Promise.all([
    import(canvas.dataset.renderer),
    map.decode(),
  ]);
  const draw = module.renderer(gl, map);
  let frame,
    last = 0;
  function paint(time) {
    if (paused || state !== 'prepartido' || document.hidden) return;
    if (time - last > 32) {
      const angle = time / 5600;
      draw(
        [
          {
            x: 150,
            y: 150,
            z: 0,
            gold: false,
            q: [0, Math.sin(angle), 0, Math.cos(angle)],
          },
        ],
        300,
        300,
        144,
        1200,
      );
      canvas.hidden = false;
      $('.ball img').hidden = true;
      last = time;
    }
    frame = requestAnimationFrame(paint);
  }
  ballFrame = () => {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(paint);
  };
  canvas.onwebglcontextlost = () => {
    cancelAnimationFrame(frame);
    ballFrame = null;
    canvas.hidden = true;
    $('.ball img').hidden = false;
  };
  document.addEventListener('visibilitychange', () => ballFrame?.());
  ballFrame();
}

const player = $('.player');
async function play() {
  if (player.dataset.video) {
    const iframe = document.createElement('iframe');
    iframe.title = 'Retransmisión en YouTube';
    iframe.allowFullscreen = true;
    iframe.src =
      'https://www.youtube-nocookie.com/embed/' + player.dataset.video;
    player.append(iframe);
    return;
  }
  simulation = !simulation;
  player.classList.toggle('playing', simulation);
  $('#play').textContent = simulation
    ? 'Ⅱ Pausar simulación'
    : '▶ Reproducir simulación';
  if (keeper === undefined) {
    keeper = null;
    const canvas = $('.spartan');
    try {
      const module = await import(canvas.dataset.module);
      keeper = await module.createKeeper(player, motion);
    } catch {
      /* The court and ball remain usable without WebGL2. */
    }
  }
  effects(paused);
}

let ballStarted = false;
function select(next) {
  state = next;
  document.body.dataset.state = state;
  $('#burst').getAnimations({ subtree: true }).forEach((effect) => effect.cancel());
  $('main').classList.remove('enter');
  for (const button of document.querySelectorAll('nav button')) {
    const active = button.dataset.state === state;
    button.setAttribute('aria-pressed', active);
    $('#' + button.dataset.state).hidden = !active;
  }
  $('#score').hidden = state !== 'directo';
  $('#reset').hidden = state !== 'victoria';
  if (state !== 'directo') $('iframe')?.remove();
  if (state === 'prepartido' && !ballStarted && !motion.matches) {
    ballStarted = true;
    setupBall().catch(() => {}); // Keep the Blender render as fallback.
  }
  url.searchParams.set('estado', state);
  history.replaceState(null, '', url);
  tick();
  if (state === 'victoria') celebrate();
  else entrance();
  effects(paused);
}

if (document.body.classList.contains('overlay')) {
  $('#score').hidden = false;
  tick();
} else {
  for (let i = 0; i < 54; i++) {
    const fleck = document.createElement('i');
    fleck.style.cssText = `left:${Math.random() * 100}%;animation-delay:-${Math.random() * 10}s;animation-duration:${4 + Math.random() * 6}s`;
    $('#dust').append(fleck);
    $('#burst').append(document.createElement('i'));
  }
  const link = $('#directo a');
  link.href += '&inicio=' + start;
  link.onclick = (event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    const popup = window.open(
      link.href,
      'bmDemoScore',
      'popup,width=460,height=130',
    );
    if (popup) event.preventDefault();
  };
  $('#play').onclick = play;
  $('#motion').onclick = () => effects(!paused);
  motion.onchange = () => effects(motion.matches);
  $('#reset').onclick = () => celebrate(true);
  $('#replay').onclick = entrance;
  for (const button of document.querySelectorAll('nav button')) {
    button.onclick = () => select(button.dataset.state);
  }
  const initial = url.searchParams.get('estado');
  select(['directo', 'victoria'].includes(initial) ? initial : 'prepartido');
}
setInterval(tick, 1000);
