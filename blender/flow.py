"""flow.py <land|port> : true screen motion between neighbouring film frames, traced through the model on the CPU. raw/flow_<w>.bin"""
from film import *
w = sys.argv[1]; NF, W, H, GX, GY = (240, 1600, 900, 48, 27) if w == 'land' else (160, 832, 1664, 27, 54); S = 2
f = Film(w, W, H, 4); sc = f.sc; mine = {o.name for k, v in f.P.items() if k != 'crystal' for o in v}; lim = int(sys.argv[2]) if len(sys.argv) > 2 else NF-1
def snap(T):
    f.set(T); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); c = sc.camera
    return {o.name: np.array(o.matrix_world) for v in f.P.values() for o in v}, np.array(c.calc_matrix_camera(dg, x=W, y=H) @ c.matrix_world.inverted())
def proj(VP, p): q = VP @ np.append(p, 1); return np.array([q[0]/q[3]*.5+.5, .5-q[1]/q[3]*.5])
def blur(a, k=(1, 4, 6, 4, 1)):
    k = np.array(k)/sum(k)
    for ax in (0, 1): p = np.pad(a, [(2, 2) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'); a = sum(k[j]*np.take(p, range(j, j+a.shape[ax]), ax) for j in range(5))
    return a
out = np.zeros((NF-1, GY, GX, 2), np.uint8); scale = []; nxt = snap(0)
for i in range(lim):
    a = nxt; nxt = b = snap((i+1)/(NF-1)); mid, VP = snap((i+.5)/(NF-1)); inv = np.linalg.inv(VP); dg = bpy.context.evaluated_depsgraph_get(); org = sc.camera.matrix_world.translation.copy()
    F = np.zeros((GY*S, GX*S, 2)); ok = np.zeros((GY*S, GX*S)); table = i/(NF-1) < .09
    for y in range(GY*S):
        for x in range(GX*S):
            q = inv @ np.array([(x+.5)/GX/S*2-1, 1-(y+.5)/GY/S*2, .5, 1]); d = (Vector(q[:3]/q[3])-org).normalized(); o = org
            for _ in range(12):
                hit, loc, _n, _k, ob, _m = sc.ray_cast(dg, o, d)
                if not hit: break
                if ob.name in mine or (table and ob.name == 'table'):
                    p = np.array(loc)
                    if ob.name in mine: l = np.linalg.inv(mid[ob.name]) @ np.append(p, 1); pa, pb = (a[0][ob.name] @ l)[:3], (b[0][ob.name] @ l)[:3]
                    else: pa = pb = p
                    F[y, x] = proj(b[1], pb)-proj(a[1], pa); ok[y, x] = 1; break
                o = loc+d*.01
    # empty ground takes the motion of what is beside it, so outlines stay whole
    v = F*ok[..., None]; n = ok.copy(); F2 = F.copy(); have = ok > 0
    for _ in range(60):
        if have.all(): break
        v, n = blur(v), blur(n); new = (~have) & (n > 1e-4); F2[new] = v[new]/n[new][:, None]; have |= new
    F2 = blur(F2); F2 = F2.reshape(GY, S, GX, S, 2).mean((1, 3)); m = max(1e-5, np.abs(F2).max()); scale.append(round(float(m), 6)); out[i] = np.round(F2/m*127+128)
    if i % 10 == 0: print('FLOW', i, 'max px', round(m*W, 1), 'cover', round(ok.mean(), 2), flush=True)
out.tofile(RAW+f'flow_{w}.bin'); json.dump(dict(w=GX, h=GY, scale=scale), open(RAW+f'flow_{w}.json', 'w')); print('DONE flow')
