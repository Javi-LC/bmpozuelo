// Perspective renderer for the indoor court and a lit, rotating leather sphere.
const TAU = Math.PI * 2;
const camera = { y: 1.4, z: -3.2 };
const postSize = 0.085;
const ivory = [237, 237, 220];
const green = [47, 113, 56];
const initialAngle = 0.68;

function random(a, b) {
  const value = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return value - Math.floor(value);
}

function normalize(vector) {
  const length = Math.hypot(...vector);
  return vector.map(component => component / length);
}

function leatherPanels() {
  const phi = (1 + Math.sqrt(5)) / 2;
  const vertices = [-1, 1].flatMap(a => [-phi, phi].flatMap(b =>
    [[0, a, b], [a, b, 0], [b, 0, a]].map(normalize),
  ));
  const centers = [...vertices];
  // The vertices and face centres of an icosahedron form 32 stitched panels.
  const adjacent = (a, b) => a.reduce((sum, component, i) => sum + component * b[i], 0) > 0.4;
  vertices.forEach((a, i) => vertices.slice(i + 1).forEach((b, j) => {
    if (!adjacent(a, b)) return;
    for (const c of vertices.slice(i + j + 2)) {
      if (adjacent(a, c) && adjacent(b, c)) {
        centers.push(normalize(a.map((value, k) => value + b[k] + c[k])));
      }
    }
  }));
  return centers.map((normal, index) => {
    const [x, y, z] = normal;
    const right = Math.abs(y) > 0.999 ? [1, 0, 0] : normalize([z, 0, -x]);
    const up = [-y * right[2], z * right[0] - x * right[2], y * right[0]];
    return { normal, right, up, index };
  });
}

function dot(vector, x, y, z) {
  return vector[0] * x + vector[1] * y + vector[2] * z;
}

function greenPrint(panel, x, y, z) {
  // Triangle clusters sit on the panel surface and rotate with the ball.
  const u = dot(panel.right, x, y, z);
  const v = dot(panel.up, x, y, z);
  if ((panel.index % 6 === 0 || panel.index % 6 === 4) || v < -0.07 - Math.abs(u) * 0.65) {
    return false;
  }
  const row = Math.floor(v * 10);
  const column = u * 10 + (row & 1) * 0.5;
  const cell = Math.floor(column);
  const seed = random(cell + panel.index * 3, row);
  const localX = column - cell - 0.5;
  const localY = v * 10 - row;
  const spread = (cell + row) % 2 ? localY : 1 - localY;
  return seed > 0.22 && localY > 0.13 && localY < 0.90
    && Math.abs(localX) < spread * (0.25 + seed * 0.24);
}

function ballMarkings(width, height) {
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext('2d');
  const front = (0.75 - initialAngle / TAU) * width;
  for (const x of [front, front - width / 2]) {
    ctx.fillStyle = '#171a18';
    ctx.font = 'bold 16px Georgia, serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.save();
    ctx.translate(x, 0);
    ctx.scale(-1, 1);
    ctx.fillText('Joma', 0, height * 0.49);
    ctx.restore();
    ctx.fillStyle = '#367237';
    ctx.beginPath();
    ctx.ellipse(x, height * 0.62, 9.5, 9, 0, 0, TAU);
    ctx.fill();
    ctx.strokeStyle = '#d8e6bf';
    ctx.lineWidth = 0.6;
    ctx.beginPath();
    ctx.ellipse(x, height * 0.62, 7.3, 6.8, 0, 0, TAU);
    ctx.stroke();
  }
  return ctx.getImageData(0, 0, width, height).data;
}

function createLeather() {
  const width = 256;
  const height = 128;
  const rgb = new Uint8ClampedArray(width * height * 3);
  const panels = leatherPanels();
  const markings = ballMarkings(width, height);
  for (let y = 0; y < height; y += 1) {
    const latitude = (y + 0.5) / height * Math.PI;
    const v = Math.cos(latitude);
    for (let x = 0; x < width; x += 1) {
      const longitude = (x + 0.5) / width * TAU - Math.PI;
      const u = Math.cos(longitude) * Math.sin(latitude);
      const w = Math.sin(longitude) * Math.sin(latitude);
      let first = -2;
      let second = -2;
      let index = 0;
      panels.forEach(({ normal }, i) => {
        const distance = dot(normal, u, v, w);
        if (distance > first) {
          second = first;
          first = distance;
          index = i;
        } else if (distance > second) {
          second = distance;
        }
      });
      const seam = first - second;
      const grain = (random(x, y) - 0.5) * 23 + (random(x >> 2, y >> 2) - 0.5) * 14;
      const color = greenPrint(panels[index], u, v, w) ? green : ivory;
      const offset = y * width + x;
      const ink = markings[offset * 4 + 3] / 255;
      const crease = Math.max(0, 1 - seam / 0.018) * 0.37;
      color.forEach((component, k) => {
        const printed = component * (1 - ink) + markings[offset * 4 + k] * ink;
        rgb[offset * 3 + k] = printed * (1 - crease) + grain;
      });
    }
  }
  return { width, height, rgb };
}

function spherePainter() {
  const texture = createLeather();
  const sprite = document.createElement('canvas');
  const size = 96;
  sprite.width = sprite.height = size;
  const surface = sprite.getContext('2d');
  const pixels = surface.createImageData(size, size);
  const normals = [];
  for (let y = 0; y < size; y += 1) {
    for (let x = 0; x < size; x += 1) {
      const nx = (x + 0.5) * 2 / size - 1;
      const ny = 1 - (y + 0.5) * 2 / size;
      const depth = 1 - nx * nx - ny * ny;
      if (depth <= 0) continue;
      const nz = Math.sqrt(depth);
      const light = 0.43 + 0.66 * Math.max(0, -nx * 0.43 + ny * 0.72 + nz * 0.54);
      const sheen = Math.max(0, -nx * 0.24 + ny * 0.39 + nz * 0.89) ** 35 * 35;
      const pixel = (y * size + x) * 4;
      pixels.data[pixel + 3] = Math.min(255, depth * 6800);
      normals.push({ nx, ny, nz, light, sheen, pixel });
    }
  }

  return (ctx, x, y, diameter, angle) => {
    const cos = Math.cos(angle + initialAngle);
    const sin = Math.sin(angle + initialAngle);
    for (const { nx, ny, nz, light, sheen, pixel } of normals) {
      // Rotate the sampling point around a tilted spin axis; lighting stays in world space.
      const u = nx * 0.83 - ny * 0.56;
      const v = nx * 0.56 + ny * 0.83;
      const tx = Math.floor((Math.atan2(nz * cos - u * sin, u * cos + nz * sin) / TAU + 0.5)
        * texture.width) % texture.width;
      const ty = Math.min(texture.height - 1, Math.floor(Math.acos(v) / Math.PI * texture.height));
      const offset = (ty * texture.width + tx) * 3;
      for (let channel = 0; channel < 3; channel += 1) {
        pixels.data[pixel + channel] = texture.rgb[offset + channel] * light + sheen;
      }
    }
    surface.putImageData(pixels, 0, 0);
    ctx.drawImage(sprite, x - diameter / 2, y - diameter / 2, diameter, diameter);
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

  const paintBall = spherePainter();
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
    const rgba = '#c9d6d75c';
    const rear = (x, y) => {
      const offset = ripple
        ? ripple.amplitude * Math.exp(-5 * ((x - ripple.x) ** 2 + (y - ripple.y) ** 2))
        : 0;
      return [x, y, back + offset];
    };

    scene.drawImage(room, 0, 0, width, height);
    fill(scene, [[-half, 0, front], [half, 0, front], [half + 0.15, 0, back + 0.18],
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
    if (frame.impact && !frame.saved && age < 0.90) paintCelebration(frame.impact, age);
    const [sx, sy, scale] = project(x, y, z);
    const [, floorY] = project(x, 0, z);
    const size = scale * radius;
    animation.fillStyle = `rgb(22 11 14 / ${Math.max(0.13, 0.52 - y * 0.2)})`;
    animation.beginPath();
    animation.ellipse(sx + size * 0.18, floorY, size * (1.1 + y * 0.35), size * 0.24, 0, 0, TAU);
    animation.fill();
    paintBall(animation, sx, sy, size * 2, frame.angle);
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
    const goalScale = Math.min(width * 0.8 / 3.2, height * 0.65 / 2.08);
    focal = goalScale * (goal.front - camera.z);
    horizon = height * 0.39 - (camera.y - goal.height / 2) * goalScale;
    const [left, top] = project(-goal.halfWidth, goal.height, goal.front);
    stage.style.setProperty('--goal-left', `${left}px`);
    stage.style.setProperty('--goal-top', `${top}px`);
    stage.style.setProperty('--goal-height', `${goalScale * goal.height}px`);
    stage.style.setProperty('--keeper-step', `${goalScale * lanes.right}px`);
    paintRoom();
    paintGoal(null);
    draw();
  }

  new ResizeObserver(resize).observe(stage);
  resize();
  return { draw };
}
