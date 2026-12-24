"""hero_render.py <land|port> : light plates, hand sprites, hand shadows. Resumable."""
from scenes import *
import json
w = sys.argv[1]; D = RAW+'hero_'+w+'/'; os.makedirs(D, exist_ok=True)
W, H = (1600, 900) if w == 'land' else (832, 1664); NL = 14 if w == 'land' else 10
STEPS = dict(hour=36, minute=60, second=60) if w == 'land' else dict(hour=30, minute=40, second=40)
sc, P = make(W, H, 72); L = hero_lights(); hero_cam(w); U0 = .3
if w == 'port': L['back'].location = (120, 135, 130); look(L['back'], (0, 0, 0))
def go(name, **k):
    p = D+name+'.png'
    if not os.path.exists(p): render(sc, p)
HANDS = ('hour', 'minute', 'second')
for h in HANDS:
    for o in P[h]: o.hide_render = True
for i in range(NL): sweep_at(L['sweep'], .06+.88*i/(NL-1)); go(f'plate_{i:02d}')
# sprites
sweep_at(L['sweep'], U0); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; sc.cycles.samples = 40
if w == 'land': sc.render.resolution_x, sc.render.resolution_y = 1600, 900
allo = [o for v in P.values() for o in v]+[bpy.data.objects['table']]
for o in allo: o.visible_camera = False
def solo(h, a):
    for q in HANDS:
        for o in P[q]: o.hide_render = q != h; o.visible_camera = True; o.rotation_euler.z = -math.radians(a)
for h in HANDS:
    for k in range(STEPS[h]): solo(h, 360/STEPS[h]*k); go(f'{h}_{k:02d}')
# shadows on a plain white copy of the dial
wm = M.plain('white', (.8, .8, .8), 1.); sc.render.film_transparent = False; sc.render.image_settings.color_mode = 'RGB'; sc.cycles.samples = 40
sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.view_settings.exposure = .7
sc.render.resolution_x, sc.render.resolution_y = (480, 270) if w == 'land' else (312, 624); sc.camera.data.dof.use_dof = False
for k, v in P.items():
    for o in v:
        if k in HANDS: continue
        if k == 'crystal': o.hide_render = True
        o.visible_camera = True
        for s in range(len(o.data.materials)): o.data.materials[s] = wm
for h in HANDS:
    for o in P[h]: o.hide_render = True
go('sh_base')
for h in HANDS:
    for k in range(STEPS[h]):
        solo(h, 360/STEPS[h]*k)
        for o in P[h]: o.visible_camera = False
        go(f'sh_{h}_{k:02d}')
c = sc.camera; m = c.matrix_world
json.dump(dict(pos=list(c.location), right=list(m.col[0][:3]), up=list(m.col[1][:3]), fwd=[-v for v in m.col[2][:3]], tan=c.data.sensor_width/2/c.data.lens, aspect=W/H, steps=STEPS, plates=NL), open(D+'cam.json', 'w'))
print('DONE')
