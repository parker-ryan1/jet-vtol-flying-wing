"""Hover simulation: can one gimballed, slow-reacting jet plus two roll fans hold this plane up?
6 degrees of freedom (small-angle attitude), tail-sitter upright. Includes engine lag, gimbal servo limits, sensor delay and noise,
gusts, and a real plane that differs from the controller's numbers. Not flight code. A = assumed.
usage: python sim_hover.py [mass kg] [case ...]   cases: hover wind lag takeoff land limits"""
import sys, math
import numpy as np
G=9.81; DEG=math.pi/180; clip=np.clip
def sim(n,m,mode,gust,lag=5.,fan=3.,seed=1,cpx=1.,Tcap=250.,lead=.8,dt=.004):
    r=np.random.default_rng(seed); u=lambda s,k=1:1+s*r.uniform(-1,1,(n,k)); c0=lambda a:a[:,0]
    I0=np.array([.82,1.65,.88]); I=I0*u(.15,3); arm0=.332; arm=c0(arm0*u(.06)); mt=c0(m*u(.04)); Tmax=c0(Tcap*u(.03)); Tmin=12.
    bias=r.uniform(-.7,.7,(n,2))*DEG                     # A: thrust line off centre
    cp=r.uniform(-.03,.08,n)*cpx                             # A: wind force acts this far above the balance point, m
    A,CD=np.array([1.13,.20]),np.array([1.2,.9])         # wing area facing the wind belly-on / edge-on; A: drag coefficients
    p,v,th,w,g,gc=np.zeros((n,3)),np.zeros((n,3)),np.zeros((n,3)),np.zeros((n,3)),np.zeros((n,2)),np.zeros((n,2))
    f,fc,Iz,It,Ip,gu=np.zeros(n),np.zeros(n),np.zeros(n),np.zeros((n,3)),np.zeros((n,2)),np.zeros((n,2))
    p[:,2]={'hover':3.,'land':4.,'takeoff':0.}[mode]; zr=p[:,2].copy(); T=np.full(n,Tmin if mode=='takeoff' else m*G); Te=T.copy(); Tc=T.copy()
    q=r.uniform(0,2*math.pi,n); mean=gust*r.uniform(.5,1,(n,1))*np.stack([np.cos(q),np.sin(q)],1)
    live=np.ones(n,bool); fail=np.zeros(n,bool); td=np.full((n,4),np.nan); X={k:np.zeros(n) for k in ('tilt','drift','zerr','gim','roll','fan')}; H=[]
    N=int(({'hover':20,'takeoff':22,'land':28}[mode])/dt)
    for k in range(N):
        t=k*dt; gu+=-gu*dt/1.5+gust*.35*math.sqrt(2*dt/1.5)*r.normal(size=(n,2))
        wind=(mean+gu)*np.minimum(1,.4+.2*np.maximum(p[:,2:],0))
        if k%2==0:                                       # 125 Hz controller, sensors 16 ms late
            H.append((p+r.normal(size=(n,3))*[.02,.02,.01],v+r.normal(size=(n,3))*.04,th+r.normal(size=(n,3))*.003,w+r.normal(size=(n,3))*.01)); P,V,TH,W=H[max(0,len(H)-3)]; h=2*dt
            up=P[:,2]>.3; air=(P[:,2]>.03)|(Te>.95*m*G)
            if mode=='takeoff': vr=.5 if 3<t<9 else 0.; zr=np.full(n,min(3.,max(0,(t-3)*.5)))
            elif mode=='hover': vr=0.
            else: vr=np.where(P[:,2]>.8,-.5,-.3); zr=np.maximum(-.3,zr+vr*h)
            az=clip(1.0*(zr-P[:,2])+1.7*(vr-V[:,2]),-2,2); Iz=np.where(P[:,2]>.05,clip(Iz+.35*(zr-P[:,2])*h,-1.5,1.5),Iz)
            want=m*(G+az+Iz)/np.maximum(.85,np.cos(TH[:,0])*np.cos(TH[:,1]))
            if mode=='takeoff' and t<3: want=np.full(n,m*G*min(.85,.05+t*.3))
            Tc=clip(want+lead*(want-Te),Tmin,Tcap)       # push harder than needed to beat the engine's lag
            Ip=np.where(up[:,None],clip(Ip-.06*P[:,:2]*h,-1.2,1.2),Ip)
            ref=np.where(up[:,None],clip(-.45*P[:,:2]-1.0*V[:,:2]+Ip,-1.8,1.8)/G,0)
            e=ref-TH[:,:2]; It[:,:2]=np.where(air[:,None],clip(It[:,:2]+1.6*e*h,-.6,.6),0); al=16*e-6.5*W[:,:2]+8*It[:,:2]
            gc=np.where(air[:,None],clip(I0[:2]*al/(np.maximum(Te,60)*arm0)[:,None],-10*DEG,10*DEG),0)
            It[:,2]=np.where(air,clip(It[:,2]-TH[:,2]*h,-1,1),0); fc=np.where(air,clip(I0[2]*(-5*TH[:,2]-3.2*W[:,2]+2*It[:,2])/(2*.93),-fan,fan),0)
        # engine: about 5 s idle to maximum (JetCat), modelled as a lag plus a rate limit
        T+=clip((np.minimum(Tc,Tmax)-T)/(lag/3),-380/lag,380/lag)*dt; Te+=clip((Tc-Te)/(5/3),-76,76)*dt
        if k%25==0: Te+=.5*(T*(1+r.normal(size=n)*.01)-Te)     # thrust worked out from the engine speed it reports
        g+=clip((gc-g)/.03,-5.2,5.2)*dt; f+=(fc-f)/.08*dt      # A: linkage and fan-reversal lags
        ga=g+bias; rel=wind-v[:,:2]; D=.6*A*CD*rel*np.abs(rel); s,c=np.sin(th[:,:2]),np.cos(th[:,:2])
        F=np.stack([T*s[:,0]-T*ga[:,0]+D[:,0],T*s[:,1]-T*ga[:,1]+D[:,1],T*c[:,0]*c[:,1]-mt*G-v[:,2]*np.abs(v[:,2])],1)
        M=np.stack([T*ga[:,0]*arm+D[:,0]*cp,T*ga[:,1]*arm+D[:,1]*cp,2*f*.93+.0003*T+.012*D[:,0]],1)-np.array([.5,.5,.4])*w*np.abs(w)-.1*w   # A: swirl and wind twist
        gr=(p[:,2]<=0)&(F[:,2]<0)&live
        if mode=='land' and gr.any(): td[gr]=np.stack([np.abs(v[gr,2]),np.hypot(th[gr,0],th[gr,1])/DEG,np.hypot(v[gr,0],v[gr,1]),np.full(gr.sum(),t)],1); live&=~gr
        mv=(live&~gr)[:,None]; v+=np.where(mv,F/mt[:,None]*dt,0); w+=np.where(mv,M/I*dt,0)
        if mode!='land': v[gr]=0; w[gr]=0; p[gr,2]=0
        p+=np.where(mv,v*dt,0); th+=np.where(mv,w*dt,0)
        tl=np.hypot(th[:,0],th[:,1])/DEG; dr=np.hypot(p[:,0],p[:,1])
        for key,val in (('tilt',tl),('drift',dr),('gim',np.abs(g).max(1)/DEG),('roll',np.abs(th[:,2])/DEG)): X[key]=np.where(live,np.maximum(X[key],val),X[key])
        X['fan']+=live*(np.abs(f)>.98*fan)*dt/(N*dt)
        if mode=='hover' or (mode=='takeoff' and t>14): X['zerr']=np.maximum(X['zerr'],np.abs(p[:,2]-3)); fail|=p[:,2]<=.2
        bad=live&((tl>30)|(dr>40)|(X['roll']>60)); fail|=bad; live&=~bad
        if not live.any(): break
    ok=~fail
    if mode=='land': ok&=(td[:,0]<1.2)&(td[:,1]<8)&(td[:,2]<1)
    else: ok&=X['zerr']<2
    return ok,X,td
def show(label,m,mode,gust,lag=5.,n=100,**k):
    ok,X,td=sim(n,m,mode,gust,lag,**k); q=lambda a:np.nanpercentile(a,95)
    s=f'  {label:46s} {100*ok.mean():4.0f}% ok | tilt {q(X["tilt"]):4.1f} deg, drift {q(X["drift"]):4.1f} m, '
    s+=f'sink {q(td[:,0]):.2f} m/s, lean {q(td[:,1]):.1f} deg, sideways {q(td[:,2]):.2f} m/s, ' if mode=='land' and not np.isnan(td).all() else f'height error {q(X["zerr"]):.2f} m, '
    print(s+f'gimbal {q(X["gim"]):4.1f} deg, roll {q(X["roll"]):4.1f} deg, fans flat out {100*q(X["fan"]):.0f}% of the time',flush=True)
if __name__=='__main__':
    m=float(sys.argv[1]) if len(sys.argv)>1 else 19.6; do=sys.argv[2:] or ['hover','wind','lag','takeoff','land','limits']
    print(f'{m} kg, 100 random planes and gusts per line; figures are the 95th percentile of the worst moment')
    if 'hover' in do: [show(f'hover, wind to {g} m/s',m,'hover',g) for g in (0,2,3)]
    if 'wind' in do: [show(f'hover, wind to {g} m/s',m,'hover',g) for g in (5,8)]
    if 'lag' in do: [show(f'hover, 3 m/s, engine {l} s idle to max',m,'hover',3,l) for l in (3,8,12)]
    if 'takeoff' in do: [show(f'take-off, wind to {g} m/s',m,'takeoff',g) for g in (0,3)]
    if 'land' in do: [show(f'landing with 1 L left, wind to {g} m/s',m-3.3,'land',g) for g in (0,3)]
    if 'limits' in do:
        show('hover, 3 m/s, roll fans only 1.5 N each',m,'hover',3,fan=1.5); show('hover, 3 m/s, roll fans only 0.7 N each',m,'hover',3,fan=.7)
        show('hover, 3 m/s, hot day: thrust capped at 215 N',m,'hover',3,Tcap=215.); show('hover, 3 m/s, wind acts twice as far off balance',m,'hover',3,cpx=2.)
