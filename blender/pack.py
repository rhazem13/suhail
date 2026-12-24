"""raw png → public/m : webp, crops, shadow atlases, meta.json. pack.py [land] [port]"""
import sys, os, json, glob
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageFilter
import numpy as np
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); ex = ThreadPoolExecutor(8)
for w in sys.argv[1:] or ('land', 'port'):
    raw = lambda p: os.path.join(R, 'raw', p); O = os.path.join(R, 'public', 'm', w); [os.makedirs(os.path.join(O, d), exist_ok=True) for d in ('hero', 'film', 'back', 'cfg')]
    def conv(a, b, q):
        if not os.path.exists(b) or os.path.getmtime(b) < os.path.getmtime(a): Image.open(a).convert('RGB').save(b, 'WEBP', quality=q, method=5)
    fut = []
    D = raw(f'hero_{w}'); cam = json.load(open(D+'/cam.json')); crop = {}; atlas = {}
    pl = sorted(glob.glob(D+'/plate_*.png')); fut += [ex.submit(conv, p, f'{O}/hero/{os.path.basename(p)[:-4]}.webp', 86) for p in pl]
    fut.append(ex.submit(conv, pl[round((.27-.0)*(len(pl)-1))], f'{O}/hero/still.webp', 84))
    base = np.asarray(Image.open(D+'/sh_base.png').convert('L'), float)
    for h, n in cam['steps'].items():
        crop[h] = []; cols = 10; rows = -(-n//cols); im0 = Image.open(D+'/sh_base.png'); sw, sh = im0.size; at = Image.new('L', (cols*sw, rows*sh), 255)
        for k in range(n):
            im = Image.open(f'{D}/{h}_{k:02d}.png').convert('RGBA'); W, H = im.size; b = im.getchannel('A').point(lambda v: 255 if v > 2 else 0).getbbox(); b = (max(0, b[0]-3), max(0, b[1]-3), min(W, b[2]+3), min(H, b[3]+3))
            crop[h].append([round(b[0]/W, 5), round(b[1]/H, 5), round((b[2]-b[0])/W, 5), round((b[3]-b[1])/H, 5)]); im.crop(b).save(f'{O}/hero/{h}_{k:02d}.webp', 'WEBP', quality=88, method=5)
            s = np.asarray(Image.open(f'{D}/sh_{h}_{k:02d}.png').convert('L'), float); r = np.clip((s+3)/(base+3), 0, 1); at.paste(Image.fromarray((r*255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.1)), ((k % cols)*sw, k//cols*sh))
        at.save(f'{O}/hero/sh_{h}.webp', 'WEBP', quality=80, method=5); atlas[h] = [cols, rows]
    B = raw(f'back_{w}'); back = json.load(open(B+'/cam.json')); fut += [ex.submit(conv, f'{B}/{i:02d}.png', f'{O}/back/{i:02d}.webp', 84) for i in range(back['n'])]
    m = Image.new('RGB', (96*back['n'], 96)); 
    for i in range(back['n']):
        b = Image.open(f"{raw('back_land')}/ball_{i:02d}.png").convert('RGBA'); a = np.asarray(b, float); c = a[..., :3]; al = a[..., 3]
        # fill outside the disc with the rim colour
        yy, xx = np.mgrid[0:96, 0:96]; dx, dy = xx-47.5, yy-47.5; rr = np.hypot(dx, dy); f = np.minimum(1, 44.5/np.maximum(rr, 1e-3)); sx, sy = np.clip(np.round(47.5+dx*f), 0, 95).astype(int), np.clip(np.round(47.5+dy*f), 0, 95).astype(int); m.paste(Image.fromarray(c[sy, sx].astype('uint8')), (96*i, 0))
    m.save(f'{O}/back/matcap.webp', 'WEBP', quality=95)
    fut += [ex.submit(conv, p, f'{O}/cfg/{os.path.basename(p)[:-4]}.webp', 86) for p in glob.glob(raw(f'cfg_{w}/*.png'))]
    fl = sorted(glob.glob(raw(f'film_{w}/*.png'))); fut += [ex.submit(conv, p, f'{O}/film/{os.path.basename(p)[:-4]}.webp', 78) for p in fl]
    loop = None; LP = raw(f'loop_{w}')
    if os.path.exists(LP+'/23.png'):
        loop = json.load(open(LP+'/loop.json')); im0 = Image.open(LP+'/00.png'); lw, lh = im0.size; sheet = Image.new('RGB', (lw*6, lh*4)); [sheet.paste(Image.open(f'{LP}/{i:02d}.png').convert('RGB'), ((i % 6)*lw, i//6*lh)) for i in range(24)]; sheet.save(f'{O}/film/loop.webp', 'WEBP', quality=80, method=5)
    flow = None
    if os.path.exists(raw(f'flow_{w}.json')): flow = json.load(open(raw(f'flow_{w}.json'))); open(O+'/film/flow.bin', 'wb').write(open(raw(f'flow_{w}.bin'), 'rb').read())
    a = cam['aspect']
    lp = raw(f'loupe_{w}'); fut += [ex.submit(conv, p, f'{O}/cfg/loupe_{os.path.basename(p)[:-4]}.webp', 80) for p in glob.glob(lp+'/*.png')]
    json.dump(dict(loupe=json.load(open(lp+'/rect.json')), loop=loop, flow=flow, cam=cam, crop=crop, atlas=atlas, back=back, film=240 if w == 'land' else 160, labels=json.load(open(B+'/labels.json')), aspect=dict(film=a, cfg=a)), open(O+'/meta.json', 'w'), separators=(',', ':'))
    [f.result() for f in fut]; print(w, len(fl), 'film frames', sum(os.path.getsize(p) for p in glob.glob(O+'/**/*', recursive=True) if os.path.isfile(p))/1e6, 'MB')
