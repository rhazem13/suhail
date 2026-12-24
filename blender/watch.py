"""The Suhail watch, 1 unit = 1 mm. Front looks along +z, 12 o'clock is +y. build() returns {part: [objects]}."""
import bpy, math, random
from mathutils import Vector, Matrix
from shapes import *
import mats as M
P = {}; MAT = {}
def reg(o, part):
    P.setdefault(part, []).append(o); o['z0'] = o.location.z; return o
def obj(name, verts, faces, part, mat, smooth=35, loc=(0, 0, 0), uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], faces)
    if uvs is not None:
        l = me.uv_layers.new(name='UV'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', np.asarray(uvs, float)[vi].ravel())
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]): me.materials.append(MAT[m])
    me.update(); 
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; return reg(o, part)
def plate(g, z0, z1, part, mat, bevel=.08, edge=None, side=None, name=None, loc=(0, 0), res=0, smooth=30):
    """extruded outline with a polished chamfer. mat = faces, edge = chamfer, side = walls"""
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; h = z1-z0
    bevel = min(bevel, h*.45); cu.extrude = h/2-bevel; cu.bevel_depth = bevel; cu.offset = -bevel; cu.bevel_resolution = res
    for p in geoms(g):
        for r in [p.exterior, *p.interiors]:
            c = list(r.coords)[:-1]; s = cu.splines.new('POLY'); s.points.add(len(c)-1)
            s.points.foreach_set('co', [v for x, y in c for v in (x, y, 0, 1)]); s.use_cyclic_u = True
    t = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(t); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t); bpy.data.curves.remove(cu)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        nz = abs(f.normal.z); f.material_index = 0 if nz > .97 else (2 if nz < .15 else 1)
    bm.to_mesh(me); bm.free(); me.materials.clear()
    for m in (mat, edge or mat, side or edge or mat): me.materials.append(MAT[m])
    me.transform(Matrix.Translation((0, 0, h/2))); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    o = bpy.data.objects.new(name or part, me); bpy.context.scene.collection.objects.link(o); o.location = (loc[0], loc[1], z0); return reg(o, part)
def fillet(pts, r, n=5):
    """round every inner vertex of a profile"""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        a, b, c = map(np.array, (a, b, c)); rr = r
        if len(b) > 2: rr = b[2]; b = b[:2]
        a, c = a[:2], c[:2]; u, v = a-b, c-b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); d = min(rr, lu*.45, lv*.45)
        p, q = b+u/lu*d, b+v/lv*d
        for i in range(n+1): t = i/n; out.append(tuple((1-t)**2*p+2*t*(1-t)*b+t*t*q))
    out.append(pts[-1][:2]); return out
def lathe(prof, part, mat, seg=200, loc=(0, 0, 0), r=.06, closed=True, name=None, smooth=32, mod=None, axis='z', picks=None):
    """prof (r,z). picks: function(face centre r,z, normal) -> material index"""
    pr = fillet([*prof, prof[0]], r) if closed and r else list(prof)
    if closed and pr[0] == pr[-1]: pr = pr[:-1]
    V = []; m = len(pr)
    for k in range(seg):
        t = 2*pi*k/seg
        for a, z in pr:
            a = max(a, 1e-4)
            if mod: a, z = mod(a, z, t)
            V.append((a*cos(t), a*sin(t), z))
    Fc = []; last = m if closed else m-1
    for k in range(seg):
        for i in range(last): a = k*m+i; b = k*m+(i+1) % m; c = ((k+1) % seg)*m+(i+1) % m; d = ((k+1) % seg)*m+i; Fc.append((a, d, c, b))
    if axis == 'x': V = [(z, x, y) for x, y, z in V]
    o = obj(name or part, V, Fc, part, mat, smooth, loc)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if picks:
        for f in bm.faces: c = f.calc_center_median(); f.material_index = picks(hypot(c.x, c.y), c.z, f.normal)
    bm.to_mesh(o.data); bm.free(); return o
def screw(x, y, z, r, part, mat='blued', ang=None, h=.34, sink=True):
    a = random.uniform(0, 180) if ang is None else ang
    g = disc(r, n=24).difference(rot(box(-r*2, -r*.13, r*2, r*.13), a, origin=(0, 0)))
    o = plate(g, z, z+h, part, mat, bevel=r*.16, loc=(x, y), res=1, name='screw')
    lathe([(0, z-1.2), (r*.55, z-1.2), (r*.55, z+h*.45), (0, z+h*.45)], part, mat, 32, (x, y, 0), 0, name='shank')
    if sink: lathe([(r*1.02, z+.02), (r*1.02, z+h*.72), (r*1.42, z+h*.80), (r*1.42, z+.02)], part, 'chamfer', 48, (x, y, 0), .02, name='sink')
    return o
def jewel(x, y, z, r, part, chaton=True, h=.32):
    """z = top"""
    if chaton: lathe([(r, z-h), (r, z-.05), (r*1.08, z+.03), (r*1.5, z+.03), (r*1.6, z-.05), (r*1.6, z-h)], part, 'gold', 64, (x, y, 0), .03, name='chaton')
    ri = r*.24; s = [(ri, z-h), (ri, z-.12)]+[(ri+(r*.62-ri)*t, z-.12-.0+(-.10+.10*t*t)) for t in (.3, .6, 1.)]+[(r*.80, z-.01), (r*.99, z-.06), (r*.99, z-h)]
    lathe(s, part, 'ruby', 48, (x, y, 0), .015, name='jewel')
def arbor(x, y, z0, z1, r, part, mat='chamfer'): lathe([(0, z0), (r*.5, z0), (r*.5, z0+.25), (r, z0+.3), (r, z1-.3), (r*.5, z1-.25), (r*.5, z1), (0, z1)], part, mat, 32, (x, y, 0), .02, name='arbor')
def spiral(r0, r1, turns, z0, z1, th, part, mat, loc=(0, 0), n=60, lift=None):
    V = []; F_ = []; N_ = int(n*turns)
    for i in range(N_+1):
        t = 2*pi*turns*i/N_; r = r0+(r1-r0)*i/N_; dz = lift(i/N_) if lift else 0
        for a, z in ((r-th/2, z0), (r+th/2, z0), (r+th/2, z1), (r-th/2, z1)): V.append((a*cos(t), a*sin(t), z+dz))
        if i: b = 4*i; a = b-4; F_ += [(a+k, a+(k+1) % 4, b+(k+1) % 4, b+k) for k in range(4)]
    return obj('spiral', V, F_, part, mat, 40, (*loc, 0))

# ---- layout of the calibre (front view)
XY = dict(w4=(0, 0), w3=(3.912, .053), w2=(8.2, 1.43), barrel=(5.22, 7.45), esc=(-3.72, -1.35), bal=(-6.58, -6.58))
XY['crownw'] = (11.32, 4.45); XY['pal'] = (-5.35, -3.65)
TR = 15.6
MAT_DIAL = {'nile': ((.004, .115, .088), (.018, .27, .20)), 'lapis': ((.004, .020, .145), (.012, .070, .40)), 'ivory': ((.74, .66, .50), (.86, .80, .66)), 'black': ((.006, .006, .007), (.022, .021, .021))}
MAT_STRAP = {'tan': (.42, .165, .052), 'brown': (.105, .040, .018), 'black': (.018, .016, .015), 'green': (.022, .062, .042)}

def materials(metal='steel', dial='lapis', strap='tan'):
    c = M.STEEL if metal == 'steel' else M.GOLD
    MAT.update(case=M.polished('case', c, .045), caseb=M.brushed_lin('caseb', c, (0, 1, 0)), cased=M.brushed_circ('cased', c, .22, 10), 
      hands=M.polished('hands', (.80, .78, .75) if metal == 'steel' else (.95, .66, .34), .06), handb=M.brushed_lin('handb', (.72, .70, .67) if metal == 'steel' else M.GOLD, (0, 1, 0), .3),
      lattice=M.brushed_lin('lattice', (.50, .49, .475) if metal == 'steel' else M.GOLD, (1, 0, 0), .27), latedge=M.polished('latedge', (.78, .76, .73) if metal == 'steel' else (.95, .66, .34), .07),
      enamel=M.enamel('enamel', *MAT_DIAL[dial], **(dict(sheen=.06, cloud=.15) if dial == 'ivory' else {})), enamside=M.plain('enamside', M.STEEL, .25, 1.),
      bridge=M.geneva('bridge', M.RHOD), chamfer=M.polished('chamfer', (.80, .785, .76), .045), bside=M.brushed_lin('bside', M.RHOD, (0, 0, 1), .3),
      plate=M.perlage('plate', M.RHOD), gilt=M.brushed_circ('gilt', M.BRASS, .20, 12), giltp=M.polished('giltp', (.92, .67, .33), .06), gold=M.polished('gold', M.GOLD, .06),
      wheelsteel=M.brushed_circ('ws', M.STEEL, .18, 14), snail=M.sunray('snail', M.STEEL, .2, .85), blued=M.blued(), ruby=M.ruby(), bluedp=M.blued('bluedp'),
      black=M.plain('black', (.012, .012, .013), .45), engr=M.plain('engr', (.03, .022, .012), .5), engrgold=M.plain('engrgold', (.95, .62, .24), .35, 1.),
      sapphire=M.sapphire(), glass=M.glass(), leather=M.leather('leather', MAT_STRAP[strap]), lining=M.plain('lining', (.36, .22, .12), .7), thread=M.plain('thread', (.80, .66, .46), .75, sheen=.4),
      numface=M.plain('numface', (.88, .83, .72) if dial != 'ivory' else (.03, .022, .02), .3, coat=.5),
      print=M.plain('print', (.86, .84, .78) if dial != 'ivory' else (.05, .045, .04), .4), rehaut=M.brushed_circ('rehaut', c, .2, 12),
      back=M.sunray('back', M.STEEL, .27, .82, k=90, bs=.12), seconds=M.polished('seconds', (.95, .60, .24), .08))
    return MAT

def dial():
    net, cells = girih(3.72, 13.55, 75)
    MJ = dict(join_style='mitre', mitre_limit=6)
    lat = disc(13.85, n=90).difference(unary_union([p for c in cells for p in geoms(c.intersection(disc(13.42, n=90)).buffer(-.17, **MJ)) if p.area > .02]))
    plate(lat, 1.42, 1.86, 'lattice', 'lattice', .09, 'latedge', name='lattice')
    en = disc(17.0, n=90).difference(unary_union([p for c in cells if is_open(c) for p in geoms(c.buffer(-.10, **MJ)) if p.area > .02]))
    plate(en, 1.12, 1.5, 'dial', 'enamel', .02, 'enamel', 'enamside', name='enamel')
    fn = F('aref-ruqaa', w=700)
    for h in range(1, 13):
        n = ''.join(chr(0x660+int(c)) for c in str(h)); x, y = polar(15.25, 90-30*h); g = center(text(n, fn, 3.5))
        plate(g, 1.50, 1.80, 'numerals', 'numface', .05, 'hands', loc=(x, y), name='numeral')
    for k in range(60):
        a = 90-6*k
        if k % 5: plate(disc(.075, *polar(16.72, a), n=6), 1.50, 1.512, 'numerals', 'print', .001, name='dot')
        else: plate(rot(box(16.5, -.075, 16.92, .075), a, origin=(0, 0)), 1.50, 1.58, 'numerals', 'hands', .02, name='bar')
    return cells
def is_open(c): return hypot(*c.centroid.coords[0]) < 7.9
def facet_hand(name, L, w, tail, z, part, h=.17, hub=.95, mat='hands', slot=None):
    """lozenge hand with a ridge; two mirror facets"""
    sh = L*.30; V = [(0, -tail), (w*.36, -tail*.75), (w*.5, sh), (.045, L), (-.045, L), (-w*.5, sh), (-w*.36, -tail*.75)]
    n = len(V); top = [(0, -tail*.85, z+h*.8), (0, sh, z+h), (0, L-.35, z+h*.35)]
    vs = [(x, y, z-.10) for x, y in V]+[(x, y, z) for x, y in V]+top; T = 2*n
    fs = [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(reversed(range(n)))]
    fs += [(n+0, n+1, T), (n+1, n+2, T+1, T), (n+2, n+3, T+2, T+1), (n+3, n+4, T+2), (n+4, n+5, T+1, T+2), (n+5, n+6, T, T+1), (n+6, n+0, T)]
    o = obj(name, vs, fs, part, mat, 0); return o
def hands():
    import bmesh
    for nm, L, w, tail, z, hub in (('hour', 9.3, 1.75, 0, 2.20, 1.25), ('minute', 14.2, 1.42, 0, 2.66, 1.05)):
        o = facet_hand(nm, L, w, 2.4 if nm == 'hour' else 2.8, z, nm)
        b = o.modifiers.new('b', 'BEVEL'); b.width = .022; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(18)
        lathe([(.3, z-.14), (hub, z-.14), (hub, z+.2), (hub-.1, z+.25), (.3, z+.25)], nm, 'hands', 96, r=.04, name=nm+'hub')
    z = 3.10; g = Polygon([(-.085, 0), (-.03, 15.9), (.03, 15.9), (.085, 0), (.13, -3.4), (-.13, -3.4)])
    st = Polygon([polar(1.05 if k % 2 == 0 else .62, 90+15*k) for k in range(24)]).difference(disc(.42))
    g = unary_union([g, move(st, 0, -4.2), disc(.72)]).difference(disc(.2)); plate(g, z-.05, z+.11, 'second', 'seconds', .03, name='second')
    lathe([(0, z), (.42, z), (.42, z+.22), (.3, z+.32), (0, z+.34)], 'second', 'hands', 64, r=.05, name='cap')

def bridges():
    zb, zt = -.45, .55; b = XY['bal']; B = XY['barrel']
    body = disc(15.0, n=100)
    keep = body.difference(disc(5.75, *b)).difference(LineString([b, (b[0]*3, b[1]*3)]).buffer(5.75))
    # cut 1: barrel bridge | train bridge, an S curve. cut 2: train | escape
    c1 = [( -16, 5.6), (-8, 4.4), (-2.6, 2.6), (1.2, 2.55), (4.6, 3.4), (7.2, 4.4)]; c1 = LineString(smooth(c1)+smooth([(7.2, 4.4), (8.4, 1.0), (11.2, -.2), (16, .4)])[1:])
    barrelside = [p for p in keep.difference(c1.buffer(.16)).geoms] if True else 0
    barrelside.sort(key=lambda p: -p.centroid.y); bb, rest = barrelside[0], unary_union(barrelside[1:])
    c2 = LineString(smooth([(-16, 1.4), (-8.5, 1.9), (-5.6, 1.1), (-1.9, -1.6), (-.9, -4.6), (-1.4, -9), (-.4, -16)]))
    pr = sorted(rest.difference(c2.buffer(.16)).geoms if hasattr(rest.difference(c2.buffer(.16)), 'geoms') else [rest], key=lambda p: -p.centroid.x)
    tb, eb = pr[0], unary_union(pr[1:])
    # windows
    bb = bb.difference(disc(3.05, *B)) .difference(disc(.5, *XY['crownw']))
    arc = ring(4.6, 6.5).intersection(Polygon([(0, 0), polar(20, 100), polar(20, 160), polar(20, 215)])); 
    bb = bb.difference(rounded(ring(6.2, 11.6).intersection(Polygon([(0, 0), polar(30, 112), polar(30, 152)])), .7))
    spine = LineString(smooth([(8.2, 1.43), (6.0, .3), (3.912, .053), (2., .02), (0, 0)]))
    strut = unary_union([spine.buffer(.95), LineString(smooth([(0, 0), (.9, -4.5), polar(13.6, -80)])).buffer(.8), LineString(smooth([(8.2, 1.43), (10.4, -.9), polar(13.8, -13)])).buffer(.85), LineString(smooth([(3.912, .053), (6.6, -5.2), polar(13.6, -48)])).buffer(.62)]+[disc(1.35, *polar(13.2, d)) for d in (-14, -80, -48)]+[disc(1.25, *XY[k]) for k in ('w2', 'w3', 'w4')])
    tb = rounded(tb.difference(rounded(tb.buffer(-1.05).difference(strut), .35)), .1)
    eb = eb.difference(rounded(disc(1.75, XY['esc'][0], XY['esc'][1]).difference(LineString([XY['esc'], (-9, 2)]).buffer(.75)), .2)).union(disc(.8, *XY['esc'])).intersection(eb.buffer(.01))
    for nm, g in (('bridge_barrel', bb), ('bridge_train', tb), ('bridge_escape', eb)):
        plate(rounded(g, .28), zb, zt, nm, 'bridge', .17, 'chamfer', 'bside', name=nm)
    # balance cock: a foot on the rim, an arm to the staff
    d = -135; foot = ring(11.6, 15.0).intersection(Polygon([(0, 0), polar(40, d-23), polar(40, d+23)]))
    arm = Polygon([polar(12.6, d-9), polar(12.6, d+9), (b[0]+1.3*cos(math.radians(d+90)), b[1]+1.3*sin(math.radians(d+90))), (b[0]-1.3*cos(math.radians(d+90)), b[1]-1.3*sin(math.radians(d+90)))])
    ck = rounded(unary_union([foot, arm, disc(1.95, *b)]), .3); ck = ck.buffer(.7).buffer(-.7).difference(disc(.95, *b))
    plate(ck, zb+.35, zt+.35, 'cock', 'bridge', .17, 'chamfer', 'bside', name='cock')
    return bb, tb, eb, ck
def smooth(p, n=14):
    """Catmull-Rom"""
    p = [np.array(q, float) for q in p]; q = [2*p[0]-p[1], *p, 2*p[-1]-p[-2]]; o = []
    for i in range(1, len(q)-2):
        for k in range(n): t = k/n; a, b, c, d = q[i-1:i+3]; o.append(tuple(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    return o+[tuple(p[-1])]

TEETH = dict(barrel=72, p2=12, w2=64, p3=8, w3=60, p4=8, w4=80, pe=8)
def movement():
    B, W2, W3, W4, E, BL, PA = (XY[k] for k in ('barrel', 'w2', 'w3', 'w4', 'esc', 'bal', 'pal')); T = TEETH
    # main plate
    g = disc(TR, n=100).difference(unary_union([disc(.35, *XY[k]) for k in ('w2', 'w3', 'w4', 'esc')])).difference(disc(5.6, *BL).difference(disc(2.0, *BL)).difference(LineString([polar(3, 45+90), polar(-30, 45)]).buffer(1.2)) if False else disc(.01, 30, 30))
    plate(g, -3.7, -2.5, 'mainplate', 'plate', .16, 'chamfer', 'cased', name='mainplate')
    plate(ring(14.35, TR-.25, 100), -2.5, -2.34, 'mainplate', 'cased', .05, 'chamfer', name='flange')
    for k in ('w2', 'w3', 'w4', 'esc', 'pal'): jewel(*XY[k], -2.44, .62 if k != 'w2' else .75, 'mainplate')
    jewel(*BL, -2.40, .85, 'mainplate')
    for a, r in ((95, 13.4), (178, 13.2), (300, 13.4), (345, 13.4), (22, 13.6), (205, 13.6), (246, 13.6)):
        x, y = polar(r, a); lathe([(0, -2.5), (.75, -2.5), (.75, -.5), (0, -.5)], 'mainplate', 'cased', 48, (x, y, 0), .06, name='pillar')
    arc_text('عيار ١٥٥٩', 'mainplate', 14.95, -90, -2.345)
    # barrel
    lathe([(0, -2.38), (5.3, -2.38), (5.3, -1.1), (5.05, -1.1), (5.05, -2.15), (0, -2.15)], 'barrel', 'gilt', 160, (*B, 0), .05, name='drum')
    plate(gear(72, .16).difference(disc(5.1)), -2.2, -1.9, 'barrel', 'gilt', .05, 'giltp', loc=B, name='barrelteeth')
    spiral(1.3, 4.95, 11, -2.1, -1.2, .10, 'spring', 'bluedp', B)
    lathe([(0, -2.3), (.9, -2.3), (.9, -1.0), (.62, -1.0), (.62, .55), (0, .55)], 'spring', 'chamfer', 48, (*B, 0), .05, name='barrelarbor')
    plate(disc(5.0, n=80).difference(disc(.95)), -1.1, -.9, 'barrellid', 'gilt', .05, 'giltp', loc=B, name='lid')
    # keyless parts on the barrel bridge
    plate(gear(48, .172, add_=1.2).difference(rot(box(-.42, -.42, .42, .42), 20)), .58, .92, 'ratchet', 'snail', .07, 'chamfer', loc=B, name='ratchet')
    screw(*B, .92, 1.15, 'ratchet', 'blued', 25, h=.3, sink=False)
    plate(gear(30, .172, meshphase(48, 0, B, 30, XY['crownw']), add_=1.2).difference(disc(.8)), .58, .92, 'ratchet', 'snail', .07, 'chamfer', loc=XY['crownw'], name='crownwheel')
    screw(*XY['crownw'], .80, .95, 'ratchet', 'blued', 70, h=.3, sink=False)
    ck = unary_union([disc(.62), Polygon([(-.45, .3), (.1, 1.9), (.75, 1.55), (.5, -.2)])]).difference(disc(.2)); al = 200
    x, y = B[0]+5.35*cos(math.radians(al)), B[1]+5.35*sin(math.radians(al)); plate(rot(ck, al-260, origin=(0, 0)), .58, .84, 'ratchet', 'wheelsteel', .06, 'chamfer', loc=(x, y), name='click'); screw(x, y, .78, .42, 'ratchet', 'blued', h=.22, sink=False)
    # train: phases that really mesh
    ph = {}; ph['barrel'] = 0; ph['p2'] = meshphase(72, 0, B, 12, W2); ph['w2'] = 0; ph['p3'] = meshphase(64, 0, W2, 8, W3); ph['w3'] = 0; ph['p4'] = meshphase(60, 0, W3, 8, W4); ph['w4'] = 0; ph['pe'] = meshphase(80, 0, W4, 8, E)
    def pinion(z, m, p, z0, z1, loc, part): plate(gear(z, m, p, thick=.42, tip=.5).difference(disc(.1)), z0, z1, part, 'chamfer', .04, 'chamfer', 'chamfer', loc=loc, name='pinion')
    pinion(12, .16, ph['p2'], -2.3, -1.5, W2, 'w2'); plate(wheel(64, .125, 0), -1.04, -.86, 'w2', 'gilt', .05, 'giltp', loc=W2, name='w2'); arbor(*W2, -2.6, .45, .3, 'w2')
    pinion(8, .125, ph['p3'], -1.25, -.75, W3, 'w3'); plate(wheel(60, .115, 0), -.72, -.55, 'w3', 'gilt', .05, 'giltp', loc=W3, name='w3'); arbor(*W3, -2.6, .45, .22, 'w3')
    pinion(8, .115, ph['p4'], -.95, -.46, W4, 'w4'); plate(wheel(80, .09, 0, rim=.45), -1.78, -1.62, 'w4', 'gilt', .045, 'giltp', loc=W4, name='w4'); arbor(*W4, -2.6, 2.95, .19, 'w4')
    pinion(8, .09, ph['pe'], -2.0, -1.4, E, 'escape'); plate(escape_wheel(2.42), -1.32, -1.16, 'escape', 'wheelsteel', .04, 'chamfer', loc=E, name='escapewheel'); arbor(*E, -2.6, .45, .2, 'escape')
    # pallet fork
    a = atan2(E[1]-PA[1], E[0]-PA[0]); A = math.degrees(a); b = math.degrees(atan2(BL[1]-PA[1], BL[0]-PA[0]))
    f = unary_union([disc(.42), LineString([polar(1.55, A+62), polar(.8, A+48), (0, 0)]).buffer(.20), LineString([polar(1.55, A-62), polar(.8, A-48), (0, 0)]).buffer(.20), LineString([(0, 0), polar(1.9, b)]).buffer(.13), LineString([polar(1.9, b), polar(2.35, b+9)]).buffer(.11), LineString([polar(1.9, b), polar(2.35, b-9)]).buffer(.11)])
    plate(f.buffer(.06).buffer(-.06).difference(disc(.09)), -1.34, -1.14, 'pallet', 'wheelsteel', .04, 'chamfer', loc=PA, name='fork'); arbor(*PA, -2.6, -.2, .15, 'pallet')
    for s in (62, -62):
        x, y = polar(1.5, A+s); plate(rot(box(-.13, -.42, .13, .42), A-90+s*.35, origin=(0, 0)), -1.36, -1.10, 'pallet', 'ruby', .02, loc=(PA[0]+x+.25*cos(a), PA[1]+y+.25*sin(a)), name='stone')
    # pallet bridge
    pb = rounded(unary_union([LineString([PA, (PA[0]-2.1, PA[1]+1.7)]).buffer(.62), disc(.72, PA[0]-2.1, PA[1]+1.7)]), .1); plate(pb, -.98, -.62, 'palletbridge', 'bridge', .08, 'chamfer', 'bside', name='palletbridge'); jewel(*PA, -.6, .34, 'palletbridge', h=.25); screw(PA[0]-2.1, PA[1]+1.7, -.74, .4, 'palletbridge', h=.25)
    # balance (built around its own axis so that it can swing)
    rim = ring(4.05, 4.72, 90); arms = box(-4.2, -.30, 4.2, .30); g = unary_union([rim, arms.buffer(0), disc(.95)]).difference(disc(.14)); g = g.difference(unary_union([disc(.13, *polar(4.4, 15+30*k), n=8) for k in range(12)]))
    plate(g, -.42, -.05, 'balance', 'gilt', .07, 'giltp', loc=BL, name='rim')
    for k in range(12):
        an = math.radians(15+30*k); o = lathe([(0, -.32), (.24, -.32), (.30, -.24), (.30, .16), (.24, .24), (.09, .24), (.09, .12), (0, .12)], 'balance', 'gold' if k % 3 else 'blued', 24, (0, 0, 0), .02, name='balscrew', axis='x')
        o.data.transform(Matrix.Translation((4.95, 0, 0))); o.data.transform(Matrix.Rotation(an, 4, 'Z')); o.location = (*BL, -.235); o['z0'] = o.location.z
    arbor(*BL, -2.6, .95, .22, 'balance'); lathe([(.2, -.95), (.62, -.95), (.62, -.82), (.2, -.82)], 'balance', 'chamfer', 48, (*BL, 0), .02, name='roller'); plate(disc(.13, .42, 0, n=10), -1.2, -.95, 'balance', 'ruby', .01, loc=BL, name='rollerjewel')
    spiral(.62, 3.05, 12, .08, .30, .035, 'hairspring', 'bluedp', BL); lathe([(.2, .05), (.62, .05), (.62, .33), (.2, .33)], 'hairspring', 'giltp', 48, (*BL, 0), .03, name='collet')
def arc_text(s, part, R, ang, z, size=1.0, mat='engr', w=700, fam='aref-ruqaa', flip=True, depth=.012, sub='arabic'):
    """text bent along a circle, readable from outside at the bottom (flip) or top; vertices are bent, letters stay joined"""
    from shapely import transform, segmentize
    g = segmentize(text(s, F(fam, sub, w), size), .12)
    def fn(c):
        a = math.radians(ang)+(c[:, 0]/R)*(1 if flip else -1); r = R-c[:, 1] if flip else R+c[:, 1]; return np.c_[r*np.cos(a), r*np.sin(a)]
    g = transform(g, fn); g = g.buffer(0); return plate(g, z-depth, z+.004, part, mat, .001, name='engraving')
def finish():
    zt = .55
    S = [(polar(13.2, 78), 'bridge_barrel'), (polar(13.2, 162), 'bridge_barrel'), (polar(13.2, 8), 'bridge_barrel'), ((-1.9, 4.6), 'bridge_barrel'), (polar(13.2, -14), 'bridge_train'), (polar(13.2, -80), 'bridge_train'), (polar(13.1, -48), 'bridge_train'), (polar(12.9, 178), 'bridge_escape'), ((-7.3, 1.0), 'bridge_escape'), (polar(13.3, -135-14), 'cock'), (polar(13.3, -135+14), 'cock')]
    for (x, y), p in S: screw(x, y, zt-.10+(.35 if p == 'cock' else 0), .72, 'screws' if p != 'cock' else 'cockscrews', h=.28)
    for k, p in (('w2', 'bridge_train'), ('w3', 'bridge_train'), ('w4', 'bridge_train'), ('esc', 'bridge_escape')): jewel(*XY[k], zt+.02, .62, p)
    jewel(*XY['bal'], zt+.40, .8, 'cock'); 
    lathe([(1.02, .9), (1.02, 1.0), (1.55, 1.0), (1.6, .9)], 'cock', 'chamfer', 72, (*XY['bal'], 0), .03, name='regring')
    plate(rot(Polygon([(1.3, -.16), (3.3, -.05), (3.3, .05), (1.3, .16)]), -45+90, origin=(0, 0)), .92, 1.02, 'cock', 'chamfer', .03, loc=XY['bal'], name='regulator')
    e = center(text('سهيل', F('aref-ruqaa', w=700), 2.7)); plate(move(e, -1.5, 10.4), zt-.02, zt+.004, 'bridge_barrel', 'engrgold', .001, name='engraving')
    arc_text('القاهرة', 'bridge_barrel', 13.6, 120, zt, 1.35, 'engrgold', flip=False)
    # motion work under the dial
    Mw = polar(3.9, 128)
    g = gear(12, .1625, 0); plate(g.difference(disc(.24)), .72, 1.02, 'motion', 'chamfer', .03, loc=(0, 0), name='cannon'); lathe([(.24, .7), (.55, .7), (.55, 2.9), (.24, 2.9)], 'motion', 'chamfer', 48, r=.02, name='cannonpipe')
    plate(wheel(36, .1625, meshphase(12, 0, (0, 0), 36, Mw), arms=4, rim=.4, hub=.6, arm=.35, hole=.15), .76, .90, 'motion', 'gilt', .04, 'giltp', loc=Mw, name='minutewheel'); arbor(*Mw, .4, 1.1, .2, 'motion')
    plate(gear(10, .156, 0, thick=.42).difference(disc(.1)), .90, 1.10, 'motion', 'chamfer', .02, loc=Mw, name='minutepinion')
    plate(wheel(40, .156, meshphase(10, 0, Mw, 40, (0, 0)), arms=5, rim=.4, hub=1.0, arm=.4, hole=.6), .95, 1.08, 'motion', 'gilt', .03, 'giltp', name='hourwheel'); lathe([(.6, .95), (.95, .95), (.95, 2.3), (.6, 2.3)], 'motion', 'giltp', 48, r=.02, name='hourpipe')

LUGY, LUGX = 23.6, 10.2
def case():
    pick = lambda r, z, n: 0 if abs(n.z) > .3 and abs(n.z) < .93 else (0 if n.z >= .93 else 1)
    lathe([(16.2, -4.1), (19.2, -4.1), (20.0, -3.3), (20.0, 1.7), (19.3, 2.4), (17.35, 2.4), (17.35, 1.0), (16.2, 1.0)], 'case', ['case', 'cased'], 256, r=.10, picks=pick, name='middle')
    # lugs: side profile (y,z) swept across x
    prof = [(14.9, 1.9), (17.5, 1.95), (20.2, 1.35), (22.6, -.4), (24.2, -2.9), (24.75, -4.6), (24.3, -5.0), (22.9, -4.7), (20.6, -3.9), (17.0, -3.8), (14.9, -3.8)]
    s1 = smooth(prof[1:6], 8); s2 = smooth(prof[7:10], 6); outline = Polygon([prof[0], *s1, prof[6], *s2, prof[10]])
    outline = outline.difference(disc(18.9))if False else outline
    for sx in (1, -1):
        for sy in (1, -1):
            o = plate(outline, 0, 2.75, 'case', 'case', .26, 'case', 'lugtop', name='lug', smooth=22); me = o.data
            me.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
            import bmesh
            if sx < 0: me.transform(Matrix.Translation((-2.75, 0, 0)))
            if sy < 0: me.transform(Matrix.Rotation(math.pi, 4, 'Z')); me.transform(Matrix.Translation((2.75 if sx > 0 else -2.75, 0, 0)))
            o.location = (sx*LUGX, 0, 0); o['z0'] = 0
    for sy in (1, -1): lathe([(0, -12.6), (.75, -12.6), (.75, 12.6), (0, 12.6)], 'case', 'case', 32, (0, sy*21.9, -2.3), .05, axis='x', name='bar')
    # bezel: polished, stepped, with a brushed top ring
    lathe([(17.0, 2.3), (19.35, 2.3), (19.35, 2.75), (18.9, 3.5), (17.75, 4.05), (17.25, 4.05), (17.0, 3.8)], 'bezel', ['case', 'cased'], 256, r=.09, picks=lambda r, z, n: 1 if 2.8 < z < 4.0 and n.z > .5 and r > 17.8 else 0, name='bezel')
    lathe([(17.02, 1.42), (17.34, 1.42), (17.34, 2.4), (17.32, 2.4), (17.22, 2.38)], 'bezel', 'rehaut', 200, r=0, name='rehaut')
    # crystal: slim box dome
    dome = lambda r, h, e: h*(1-(r/17.0)**2)+e
    lathe([(r, dome(r, .75, 4.35)) for r in np.linspace(0, 16.4, 28)]+[(16.8, 4.30), (17.0, 4.12)], 'crystal', 'sapphire', 200, r=0, closed=False, name='crystaltop', smooth=60)
    lathe([(17.0, 4.12), (17.0, 3.1), (16.35, 3.1), (16.35, 4.30), (16.8, 4.30)], 'crystal', 'glass', 200, r=.03, name='crystaledge')
    # crown at 3: onion with 24 flutes
    pr = [(0, 21.0), (1.7, 21.0), (2.2, 21.25), (2.95, 22.1), (3.2, 23.0), (2.9, 24.0), (2.0, 24.75), (1.15, 25.05), (1.0, 25.25), (.6, 25.42), (0, 25.45)]
    pr = [pr[0]]+smooth(pr[1:8], 5)+pr[8:]
    def flute(a, z, t): e = max(0, min(1, (a-1.5)/1.1)); return a*(1-.085*e*(1-abs(cos(12*t))**.7)), z
    lathe(pr, 'crown', 'case', 288, (-.7, 0, -.8), 0, mod=flute, axis='x', name='crown', smooth=50)
    lathe([(0, 11), (.55, 11), (.55, 19.4), (1.45, 19.4), (1.45, 21.1), (0, 21.1)], 'crown', 'cased', 48, (0, 0, -.8), .04, axis='x', name='stem')
    # back
    lathe([(0, -5.25), (17.6, -5.25), (18.5, -4.75), (18.9, -4.1), (18.9, -3.95), (0, -3.95)], 'back', ['back', 'case', 'cased'], 256, r=.07, picks=lambda r, z, n: 0 if n.z < -.98 and r < 14.2 else (2 if n.z < -.98 else 1), name='back')
def back_engraving():
    lathe([(14.25, -5.27), (14.45, -5.27), (14.45, -5.2), (14.25, -5.2)], 'back', 'engr', 200, r=.01, name='groove')
    T = [(w, 90-d, False) for w, d in (('ساعة ميكانيكية', -42), ('تعبئة يدوية', 0), ('بلورة ياقوتية', 38))]+[(w, -90-d, True) for w, d in (('سهيل', 34), ('القاهرة', 0), ('عيار ١٢', -34))]
    st = Polygon([polar(.30 if k % 2 == 0 else .15, 90+30*k) for k in range(12)])
    def put(o): o.data.transform(Matrix.Diagonal((-1, 1, 1, 1))); o.data.flip_normals(); o.location.z = -5.262; o['z0'] = o.location.z
    for s, a, fl in T: put(arc_text(s, 'back', 15.55 if not fl else 16.3, a, -5.25, 1.55, 'engr', flip=fl))
    for a in (112, 71, -73, -109): put(plate(move(st, *polar(15.95, a)), -5.262, -5.246, 'back', 'engr', .001, name='star'))

def strap(ground=-7.0):
    """two leather halves leaving the lugs, easing down to the table"""
    for sy in (1, -1):
        L = 95 if sy > 0 else 118; n = 220; path = []
        for i in range(n+1):
            s = L*i/n; e = min(1, s/26); e = e*e*(3-2*e); path.append((21.3+s*.985, -2.2+(ground+1.75+2.2)*e))
        V = []; UV = []; Fc = []; m = 26; 
        def sect(i):
            s = L*i/n; w = 9.85-1.35*min(1, s/75); tip = max(0, (s-(L-9))/9); w *= sqrt(max(.0004, 1-tip**2.4)) if tip > 0 else 1
            hump = 1.95 if s < 14 else 1.95-.75*min(1, (s-14)/30); st = min(1, .55+s/3) ; return s, w, hump*st
        for i in range(n+1):
            s, w, h = sect(i); y, z = path[i]; j = min(i, n-1); d = np.array(path[j+1])-np.array(path[j]); d /= np.linalg.norm(d); nn = (-d[1], d[0])
            for k in range(m):
                a = k/(m-1)*2-1; x = w*a; q = abs(a); t = (.95+h*max(0, 1-(max(0, q-.55)/.37)**2)*(1 if q < .92 else 0)) if q < .92 else .95-.55*((q-.92)/.08)**2
                t = max(t, .95+0.) if q < .92 else t; V.append((x, sy*(y+nn[0]*t), z+nn[1]*t)); UV.append((x, s))
            for k in range(m):
                a = 1-k/(m-1)*2; V.append((w*a, sy*y, z)); UV.append((w*a, s+500))
        c = 2*m
        for i in range(n):
            for k in range(c): a = i*c+k; b = i*c+(k+1) % c; f = (a, b, b+c, a+c); Fc.append(f if sy > 0 else f[::-1])
        Fc.append(tuple(range(c))[::-1] if sy > 0 else tuple(range(c))); Fc.append(tuple(n*c+k for k in range(c)) if sy > 0 else tuple(n*c+k for k in range(c))[::-1])
        part = 'strap12' if sy > 0 else 'strap6'; o = obj(part, V, Fc, part, 'leather', 50, uvs=UV)
        # stitches: short capsules pulled into the leather
        SV = []; SF = []
        for sx in (1, -1):
            k = 0; s = 3.0
            while s < L-10:
                i = s/L*n; j = int(i); sw = sect(j); y, z = np.array(path[j])*(1-(i-j))+np.array(path[j+1])*(i-j); x = sx*(sw[1]*.86); d = np.array(path[j+1])-np.array(path[j]); d /= np.linalg.norm(d); t = .95+sw[2]*.30+.06
                cen = np.array((x, y-d[1]*t, z+d[0]*t)); fw = np.array((.10*sx, d[0], d[1])); up = np.array((0, -d[1], d[0])); sd = np.cross(fw, up); b0 = len(SV); R_, S_ = 9, 8
                for u in range(R_):
                    p = u/(R_-1)*2-1; rr = .30*sqrt(max(.02, 1-abs(p)**3)); dip = -.34*abs(p)**3
                    for v in range(S_): g = 2*pi*v/S_; q = cen+fw*p*1.12+up*(rr*sin(g)+dip)+sd*rr*cos(g); SV.append((q[0], sy*q[1], q[2]))
                for u in range(R_-1):
                    for v in range(S_): a = b0+u*S_+v; b = b0+u*S_+(v+1) % S_; SF.append((a, b, b+S_, a+S_))
                s += 2.95
        obj(part+'stitch', SV, SF, part, 'thread', 60)

def build(metal='steel', dial_='lapis', strap_='tan', ground=-7.0):
    random.seed(4); P.clear(); MAT.clear(); materials(metal, dial_, strap_)
    c = M.STEEL if metal == 'steel' else M.GOLD; MAT['lugtop'] = M.brushed_lin('lugtop', c, (1, 0, 0) if False else (0, 1, 0), .25)
    dial(); hands(); movement(); bridges(); finish(); case(); back_engraving(); strap(ground)
    return P
