// Perspective renderer for the indoor court and a lit, rotating leather sphere.
const TAU = Math.PI * 2;
const camera = { y: 1.4, z: -3.2 };
const postSize = 0.085;
function random(a, b) {
  const value = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return value - Math.floor(value);
}

async function loadImage(src) {
  const image = new Image();
  image.src = src;
  await image.decode();
  return image;
}

// Reuse the pool mesh on a small transparent surface above the keeper.
async function spherePainter(stage) {
  const surface = document.createElement('canvas');
  surface.width = surface.height = 192;
  const gl = surface.getContext('webgl2', { alpha: true, antialias: true });
  if (!gl) return null;
  const [module, panels] = await Promise.all([
    import(stage.dataset.sphere), loadImage(stage.dataset.panels),
  ]);
  let render = module.renderer(gl, panels);
  surface.addEventListener('webglcontextlost', event => event.preventDefault());
  surface.addEventListener('webglcontextrestored', () => { render = module.renderer(gl, panels); });
  return angle => {
    if (gl.isContextLost()) return null;
    const spin = Math.sin(angle / 2);
    const q = [spin * .48, spin * .8, spin * .36, Math.cos(angle / 2)];
    render([{ x: 96, y: 96, z: 0, q, gold: false }], 192, 192, 94, 1800);
    return surface;
  };
}

export function createCourt(stage, { goal, launch, radius, lanes }) {
  const world = stage.querySelector('.throw-world');
  const motion = stage.querySelector('.throw-flight');
  const room = document.createElement('canvas');
  const backdrop = room.getContext('2d');
  const scene = world.getContext('2d');
  const animation = motion.getContext('2d');
  if (!backdrop || !scene || !animation) return null;

  let arena, ball, sphere;
  const sparks = Array.from({ length: 44 }, (_, index) => {
    const side = index < 24 ? 0 : (index % 2 ? -1 : 1);
    return {
      side,
      vx: side ? -side * (0.25 + 2.8 * random(index, 2)) : 5.2 * (random(index, 2) - 0.5),
      vy: 0.55 + (side ? 2.5 : 3.8) * random(index, 5),
      vz: 0.45 + 4.1 * random(index, 8),
      spin: 3 + random(index, 12) * 11,
      size: 0.013 + random(index, 7) * 0.037,
      color: ['#ffda88', '#fff1cb', '#ef4160', '#ce2949'][index % 4],
    };
  });
  let width;
  let height;
  let focal;
  let horizon;
  let frame = { position: launch, angle: 0 };
  let lastRipple = false;

  function project(x, y, z) {
    const scale = focal / (z - camera.z);
    return [width / 2 + x * scale, horizon + (camera.y - y) * scale, scale];
  }

  function path(ctx, points) {
    ctx.beginPath();
    points.forEach((point, index) => {
      const [x, y] = project(...point);
      if (index === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
  }

  function fill(ctx, points, color) {
    path(ctx, points);
    ctx.fillStyle = color;
    ctx.fill();
  }

  function line(ctx, points, color, size = 1) {
    path(ctx, points);
    ctx.strokeStyle = color;
    ctx.lineWidth = size;
    ctx.stroke();
  }

  function paintRoom() {
    // Blender camera at (0, -3.2, 1.4), covering 8 x 6 m at the goal line.
    if (arena) {
      const [x, y, scale] = project(-4, 3.8, goal.front);
      backdrop.drawImage(arena, x, y, 8 * scale, 6 * scale);
      // Soft bloom follows the two lighting rigs in the Blender scene.
      for (const side of [-1, 1]) {
        const [cx, cy, zoom] = project(side * 2.83, 2.73, 9.96);
        const glow = backdrop.createRadialGradient(cx, cy, 0, cx, cy, zoom * 1.24);
        glow.addColorStop(0, '#d7eaff95');
        glow.addColorStop(.38, '#95caff3d');
        glow.addColorStop(1, '#74acff00');
        backdrop.fillStyle = glow;
        backdrop.fillRect(0, 0, width, height);
      }
      return;
    }
    const depth = 11;
    const [,, floorScale] = project(0, 0, depth);
    const [, backFloor] = project(0, 0, depth);
    const wall = backdrop.createLinearGradient(0, 0, 0, backFloor);
    wall.addColorStop(0, '#101720');
    wall.addColorStop(0.61, '#272e3a');
    wall.addColorStop(1, '#161b25');
    backdrop.fillStyle = wall;
    backdrop.fillRect(0, 0, width, height);

    for (let x = -9; x <= 9; x += 0.85) {
      const color = Math.round(25 + random(x, 6) * 16);
      fill(backdrop, [[x, 0, depth], [x + 0.82, 0, depth], [x + 0.82, 1.06, depth],
        [x, 1.06, depth]], `rgb(${color + 14} ${color - 2} ${color + 1})`);
      line(backdrop, [[x, 1.1, depth], [x, 4, depth]], '#9daab51a');
    }
    line(backdrop, [[-12, 1.12, depth], [12, 1.12, depth]], '#bd6d6a55', 2);
    line(backdrop, [[-12, 2.67, depth], [12, 2.67, depth]], '#83919b36', 2);
    for (const x of [-4.3, -1.65, 1.65, 4.3]) {
      const [sx, sy] = project(x, 2.95, depth);
      const glow = backdrop.createRadialGradient(sx, sy, 0, sx, sy, floorScale * 1.12);
      glow.addColorStop(0, '#ffefce40');
      glow.addColorStop(1, '#ffefce00');
      backdrop.fillStyle = glow;
      backdrop.fillRect(sx - floorScale * 1.12, sy - floorScale * 1.12,
        floorScale * 2.24, floorScale * 2.24);
      line(backdrop, [[x - 0.39, 2.95, depth], [x + 0.39, 2.95, depth]], '#f6e8cd', 2);
    }

    for (let lane = -36; lane < 36; lane += 1) {
      const x = lane * 0.23;
      for (let board = -2; board < 8; board += 1) {
        const z = board * 1.74 + (lane % 3) * 0.52;
        const start = Math.max(-2.55, z);
        const end = Math.min(depth, z + 1.74);
        if (end <= start) continue;
        const tint = Math.round(random(lane, board) * 34);
        fill(backdrop, [[x, 0, start], [x + 0.232, 0, start], [x + 0.232, 0, end], [x, 0, end]],
          `rgb(${105 + tint} ${65 + tint} ${47 + tint})`);
        line(backdrop, [[x, 0, start], [x, 0, end]], '#331d165c', 0.65);
        line(backdrop, [[x, 0, end], [x + 0.23, 0, end]], '#3322199c', 0.8);
        const grain = x + 0.046 + random(lane + 7, board) * 0.13;
        line(backdrop, [[grain, 0, start], [grain, 0, (end + start) / 2]], '#f9d1a329', 0.6);
      }
    }

    const varnish = backdrop.createLinearGradient(0, backFloor, 0, height);
    varnish.addColorStop(0, '#edddd050');
    varnish.addColorStop(0.38, '#ffc58f13');
    varnish.addColorStop(1, '#15131d7d');
    backdrop.fillStyle = varnish;
    backdrop.fillRect(0, backFloor, width, height - backFloor);
    backdrop.save();
    backdrop.beginPath();
    backdrop.rect(0, backFloor, width, height - backFloor);
    backdrop.clip();
    for (const x of [-2.7, 0, 2.7]) {
      const [sx, sy, scale] = project(x, 0, 4.5);
      backdrop.save();
      backdrop.translate(sx, sy);
      backdrop.scale(scale * 1.12, scale * 0.46);
      const reflection = backdrop.createRadialGradient(0, 0, 0, 0, 0, 1);
      reflection.addColorStop(0, '#ffe1b141');
      reflection.addColorStop(1, '#ffe1b100');
      backdrop.fillStyle = reflection;
      backdrop.fillRect(-1, -1, 2, 2);
      backdrop.restore();
    }
    backdrop.restore();
    line(backdrop, [[-9, 0, goal.front], [9, 0, goal.front]], '#f0d7b59c', 1.6);
    const arc = Array.from({ length: 41 }, (_, i) => {
      const angle = (i - 20) / 20 * 1.08;
      return [Math.sin(angle) * 5.85, 0, goal.front - Math.cos(angle) * 5.85];
    });
    line(backdrop, arc, '#f4dac0d4', 2);
    line(backdrop, [[-0.45, 0, 0], [0.45, 0, 0]], '#fff0d6df', 3);
  }

  function paintGoal(ripple) {
    const { halfWidth, front, back, height: top } = goal;
    const half = halfWidth + postSize / 2;
    const topRail = top + postSize / 2;
    const rgba = '#e9f4ff82';
    const rear = (x, y) => {
      const offset = ripple
        ? ripple.amplitude * Math.exp(-5 * ((x - ripple.x) ** 2 + (y - ripple.y) ** 2))
        : 0;
      return [x, y, back + offset];
    };

    scene.drawImage(room, 0, 0, width, height);
    if (!arena) fill(scene, [[-half, 0, front], [half, 0, front], [half + 0.15, 0, back + 0.18],
      [-half + 0.14, 0, back + 0.18]], '#34283382');
    const [keeperX, keeperY, keeperScale] = project(0, 0, front - 0.34);
    scene.save();
    scene.translate(keeperX, keeperY);
    scene.scale(keeperScale * 0.7, keeperScale * 0.16);
    const shade = scene.createRadialGradient(0, 0, 0, 0, 0, 1);
    shade.addColorStop(0, '#120f16a8');
    shade.addColorStop(1, '#120f1600');
    scene.fillStyle = shade;
    scene.fillRect(-1, -1, 2, 2);
    scene.restore();
    fill(scene, [[-half, 0, back], [half, 0, back], [half, top, back], [-half, top, back]], '#1118214f');
    for (let i = 0; i <= 24; i += 1) {
      const x = half * (i / 12 - 1);
      const column = Array.from({ length: 13 }, (_, j) => rear(x, top * j / 12));
      line(scene, column, rgba, 0.75);
      line(scene, [[x, top, front], [x, top, back]], '#d8e6e885', 0.8);
    }
    for (let i = 0; i <= 16; i += 1) {
      const y = top * i / 16;
      const row = Array.from({ length: 17 }, (_, j) => rear(half * (j / 8 - 1), y));
      line(scene, row, rgba, 0.75);
      for (const edge of [-half, half]) {
        line(scene, [[edge, y, front], [edge, y, back]], '#c9d9db70', 0.85);
      }
    }
    for (let i = 0; i <= 7; i += 1) {
      const z = front + (back - front) * i / 7;
      line(scene, [[-half, top, z], [half, top, z]], '#d3e2e694', 0.8);
      for (const edge of [-half, half]) {
        line(scene, [[edge, 0, z], [edge, top, z]], '#bcced383', 0.85);
      }
    }

    if (arena) return;
    for (const side of [-1, 1]) {
      const x = side * half;
      line(scene, [[x, 0, back], [x, top, back], [x, top, front]], '#959e9b', 2);
      line(scene, [[x, 0, back], [x, 0, front]], '#a8a39b', 2);
      for (let i = 0; i < 9; i += 1) {
        const y0 = topRail * i / 9;
        const y1 = topRail * (i + 1) / 9;
        const inner = x - side * postSize / 2;
        const outer = x + side * postSize / 2;
        fill(scene, [[inner, y0, front], [inner, y1, front], [inner, y1, front + postSize],
          [inner, y0, front + postSize]], i % 2 ? '#7a252f' : '#aca6a0');
        fill(scene, [[inner, y0, front], [outer, y0, front], [outer, y1, front], [inner, y1, front]],
          i % 2 ? '#bd2942' : '#f7ebd8');
      }
    }
    for (let i = 0; i < 15; i += 1) {
      const x0 = (half + postSize / 2) * (2 * i / 15 - 1);
      const x1 = (half + postSize / 2) * (2 * (i + 1) / 15 - 1);
      fill(scene, [[x0, top, front], [x1, top, front], [x1, top, front + postSize],
        [x0, top, front + postSize]], i % 2 ? '#e15b60' : '#fff3de');
      fill(scene, [[x0, top, front], [x1, top, front], [x1, topRail, front], [x0, topRail, front]],
        i % 2 ? '#bd2942' : '#f7ebd8');
    }
  }

  function paintCelebration(impact, age) {
    const [x, y, scale] = project(impact.x, impact.y, goal.back);
    const bloomSize = scale * (0.18 + age * 1.65);
    const fade = Math.max(0, 1 - age / 0.90);
    const light = animation.createRadialGradient(x, y, 0, x, y, bloomSize);
    light.addColorStop(0, `rgb(255 213 155 / ${0.42 * fade ** 3})`);
    light.addColorStop(1, 'rgb(255 135 84 / 0)');
    animation.fillStyle = light;
    animation.fillRect(x - bloomSize, y - bloomSize, bloomSize * 2, bloomSize * 2);

    animation.save();
    animation.globalAlpha = fade ** 1.8;
    animation.lineWidth = Math.max(0.7, scale * 0.019 * fade);
    animation.strokeStyle = '#ffdb91';
    animation.beginPath();
    animation.ellipse(x, y, bloomSize, bloomSize * 0.79, 0, 0, TAU);
    animation.stroke();
    animation.restore();

    animation.save();
    animation.globalAlpha = fade ** 0.75;
    for (const spark of sparks) {
      const startX = spark.side ? spark.side * (goal.halfWidth + 0.08) : impact.x;
      const startY = spark.side ? goal.height - 0.28 : impact.y;
      const startZ = spark.side ? goal.front : goal.back;
      const [px, py, zoom] = project(
        startX + spark.vx * age,
        startY + spark.vy * age - 3.8 * age ** 2,
        startZ - spark.vz * age,
      );
      animation.save();
      animation.translate(px, py);
      animation.rotate(spark.spin * age);
      animation.fillStyle = spark.color;
      const size = zoom * spark.size;
      animation.fillRect(-size * 0.5, -size, size, size * 2);
      animation.restore();
    }
    animation.restore();
  }

  function paintSave(impact, age) {
    const [x, y, scale] = project(impact.x, impact.y, goal.front - .29);
    const t = Math.min(1, age / .43);
    animation.save();
    animation.translate(x, y);
    animation.globalAlpha = (1 - t) ** 2;
    animation.strokeStyle = '#fff6cc';
    animation.lineWidth = scale * .039;
    animation.beginPath();
    animation.arc(0, 0, scale * (.085 + .48 * t), 0, TAU);
    animation.stroke();
    for (let i = 0; i < 12; i++) {
      animation.rotate(TAU / 12);
      const distance = scale * (.12 + (.4 + random(i, 2) * .34) * t);
      animation.fillStyle = i % 2 ? '#fbb933' : '#fff';
      animation.fillRect(distance, 0, scale * .145, scale * .025);
    }
    animation.restore();
  }

  function draw(state = frame) {
    frame = state;
    if (!width || !height) return;
    const { x, y, z } = frame.position;
    const age = frame.impact ? frame.age - frame.impact.time : 1;
    const ripple = frame.impact && !frame.saved && age < 0.86;
    if (ripple || lastRipple) {
      paintGoal(ripple ? {
        ...frame.impact,
        amplitude: Math.sin(age * 20) * Math.exp(-age * 5.5) * 0.49,
      } : null);
    }
    lastRipple = ripple;

    animation.clearRect(0, 0, width, height);
    if (frame.impact && frame.saved && age < .43) paintSave(frame.impact, age);
    if (frame.impact && !frame.saved && age < 0.90) paintCelebration(frame.impact, age);
    const [sx, sy, scale] = project(x, y, z);
    const [, floorY] = project(x, 0, z);
    const size = scale * radius;
    animation.save();
    animation.translate(sx, Math.min(floorY, height - size * .28));
    animation.scale(size * (1.45 + y * .5), size * .31);
    const shadow = animation.createRadialGradient(0, 0, 0, 0, 0, 1);
    shadow.addColorStop(0, '#03121d99');
    shadow.addColorStop(1, '#03121d00');
    animation.fillStyle = shadow;
    animation.fillRect(-1, -1, 2, 2);
    animation.restore();
    const mesh = sphere?.(frame.angle);
    animation.save();
    animation.translate(sx, sy);
    if (!mesh) animation.rotate(frame.angle);
    if (mesh || ball) {
      animation.drawImage(mesh || ball, -size, -size, size * 2, size * 2);
    } else {
      animation.fillStyle = '#e23b46';
      animation.beginPath();
      animation.arc(0, 0, size, 0, TAU);
      animation.fill();
    }
    animation.restore();
  }

  function resize() {
    width = stage.clientWidth;
    height = stage.clientHeight;
    if (!width || !height) return;
    const pixelRatio = Math.min(devicePixelRatio || 1, 2);
    [[room, backdrop], [world, scene], [motion, animation]].forEach(([canvas, ctx]) => {
      canvas.width = Math.round(width * pixelRatio);
      canvas.height = Math.round(height * pixelRatio);
      ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    });
    // Frame the posts and the near edge of the ball with the same projection as the targets.
    const ballBottom = (camera.y - launch.y + radius) * (goal.front - camera.z) / (launch.z - camera.z);
    const goalScale = Math.min(width / 3.56, height * .88 / (goal.height + postSize - camera.y + ballBottom));
    focal = goalScale * (goal.front - camera.z);
    horizon = height / 2 + (goal.height + postSize - camera.y - ballBottom) * goalScale / 2;
    const [left, top] = project(-goal.halfWidth, goal.height, goal.front);
    stage.style.setProperty('--goal-left', `${left}px`);
    stage.style.setProperty('--goal-top', `${top}px`);
    stage.style.setProperty('--goal-height', `${goalScale * goal.height}px`);
    stage.style.setProperty('--keeper-step', `${goalScale * lanes.right}px`);
    paintRoom();
    paintGoal(null);
    draw();
  }

  const assets = new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    assets.disconnect();
    loadImage(stage.dataset.arena).then(image => {
      arena = image;
      resize();
    }).catch(() => { /* Keep the procedural court offline. */ });
    loadImage(stage.dataset.ball).then(image => {
      ball = image;
      draw();
    }).catch(() => { /* Keep the solid ball. */ });
    spherePainter(stage).then(painter => {
      sphere = painter;
      draw();
    }).catch(() => { /* Keep the Blender sprite without WebGL. */ });
  }, { rootMargin: '500px' });
  assets.observe(stage);
  new ResizeObserver(resize).observe(stage);
  resize();
  return { draw };
}
