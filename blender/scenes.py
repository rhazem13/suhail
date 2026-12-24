import sys; sys.path[:0] = ["H:/Work/Personal/suhail/blender"]
import bpy, math, os
from studio import *
import studio
from rig import setup, render
import watch
ROOT = 'H:/Work/Personal/suhail/'; LOOK = ROOT+'look/'; RAW = ROOT+'raw/'
SAFF = (.95, .44, .018)
def pose(h, m, s):
    for k, a in (('hour', h*30+m/2), ('minute', m*6+s/10), ('second', s*6)):
        for o in watch.P[k]: o.rotation_euler.z = -math.radians(a)
def make(w, h, samples, metal='steel', dial='lapis', strap='tan', look_='AgX - High Contrast', exposure=.35, **k):
    scene_reset(); P = watch.build(metal, dial, strap); sc = bpy.context.scene; setup(sc, w, h, samples, **k); grade(sc, look_, exposure)
    sc.cycles.max_bounces = 10; sc.cycles.transparent_max_bounces = 12; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False; sc.cycles.sample_clamp_indirect = 6
    return sc, P
HERO = {'land': dict(t=(12.6, 2.4, 1), az=-77, el=52, d=182, lens=138, f=(-1, 0, 2.2), blur=2.7),
        'port': dict(t=(0, 6.5, 1), az=-112, el=55, d=190, lens=128, f=(0, 0, 2.2), blur=2.9)}
def hero_cam(which='land'):
    c = HERO[which]; return camera(spherical(c['t'], c['az'], c['el'], c['d']), c['t'], c['lens'], blur=c['blur'], focus=c['f'], up=(0, 0, 1))
def hero_lights():
    world(top=(.50, .41, .33), bottom=(.30, .12, .03), strength=.40); table(col=SAFF)
    L = {}
    L['back'] = soft('back', (-70, 150, 120), (0, 0, 0), 130, 70, 7.5, edge=.8)
    L['side'] = soft('side', (110, 40, 55), (0, 0, 0), 14, 130, 15, col=(1, .93, .84))
    L['key'] = soft('key', (-95, -40, 130), (0, 0, 0), 55, 55, 13, edge=.6)
    L['low'] = soft('low', (-20, -150, 40), (0, 0, 0), 150, 12, 5, col=(1, .90, .76))
    L['sweep'] = soft('sweep', (0, 130, 135), (0, 0, 0), 16, 120, 20, col=(1, .985, .96), edge=.9)
    flag('f1', (40, 170, 60), (0, 0, 0), 90, 60)
    return L
def sweep_at(o, u):
    """u 0..1: a tall light card carried from left to right behind the watch"""
    x = -170+340*u; o.location = (x, 128-.0025*x*x, 118); look(o, (0, 0, 0))

def cfg_cam(which='land'):
    if which == 'land': return camera(spherical((13, -1, 0), -84, 64, 300), (13, -1, 0), 118, blur=2.2, focus=(0, -4, 2), up=(0, 0, 1))
    return camera(spherical((1.5, -28, 0), -90, 66, 300), (1.5, -28, 0), 172, blur=2.2, focus=(0, -4, 2), up=(0, 0, 1))

def cfg_lights():
    L = hero_lights(); sweep_at(L['sweep'], .3)
    power(L['key'], 10); soft('over', (-30, 40, 230), (0, 0, 0), 150, 150, 2.2, col=(1, .985, .97), edge=.9)
    return L
import msvcrt, time
from rig import LOCK
_L = dict(f=None, t=0, turn=22)
def release():
    f = _L['f']
    if f: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1); f.close(); _L['f'] = None
import atexit; atexit.register(release)
def render(scene, path, turn=22, **kw):
    """same lock as rig.render. Short frames share one turn of about 20 s, then the lock is given up long enough for the others"""
    w = 0
    if not _L['f']:
        f = open(LOCK, 'a+'); t = time.time()
        while True:
            try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
            except OSError: time.sleep(.015)
        w = time.time()-t; _L.update(f=f, t=time.time(), turn=max(turn, min(90, w/2)))   # an equal third, however long the others' turns are
    t = time.time()
    try: scene.render.filepath = path; bpy.ops.render.render(write_still=True, **kw)
    except BaseException: release(); raise
    print(f'RENDER {path} {time.time()-t:.1f}s (waited {w:.0f}s)', flush=True)
    if time.time()-_L['t'] > _L['turn']: release(); time.sleep(.7)
