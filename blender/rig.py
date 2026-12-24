"""Shared Cycles setup. `from rig import setup, render` (sys.path must hold the night-three folder).
render() takes a machine-wide lock: only one Cycles render uses the 4 GB GPU at a time."""
import bpy, os, time, msvcrt
LOCK = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.gpu.lock')
def setup(scene, w, h, samples=64, denoise=True, exr=False):
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    scene.render.engine = 'CYCLES'; c = scene.cycles
    c.device = 'GPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.use_denoising = denoise
    if denoise: c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True
    r = scene.render; r.resolution_x = w; r.resolution_y = h; r.resolution_percentage = 100
    r.use_persistent_data = False  # each process that keeps its scene on the 4 GB card slows everybody
    r.image_settings.file_format = 'OPEN_EXR' if exr else 'PNG'
    if exr: r.image_settings.color_depth = '16'
def render(scene, path, **kw):
    f = open(LOCK, 'a+'); t = time.time()
    while True:
        try: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
        except OSError: time.sleep(.04)
    w = time.time() - t; t = time.time()
    try:
        scene.render.filepath = path; bpy.ops.render.render(write_still=True, **kw)
    finally:
        f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1); f.close(); time.sleep(.25)  # let a waiting project in
    print(f'RENDER {path} {time.time()-t:.1f}s (waited {w:.0f}s)', flush=True)
