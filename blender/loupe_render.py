"""loupe_render.py <land|port> : the face of the finished watch, two and a half times larger, for the magnifier"""
from scenes import *
import json
from bpy_extras.object_utils import world_to_camera_view as see
w = sys.argv[1]; D = RAW+'loupe_'+w+'/'; os.makedirs(D, exist_ok=True); W, H = (4400, 2475) if w == 'land' else (2496, 4992)
for metal in ('steel', 'gold'):
    for dial in ('lapis', 'nile', 'ivory', 'black'):
        p = f'{D}{metal}_{dial}.png'
        if os.path.exists(p): continue
        sc, P = make(W, H, 48, metal, dial, 'tan'); cfg_lights(); cam = cfg_cam(w); pose(10, 8, 37); bpy.context.view_layer.update()
        q = [see(sc, cam, watch.Matrix.Translation((19.4*math.cos(a/16*math.pi), 19.4*math.sin(a/16*math.pi), 2.6)).to_translation()) for a in range(32)]
        x0, x1, y0, y1 = min(v.x for v in q), max(v.x for v in q), min(v.y for v in q), max(v.y for v in q); r = sc.render
        r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, y0, y1
        json.dump([x0, 1-y1, x1-x0, y1-y0], open(D+'rect.json', 'w')); render(sc, p)
print('DONE')
