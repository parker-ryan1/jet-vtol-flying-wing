"""Fuel system and wiring: can the tanks slide in, do hoses/wires have a clear path, does fuel reach the engine in both attitudes.
usage: python check_fuel_and_wiring.py <stl folder>"""
import sys,math; sys.path.insert(0,'checks')
import numpy as np
from check_fit import P,bb,overlap
def inside(T,pts):
    pts=np.asarray(pts,float)+[.00137,.00191,0]; l,h=pts.min(0),pts.max(0); lo,hi=T.min(1),T.max(1)
    T=T[(hi[:,0]>=l[0])&(lo[:,0]<=h[0])&(hi[:,1]>=l[1])&(lo[:,1]<=h[1])&(hi[:,2]>=l[2])]; n=np.zeros(len(pts),int)
    if not len(T): return n>0
    lo,hi=T.min(1),T.max(1); A0,B0,C0=T[:,0],T[:,1],T[:,2]; det=(B0[:,0]-A0[:,0])*(C0[:,1]-A0[:,1])-(C0[:,0]-A0[:,0])*(B0[:,1]-A0[:,1]); D0=det; good=abs(det)>1e-10
    for i in range(0,len(pts),44):
        q=pts[i:i+44]; a,b=q.min(0),q.max(0); k=good&(hi[:,0]>=a[0])&(lo[:,0]<=b[0])&(hi[:,1]>=a[1])&(lo[:,1]<=b[1])
        A,B,C,det=A0[k],B0[k],C0[k],D0[k]; p=q[:,None]; X,Y=p[...,0],p[...,1]
        u=((X-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(Y-A[:,1]))/det; v=((B[:,0]-A[:,0])*(Y-A[:,1])-(X-A[:,0])*(B[:,1]-A[:,1]))/det
        z=A[:,2]+u*(B[:,2]-A[:,2])+v*(C[:,2]-A[:,2]); n[i:i+44]=((u>=0)&(v>=0)&(u+v<=1)&(z>p[...,2])).sum(1)
    return n%2==1
def tube(path,d,step=1.5):
    out=[]
    for a,b in zip(np.array(path[:-1],float),np.array(path[1:],float)):
        L=np.linalg.norm(b-a); w=(b-a)/L; u=np.cross(w,[0,0,1.] if abs(w[2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); v=np.cross(w,u)
        for t in np.linspace(0,1,int(L/step)+2):
            c=a+(b-a)*t; out.append(c); out+= [c+d/2*(math.cos(q)*u+math.sin(q)*v) for q in np.arange(0,2*math.pi,math.pi/5)]
    return np.array(out)
def route(name,path,d,ends=()):
    pts=tube(path,d); hit={}
    for k,T in P.items():
        if k in ends: continue
        l,h=bb(T)
        if (pts.max(0)<l).any() or (pts.min(0)>h).any(): continue
        near=((pts>=l)&(pts<=h)).all(1); m=np.zeros(len(pts),bool)
        if near.any(): m[near]=inside(T,pts[near])
        if m.any(): hit[k]=(int(m.sum()),tuple(int(q) for q in pts[m].mean(0).round()))
    print(f'  {"CLEAR  " if not hit else "BLOCKED"} {name}',hit or ''); return not hit
def job(a):
    q,s,dx=a; return a,overlap(P['Fuel_Tank_'+q]+[s*dx,0,0],P['Center_Mid'],1.5)
def job_eng(a):
    k,dy,n=a; return a,overlap(P[k]+[0,dy,0],P[n],1.5)
if __name__=='__main__':
    from multiprocessing import Pool
    do=sys.argv[2:] or ['slides','routes']; bad=0
    if 'slides' in do:
        with Pool(4) as pool: SL=pool.map(job,[(q,s,dx) for q,s in (('R',1),('L',-1)) for dx in (2,10,25,50,80,105)],chunksize=1)
        with Pool(4) as pool: EN=pool.map(job_eng,[(k,dy,n) for k in P if k=='Metal_Engine_Mount' or 'Turbojet' in k for dy in (3,15,40,80,130,190) for n in ('Center_Mid','Hot_Liner_Stainless','Hot_Ceramic_Blanket')],chunksize=1)
        w=[(a,round(float(o[0])),o[1]) for a,o in EN if o[0]]; bad+=bool(w); print('== engine and mount slide in from the front:','BLOCKED '+str(w) if w else f'clear at every step ({len(EN)} checks)')
        from check_fit import crossings
        for z in (1,-1):
            I,Z=crossings(P['Center_Mid'],np.array([.013,.513]),np.array([452.517,453.017])); w=(Z*z>88).any(); bad+=bool(w); print('   mount screw reachable from',('above' if z>0 else 'below')+':','NO' if w else 'yes')
        print('== tank slides in from the wing side (hose fed through first)')
        for q,s in (('R',1),('L',-1)):
            w=[(a[2],)+o for a,o in SL if a[0]==q]
            w=[(a,round(float(b)),c) for a,b,c in w if b]; bad+=bool(w); print('  tank',q,'BLOCKED' if w else 'clear at every step',w or '')
    if 'routes' not in do: print('RESULT:','all clear' if not bad else f'{bad} problem(s)'); sys.exit()
    print('== hoses (outside diameter)')
    ok=[]
    for q,s in (('R',1),('L',-1)):
        ok+=[route(f'tank {q} to filter, 6 mm',[(s*112,557,-40),(s*112,577,-40)],6),route(f'filter {q} to nose, 6 mm',[(s*112,636,-40),(s*112,701,-40)],6),
             route(f'nose crossing {q}, 6 mm',[(s*110,703,-41.3),(s*37,703,-71.7)],6)]
    ok+=[route('left line across to tee and header, 6 mm',[(-37,703,-71.7),(-28,703,-69.5),(14,703,-68.5)],6),
     route('header to valve, 6 mm',[(20,797.5,-76.5),(20,802,-76.5),(12,808,-76.5),(-6,808,-77),(-16,800,-79),(-19,790,-80.5),(-19,762,-80.5)],6),
     route('valve to flow sensor, 6 mm',[(-19,710,-80.5),(-19,684,-81),(-19,665,-83.7)],6),
     route('flow sensor to engine, 6 mm',[(49,659,-83.7),(49,650,-83.7),(47,642.3,-75.9),(42.5,629.4,-59.8),(38,612,-44),(34.3,596,-35),(34.3,579,-34.3)],6)]
    print('== vent air path'); ok+=[route(f'vent {q}, 6 mm',[(s*112,534,52),(s*112,534,99)],6) for q,s in (('R',1),('L',-1))]
    print('== wires (bundle diameter)')
    ok+=[route('flow sensor to battery bay, 5 mm',[(52.6,676,-77),(85.2,676,-25)],5),
     route('engine cable, under-nose bay to battery bay, 7 mm',[(-94,672,-71.5),(-94,672,-25)],7),
     route('engine cable, engine to under-nose bay, 9 mm',[(-59.5,647,-77),(-50.5,629,-53.3)],9),
     route('valve servo to battery bay, 6 mm',[(-36,745,-71),(-81.6,745,-25.4)],6), route('lower bay to right battery bay, 6 mm',[(38,745,-69),(81.6,745,-25.4)],6)]
    for q,s in (('R',1),('L',-1)): ok+=[route(f'cooling fan {q} power, 3 mm',[(s*52,588,84.7),(s*70,588,71.2)],3,('REF_Cooling_Fan_'+q,))]
    for q,s in (('R',1),('L',-1)):
        ok+=[route(f'side rangefinder {q}, 5 mm',[(s*157.5,700,12),(s*104,700,12)],5), route(f'pitot {q} tube, 5 mm',[(s*146,665,0),(s*109,665,0),(s*97.5,655.4,0)],5,('REF_Pitot','REF_Pitot_L')),
         route(f'battery bay {q} up to computer, 9 mm',[(s*80.6,740,25.5),(s*36,740,71)],9),
         route(f'bay temperature {q}, 3 mm',[(s*69,520,71),(s*56,520,57.6)],3,('REF_Bay_Temp_'+q,)), route(f'main harness {q}, 7 mm',[(s*70,510,72),(s*70,700,72)],7)]
    print('== side rangefinder beams (14 mm at each lens, out to 1.2 m)')
    ok+=[route(f'beam {q}, lens z={z}',[(s*176,700,z),(s*1200,700,z)],14) for q,s in (('R',1),('L',-1)) for z in (-10,10)]
    bad+=ok.count(False)
    print('== fuel')
    A=lambda x0,x1,y0,y1,z0,z1:(x1-x0)*(y1-y0)*(z1-z0)/1e6
    V=A(92,196.5,287.5,413.7,-49.5,49.5)+A(92,196.5,415.2,542.5,-49.5,49.5)-math.pi*9*250/1e6
    lev=104.5*253.5*(49.5-48.3)/1e6; hov=104.5*(295-287.5)*99/1e6
    print(f'  tank {V:.2f} L each; cannot be reached: level {lev*1000:.0f} ml, hovering {hov*1000:.0f} ml (old outlet when hovering: about {104.5*250*99/1e3:.0f} ml)')
    mu,rho=1.3e-3,800.
    def dp(Qml,d,L,K=0):
        Q=Qml/6e7; v=Q/(math.pi*d*d/4); Re=rho*v*d/mu; f=64/Re if Re<2300 else .316/Re**.25; return (f*L/d+K)*rho*v*v/2
    for nm,Q,head in (('full power, nose-up',820,.27),('cruise',215,.05)):
        base={'tank tube+hose, half flow each':dp(Q/2,.004,.57,3),'filter (3 mm, K=4 assumed)':dp(Q/2,.003,.01,4),'tee, header, tubing':dp(Q,.004,.35,6),'valve (4 mm bore, K=1)':dp(Q,.004,.02,1),'lift':rho*9.81*head}
        t=sum(base.values()); print(f'  suction at engine, {nm} {Q} ml/min: {t/1000:.1f} kPa without a flow sensor ('+', '.join(f'{k} {v/1000:.2f}' for k,v in base.items())+')')
        for d in (.0016,.003): print(f'     flow sensor with {d*1000:.1f} mm nozzle (K=1 to 1.5) adds {dp(Q,d,0,1)/1000:.1f}-{dp(Q,d,0,1.5)/1000:.1f} kPa -> {(t+dp(Q,d,0,1.5))/1000:.1f} kPa')
    a=dp(410,.004,.57,3)+dp(410,.003,.01,4); print(f'  uneven draw: a 10 % line mismatch settles at {a*.1/(rho*9.81)*1000:.0f} mm level difference = {a*.1/(rho*9.81)*104.5*99*1e-3*1000:.0f} ml in hover')
    print(f'  flow sensor signal (6800 pulses/L): idle {138*6.8/60:.0f} Hz, full {820*6.8/60:.0f} Hz')
    vol=math.pi*4*(150+130)/1000; print(f'  after the valve shuts, {vol+3:.0f} ml remains downstream: about {(vol+3)/820*60:.1f} s at full power, {(vol+3)/138*60:.1f} s at idle')
    print('RESULT:',f'{bad} problem(s)' if bad else 'all clear')
