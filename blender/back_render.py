"""back_render.py <land|port> : case back under a light carried round it, the same light on a small mirror-cut sphere, part labels"""
from film import *
w = sys.argv[1]; D = RAW+'back_'+w+'/'; os.makedirs(D, exist_ok=True); N = 36; NF = int(sys.argv[2])
W, H = (1600, 900) if w == 'land' else (832, 1664); f = Film(w, W, H, 56); sc = f.sc
def go(name, i):
    p = D+name+'.png'
    if not os.path.exists(p): render(sc, p)
lab = {}; anchors = dict(crystal=(0, 17, 4), minute=(3, 6, 2.6), lattice=(0, 13.8, 1.8), dial=(0, -17, 1.4), bridge_barrel=(-2, 14.8, .5), balance=(-6.6, -11.4, 0), spring=(5.2, 12.4, -1.5), mainplate=(0, -15.6, -3), case=(-10, 24, -2)) if w == 'land' else None
order = ['crystal', 'minute', 'lattice', 'dial', 'bridge_barrel', 'balance', 'spring', 'mainplate', 'case']
for i in range(int(.54*NF), int(.69*NF)+1):
    f.set(i/(NF-1)); cam = sc.camera; r = {}
    right = cam.matrix_world.to_3x3().col[0]
    for j, k in enumerate(order):
        if w == 'land': x, y, z = anchors[k]
        else:
            R = dict(crystal=17, minute=0, lattice=13.8, dial=17, bridge_barrel=15, balance=0, spring=5.2, mainplate=15.6, case=20)[k]; q = Vector((right.x, right.y, 0)).normalized()*R*(1 if j % 2 == 0 else -1)
            cx, cy = dict(balance=(-6.6, -6.6), spring=(5.2, 7.45), minute=(-2, -2)).get(k, (0, 0)); x, y, z = q.x+cx, q.y+cy, dict(crystal=4, lattice=1.8, dial=1.3).get(k, 0)
        r[k] = project(sc, cam, (x, y, z+f.pos[k]))
    lab[i] = r
json.dump(lab, open(D+'labels.json', 'w'))
for i in range(N): f.set(1, 62+360*i/N); go(f'{i:02d}', i)
f.set(1, 62); c = sc.camera; m = c.matrix_world.copy()
json.dump(dict(pos=list(c.location), right=list(m.col[0][:3]), up=list(m.col[1][:3]), fwd=[-v for v in m.col[2][:3]], tan=c.data.sensor_width/2/c.data.lens, aspect=W/H, n=N), open(D+'cam.json', 'w'))
# the sphere: everything else only seen by reflection
if w == 'land':
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2, segments=96, ring_count=48, location=(0, 0, -5.3)); s = bpy.context.object; s.data.materials.append(M.plain('cutmetal', M.STEEL, .2, 1.)); s.data.shade_smooth()
    for v in f.P.values():
        for o in v: o.visible_camera = False
    sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; sc.render.resolution_x = sc.render.resolution_y = 96
    p = Vector((0, 0, -5.3)); d = (Vector(c.location)-p).normalized()
    for i in range(N):
        f.set(1, 62+360*i/N); up = sc.camera.matrix_world.to_3x3().col[1].copy(); camera(p+d*300, p, 36/4.02*300*1., blur=0, up=up); go(f'ball_{i:02d}', i)
print('DONE')
