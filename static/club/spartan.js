const vertex = `#version 300 es
layout(location=0) in vec3 point;
layout(location=1) in float material;
layout(location=2) in float joint;
uniform mat4 bones[14];
out vec3 position;
flat out int surface;
void main(){
  position=(bones[int(joint)]*vec4(point*.001,1.)).xyz;
  surface=int(material);
  gl_Position=vec4(position.x*.5,(position.y-1.08)/1.2,-position.z,1.);
}`;

const fragment = `#version 300 es
precision highp float;
in vec3 position;
flat in int surface;
out vec4 color;
const vec3 colors[8]=vec3[](
  vec3(.09,.11,.17),vec3(1.,.68,.19),vec3(.89,.035,.12),vec3(1.,.97,.87),
  vec3(.43,.16,.07),vec3(.53,.02,.1),vec3(.025,.035,.08),vec3(1.,1.,.8)
);
void main(){
  vec3 n=normalize(cross(dFdx(position),dFdy(position)));
  vec3 light=normalize(vec3(-.6,.85,.58));
  float spec=pow(max(0.,dot(n,normalize(light+vec3(0,0,1)))),22.);
  vec3 c=colors[surface]*(.63+.48*dot(n,light));
  c+=spec*(surface==1?.88:.13)+vec3(.43,.52,.7)*pow(1.-abs(n.z),3.);
  color=vec4(surface==7 ? colors[7] : c,1.);
}`;

// Blender export: count, then 8 bytes per vertex (mm xyz, material, joint), then triangle indices.
function mesh(gl, data) {
  const count = new DataView(data).getUint32(0, true);
  const bytes = new Uint8Array(data, 4, count * 8);
  const triangles = new Uint16Array(data, 4 + bytes.length);
  const points = new Uint8Array(bytes.length * 2);
  points.set(bytes);
  points.set(bytes, bytes.length);
  const indices = [...triangles];
  // Mirror the six limb joints, sharing the torso and helmet.
  for (let i = 0; i < count; i++) {
    const k = bytes.length + i * 8 + 7;
    if (points[k] >= 2) points[k] += 6;
  }
  for (const i of triangles) if (bytes[i * 8 + 7] >= 2) indices.push(i + count);
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, points, gl.STATIC_DRAW);
  gl.vertexAttribPointer(0, 3, gl.SHORT, false, 8, 0);
  gl.vertexAttribPointer(1, 1, gl.UNSIGNED_BYTE, false, 8, 6);
  gl.vertexAttribPointer(2, 1, gl.UNSIGNED_BYTE, false, 8, 7);
  for (let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);
  gl.enable(gl.DEPTH_TEST);
  const location = gl.getUniformLocation(program, 'bones');
  return bones => {
    gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniformMatrix4fv(location, false, bones);
    gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
  };
}

const mix = (a, b, t) => a + (b - a) * t;
function ease(time, start, end) {
  const t = Math.max(0, Math.min(1, (time - start) / (end - start)));
  return t * t * (3 - 2 * t);
}

function pose(bones, time, hint, shot) {
  // Local -Y runs down each bone. Rotate in the court plane, then turn the helmet.
  function joint(id, x, y, z, angle = 0, stretch = 1, yaw = 0, mirror = 1) {
    const c = Math.cos(angle), s = Math.sin(angle), u = Math.cos(yaw), v = Math.sin(yaw);
    bones.set([c*u*mirror,s*u*mirror,-v*mirror,0, -s*stretch,c*stretch,0,0,
      c*v,s*v,u,0, x,y,z,1], id * 16);
  }
  // Solve the elbow or knee from two equal-length segments and a target.
  function limb(id, x, y, tx, ty, length, bend, z) {
    const dx = tx - x, dy = ty - y;
    const d = Math.max(.001, Math.hypot(dx, dy));
    const offset = bend * Math.sqrt(Math.max(0, length*length - d*d/4)) / d;
    const mx = dx/2 - dy*offset, my = dy/2 + dx*offset;
    const stretch = Math.max(1, d/(2*length));
    joint(id, x, y, z, Math.atan2(mx,-my), stretch);
    joint(id+1, x+mx, y+my, z+.025, Math.atan2(dx-mx,my-dy), stretch);
  }

  const t = shot?.age ?? 0;
  const direction = shot?.direction ?? 0;
  const reach = ease(t,.09,.49) * (1-ease(t,.66,1.32));
  const push = ease(t,0,.13) * (1-ease(t,.13,.32));
  const land = ease(t,.55,.81) * (1-ease(t,.81,1.26));
  const recoil = shot?.saved ? Math.sin(Math.max(0,t-.507)*22)*Math.exp(-Math.max(0,t-.507)*8) : 0;
  const sway = .045*Math.sin(time*3.8) + hint*.095;
  const x = mix(sway,direction*.41,reach);
  const y = .69 + .024*Math.sin(time*6) - .085*push + .086*reach - .14*land;
  const lean = -.11*sway - direction*(.29*reach + .11*recoil);
  const chestX = x - Math.sin(lean)*.37;
  const chestY = y + Math.cos(lean)*.37;
  joint(0,x,y,0,lean);
  joint(1,x-Math.sin(lean)*.672,y+Math.cos(lean)*.672,.024,lean*.64,1,
    .18*hint*(1-reach)+.32*direction*reach+.055*Math.sin(time*2.7));
  for (const side of [-1,1]) {
    const id = side === 1 ? 2 : 8;
    const lead = side === direction;
    const shoulderX = chestX + side*.207;
    const shoulderY = chestY + side*.207*Math.sin(lean);
    const handX = mix(shoulderX + side*.41, direction ? (lead ? direction*1.04 : x+side*.36) : side*.105, reach);
    const handY = mix(1.34 + side*.065*Math.sin(time*4.3) - .15*push - .24*land,
      direction ? (lead ? 1.21 : 1.53) : 1.37, reach) - .105*recoil;
    limb(id,shoulderX,shoulderY,handX,handY,.268,-side,.09);
    joint(id+2,handX,handY,.31,Math.PI-side*(.25+.35*reach),1,0,side);
    const footX = mix(side*.32, side*(lead ? .96 : .18),reach);
    const footY = .092 + reach*(lead ? .21 : .025);
    limb(id+3,x+side*.115,y,footX,footY,.33,side,-.035);
    joint(id+5,footX,footY,.015,side*.26*reach,1,side*.39);
  }
}

export async function createKeeper(game, motion) {
  const court = game.querySelector('.throw-court');
  const canvas = court.querySelector('.spartan');
  const toggle = game.querySelector('[data-switch-keeper]');
  const gl = canvas.getContext('webgl2', {alpha:true, antialias:true});
  if (!gl) return null;
  const response = await fetch(canvas.dataset.model);
  if (!response.ok) return null;
  const render = mesh(gl, await response.arrayBuffer());
  const bones = new Float32Array(14 * 16);
  let frame, visible = false, active = true, shot, last = 0;
  const lane = value => value === 'left' ? -1 : value === 'right' ? 1 : 0;
  function paint(now) {
    pose(bones, motion.matches ? 0 : now/1000, lane(court.dataset.hint), shot);
    render(bones);
  }
  function tick(now) {
    frame = 0;
    if (!active || !visible || motion.matches || shot) return;
    if (now-last >= 32) {
      paint(now);
      last = now;
    }
    frame = requestAnimationFrame(tick);
  }
  function refresh() {
    cancelAnimationFrame(frame);
    if (!visible || !active) return;
    paint(performance.now());
    if (!motion.matches && !shot) frame = requestAnimationFrame(tick);
  }
  function select() {
    game.classList.toggle('has-spartan', active);
    const alternative = game.querySelector('[data-keeper-portrait]') ? 'Usar porteras del club' : 'Usar silueta';
    toggle.textContent = active ? alternative : 'Usar espartano 3D';
    refresh();
  }
  canvas.addEventListener('webglcontextlost', () => {
    active = false;
    select();
    toggle.hidden = true;
  });
  toggle.hidden = false;
  toggle.addEventListener('click', () => { active = !active; select(); });
  motion.addEventListener('change', refresh);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; refresh(); }).observe(court);
  select();
  return {
    move(age, saved) {
      shot = {age, saved, direction: lane(court.dataset.keeper)};
      if (active && visible) paint(performance.now());
    },
    reset() { shot = null; refresh(); },
  };
}
