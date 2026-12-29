"""entrance drive-in over the new banks: grade per metre and steps, on the plan's rows (offline check)"""
import json
from mine_fit import *
P=json.load(open(R+'/dc_work/metropolis/level_merge/level_merge_mines.json'))['levels']['Highland']; I=json.load(open(R+'/dc_work/restaurants/highland_sites.json'))
for s in ('Nickel','Tin','Copper'):
    ob=[l.split() for l in open(R+f'/dc_work/restaurants/banks/SM_HL_Bank_{s}.obj')]; v=np.array([[float(a) for a in l[1:]] for l in ob if l[0]=='v'])/100*[1,-1,1]; f=np.array([[int(a)-1 for a in l[1:]] for l in ob if l[0]=='f'])
    b=next(r for r in P['add'] if r['actor_label']==f'Highland_{s}_Bank'); T=[T0[s],xf(b,v)[f]]
    for r in rows:
        if r['actor_label'] in(f'Highland_{s}_Pad',f'Highland_{s}_Ramp'): q=geo(r['asset_path'][6:].split('.')[0]); T.append(xf(r,q[0])[q[1]])
    T=np.concatenate(T); c=np.array(SITES[s]); a=np.radians(I[s]['entrance_yaw']); n=np.array([np.cos(a),np.sin(a)]); t=np.array([-n[1],n[0]]); d=np.arange(0,42,.25); g=st=0
    for o in (-1.5,0,1.5): h=height(T,c+n*d[:,None]+t*o); g=max(g,abs(h[4:]-h[:-4]).max()); st=max(st,abs(np.diff(h)).max())
    print(s,'worst grade over 1 m',round(100*g),'%  biggest 25 cm step',round(st,2),'m'); assert g<.34 and st<.15
