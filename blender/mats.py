"""Procedural materials. Everything is computed in object space (mm); parts only translate or turn about z."""
import bpy, math
class N:
    def __init__(s, name, reuse=False):
        m = bpy.data.materials.new(name); m.use_nodes = True; s.m = m; s.t = m.node_tree; s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial'); s._c = None
    def node(s, typ, inp=None, out=0, **props):
        n = s.t.nodes.new('ShaderNode'+typ)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (inp or {}).items():
            sock = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            elif v is not None:
                if sock.type == 'RGBA' and len(v) == 3: v = (*v, 1)
                sock.default_value = v
        return n if out is None else n.outputs[out]
    def f(s, op, *a, clamp=False): return s.node('Math', dict(enumerate(a)), operation=op, use_clamp=clamp)
    def v(s, op, *a, out=0, **k):
        d = dict(enumerate(a)); d.update(k); return s.node('VectorMath', d, out='Value' if op in ('LENGTH','DOT_PRODUCT','DISTANCE') else 0, operation=op)
    def xyz(s, v): n = s.node('SeparateXYZ', {0: v}, None); return n.outputs
    def comb(s, x=0, y=0, z=0): return s.node('CombineXYZ', {0: x, 1: y, 2: z})
    @property
    def co(s):
        if s._c is None: s._c = s.node('TexCoord', None, 'Object')
        return s._c
    def noise(s, vec, scale=1, detail=2, rough=.5, dist=0): return s.node('TexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}, 'Fac' if 'Fac' in s.t.nodes.new('ShaderNodeTexNoise').outputs else 0)
    def map(s, v, a, b, c, d): return s.node('MapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d})
    def mix(s, f, a, b):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'
        so = [i for i in n.inputs if i.enabled]
        for sock, v in zip(so, (f, a, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
            else: sock.default_value = (*v, 1) if sock.type == 'RGBA' and len(v) == 3 else v
        return [o for o in n.outputs if o.enabled][0]
    def world(s, v, kind='VECTOR'): return s.node('VectorTransform', {0: v}, vector_type=kind, convert_from='OBJECT', convert_to='WORLD')
    def bump(s, h, strength=.1, dist=.01, normal=None): return s.node('Bump', {'Height': h, 'Strength': strength, 'Distance': dist, 'Normal': normal})
    def surf(s, sh): s.t.links.new(sh, s.out.inputs['Surface']); return s.m
    def pbr(s, **k):
        ren = dict(base='Base Color', metal='Metallic', rough='Roughness', ior='IOR', normal='Normal', aniso='Anisotropic', tangent='Tangent', coat='Coat Weight', coatr='Coat Roughness', coatn='Coat Normal', trans='Transmission Weight', spec='Specular IOR Level', tint='Specular Tint', sheen='Sheen Weight', sss='Subsurface Weight', sssr='Subsurface Radius', ssss='Subsurface Scale', coattint='Coat Tint', anirot='Anisotropic Rotation')
        return s.node('BsdfPrincipled', {ren[a]: b for a, b in k.items()})

STEEL = (.66, .645, .625); GOLD = (.93, .62, .30); RHOD = (.70, .69, .68); BRASS = (.86, .60, .27); ROSE = (.90, .56, .38)
def smudge(n, lo, hi, scale=.35): return n.map(n.noise(n.co, scale, 5, .62), .35, .7, lo, hi)
def scratches(n, normal=None, s=.035):
    """hairlines: strongly stretched noise in two directions"""
    a = n.noise(n.node('Mapping', {'Vector': n.co, 'Rotation': (0, 0, .5), 'Scale': (14, .35, 1)}), 1, 1)
    b = n.noise(n.node('Mapping', {'Vector': n.co, 'Rotation': (0, 0, -1.1), 'Scale': (.3, 11, 1)}), 1, 1)
    return n.bump(n.f('ADD', n.f('GREATER_THAN', a, .72), n.f('GREATER_THAN', b, .74)), s, .004, normal)
def polished(name, col, rough=.05):
    n = N(name); return n.surf(n.pbr(base=col, metal=1., rough=smudge(n, rough*.7, rough*2.1), normal=scratches(n)))
def aniso(n, col, tan, h, rough=.26, an=.75, normal=None, bs=.12, coat=0, metal=1.):
    return n.surf(n.pbr(base=col, metal=metal, rough=rough, aniso=an, tangent=n.world(tan), normal=n.bump(h, bs, .01, normal), coat=coat, coatr=.03))
def circ(n, c=(0, 0)):
    p = n.v('SUBTRACT', n.co, (c[0], c[1], 0)); x, y, z = n.xyz(p); r = n.v('LENGTH', n.comb(x, y, 0)); return x, y, z, r
def brushed_circ(name, col, rough=.24, k=9., an=.7, metal=1., coat=0):
    """concentric lines (turned): scratches follow the circle"""
    n = N(name); x, y, z, r = circ(n); tan = n.comb(n.f('MULTIPLY', y, -1.), x, 0)
    h = n.noise(n.comb(n.f('MULTIPLY', r, k), n.f('MULTIPLY', z, k), 0), 1, 3)
    return aniso(n, col, tan, h, rough, an, metal=metal, coat=coat)
def sunray(name, col, rough=.3, an=.8, metal=1., coat=0., k=60., bs=.10):
    """lines run out from the centre"""
    n = N(name); x, y, z, r = circ(n); tan = n.comb(x, y, 0)
    d = n.v('NORMALIZE', n.comb(x, y, 0)); h = n.noise(n.v('SCALE', d, Scale=k), 1, 3)
    return aniso(n, col, tan, h, rough, an, metal=metal, coat=coat, bs=bs)
def brushed_lin(name, col, axis=(1, 0, 0), rough=.26, k=11.):
    n = N(name); sc = [k*.012 if abs(a) > .5 else k for a in axis]
    return aniso(n, col, n.comb(*axis), n.noise(n.v('MULTIPLY', n.co, tuple(sc)), 1, 3), rough, .75)
def geneva(name, col, ang=35, w=1.55, rough=.23):
    n = N(name); a = math.radians(ang); d = (math.cos(a), math.sin(a), 0); e = (-math.sin(a), math.cos(a), 0)
    u = n.f('DIVIDE', n.v('DOT_PRODUCT', n.co, d), w); f = n.f('SUBTRACT', n.f('FRACT', u), .5)
    t = n.f('MULTIPLY', f, 1.9); tan = n.v('ADD', n.v('SCALE', e, Scale=n.f('COSINE', t)), n.v('SCALE', d, Scale=n.f('SINE', t)))
    # arcs left by the turning abrasive
    vv = n.v('DOT_PRODUCT', n.co, e); arc = n.f('SUBTRACT', n.f('MULTIPLY', n.f('COSINE', n.f('MULTIPLY', f, 2.6)), .55), n.f('MULTIPLY', vv, 0.))
    h = n.noise(n.comb(n.f('MULTIPLY', n.f('SUBTRACT', n.f('MULTIPLY', f, w), n.f('MULTIPLY', arc, .3)), 16.), n.f('MULTIPLY', vv, .5), n.f('FLOOR', u)), 1, 3)
    nz = n.node('Normal') if False else None
    tilt = n.world(n.v('NORMALIZE', n.v('ADD', (0, 0, 1), n.v('SCALE', d, Scale=n.f('MULTIPLY', f, .22)))), 'NORMAL')
    g = n.node('NewGeometry', None, None); up = n.f('GREATER_THAN', n.f('ABSOLUTE', n.xyz(g.outputs['True Normal'])[2]), .9)
    m2 = n.node('Mix', None, None, data_type='VECTOR'); s = [i for i in m2.inputs if i.enabled]
    n.t.links.new(up, s[0]); n.t.links.new(g.outputs['Normal'], s[1]); n.t.links.new(tilt, s[2]); nn = [o for o in m2.outputs if o.enabled][0]
    return aniso(n, col, tan, h, rough, .8, normal=nn, bs=.10)
def perlage(name, col, p=.95, rough=.2):
    """overlapping turned spots: each spot is laid over its left and lower neighbours"""
    n = N(name); x, y, z = n.xyz(n.co); u, v = n.f('DIVIDE', x, p), n.f('DIVIDE', y, p); i, j = n.f('FLOOR', u), n.f('FLOOR', v)
    fx, fy = n.f('SUBTRACT', u, i), n.f('SUBTRACT', v, j); cur = None
    def vmix(f, a, b): return n.v('ADD', n.v('SCALE', a, Scale=n.f('SUBTRACT', 1., f)), n.v('SCALE', b, Scale=f))
    for dy in (0, 1):
        for dx in (0, 1):
            c = n.comb(n.f('SUBTRACT', fx, dx), n.f('SUBTRACT', fy, dy), n.f('ADD', n.f('ADD', i, dx), n.f('MULTIPLY', n.f('ADD', j, dy), 7.)))
            if cur is None: cur = c
            else: cur = vmix(n.f('LESS_THAN', n.v('LENGTH', n.v('MULTIPLY', c, (1, 1, 0))), .74), cur, c)
    cx, cy, idd = n.xyz(cur); r = n.v('LENGTH', n.comb(cx, cy, 0)); tan = n.comb(n.f('MULTIPLY', cy, -1.), cx, 0)
    h = n.noise(n.comb(n.f('MULTIPLY', r, 18.), idd, 0), 1, 2)
    return aniso(n, n.mix(n.map(r, .60, .74, 0., .5), col, tuple(c*.4 for c in col)), tan, h, rough, .85, bs=.16)
def blued(name='blued'):
    n = N(name); lw = n.node('LayerWeight', {'Blend': .35}, 'Facing')
    return n.surf(n.pbr(base=n.mix(lw, (.012, .045, .42), (.10, .05, .42)), metal=1., rough=.12, coat=.4, coatr=.04))
def ruby(name='ruby'):
    n = N(name); return n.surf(n.pbr(base=(.86, .012, .055), metal=0., rough=.02, ior=1.76, trans=.85))
def enamel(name, col, col2=None, sheen=.45, cloud=1.):
    """translucent enamel over a sunray-cut ground, polished"""
    n = N(name); x, y, z, r = circ(n); d = n.v('NORMALIZE', n.comb(x, y, 0))
    h = n.noise(n.v('SCALE', d, Scale=70.), 1, 3); depth = n.map(n.noise(n.co, .5, 4), .3, .7, 1-.15*cloud, 1+.12*cloud)
    base = n.mix(n.map(r, 5., 17.3, 0., 1.), col2 or col, col)
    base = n.v('SCALE', base, Scale=depth)
    ripple = n.bump(n.noise(n.co, .55, 2), .10, .05)
    return n.surf(n.pbr(base=base, metal=sheen, rough=.34, aniso=.8, tangent=n.world(n.comb(x, y, 0)), normal=n.bump(h, .10, .01), coat=1., coatr=.02, coatn=ripple))
def leather(name, col):
    n = N(name); uv = n.node('TexCoord', None, 'UV')
    def vor(s): return n.node('TexVoronoi', {'Vector': n.v('ADD', uv, n.v('SCALE', n.node('TexNoise', {'Vector': uv, 'Scale': .8}, 'Color'), Scale=.35)), 'Scale': s}, 'Distance', feature='DISTANCE_TO_EDGE')
    c = n.f('MINIMUM', n.map(vor(1.75), 0, .20, .1, 1), n.map(vor(3.9), 0, .14, .5, 1)); pores = n.noise(uv, 9, 3)
    h = n.f('ADD', c, n.f('MULTIPLY', pores, .25)); big = n.noise(uv, .12, 3)
    dark = tuple(x*.55 for x in col); base = n.mix(n.f('MULTIPLY', n.map(c, 0, 1, .25, 1.), n.map(big, .3, .7, .75, 1.)), dark, col)
    return n.surf(n.pbr(base=base, metal=0., rough=n.map(h, 0, 1.2, .62, .42), spec=.45, normal=n.bump(h, .45, .07), sheen=.12))
def plain(name, col, rough=.5, metal=0., **k):
    n = N(name); return n.surf(n.pbr(base=col, metal=metal, rough=rough, **k))
def sapphire(name='sapphire', ar=.35):
    """anti-reflective coated: straight-through view, weak blue-violet reflection growing at the rim"""
    n = N(name); fr = n.node('Fresnel', {'IOR': 1.76}); g = n.node('BsdfGlossy' if hasattr(bpy.types, 'ShaderNodeBsdfGlossy') else 'BsdfAnisotropic', {'Color': (.62, .66, 1.), 'Roughness': .0})
    t = n.node('BsdfTransparent', {'Color': (.985, .99, 1.)})
    return n.surf(n.node('MixShader', {0: n.f('MULTIPLY', fr, ar), 1: t, 2: g}))
def glass(name='glass', ior=1.6): 
    n = N(name); lp = n.node('LightPath', None, None).outputs
    return n.surf(n.node('MixShader', {0: n.f('MAXIMUM', lp['Is Shadow Ray'], lp['Is Diffuse Ray']), 1: n.node('BsdfGlass', {'IOR': ior, 'Roughness': 0.}), 2: n.node('BsdfTransparent')}))
