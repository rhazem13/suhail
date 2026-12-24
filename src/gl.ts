export type Cam = { pos: number[]; right: number[]; up: number[]; fwd: number[]; tan: number; aspect: number }
const VS = `#version 300 es
in vec2 p; out vec2 s; void main(){ s=p*.5+.5; gl_Position=vec4(p,0,1); }`
const HEAD = `#version 300 es
precision highp float; in vec2 s; out vec4 o; uniform vec4 view; /* scale xy, offset xy: canvas → picture */
vec2 pic(){ return vec2((s.x-.5)*view.x+.5+view.z, (.5-s.y)*view.y+.5+view.w); }`
const CAM = `uniform vec3 cp,cr,cu,cf; uniform vec2 ct; /* tan x, tan y */
vec2 toPlane(vec2 u,float z){ vec3 d=cf+cr*((u.x*2.-1.)*ct.x)+cu*((1.-u.y*2.)*ct.y); return (cp+d*((z-cp.z)/d.z)).xy; }
vec2 toPic(vec2 p,float z){ vec3 d=vec3(p,z)-cp; float w=dot(d,cf); return vec2(dot(d,cr)/w/ct.x*.5+.5,.5-dot(d,cu)/w/ct.y*.5); }`
export const SRC = {
  // between two film frames: each is carried along the true motion of the parts to the moment in between, then they are blended
  flow: `${HEAD} uniform sampler2D a,b,fl; uniform float m,sc; void main(){ vec2 q=pic(), v=(texture(fl,q).rg*255.-128.)/127.*sc; o=mix(texture(a,q-v*m),texture(b,q+v*(1.-m)),smoothstep(.15,.85,m)); }`,
  plain: `${HEAD} uniform sampler2D a; void main(){ o=texture(a,pic()); }`,
  loop: `${HEAD} uniform sampler2D a; uniform vec4 rc; uniform float k0,k1,m,on; vec3 cell(float k,vec2 q){ return texture(a,(vec2(mod(k,6.),floor(k/6.))+clamp(q,.004,.996))/vec2(6.,4.)).rgb; }
  void main(){ vec2 q=(pic()-rc.xy)/rc.zw; if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) discard; vec2 f=smoothstep(vec2(0),vec2(.05),q)*smoothstep(vec2(0),vec2(.05),1.-q); float al=f.x*f.y*on; o=vec4(mix(cell(k0,q),cell(k1,q),m)*al,al); }`,
  hero: `${HEAD}${CAM} uniform sampler2D a,b,h0,h1,h2,h3,h4,h5,w0,w1,w2; uniform float m;
  uniform vec4 rc[6]; uniform float da[6]; uniform vec3 hz; uniform vec4 sc[6]; uniform float hm[3]; uniform vec2 sd;
  vec2 turn(vec2 p,float a){ float c=cos(a),k=sin(a); return vec2(c*p.x-k*p.y,k*p.x+c*p.y); }
  vec4 spr(sampler2D t,vec2 pl,float z,int i){ vec2 q=(toPic(turn(pl,da[i]),z)-rc[i].xy)/rc[i].zw; if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) return vec4(0); return texture(t,q); }
  float sh(sampler2D t,vec2 pl,int i){ vec2 q=clamp(toPic(turn(pl,da[i]),1.7),sd,1.-sd); return texture(t,sc[i].xy+q*sc[i].zw).r; }
  void main(){ vec2 u=pic(); vec3 c=mix(texture(a,u),texture(b,u),m).rgb; vec2 f=toPlane(u,1.7);
    if(dot(f,f)<300.){ float k=mix(sh(w0,f,0),sh(w0,f,1),hm[0])*mix(sh(w1,f,2),sh(w1,f,3),hm[1])*mix(sh(w2,f,4),sh(w2,f,5),hm[2]); c*=mix(1.,clamp(k*1.02,0.,1.06),.9); }
    vec2 p=toPlane(u,hz.x); if(dot(p,p)<330.){ vec4 x=mix(spr(h0,p,hz.x,0),spr(h1,p,hz.x,1),hm[0]); c=c*(1.-x.a)+x.rgb;
      p=toPlane(u,hz.y); x=mix(spr(h2,p,hz.y,2),spr(h3,p,hz.y,3),hm[1]); c=c*(1.-x.a)+x.rgb;
      p=toPlane(u,hz.z); x=mix(spr(h4,p,hz.z,4),spr(h5,p,hz.z,5),hm[2]); c=c*(1.-x.a)+x.rgb; }
    o=vec4(c,1); }`,
  back: `${HEAD}${CAM} uniform sampler2D a,b,mc,tx; uniform float m,f0,f1,nf,on;
  vec3 mat(vec2 n,float f){ vec2 q=vec2((f+clamp(.5+n.x*.47,.03,.97))/nf,.5-n.y*.47); return texture(mc,q).rgb; }
  void main(){ vec2 u=pic(); vec3 c=mix(texture(a,u),texture(b,u),m).rgb; vec2 p=toPlane(u,-5.25); vec2 q=vec2(.5-p.x/26.,.5-p.y/13.);
    if(q.x>.002&&q.y>.002&&q.x<.998&&q.y<.998&&dot(p,p)<200.){ vec4 t=texture(tx,q); vec2 g=(t.rg-.50196)*2.55; float l=length(g); vec2 n=l>.001?g/l*min(l,1.)*.74:g;
      vec3 k=mix(mat(n,f0),mat(n,f1),m); float d=t.b; k=k*k*1.12*(1.-.42*d); k=mix(k,c*.5,.12);
      float lip=texture(tx,q+vec2(.0014,-.0024)).a-texture(tx,q-vec2(.0014,-.0024)).a;
      c=mix(c*(1.+.16*lip*(1.-t.a)),k,t.a*on); }
    o=vec4(c,1); }`,
  cfg: `${HEAD} uniform sampler2D a,b; uniform float w,e; 
  vec3 lit(vec3 c,float g){ float l=dot(c,vec3(.3,.59,.11)); return 1.-(1.-c)*(1.-g*(.10+.62*l*l)*vec3(1.,.97,.9)); }
  float edge(float t){ vec2 u=s; return u.x+u.y*.32-mix(-.35,1.67,t); }
  void main(){ vec2 u=pic(); vec3 A=texture(a,u).rgb,B=texture(b,u).rgb; float d=edge(w); vec3 c=mix(B,A,smoothstep(-.03,.03,d)); 
    float g=exp(-d*d*46.)*step(.0001,w)*step(w,.9999); c=lit(c,g); float de=edge(e),al=1.-smoothstep(-.03,.03,de); float h=exp(-de*de*46.)*step(e,.9999)*step(.0001,e); c=lit(c,h); o=vec4(c*al,al); }`
}
export class GL {
  g: WebGL2RenderingContext; P: Record<string, { p: WebGLProgram; u: Record<string, WebGLUniformLocation | null> }> = {}
  constructor(public c: HTMLCanvasElement) {
    const g = this.g = c.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' })!
    if (!g) throw Error('webgl2'); const b = g.createBuffer(); g.bindBuffer(g.ARRAY_BUFFER, b); g.bufferData(g.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), g.STATIC_DRAW); g.enableVertexAttribArray(0); g.vertexAttribPointer(0, 2, g.FLOAT, false, 0, 0)
    g.blendFunc(g.ONE, g.ONE_MINUS_SRC_ALPHA)
    for (const [k, f] of Object.entries(SRC)) {
      const p = g.createProgram()!; for (const [t, s] of [[g.VERTEX_SHADER, VS], [g.FRAGMENT_SHADER, f]] as const) { const h = g.createShader(t)!; g.shaderSource(h, s); g.compileShader(h); g.attachShader(p, h) }
      g.bindAttribLocation(p, 0, 'p'); g.linkProgram(p); this.P[k] = { p, u: {} }
    }
    for (const k in this.P) if (!g.getProgramParameter(this.P[k].p, g.LINK_STATUS)) throw Error(k + g.getProgramInfoLog(this.P[k].p))
  }
  /** draw every program once, unseen, so the driver compiles before the visitor scrolls */
  warm() { const g = this.g; g.enable(g.SCISSOR_TEST); g.scissor(0, 0, 1, 1); for (const k in this.P) { g.useProgram(this.P[k].p); g.drawArrays(g.TRIANGLES, 0, 3) } g.disable(g.SCISSOR_TEST) }
  tex() { const g = this.g, t = g.createTexture()!; g.bindTexture(g.TEXTURE_2D, t); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, 1, 1, 0, g.RGBA, g.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 0])); for (const [k, v] of [[g.TEXTURE_MIN_FILTER, g.LINEAR], [g.TEXTURE_MAG_FILTER, g.LINEAR], [g.TEXTURE_WRAP_S, g.CLAMP_TO_EDGE], [g.TEXTURE_WRAP_T, g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, k, v); return t }
  up(t: WebGLTexture, im: TexImageSource, premul = false) { const g = this.g; g.bindTexture(g.TEXTURE_2D, t); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, premul); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, im) }
  field(t: WebGLTexture, w: number, h: number, d: Uint8Array) { const g = this.g; g.bindTexture(g.TEXTURE_2D, t); g.pixelStorei(g.UNPACK_ALIGNMENT, 1); g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); g.texImage2D(g.TEXTURE_2D, 0, g.RG8, w, h, 0, g.RG, g.UNSIGNED_BYTE, d); g.pixelStorei(g.UNPACK_ALIGNMENT, 4) }
  use(k: string, view: number[], tex: Record<string, WebGLTexture>, un: Record<string, number | number[]> = {}, vec: Record<string, [number, number[]]> = {}, blend = false) {
    const g = this.g, P = this.P[k], L = (n: string) => n in P.u ? P.u[n] : P.u[n] = g.getUniformLocation(P.p, n); g.useProgram(P.p); blend ? g.enable(g.BLEND) : g.disable(g.BLEND)
    g.uniform4fv(L('view'), view); let i = 0; for (const n in tex) { g.activeTexture(g.TEXTURE0 + i); g.bindTexture(g.TEXTURE_2D, tex[n]); g.uniform1i(L(n), i++) }
    for (const n in un) { const v = un[n]; typeof v === 'number' ? g.uniform1f(L(n), v) : v.length === 2 ? g.uniform2fv(L(n), v) : v.length === 3 ? g.uniform3fv(L(n), v) : g.uniform4fv(L(n), v) }
    for (const n in vec) { const [w, v] = vec[n]; w === 1 ? g.uniform1fv(L(n), v) : g.uniform4fv(L(n), v) }
    g.drawArrays(g.TRIANGLES, 0, 3)
  }
}
export const cam = (c: Cam) => ({ cp: c.pos, cr: c.right, cu: c.up, cf: c.fwd, ct: [c.tan, c.tan / c.aspect] })
