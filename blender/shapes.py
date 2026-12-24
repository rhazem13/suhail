"""Exact 2D geometry (mm): girih, gears, text outlines. Needs ../pylib."""
import sys, os, math, io
from math import pi, sin, cos, tan, atan2, hypot, sqrt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.join(HERE, '..', 'pylib'))
import numpy as np
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union, polygonize
from shapely import affinity
rot, move = affinity.rotate, affinity.translate
def disc(r, x=0, y=0, n=48): return Point(x, y).buffer(r, quad_segs=n)
def ring(a, b, n=64): return disc(b, n=n).difference(disc(a, n=n))
def polar(r, deg): return (r*cos(math.radians(deg)), r*sin(math.radians(deg)))
def rounded(p, r): return p.buffer(-r).buffer(2*r).buffer(-r)

# ---------- girih: Hankin's polygons in contact on the 4.6.12 tiling, contact angle 60 degrees
def tiling_4_6_12(a, R):
    """All polygons of the 4.6.12 tiling (edge a) that reach the disc R, one dodecagon centred at 0."""
    ap12 = a*(2+sqrt(3))/2; ap4 = a/2; ap6 = a*sqrt(3)/2
    L = 2*ap12 + a                      # distance between dodecagon centres (square between them)
    def ngon(n, cx, cy, start):         # start = direction of first edge midpoint
        rr = a/(2*sin(pi/n)); return [(cx+rr*cos(start+pi/n+2*pi*k/n), cy+rr*sin(start+pi/n+2*pi*k/n)) for k in range(n)]
    out = {}
    N = int(R/L)+3
    for i in range(-N, N+1):
        for j in range(-N, N+1):
            cx = L*(i+j/2); cy = L*j*sqrt(3)/2
            out[('d', round(cx,4), round(cy,4))] = ngon(12, cx, cy, 0)
            for k in range(3):          # squares half way to neighbours
                t = k*pi/3; x, y = cx+L/2*cos(t), cy+L/2*sin(t)
                out[('s', round(x,4), round(y,4))] = ngon(4, x, y, t)
            for k in range(2):          # hexagons on the triangle centres
                t = pi/6+k*pi/3; x, y = cx+L/sqrt(3)*cos(t), cy+L/sqrt(3)*sin(t)
                out[('h', round(x,4), round(y,4))] = ngon(6, x, y, t)
    return [(k[0], v) for k, v in out.items() if hypot(k[1], k[2]) < R+2*ap12]

def hankin(a, R, theta=60):
    """Strand segments: from every edge midpoint two rays leave at theta; each runs to the partner ray, full chord."""
    segs = {}
    for kind, P in tiling_4_6_12(a, R):
        n = len(P); c = np.mean(P, axis=0); m = [((P[k][0]+P[(k+1)%n][0])/2, (P[k][1]+P[(k+1)%n][1])/2) for k in range(n)]
        # chord from midpoint k to midpoint k+s makes angle pi*s/n with the edge
        s = theta*n/180
        if abs(s-round(s)) < 1e-9 and s <= n/2+1e-9:
            s = round(s)
            for k in range(n): add(segs, m[k], m[(k+s)%n])
        else:                           # rays meet on the symmetry axis: two segments
            for k in range(n):
                p, q = np.array(m[k]), np.array(m[(k+1)%n]); mid = (p+q)/2; half = np.linalg.norm(q-p)/2
                alpha = math.radians(theta)-pi/n       # angle between ray and pq
                u = mid-c; ln = np.linalg.norm(u); u = u/ln
                x = mid - u*half*tan(alpha); add(segs, tuple(p), tuple(x)); add(segs, tuple(q), tuple(x))
    return list(segs.values())
def add(d, p, q):
    k = tuple(sorted([(round(p[0],4), round(p[1],4)), (round(q[0],4), round(q[1],4))])); d[k] = (p, q)

def girih(a=4.05, R=13.6, theta=60, spin=90):
    lines = [LineString(s) for s in hankin(a, R, theta)]
    net = rot(unary_union(lines), spin, origin=(0, 0))
    net = net.intersection(disc(R, n=64)); rim = LineString(list(disc(R, n=64).exterior.coords))
    cells = [c for c in polygonize(unary_union([net, rim]))]
    return net, cells

# ---------- gears
def gear(z, m, phase=0, thick=.5, add_=1.25, ded=1.5, tip=.32):
    """Watch tooth: radial flank, ogive addendum. phase in degrees = direction of a tooth centre."""
    r = z*m/2; ro = r+add_*m; ri = r-ded*m; pts = []; p = 2*pi/z
    for k in range(z):
        t0 = math.radians(phase)+k*p; h = p*thick/2
        prof = [(ri, -h*.92), (r, -h)] + [(r+(ro-r)*f, -h*sqrt(max(0, 1-(f*(1-tip*.35))**2.2))) for f in (.35, .65, .85, 1)]
        for q in prof: pts.append((q[0]*cos(t0+q[1]), q[0]*sin(t0+q[1])))
        for q in reversed(prof): pts.append((q[0]*cos(t0-q[1]), q[0]*sin(t0-q[1])))
    return Polygon(pts)
def wheel(z, m, phase=0, arms=5, rim=.55, hub=.75, arm=.42, hole=.2, fillet=.22):
    g = gear(z, m, phase); ri = z*m/2-1.5*m-rim
    void = disc(ri).difference(disc(hub))
    sp = unary_union([Polygon([polar(hub*.5, t-90), polar(hub*.5, t+90)] + []) if False else rot(box(0, -arm/2, ri+.2, arm/2), t, origin=(0, 0)) for t in [phase+360*k/arms for k in range(arms)]])
    void = void.difference(sp).buffer(-fillet).buffer(fillet)
    return g.difference(void).difference(disc(hole))
def escape_wheel(R=2.45, n=15, phase=0):
    pts = []
    for k in range(n):
        t = phase+360*k/n
        for r, d in ((R*.76, -9), (R*.80, -3.2), (R*.985, 2.2), (R*1.0, 5.6), (R*.93, 5.0), (R*.80, 1.6), (R*.76, 4.5)): pts.append(polar(r, t+d))
    g = Polygon(pts); void = disc(R*.62).difference(disc(.55))
    sp = unary_union([rot(box(0, -.17, R, .17), phase+90*k, origin=(0, 0)) for k in range(4)])
    return g.difference(void.difference(sp).buffer(-.12).buffer(.12)).difference(disc(.14))
def meshphase(zA, phA, xyA, zB, xyB):
    """Phase of B so that a gap of B faces a tooth of A on the line of centres."""
    al = math.degrees(atan2(xyB[1]-xyA[1], xyB[0]-xyA[0])); pA = 360/zA; pB = 360/zB
    off = ((al-phA)/pA) % 1               # how far (in teeth) the line of centres is past a tooth of A
    return al+180 + pB*(.5 + off)         # B turns the other way

# ---------- text
_f = {}
def font(path):
    import uharfbuzz as hb
    if path not in _f:
        from fontTools.ttLib import TTFont
        t = TTFont(path); t.flavor = None; b = io.BytesIO(); t.save(b)
        _f[path] = hb.Font(hb.Face(b.getvalue()))
    return _f[path]
FD = os.path.join(HERE, '..', 'node_modules', '@fontsource')
def F(fam, sub='arabic', w=400): return os.path.join(FD, fam, 'files', f'{fam}-{sub}-{w}-normal.woff2')
def text(s, path, size=1, spacing=0, res=8, features=None):
    """Shaped text as shapely geometry, centred on (0,0) horizontally, baseline 0. size = em."""
    import uharfbuzz as hb, re
    if not all(0x660 <= ord(c) <= 0x669 for c in s): s = re.sub('[\u0660-\u0669]+', lambda m: m.group()[::-1], s)   # numbers read left to right inside Arabic
    f = font(path); buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties()
    if all(0x660 <= ord(c) <= 0x669 for c in s): buf.direction = 'ltr'
    hb.shape(f, buf, features)
    upm = f.face.upem; x = 0; polys = []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        cs = []
        class P:
            pass
        fn = hb.DrawFuncs(); st = {'c': None, 'p': None}
        def mt(px, py, d): st['c'] = [(px, py)]; st['p'] = (px, py)
        def lt(px, py, d): st['c'].append((px, py)); st['p'] = (px, py)
        def qt(ax, ay, px, py, d):
            o = st['p']
            for i in range(1, res+1): t = i/res; st['c'].append(((1-t)**2*o[0]+2*t*(1-t)*ax+t*t*px, (1-t)**2*o[1]+2*t*(1-t)*ay+t*t*py))
            st['p'] = (px, py)
        def ct(ax, ay, bx, by, px, py, d):
            o = st['p']
            for i in range(1, res+1): t = i/res; u = 1-t; st['c'].append((u**3*o[0]+3*u*u*t*ax+3*u*t*t*bx+t**3*px, u**3*o[1]+3*u*u*t*ay+3*u*t*t*by+t**3*py))
            st['p'] = (px, py)
        def cl(d): cs.append(st['c'])
        fn.set_move_to_func(mt); fn.set_line_to_func(lt); fn.set_quadratic_to_func(qt); fn.set_cubic_to_func(ct); fn.set_close_path_func(cl)
        f.draw_glyph(info.codepoint, fn, None)
        g = None
        for c in sorted((Polygon(c).buffer(0) for c in cs if len(c) > 3), key=lambda p: -p.area):
            if g is None: g = c
            else: g = g.difference(c) if g.contains(c.representative_point()) else g.union(c)
        if g is not None: polys.append(move(g, x+pos.x_offset, pos.y_offset))
        x += pos.x_advance+spacing*upm
    u = unary_union(polys) if polys else Polygon()
    u = affinity.scale(move(u, -(x-spacing*upm)/2, 0), size/upm, size/upm, origin=(0, 0))
    return u.simplify(size*.0015)
def center(g): b = g.bounds; return move(g, -(b[0]+b[2])/2, -(b[1]+b[3])/2)
def geoms(g): return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and p.area > 1e-5]
