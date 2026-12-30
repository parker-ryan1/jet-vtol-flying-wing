"""Fit checks on the exported STL parts (right half + centre): overlaps, gimbal swing, wall thickness.
usage: python check_fit.py <stl folder> [overlaps] [swing] [walls]   (no names = all three)"""
import sys, glob, os, math, itertools
import numpy as np
D=sys.argv[1]
def load(f):
    b=open(f,'rb').read(); n=int.from_bytes(b[80:84],'little')
    return np.frombuffer(b[84:],dtype=[('n','<f4',3),('v','<f4',(3,3)),('a','<u2')],count=n)['v'].astype(float)
P={os.path.basename(f)[:-4]:load(f) for f in sorted(glob.glob(D+'/*.stl'))}
bb=lambda T:(T.reshape(-1,3).min(0),T.reshape(-1,3).max(0))
def vol(T): return np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])).sum()/6
def crossings(T,xs,ys,chunk=2_000_000):
    """for each (x,y) ray along z: arrays (ray index, z); vectorised over triangles"""
    h=xs[1]-xs[0]; lo=T[:,:,:2].min(1); hi=T[:,:,:2].max(1)
    i0=np.maximum(0,np.ceil((lo[:,0]-xs[0])/h)).astype(int); i1=np.minimum(len(xs)-1,np.floor((hi[:,0]-xs[0])/h)).astype(int)
    j0=np.maximum(0,np.ceil((lo[:,1]-ys[0])/h)).astype(int); j1=np.minimum(len(ys)-1,np.floor((hi[:,1]-ys[0])/h)).astype(int)
    A,B,C=T[:,0],T[:,1],T[:,2]
    det=(B[:,0]-A[:,0])*(C[:,1]-A[:,1])-(C[:,0]-A[:,0])*(B[:,1]-A[:,1])
    k=np.nonzero((i1>=i0)&(j1>=j0)&(np.abs(det)>1e-10))[0]
    if not len(k): return np.zeros(0,int),np.zeros(0)
    ni=(i1-i0+1)[k]; nj=(j1-j0+1)[k]; n=ni*nj; cs=np.cumsum(n); I,Z=[],[]; s=0
    while s<len(k):
        e=max(s+1,np.searchsorted(cs,(cs[s-1] if s else 0)+chunk,'right')); q=k[s:e]; m=n[s:e]
        t=np.repeat(q,m); r=np.arange(m.sum())-np.repeat(np.cumsum(m)-m,m); w=np.repeat(nj[s:e],m)
        i=i0[t]+r//w; j=j0[t]+r%w; X=xs[i]; Y=ys[j]; a,b,c,d=A[t],B[t],C[t],det[t]
        u=((X-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(Y-a[:,1]))/d; v=((b[:,0]-a[:,0])*(Y-a[:,1])-(X-a[:,0])*(b[:,1]-a[:,1]))/d
        g=(u>=0)&(v>=0)&(u+v<=1)
        I.append(i[g]*len(ys)+j[g]); Z.append((a[:,2]+u*(b[:,2]-a[:,2])+v*(c[:,2]-a[:,2]))[g]); s=e
    return np.concatenate(I),np.concatenate(Z)
def occ(T,xs,ys,zs):
    h=zs[1]-zs[0]; I,Z=crossings(T,xs,ys); G=np.zeros((len(xs)*len(ys),len(zs)+1),np.int32)
    np.add.at(G,(I,np.clip(np.ceil((Z-zs[0])/h),0,len(zs)).astype(int)),1)
    return np.cumsum(G,1)[:,:-1]%2==1
def overlap(A,B,h):
    la,ha=bb(A); lb,hb=bb(B); lo=np.maximum(la,lb); hi=np.minimum(ha,hb)
    if (hi-lo<=.05).any(): return None,None
    ax=[lo[i]+h*(np.arange(max(2,int((hi[i]-lo[i])/h)+1))+(.4137,.3291,.4719)[i]) for i in range(3)]
    o=occ(A,*ax)&occ(B,*ax); k=o.sum()
    if not k: return 0.,None
    r,z=np.nonzero(o); return k*h**3,(ax[0][r//len(ax[1])].mean(),ax[1][r%len(ax[1])].mean(),ax[2][z].mean())
def rot(T,ax,deg,o=(0,70,0)):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg)); o=np.array(o,float)
    R=np.array([[1,0,0],[0,c,-s],[0,s,c]]) if ax=='x' else np.array([[c,-s,0],[s,c,0],[0,0,1]])
    return (T-o)@R.T+o
big=lambda k:k.startswith(('Center','Wing'))
def job_pair(ab):
    a,b=ab; o,w=overlap(P[a],P[b],1.5 if big(a) and big(b) else 1.0); return a,b,o,w
def job_swing(dab):
    d,a,b=dab; r=rot(P['Hot_Gimbal_Ring'],'z',b); m=rot(rot(P['Hot_Gimbal_Nozzle'],'x',a),'z',b); out=[]
    for nm,x,y in (('ring',m,r),('tailpipe',m,P['Hot_Tailpipe_Ball']),('carrier',m,P['Hot_Gimbal_Carrier']),('body',m,P['Center_Rear']),('ear shields',m,np.concatenate([P['Hot_Ear_Shield_R'],P['Hot_Ear_Shield_L']])),('tail blanket',m,P['Hot_Tail_Blanket']),
                   ('ring-carrier',r,P['Hot_Gimbal_Carrier']),('ring-pipe',r,P['Hot_Tailpipe_Ball'])):
        o,p=overlap(x,y,.6); out.append((nm,o or 0,p))
    return d,out
def job_wall(k):
    lo,hi=bb(P[k]); xs=np.arange(lo[0]+1.37,hi[0],3.); ys=np.arange(lo[1]+1.21,hi[1],3.); I,Z=crossings(P[k],xs,ys)
    o=np.lexsort((Z,I)); I,Z=I[o],Z[o]; c=np.bincount(I,minlength=len(xs)*len(ys)); odd=(c%2).sum(); g=c[I]%2==0; I,Z=I[g],Z[g]
    i2=I[::2]; t=Z[1::2]-Z[::2]; mid=(Z[1::2]+Z[::2])/2; X=xs[i2//len(ys)]; Y=ys[i2%len(ys)]
    q=(t<2)&(np.bincount(i2,minlength=len(c))[i2]>1); cl={}
    for x,y,z,tt in zip(X[q],Y[q],mid[q],t[q]): cl.setdefault((round(x/40)*40,round(y/40)*40,round(z/20)*20),[]).append(tt)
    return k,len(np.unique(i2)),odd,q.sum(),sorted(((kk,len(v),min(v)) for kk,v in cl.items()),key=lambda e:-e[1])[:8]
if __name__=='__main__':
    from multiprocessing import Pool
    do=sys.argv[2:] or ['overlaps','swing','walls']
    B={k:bb(T) for k,T in P.items()}
    near=[(a,b) for a,b in itertools.combinations(P,2) if (np.minimum(B[a][1],B[b][1])-np.maximum(B[a][0],B[b][0])>.05).all()]
    near.sort(key=lambda e:-len(P[e[0]])-len(P[e[1]]))   # biggest first
    with Pool(5) as pool:
        if 'overlaps' in do:
            print('== overlaps, mm3 (centre, right side and the new left-side parts)'); r=list(pool.imap_unordered(job_pair,near,chunksize=1)); hit=sorted((x for x in r if x[2]),key=lambda x:-x[2])
            for a,b,o,w in hit: print(f'  {a} x {b}: {o:.0f} at ({w[0]:.0f},{w[1]:.0f},{w[2]:.0f})')
            print(f'  {len(r)} candidate pairs checked, {len(hit)} overlapping')
        if 'swing' in do:
            print('== gimbal swing'); W={}
            for d,out in pool.map(job_swing,[(d,a,b) for d in (5,8,10) for a in (-d,0,d) for b in (-d,0,d)],chunksize=1):
                for nm,o,p in out:
                    if o>=W.get((d,nm),(-1,0))[0]: W[d,nm]=(o,p)
            for d in (5,8,10): print(f'  +-{d} deg:',{nm:(round(v[0],1),v[1] and tuple(round(float(q)) for q in v[1])) for (dd,nm),v in W.items() if dd==d})
        if 'walls' in do:
            print('== thin spots (<2 mm along z) next to a cavity')
            for k,n,odd,c,cl in pool.map(job_wall,[k for k in P if big(k)],chunksize=1):
                print(f'  {k}: rays {n}, open rays {odd}, thin spots {c}')
                for kk,m,t in cl: print('     near',kk,'n',m,'min %.2f'%t)
