"""film.py <land|port> <frames> <w> <h> <samples> <outdir> [every] [first] : the exploded-view film"""
from scenes import *
import json
import numpy as np
from mathutils import Vector
def ss(a, b, t): x = min(1, max(0, (t-a)/(b-a))); return x*x*x*(x*(6*x-15)+10)
def cr(keys, t):
    """Catmull-Rom through (t, vector) keys, clamped ends, monotone in time"""
    ts = [k[0] for k in keys]; i = max(0, min(len(ts)-2, int(np.searchsorted(ts, t, 'right'))-1)); v = [np.array(k[1], float) for k in keys]
    h = ts[i+1]-ts[i]; u = min(1, max(0, (t-ts[i])/h))
    def m(j):
        if j == 0 or j == len(ts)-1: return np.zeros_like(v[0])
        a, b = (v[j]-v[j-1])/(ts[j]-ts[j-1]), (v[j+1]-v[j])/(ts[j+1]-ts[j]); g = np.where(a*b > 0, 2*a*b/np.where(a+b == 0, 1, a+b), 0); return g
    return (2*u**3-3*u*u+1)*v[i]+(u**3-2*u*u+u)*h*m(i)+(-2*u**3+3*u*u)*v[i+1]+(u**3-u*u)*h*m(i+1)
# distance along the axis when open (mm), front to back
OUT = dict(crystal=60, bezel=51, second=43, minute=39, hour=35, numerals=20.5, lattice=27, dial=20.5, motion=14.5, screws=12, cockscrews=15, ratchet=9, cock=9.5, bridge_barrel=4, bridge_train=4, bridge_escape=4,
  hairspring=2.5, balance=-1.5, w3=-3.5, w2=-6.5, w4=-9.5, palletbridge=-4.5, pallet=-8, escape=-11.5, barrellid=-6, spring=-11, barrel=-17.5, mainplate=-26, crown=-39, case=-39, strap12=-39, strap6=-39, back=-54)
rank = {k: (60-v)/114 for k, v in OUT.items()}
def dvec(az, el): return spherical((0, 0, 0), az, el, 1)
KEYS = {'land': [ # t, direction, target, distance, lens, up, blur
  (0, None), (.085, (dvec(-84, 40), (-1.5, -1.5, 1), 118, 138, (0, .35, .8), 2.4)), (.19, ((-.46, -.39, .80), (-13, 0, 7), 205, 100, (0, 1, .16), 2.6)), (.275, ((-.56, -.27, .78), (-14.5, 0, 12), 205, 100, (0, 1, .08), 2.6)), (.375, ((-.74, .02, .67), (1, -1, 15), 150, 100, (.04, 1, 0), 2.8)),
  (.46, ((-.80, .20, .56), (0, -1.5, -4), 158, 100, (.05, 1, 0), 2.8)), (.575, ((-.80, .27, .53), (0, 0, 6), 302, 86, (.06, 1, 0), 2.4)), (.65, ((-.84, .26, .47), (0, 0, 6), 298, 86, (.06, 1, 0), 2.4)), (.79, ((-.96, .10, -.26), (0, 0, -6), 225, 96, (0, 1, 0), 2.6)), (.92, ((-.34, -.03, -.94), (-9, 0, -4), 190, 100, (0, 1, 0), 2.2)), (1, ((-.12, -.16, -.98), (-13, 0, -4), 182, 100, (0, 1, 0), 1.6))],
 'port': [
  (0, None), (.085, (dvec(-108, 44), (0, -.5, 1), 128, 138, (0, 0, 1), 2.4)), (.22, (dvec(-116, 34), (0, 0, 14), 230, 122, (0, 0, 1), 2.6)), (.36, (dvec(-118, 27), (0, 0, 14), 215, 116, (0, 0, 1), 2.8)),
  (.46, (dvec(-116, 24), (0, 0, -4), 215, 118, (0, 0, 1), 2.8)), (.575, (dvec(-114, 22), (0, 0, 3), 330, 152, (0, 0, 1), 2.4)), (.65, (dvec(-120, 19), (0, 0, 3), 325, 152, (0, 0, 1), 2.4)), (.79, ((-.97, -.12, -.22), (0, 0, -8), 280, 128, (0, .75, .65), 2.4)), (.92, ((-.34, -.03, -.94), (0, -8, -4), 215, 130, (0, 1, .05), 2.0)), (1, ((-.12, -.16, -.98), (0, -10, -4), 210, 138, (0, 1, 0), 1.6))]}
class Film:
    def __init__(s, which, w, h, samples, **k):
        s.which = which; s.sc, s.P = make(w, h, samples, **k); s.L = hero_lights(); sweep_at(s.L['sweep'], .3)
        if which == 'port': s.L['back'].location = (120, 135, 130); look(s.L['back'], (0, 0, 0))
        hero_cam(which); pose(10, 8, 37); c = HERO[which]
        key0 = (dvec(c['az'], c['el']), c['t'], c['d'], c['lens'], (0, 0, 1), c['blur'])
        s.keys = [(t, key0 if v is None else v) for t, v in KEYS[which]]; s.f0 = c['f']
        s.base = {n: o['val'] and o.data.materials[0].node_tree.nodes[o['val']].outputs[0].default_value for n, o in s.L.items()}
        ar = w/h
        bpy.data.worlds.remove(s.sc.world); world(top=(.50, .41, .33), bottom=(.30, .12, .03), strength=.40, cam=dict(a=(.86, .335, .008), b=(.40, .135, .003), cx=.5, cy=.55, ax=ar, r=1.05 if ar > 1 else .85))
        # table that can dissolve
        m = bpy.data.objects['table'].data.materials[0]; n = M.N.__new__(M.N); n.t = m.node_tree; n._c = None; n.m = m; n.out = [x for x in n.t.nodes if x.type == 'OUTPUT_MATERIAL'][0]; sh = n.out.inputs['Surface'].links[0].from_socket
        s.tab = n.node('Value', None, None); s.tab.outputs[0].default_value = 0; n.surf(n.node('MixShader', {0: s.tab.outputs[0], 1: sh, 2: n.node('BsdfTransparent')}))
        s.R = dict(face=(soft('rface', (0, 0, 200), (0, 0, 0), 190, 150, 1, col=(1, .975, .94), edge=.95, grad=.8), 1.5), top=(soft('rtop', (0, 0, 200), (0, 0, 0), 300, 46, 1, col=(1, .985, .97), edge=.5), 11), rim=(soft('rrim', (0, 0, 200), (0, 0, 0), 40, 260, 1, col=(1, .86, .66), edge=.7), 9), low=(soft('rlow', (0, 0, 200), (0, 0, 0), 280, 30, 1, col=(1, .80, .52), edge=.7), 4))
    orb = None
    def orbit(s, phi, p, t):
        a = math.radians(phi); e = math.radians(48); o = s.orb; o.location = Vector(t)*0+Vector((130*math.cos(a)*math.cos(e), 130*math.sin(a)*math.cos(e), -5-130*math.sin(e))); look(o, (0, 0, -5), up=(0, 0, 1)); power(o, p); o.hide_render = p < .01
    def set(s, T, phi=62, dph=0.):
        P = s.P; cl = lambda k: 1-ss(.655+.05*(1-rank[k]), .80+.07*(1-rank[k]), T); s.pos = {}
        for k, objs in P.items():
            op = ss(.10+.10*rank[k], .30+.17*rank[k], T)*cl(k); dz = OUT[k]*op; s.pos[k] = dz
            sy = (ss(.10, .27, T)*(1-ss(.79, .93, T)))*(150 if s.which == 'land' else 340)*(1 if k == 'strap12' else -1 if k == 'strap6' else 0); sx = 12*op if k == 'crown' else 0
            for o in objs:
                if '_xy' not in o: o['_xy'] = (o.location.x, o.location.y)
                o.location = (o['_xy'][0]+sx, o['_xy'][1]+sy, o['z0']+dz)
        a = 360*.42*T; rz = dict(w4=-a, w3=a*8/60, w2=-a*8/60*8/64, escape=a*10+24*dph/(2*math.pi))
        ph = 20*pi_*T+dph; rz['balance'] = 165*math.sin(ph); rz['hairspring'] = 28*math.sin(ph); sw = math.tanh(6*math.sin(ph)); rz['pallet'] = 4.5*sw
        for k, v in rz.items():
            for o in P[k]: o.rotation_euler.z = math.radians(v)
        for o in P['pallet']:   # built with their own origins: swing about the staff
            px, py = watch.XY['pal']; dx, dy = o['_xy'][0]-px, o['_xy'][1]-py; q = math.radians(rz['pallet']); o.location.x = px+dx*math.cos(q)-dy*math.sin(q); o.location.y = py+dx*math.sin(q)+dy*math.cos(q)
        k = [cr([(t, v[i] if hasattr(v[i], '__len__') else (v[i],)) for t, v in s.keys], T) for i in range(6)]
        d = Vector(k[0]).normalized(); t = Vector(k[1]); D, lens, blur = k[2][0], k[3][0], k[5][0]; up = Vector(k[4]).normalized()
        fz = ss(.0, .10, T); f = Vector(s.f0).lerp(t-Vector((0, 0, 0)), fz); cam = camera(t+d*D, t, lens, blur=blur, focus=f+d*(6*ss(.12, .3, T)*(1-ss(.8, .95, T))), up=up)
        s.tab.outputs[0].default_value = ss(.05, .15, T); bpy.data.objects['table'].location.z = -7-60*ss(.07, .2, T); bpy.data.objects['table'].hide_render = T > .16
        g = ss(.05, .20, T)
        for n, o in s.L.items():
            if n in s.base: power(o, s.base[n]*(1-g)); o.hide_render = g > .999
        x, y, z = (cam.matrix_world.to_3x3().col[i].copy() for i in range(3))
        r = Vector((-d.x, -d.y, d.z)); r = (r+x*.12+y*.10).normalized()
        at = dict(face=t+r*215, top=t+y*120+z*35, rim=t-x*150+z*-40+y*20, low=t-y*120+z*60)
        for n, (o, p) in s.R.items(): o.location = at[n]; look(o, t, up=y if n != 'rim' else y); power(o, p*g*(1-.62*ss(.70, .84, T) if n in ('face', 'top') else 1)); o.hide_render = g < .001
        if s.orb is None: s.orb = soft('orbit', (0, 0, -200), (0, 0, 0), 26, 110, 1, col=(1, .975, .94), edge=.8)
        s.orbit(phi, 15*ss(.87, .99, T), t)
        return cam
pi_ = math.pi
def project(sc, cam, p):
    from bpy_extras.object_utils import world_to_camera_view as w; bpy.context.view_layer.update(); v = w(sc, cam, Vector(p)); return [round(v.x, 4), round(1-v.y, 4)]
if __name__ == '__main__':
    which, NF, W, H, S, out = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]; every = int(sys.argv[7]) if len(sys.argv) > 7 else 1; first = int(sys.argv[8]) if len(sys.argv) > 8 else 0
    D = RAW+out+'/'; os.makedirs(D, exist_ok=True); F_ = Film(which, W, H, S)
    for i in range(first, NF, every) if not os.environ.get('ONLY') else map(int, os.environ['ONLY'].split(',')):
        p = f'{D}{i:04d}.png'
        if os.path.exists(p): continue
        F_.set(i/(NF-1)); render(F_.sc, p)
    print('DONE')
