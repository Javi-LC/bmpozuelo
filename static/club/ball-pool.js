const pool = document.querySelector("#piscina");
let canvas = pool.querySelector("canvas");
let ctx, render3D, camera, depth;
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const balls = [];
let width, height, radius, frame, last, remaining, visible = false;
let sprites;

function draw() {
  if (render3D) return render3D(balls, width, height, radius, camera);
  ctx.clearRect(0, 0, width, height);
  for (const b of balls) {
    ctx.save();
    ctx.translate(b.x, b.y);
    ctx.rotate(b.angle);
    const size = radius * 2.1;
    ctx.drawImage(sprites[Number(b.gold)], -size / 2, -size / 2, size, size);
    ctx.restore();
  }
}

function resize() {
  width = canvas.clientWidth;
  height = canvas.clientHeight;
  const scale = Math.min(devicePixelRatio, 2, 2560 / width);
  canvas.width = width * scale;
  canvas.height = height * scale;
  ctx?.setTransform(scale, 0, 0, scale, 0, 0);
  const columns = Math.max(4, Math.min(19, Math.round(width / Math.min(108, width / 6))));
  radius = Math.min(width / (2 * columns + 1), height / 7.6);
  camera = Math.max(width * .95, height * 1.65);
  depth = render3D ? radius * 1.35 : 0;
  balls.length = 0;
  for (let row = 0; row < (render3D ? 5 : 3); row++) {
    for (let i = 0; i < columns; i++) {
      const gold = row === 2 && i === Math.floor(columns * .6);
      const angle = gold ? 0 : Math.random() * Math.PI;
      const layer = render3D ? Math.floor(row / 2) : row;
      balls.push({
        z: render3D ? (row % 2 ? -depth : depth) : 0, vz: 0,
        q: [0, 0, Math.sin(angle), Math.cos(angle)],
        x: width / 2 + (2 * i + 1 - columns + (layer % 2 - .5)) * radius,
        y: height - radius * (1.45 + layer * Math.sqrt(3)),
        vx: 0, vy: 0, angle: gold ? 0 : Math.random() * 6.28, gold,
      });
    }
  }
  draw();
}

function step(dt) {
  const diameter = radius * 2;
  for (const b of balls) {
    b.vy += 1500 * dt;
    b.x += b.vx * dt;
    b.y += b.vy * dt;
    b.z += b.vz * dt;
    b.vz *= .987;
    if (render3D) {
      // Integrate angular velocity as a unit quaternion.
      const k = dt / (2 * radius);
      const u = (b.vz + b.vy * .32) * k, v = b.vx * k * .65, w = -b.vx * k;
      const [x,y,z,t] = b.q;
      const length = Math.sqrt(1 + u*u + v*v + w*w);
      b.q[0] = (x + u*t + v*z - w*y) / length;
      b.q[1] = (y + v*t + w*x - u*z) / length;
      b.q[2] = (z + w*t + u*y - v*x) / length;
      b.q[3] = (t - u*x - v*y - w*z) / length;
    }
    b.angle += b.vx * dt / radius;
    b.vx *= .994;
  }
  // Separate equal-mass spheres, then exchange their approaching normal velocity.
  for (let pass = 0; pass < 4; pass++) {
    balls.forEach((a, i) => {
      for (let j = i + 1; j < balls.length; j++) {
        const b = balls[j];
        const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
        const squared = dx * dx + dy * dy + dz * dz;
        if (squared >= diameter * diameter) continue;
        const distance = Math.sqrt(squared);
        const nx = distance ? dx / distance : 1, ny = distance ? dy / distance : 0;
        const nz = distance ? dz / distance : 0;
        const shift = (diameter - distance) / 2;
        a.x -= shift * nx;
        a.y -= shift * ny;
        b.x += shift * nx;
        b.y += shift * ny;
        a.z -= shift * nz;
        b.z += shift * nz;
        const impulse = Math.min(0, (b.vx - a.vx) * nx + (b.vy - a.vy) * ny + (b.vz - a.vz) * nz) * .78;
        a.vx += impulse * nx;
        a.vy += impulse * ny;
        b.vx -= impulse * nx;
        b.vy -= impulse * ny;
        a.vz += impulse * nz;
        b.vz -= impulse * nz;
      }
    });
    for (const b of balls) {
      if (Math.abs(b.z) > depth) {
        b.z = Math.sign(b.z) * depth;
        b.vz *= -.55;
      }
      if (b.x < radius || b.x > width - radius) {
        b.x = Math.min(width - radius, Math.max(radius, b.x));
        b.vx = (b.x === radius ? 1 : -1) * Math.abs(b.vx) * .68;
      }
      if (b.y < radius || b.y > height - radius) {
        b.y = Math.min(height - radius, Math.max(radius, b.y));
        b.vy = (b.y === radius ? 1 : -.54) * Math.abs(b.vy);
      }
    }
  }
}

function animate(now) {
  frame = 0;
  if (!visible || reduced.matches) return;
  const elapsed = Math.min(.04, Math.max(0, now - last) / 1000);
  last = now;
  const steps = Math.ceil(elapsed * 120);
  for (let i = 0; i < steps; i++) step(elapsed / steps);
  draw();
  remaining -= elapsed;
  if (remaining > 0) frame = requestAnimationFrame(animate);
}

function wake() {
  remaining = 3.2;
  if (!frame && visible && !reduced.matches) {
    last = performance.now();
    frame = requestAnimationFrame(animate);
  }
}

function launch() {
  if (reduced.matches) {
    const gold = balls.find(b => b.gold);
    const choices = balls.filter(b => !b.gold && b.z >= 0);
    const target = choices[Math.floor(Math.random() * choices.length)];
    gold.gold = false;
    target.gold = true;
    draw();
    return;
  }
  for (const b of balls) {
    b.vz = render3D ? (Math.random() - .5) * 650 : 0;
    b.vx = (Math.random() - .5) * 780;
    b.vy = -Math.sqrt(3000 * height) * (.58 + Math.random() * .52);
  }
  wake();
}

function push(event) {
  const down = event.type === "pointerdown";
  if (!down && (reduced.matches || event.pointerType === "touch" && !event.buttons)) return;
  const {left, top} = canvas.getBoundingClientRect();
  const x = event.clientX - left, y = event.clientY - top;
  // Project the pointer back onto each depth plane, nearest first.
  let nearest = null, front = -Infinity;
  for (const b of balls) {
    const w = 1 - b.z / camera;
    const dx = b.x - width/2 - (x - width/2)*w;
    const dy = b.y - height/2 - (y - height/2)*w;
    const distance = Math.hypot(dx, dy);
    if (distance > radius * (down ? 1.3 : 1.55)) continue;
    const surface = Math.sqrt(Math.max(0, radius * radius - distance * distance));
    const score = b.z + surface - (distance > radius ? radius * 4 : 0);
    if (score > front) {
      nearest = {b, dx, distance};
      front = score;
    }
  }
  if (!nearest) return;
  const {b, dx, distance} = nearest;
  if (down && b.gold) return launch();
  if (reduced.matches) return;
  const power = down ? 790 : 480;
  // Keep the bonus ball within reach while the pointer approaches it.
  if (!b.gold || event.buttons) {
    if (render3D) b.vz = b.z > 0 ? -310 : 310;
    b.vx = power * dx / Math.max(distance, 1);
    b.vy = -power;
  }
  for (const other of balls) {
    if (other === b || other.gold) continue;
    const gap = Math.hypot(other.x - b.x, other.y - b.y, other.z - b.z);
    const force = power * Math.max(0, 1 - gap / (radius * 3.6));
    if (!force) continue;
    other.vx = Math.sign(other.x - b.x) * force;
    other.vy = Math.min(other.vy, -force);
  }
  wake();
}

async function load(src) {
  const image = new Image();
  image.src = src;
  await image.decode();
  return image;
}

async function start() {
  const gl = canvas.getContext("webgl2", {alpha:true, antialias:true});
  if (gl) {
    try {
      const url = document.querySelector("script[data-renderer]").dataset.renderer;
      const [module, map] = await Promise.all([import(url), load(canvas.dataset.panels)]);
      render3D = module.renderer(gl, map);
      canvas.addEventListener("webglcontextlost", e => e.preventDefault());
      canvas.addEventListener("webglcontextrestored", () => {
        render3D = module.renderer(gl, map);
        draw();
      });
    } catch (error) {
      console.warn("Piscina sin WebGL", error);
      const next = canvas.cloneNode();
      canvas.replaceWith(next);
      canvas = next;
    }
  }
  if (!render3D) {
    ctx = canvas.getContext("2d");
    sprites = await Promise.all([canvas.dataset.ball, canvas.dataset.gold].map(load));
  }
  pool.hidden = false;
  resize();
  if (location.hash === "#piscina") pool.scrollIntoView({behavior:"instant"});
  new ResizeObserver(resize).observe(canvas);
  const button = pool.querySelector("button");
  const hint = pool.querySelector("p");
  const original = [button.innerHTML, hint.textContent];
  function motion() {
    if (reduced.matches) {
      button.textContent = "Mezclar";
      hint.textContent = "Encuentra el balÃ³n dorado y tÃ³calo para cambiarlo de sitio.";
      resize();
    } else {
      button.innerHTML = original[0];
      hint.textContent = original[1];
    }
  }
  motion();
  reduced.addEventListener("change", motion);
  button.addEventListener("click", launch);
  canvas.addEventListener("pointermove", push);
  canvas.addEventListener("pointerdown", push);
  let entered = false;
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (!visible) return;
    if (!entered && !reduced.matches) launch();
    else if (remaining > 0) wake();
    entered = true;
  }).observe(canvas);
}

if (window.ResizeObserver && window.IntersectionObserver) {
  // Only allocate the GPU resources near the end of the page.
  const lazy = new IntersectionObserver(([entry]) => {
    if (entry.isIntersecting) init();
  }, {rootMargin: "700px"});
  function init() {
    lazy.disconnect();
    window.removeEventListener("hashchange", checkLink);
    start().catch(() => { pool.hidden = true; });
  }
  function checkLink() {
    if (location.hash === "#piscina") init();
  }
  lazy.observe(document.querySelector("footer") || pool.parentElement);
  window.addEventListener("hashchange", checkLink);
  checkLink();
}
