from scenes import *
w=sys.argv[1]; u=float(sys.argv[2]); 
W,H=(1600,900) if w=='land' else (832,1664)
sc,P=make(W,H,int(sys.argv[3])); L=hero_lights(); sweep_at(L['sweep'],u); hero_cam(w); pose(10,8,37); render(sc,LOOK+f'hero-{w}.png')
if w=='land': cfg_cam(); power(L['key'], 10); soft('over', (-30, 40, 230), (0, 0, 0), 150, 150, 2.2, col=(1, .985, .97), edge=.9); render(sc,LOOK+'cfg.png')
