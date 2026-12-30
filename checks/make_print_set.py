"""Turn sliced pieces into the final print set: name, mirror left wing, lay on bed, check 256 mm printer fit and total volume."""
import sys, os, glob, math; sys.path.insert(0,'checks')
import numpy as np
from check_fit import load, vol, bb
src=sys.argv[1]
def save(T,f):
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); l=np.linalg.norm(n,axis=1,keepdims=True); n/=np.where(l>0,l,1)
    r=np.zeros(len(T),dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]); r['n']=n; r['v']=T
    open(f,'wb').write(b'jet vtol'.ljust(80,b'\0')+len(T).to_bytes(4,'little')+r.tobytes())
def lay(T):
    best=None; V=np.unique(T.reshape(-1,3).round(1),axis=0)
    for up,ax in enumerate(((1,2,0),(2,0,1),(0,1,2))):
        H=np.ptp(V[:,ax[2]]); q=V[:,ax[:2]]
        for t in range(0,90,1):
            c,s=math.cos(math.radians(t)),math.sin(math.radians(t)); w=max(np.ptp(q@[c,-s]),np.ptp(q@[s,c]))
            k=max(w,H)
            if best is None or k<best[0]-.01: best=(k,w,H,ax,c,s)
    k,w,H,ax,c,s=best; R=np.array([[c,-s,0],[s,c,0],[0,0,1]]); O=T[:,:,ax]@R.T; return w,H,O-O.reshape(-1,3).min(0)
flip=lambda T:(T*[-1,1,1])[:,::-1]
P={os.path.basename(f)[3:-4]:load(f) for f in glob.glob(src+'/pc_*.stl')}
w={k:v for k,v in P.items() if k.startswith('W')}; c={k:v for k,v in P.items() if k.startswith('C')}
print('wing pieces vs whole wing: %.0f / %.0f mm3'%(sum(map(vol,w.values())),vol(load('stl/Wing_R.stl'))))
print('centre pieces vs whole centre: %.0f / %.0f mm3'%(sum(map(vol,c.values())),sum(vol(load(f'stl/Center_{q}.stl')) for q in ('Rear','Mid','Front'))))
for f in glob.glob('print/*.stl'): os.remove(f)
out={}
for i,(k,T) in enumerate(sorted(w.items(),key=lambda e:(round(bb(e[1])[0][0]),bb(e[1])[0][1])),1):
    out[f'wing_R_{i:02d}']=T; out[f'wing_L_{i:02d}']=flip(T)
for i,(k,T) in enumerate(sorted(c.items(),key=lambda e:(round(bb(e[1])[0][1]),bb(e[1])[0][0])),1):
    out[f'centre_{i:02d}_{"R" if bb(T)[1][0]>10 else "L"}']=T
for k in ('Hatch_Computer','Hatch_Fuel','Hatch_Valve_Bay','Fuel_Sensor_Clamp','Elevon_R','Roll_Fan_Mount_R'):
    T=load(f'stl/{k}.stl'); out[k.lower()]=T
    if k.endswith('_R'): out[k.lower()[:-2]+'_l']=flip(T)
bad=0; rows=[]
for k,T in out.items():
    W,H,O=lay(T); lo,hi=bb(T); ok=max(W,H)<=250; bad+=not ok; save(O,f'print/{k}.stl'); rows.append((k,W,H,lo,hi))
    if not k.startswith('wing_L'): print(f'{k:20s} bed {W:4.0f} height {H:4.0f} {"ok" if ok else "TOO BIG"}   {vol(T)/1000:6.0f} cm3   x {lo[0]:.0f}..{hi[0]:.0f} y {lo[1]:.0f}..{hi[1]:.0f}')
print(len(out),'print files,',bad,'too big')
