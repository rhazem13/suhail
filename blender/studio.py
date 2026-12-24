"""Light, table and camera."""
import bpy, math
from mathutils import Vector, Matrix
import mats as M
def scene_reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
def look(o, target, up=(0, 0, 1)):
    z = (Vector(o.location)-Vector(target)).normalized(); x = Vector(up).cross(z)
    if x.length < 1e-4: x = Vector((1, 0, 0))
    x.normalize(); y = z.cross(x); o.matrix_world = Matrix.Translation(o.location) @ Matrix((x, y, z)).transposed().to_4x4()
def soft(name, loc, target, w, h, power, col=(1, .96, .90), edge=.35, up=(0, 0, 1), grad=0):
    """softbox: an emitting card, bright in the middle, falling off at the edges. grad tilts the brightness along x"""
    me = bpy.data.meshes.new(name); me.from_pydata([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [], [(0, 1, 2, 3)]); l = me.uv_layers.new(); 
    for i, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): l.data[i].uv = uv
    n = M.N(name); x, y, _ = n.xyz(n.node('TexCoord', None, 'UV'))
    def fall(t): return n.map(n.f('ABSOLUTE', n.f('SUBTRACT', t, .5)), .5, .5-.5*edge, 0, 1)
    s = n.f('MULTIPLY', fall(x), fall(y)); s = n.f('POWER', s, 1.3)
    if grad: s = n.f('MULTIPLY', s, n.map(x, 0, 1, 1-grad, 1))
    val = n.node('Value', None); val.default_value = power
    g = n.node('NewGeometry', None, 'Backfacing'); s = n.f('MULTIPLY', n.f('MULTIPLY', s, val), g)
    me.materials.append(n.surf(n.node('Emission', {'Color': col, 'Strength': s})))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; look(o, target, up); o.visible_camera = False; o.visible_shadow = False
    o['val'] = val.node.name; return o
def power(o, p): o.data.materials[0].node_tree.nodes[o['val']].outputs[0].default_value = p
def flag(name, loc, target, w, h, col=(.004, .003, .003)):
    me = bpy.data.meshes.new(name); me.from_pydata([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [], [(0, 1, 2, 3)]); me.materials.append(M.plain(name, col, 1.))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = loc; look(o, target); o.visible_camera = False; o.visible_shadow = False; o.visible_diffuse = False; return o
def world(top=(.30, .10, .018), bottom=(.05, .014, .003), strength=1., cam=None):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; n = M.N.__new__(M.N); n.t = w.node_tree; n.t.nodes.clear(); n._c = None; n.out = n.t.nodes.new('ShaderNodeOutputWorld')
    x, y, z = n.xyz(n.node('TexCoord', None, 'Generated')); g = n.map(z, -.4, .9, 0, 1); env = n.node('Background', {'Color': n.mix(g, bottom, top), 'Strength': strength})
    if cam:
        u, v, _ = n.xyz(n.node('TexCoord', None, 'Window')); d = n.v('LENGTH', n.comb(n.f('MULTIPLY', n.f('SUBTRACT', u, cam.get('cx', .5)), cam.get('ax', 1.)), n.f('SUBTRACT', v, cam.get('cy', .6)), 0))
        cb = n.node('Background', {'Color': n.mix(n.node('MapRange', {'Value': d, 'From Min': 0., 'From Max': cam.get('r', .95)}, interpolation_type='SMOOTHSTEP'), cam['a'], cam['b']), 'Strength': 1.})
        env = n.node('MixShader', {0: n.node('LightPath', None, 'Is Camera Ray'), 1: env, 2: cb})
    n.t.links.new(env, n.out.inputs['Surface']); return w
def table(z=-7.0, col=(.72, .285, .028), rough=.62):
    """saffron-dyed paper, slightly fibrous, sweeping up behind"""
    import math
    me = bpy.data.meshes.new('table'); s = 900; me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); n = M.N('table')
    fib = n.noise(n.co, 5.5, 5, .7); big = n.noise(n.co, .02, 3); base = n.mix(n.map(big, .3, .7, 0, 1), tuple(c*.86 for c in col), col)
    me.materials.append(n.surf(n.pbr(base=base, metal=0., rough=rough, spec=.3, normal=n.bump(fib, .22, .10))))
    o = bpy.data.objects.new('table', me); bpy.context.scene.collection.objects.link(o); o.location.z = z; return o
def camera(loc, target, lens=100, sensor=36, blur=0, focus=None, up=(0, 1, 0)):
    """blur = lens opening in mm (diameter); focus = point"""
    sc = bpy.context.scene; c = sc.camera
    if not c: d = bpy.data.cameras.new('cam'); c = bpy.data.objects.new('cam', d); sc.collection.objects.link(c); sc.camera = c; d.clip_start = .5; d.clip_end = 5000; d.sensor_width = sensor; d.sensor_fit = 'HORIZONTAL'
    c.location = loc; look(c, target, up); d = c.data; d.lens = lens
    if blur:
        d.dof.use_dof = True; f = Vector(focus or target)-Vector(loc); d.dof.focus_distance = f.dot(-(c.matrix_world.to_3x3() @ Vector((0, 0, 1)))); d.dof.aperture_fstop = lens*.001/blur
    else: d.dof.use_dof = False
    return c
def grade(scene, look_='AgX - Medium High Contrast', exposure=0):
    v = scene.view_settings; scene.display_settings.display_device = 'sRGB'; v.view_transform = 'AgX'; v.look = look_; v.exposure = exposure
def spherical(target, az, el, d):
    a, e = math.radians(az), math.radians(el); return (target[0]+d*math.cos(e)*math.cos(a), target[1]+d*math.cos(e)*math.sin(a), target[2]+d*math.sin(e))
