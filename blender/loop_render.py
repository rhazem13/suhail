"""loop_render.py <land|port> : one full swing of the balance at the open pose, only the part of the frame that moves"""
from film import *
w = sys.argv[1]; NF, i0, W, H = (240, 146, 1600, 900) if w == 'land' else (160, 97, 832, 1664); D = RAW+'loop_'+w+'/'; os.makedirs(D, exist_ok=True)
f = Film(w, W, H, 40); sc = f.sc; f.set(i0/(NF-1)); xs = []; ys = []
for k in ('balance', 'hairspring', 'pallet', 'escape'):
    for o in f.P[k]:
        for c in o.bound_box:
            bpy.context.view_layer.update()
            r = Vector(c).to_2d().length if k in ('balance', 'hairspring', 'escape') else 0
            for q in ([c] if not r else [(r*math.cos(t), r*math.sin(t), c[2]) for t in np.linspace(0, 6.28, 9)]): x, y = project(sc, sc.camera, o.matrix_world @ Vector(q)); xs.append(x); ys.append(y)
m = 14; x0, x1 = int(min(xs)*W)-m, int(max(xs)*W)+m; y0, y1 = int(min(ys)*H)-m, int(max(ys)*H)+m
r = sc.render; r.use_border = True; r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0/W, x1/W, 1-y1/H, 1-y0/H
json.dump(dict(frame=i0, n=24, rect=[x0/W, y0/H, (x1-x0)/W, (y1-y0)/H]), open(D+'loop.json', 'w')); print('region', x1-x0, y1-y0)
for k in range(24):
    p = f'{D}{k:02d}.png'
    if not os.path.exists(p): f.set(i0/(NF-1), dph=2*math.pi*k/24); render(sc, p)
print('DONE')
