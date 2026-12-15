// One shared sphere, instanced once per ball. World coordinates use CSS pixels.
const vertex = `#version 300 es
layout(location=0) in vec3 point;
uniform vec4 bodies[96];
uniform vec4 spins[96];
uniform int count;
uniform vec2 viewport;
uniform float radius, camera;
out vec3 normal, local;
out float shade;
flat out float gold;
void main(){
  vec4 body=bodies[gl_InstanceID], q=spins[gl_InstanceID];
  gold=body.w;
  local=point;
  vec3 n=point+2.*cross(q.xyz,cross(q.xyz,point)+q.w*point);
  vec3 p=body.xyz+radius*n;
  normal=n;
  shade=1.;
  for(int j=0;j<count;j++){
    vec3 delta=(bodies[j].xyz-p)/radius;
    float d=dot(delta,delta);
    if(d<9.) shade-=.38*max(0.,dot(n,delta))*(1./max(1.,d)-.111);
  }
  shade=max(.36,shade);
  float w=1.-p.z/camera;
  gl_Position=vec4(2.*p.xy/viewport,-p.z/(radius*6.),w);
}`;

const fragment = `#version 300 es
precision highp float;
in vec3 normal, local;
in float shade;
flat in float gold;
uniform sampler2D panels;
out vec4 color;
void main(){
  vec3 l=normalize(local);
  vec2 uv=vec2(atan(l.x,l.z)/6.2831853,asin(clamp(l.y,-1.,1.))/3.14159265)+.5;
  vec2 dx=dFdx(uv),dy=dFdy(uv);
  dx.x-=round(dx.x);
  dy.x-=round(dy.x);
  vec2 map=textureGrad(panels,uv,dx,dy).rg;
  float white=smoothstep(.64,.86,map.r);
  float ink=1.-smoothstep(.24,.43,map.r);
  // Twin red bands around the back panels leave the front wordmark clear.
  float band=abs(l.z+.33+.12*l.x);
  float stripes=(1.-smoothstep(.047,.075,band))+
      (1.-smoothstep(.012,.036,abs(band-.117)));
  vec3 base=mix(vec3(.86,.045,.116),vec3(.95,.92,.875),white*(1.-stripes));
  base=mix(base,vec3(1.,.685,.205),gold);
  base=mix(base,vec3(.105,.114,.145),ink);
  float grain=fract(sin(dot(floor(uv*vec2(780.,390.)),vec2(12.98,78.23)))*43758.5);
  vec3 n=normalize(normal+vec3(dFdx(map.g),dFdy(map.g),0.)*.16);
  vec3 light=normalize(vec3(-.55,.76,.55));
  float diffuse=.62+.385*dot(n,light);
  float gloss=pow(max(0.,dot(n,normalize(light+vec3(0,0,1)))),mix(20.,50.,gold));
  vec3 rim=vec3(.85,.89,1.)*pow(1.-abs(n.z),3.)*.45;
  vec3 lit=base*(diffuse+.07*(grain-.5)) + rim + gloss*mix(.19,.95,gold);
  lit+=vec3(.23,.026,.045)*max(0.,-n.y);
  color=vec4(lit*shade*(.54+.46*smoothstep(.06,.9,map.g)),1.);
}`;

export function renderer(gl, image) {
  const program = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const positions = [], indices = [];
  const rings = 20, segments = 32;
  for (let i = 0; i <= rings; i++) {
    const lat = Math.PI * i / rings;
    for (let j = 0; j <= segments; j++) {
      const lon = 2 * Math.PI * j / segments;
      positions.push(Math.sin(lat)*Math.sin(lon), Math.cos(lat), Math.sin(lat)*Math.cos(lon));
      if (i && j) {
        const a = i * (segments + 1) + j, b = a - segments - 1;
        indices.push(b-1, a-1, a, b-1, a, b);
      }
    }
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(positions), gl.STATIC_DRAW);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  gl.enableVertexAttribArray(0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.enable(gl.DEPTH_TEST);
  gl.enable(gl.CULL_FACE);
  const loc = name => gl.getUniformLocation(program, name);
  const bodies = new Float32Array(384), spins = new Float32Array(384);
  const uniforms = ['bodies','spins','count','viewport','radius','camera'].map(loc);
  return (balls, width, height, radius, camera) => {
    gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    balls.forEach((b, i) => {
      const k = 4*i;
      bodies[k] = b.x - width/2;
      bodies[k+1] = height/2 - b.y;
      bodies[k+2] = b.z;
      bodies[k+3] = Number(b.gold);
      spins.set(b.q, k);
    });
    gl.uniform4fv(uniforms[0], bodies);
    gl.uniform4fv(uniforms[1], spins);
    gl.uniform1i(uniforms[2], balls.length);
    gl.uniform2f(uniforms[3], width, height);
    gl.uniform1f(uniforms[4], radius);
    gl.uniform1f(uniforms[5], camera);
    gl.drawElementsInstanced(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0, balls.length);
  };
}
