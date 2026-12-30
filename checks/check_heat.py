"""Engine-bay heat estimate: 1-D radial, time-stepped, per metre of length. usage: python check_heat.py
Not a substitute for thermocouples in a ground run. A = assumed. No heat along the length, no hot-gas leaks, no soak of the engine core."""
import math
SB=5.67e-8; K=273.15
def air_k(T): return .026*(T/300)**.8                    # W/mK
def blanket_k(T): return .035+1.0e-10*T**3+3e-5*T        # A: 128 kg/m3 fibre, about .06 at 200 C, .2 at 800 C
def rad(r1,e1,r2,e2,T1,T2): return 2*math.pi*r1*SB*(T1**4-T2**4)/(1/e1+r1/r2*(1/e2-1))
def cond(k,r1,r2,T1,T2): return 2*math.pi*k*(T1-T2)/math.log(r2/r1)
PLA=60.                                                   # C: plain foaming PLA; annealed LW-PLA-HT holds more, epoxy must be post-cured too
def run(name,layers,profile,flow_gap=None,flow=0.,L=.2,hot=.035,quiet=False,dt=.1,Tair=20):
    """layers: (label, r_in, r_out, k or fn, rho, c, e_in, e_out, cells). Between layers is an air gap (radiation + still air).
    flow: kg/s of cooling air through gap number flow_gap, length L"""
    N=[]
    for li,(lab,a,b,k,rho,c,ei,eo,n) in enumerate(layers):
        for j in range(n):
            r0,r1=a+(b-a)*j/n,a+(b-a)*(j+1)/n
            N.append(dict(l=li,lab=lab,r0=r0,r1=r1,rm=(r0+r1)/2,k=k,C=rho*c*math.pi*(r1*r1-r0*r0),ei=ei,eo=eo,T=Tair+K,pk=0))
    t=0; Ta=Tair+K
    for dur,Tg,hg,ho,*fx in profile:
        now=flow*(fx[0] if fx else 1)
        for _ in range(int(dur/dt)):
            q=[0.]*len(N); Tg_=Tg+K; q[0]+=2*math.pi*hot*hg*(Tg_-N[0]['T'])
            for i in range(len(N)-1):
                A,B=N[i],N[i+1]
                if A['l']!=B['l'] and B['r0']-A['r1']<1e-6:      # layers touching: half a cell each side
                    ka,kb=[(n['k'](n['T']) if callable(n['k']) else n['k']) for n in (A,B)]
                    f=2*math.pi*A['r1']*(A['T']-B['T'])/((A['r1']-A['rm'])/ka+(B['rm']-B['r0'])/kb); q[i]-=f; q[i+1]+=f
                elif A['l']==B['l']:
                    k=A['k'](.5*(A['T']+B['T'])) if callable(A['k']) else A['k']; f=cond(k,A['rm'],B['rm'],A['T'],B['T']); q[i]-=f; q[i+1]+=f
                else:
                    f=rad(A['r1'],A['eo'],B['r0'],B['ei'],A['T'],B['T'])
                    if now and A['l']==flow_gap:
                        area=math.pi*(B['r0']**2-A['r1']**2); V=now/1.0/area; D=2*(B['r0']-A['r1']); Re=V*D/2.5e-5; h=max(5.,(.023*Re**.8*.87 if Re>4000 else 5.)*.03/D)
                        hA,hB=h*2*math.pi*A['r1'],h*2*math.pi*B['r0']; NTU=(hA+hB)*L/(now*1005)
                        Tw=(hA*A['T']+hB*B['T'])/(hA+hB); Tm=Tw+(Ta-Tw)*math.exp(-NTU)     # air at the far (hottest) end
                        q[i]-=f+hA*(A['T']-Tm); q[i+1]+=f+hB*(Tm-B['T'])
                    else:
                        gap=B['r0']-A['r1']; dT=max(0,A['T']-B['T']); k=air_k(.5*(A['T']+B['T'])); Ra=9.8*dT*gap**3/(.5*(A['T']+B['T'])*3e-5**2)*.7; k*=max(1,.2*Ra**.25)
                        g=cond(k,A['r1'],B['r0'],A['T'],B['T']); q[i]-=f+g; q[i+1]+=f+g
            Z=N[-1]; q[-1]-=2*math.pi*Z['r1']*(ho*(Z['T']-Ta)+.9*SB*(Z['T']**4-Ta**4))
            for i,n in enumerate(N): n['T']+=q[i]*dt/n['C']; n['pk']=max(n['pk'],n['T'])
            t+=dt
    out={}
    for n in N: out[n['lab']]=max(out.get(n['lab'],0),n['pk']-K)
    if not quiet: print(f'  {name:58s} '+', '.join(f'{k} {v:.0f}' for k,v in out.items())+('   OK' if out['printed body']<PLA else '   TOO HOT'))
    return out
steel=lambda a,b,l,ei=.7,eo=.7:(l,a,b,18,7900,500,ei,eo,1)
pla=lambda a,b:('printed body',a,b,.06,500,1500,.9,.9,6)   # A: foamed core
fibre=lambda a,b,l='blanket',eo=.8:(l,a,b,blanket_k,128,1000,.8,eo,6)
# (seconds, gas C, gas-side W/m2K, outside W/m2K): start+hover, cruise, land, then engine off with the heat still in the metal
FLIGHT=[(75,700,330,10),(900,520,200,45),(75,700,330,10),(600,60,8,6)]
GROUND=[(300,750,330,8),(600,60,8,6)]
OFF=lambda P:P[:-1]+[P[-1]+(0,)]            # fans stop with the engine
foil=.25                                    # A: bright stainless foil facing
def bay(): return [steel(.0346,.0354,'pipe'),('pipe wrap',.0359,.0459,blanket_k,128,1000,.8,foil,6),('liner',.0678,.0681,18,7900,500,foil,.7,1),fibre(.0688,.0748,eo=foil),('printed body',.081,.092,.06,500,1500,.9,.9,6)]
def tail(): return [('nozzle',.0411,.0421,18,7900,500,.7,foil,1),('carrier',.0600,.0612,18,7900,500,foil,.7,1),fibre(.0614,.067,eo=foil),('printed body',.072,.082,.06,500,1500,.9,.9,6)]
def old1(): return [steel(.0346,.0354,'pipe'),steel(.0678,.0681,'liner'),fibre(.0688,.0748),pla(.076,.100)]
def old2(): return [steel(.0411,.0421,'nozzle'),steel(.0598,.0610,'carrier'),pla(.0638,.0820)]
CASES=[]
for nm,L1,L2,P,fl,Ta in (('BEFORE this redesign, flight',old1,old2,FLIGHT,0,20),('flight, both fans (15 g/s), kept on 10 min after',bay,tail,FLIGHT,.015,20),('5 min tied down, both fans, kept on after',bay,tail,GROUND,.015,20),
    ('flight, one fan only (7.5 g/s)',bay,tail,FLIGHT,.0075,20),('flight, fans stop with the engine',bay,tail,OFF(FLIGHT),.015,20),('flight, both fans dead',bay,tail,FLIGHT,0,20),('flight, both fans, 35 C day',bay,tail,FLIGHT,.015,35)):
    CASES+=[(nm+' | engine bay',L1,P,3 if L1 is bay else None,fl,.4,.035,Ta),(nm+' | gimbal area',L2,P,2 if L2 is tail else None,fl,.12,.041,Ta)]
def go(c): n,L,P,g,fl,Ln,h,Ta=c; return n,run(n,L(),P,g,fl,Ln,h,True,.1,Ta)
if __name__=='__main__':
    from multiprocessing import Pool
    print('peak temperatures, C; printed body must stay under %.0f'%PLA)
    with Pool(4) as p:
        for n,o in p.imap(go,CASES): print(f'  {n:66s} body {o["printed body"]:4.0f} {"ok     " if o["printed body"]<PLA else "TOO HOT"}  '+', '.join(f'{k} {v:.0f}' for k,v in o.items() if k!='printed body'),flush=True)
