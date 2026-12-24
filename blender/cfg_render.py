"""cfg_render.py <land|port> : the finished watch in every combination"""
from scenes import *
w = sys.argv[1]; D = RAW+'cfg_'+w+'/'; os.makedirs(D, exist_ok=True); W, H = (1600, 900) if w == 'land' else (832, 1664)
for metal in ('steel', 'gold'):
    for dial in ('lapis', 'nile', 'ivory', 'black'):
        for strap in ('tan', 'brown', 'black'):
            p = f'{D}{metal}_{dial}_{strap}.png'
            if os.path.exists(p): continue
            sc, P = make(W, H, 72, metal, dial, strap); cfg_lights(); cfg_cam(w); pose(10, 8, 37); render(sc, p)
print('DONE')
