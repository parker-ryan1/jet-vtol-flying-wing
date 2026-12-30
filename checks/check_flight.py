"""Weight, balance, thrust, hover control, fuel and strength from the real part geometry.
usage: python check_flight.py <stl folder>.  Assumed (not weighed) values are marked A."""
import sys, math; sys.path.insert(0,'checks')
import numpy as np
from check_fit import P, vol
from sizing import X,LE,TE,TH
def area(T): return np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1).sum()/2
def ext_area(k,T):
    # outer area only: leave out the glue faces where the centre was sliced
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(n,axis=1)/2; cut=np.zeros(len(T),bool)
    if k.startswith('Center'):
        for ax,v in ((0,0.),(1,122.),(1,452.)): cut|=(abs(T[:,:,ax]-v)<.01).all(1)
    return a[~cut].sum()
def cen(T):
    d=np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])); return (T.sum(1)*d[:,None]).sum(0)/4/d.sum()
M=[]   # name, kg, x,y,z  (R parts doubled, mirrored so x cancels)
def add(n,m,c): M.append((n,m,abs(c[0]),c[1],c[2]))
STEEL,ALU,CFRP=7.9e-6,2.7e-6,1.55e-6
skin=0
for k,T in P.items():
    if k.startswith('REF'): continue
    f=2 if k.endswith('_R') and k[:-2]+'_L' not in P else 1; V,A,c=vol(T),area(T),cen(T)
    if k.startswith(('Center','Wing','Hatch','Elevon')):
        add(k,f*(A*.9*.70e-6+max(0,V-A*.9)*.03*.70e-6),c)              # A: 2 walls + 3 % infill in foaming PLA
        s=ext_area(k,T)*(.62 if k.startswith('Center') else .95); add('skin '+k,f*s*330e-9,c)   # A: 163 g/m2 glass+epoxy
    elif k.startswith(('Hot_Cer','Hot_Pipe_Wrap','Hot_Tail_Bl','Hot_Slot','Hot_Ear')): add(k,V*0.14e-6,c)     # 128 kg/m3 fibre plus foil
    elif k.startswith('Hot') or k=='Metal_Front_Intake': add(k+' (stainless)',V*STEEL,c)
    elif k.startswith('Leg'): add(k,2*V*CFRP*.32,c)                   # A: carbon-foam sandwich plate
    elif k=='Fuel_Sensor_Clamp': add(k,V*1.2e-6,c)
    elif k.startswith(('Metal','Fuel')): add(k,f*V*ALU,c)
    elif k.startswith('Roll'): add(k,f*(V*1.2e-6+.045),c)
TRIM=.0   # kg of steel or lead at y=800
# maker's or shop's stated weights unless marked A (allowance)
bought=[('turbine JetCat P250-PRO-S-V2',2.16,(0,465,0)),('hoses+fittings+fuel in lines (A)',.18,(0,680,-60)),('2 fuel filters',.012,(112,606,-40)),('Festo ball valve',.013,(-19,736,-80)),('valve servo X12-508',.02,(-3,731,-82)),('fuel flow sensor',.035,(13,667,-86)),
 ('2 side rangefinders',.012,(167,700,0)),('2 thermocouples+boards (A)',.02,(60,540,60)),('header tank fuel+fittings',.035,(20,751,-72)),('batteries 2x3S3300',.526,(91,735,0)),('2 cooling fans 40x28',.10,(37,588,90)),('nose trim weight',TRIM,(0,800,0)),('flight computer+GPS',.053,(0,745,74)),('2 airspeed sensors+pitots (A)',.05,(70,780,40)),
 ('JetCat PRO-Interface (A)',.03,(-65,668,-81)),('2 gimbal servos+horns',.11,(82,150,60)),('2 elevon servos',.05,(655,45,0)),('tail rangefinder',.006,(108,8,0)),('spar tubes',.253,(440,180,0)),('wiring (A)',.25,(60,420,30)),('screws+inserts+epoxy (A)',.35,(0,350,0))]
for n,m,c in bought: add(n,m,c)
dry=sum(m[1] for m in M); cg=sum(m[1]*m[3] for m in M)/dry
Vt=2*((104.5*126.2*99)+(104.5*127.3*99))/1e6*.97; fuel=Vt*.80; yf=415
k=1.6; x=np.linspace(0,710,2841); le=np.interp(x,X,LE); c=le-np.interp(x,X,TE); dx=x[1]-x[0]
S=2*c.sum()*dx*k*k/1e6; mac=2*(c*c).sum()*dx/(2*c.sum()*dx)*k; ac=2*((le-c/4)*c).sum()*dx/(2*c.sum()*dx)*k
if __name__=='__main__':
    for n,m,*r in sorted(M,key=lambda t:-t[1])[:14]: print(f'  {n:28s}{m:6.2f} kg  y={r[1]:.0f}')
    full=dry+fuel; cf=(dry*cg+fuel*yf)/full; T=250
    print(f'dry {dry:.2f} kg, fuel {Vt:.2f} L = {fuel:.2f} kg, take-off {full:.2f} kg')
    print(f'neutral point y={ac:.0f}, MAC {mac:.0f}; CG dry y={cg:.0f} ({100*(cg-ac)/mac:.1f} %), full y={cf:.0f} ({100*(cf-ac)/mac:.1f} %)  [want +5..+12 %]')
    if cg<ac+.05*mac: b=dry*(ac+.07*mac-cg)/(800-(ac+.07*mac)); print(f'  nose ballast at y=800 for +7 % dry: {b:.2f} kg')
    print(f'thrust/weight: take-off {T/full/9.81:.2f}, landing with 1 L left {T/(dry+.8)/9.81:.2f}')
    W=full*9.81; print(f'stall {math.sqrt(2*W/(1.225*S*.9)):.1f} m/s, wing loading {full/S:.1f} kg/m2')
    fl=lambda F:138+(820-138)*F/250; cr=W*.93/8
    print(f'fuel flow hover {fl(W):.0f} ml/min, cruise {fl(cr):.0f} ml/min (L/D 8 assumed); 1 min up + 1 min down + 15 % reserve leaves {(Vt*1000*.95*.85-fl(W)-fl(dry*9.81+10))/fl(cr):.0f} min')
    I=lambda a,b:sum(m*((r[a])**2+(r[b])**2) for m,*r in [(q[1],q[2]/1e3,(q[3]-cf)/1e3,q[4]/1e3) for q in M])
    arm=(cf-70)/1e3
    print(f'gimbal 10 deg at hover: side force {W*math.sin(math.radians(10)):.0f} N, pitch accel {W*.174*arm/(I(1,2)):.0f} rad/s2, yaw accel {W*.174*arm/(I(0,1)):.0f} rad/s2')
    Ff=3; print(f'roll fans {Ff} N each (A): {2*Ff*.93:.1f} N m, roll accel {2*Ff*.93/I(0,2):.1f} rad/s2')
    Mb=full*9.81*4/2*.45; Iz=math.pi/64*(25**4-22**4); print(f'spar root bending at 4 g: {Mb:.0f} N m, stress {Mb*1e3*12.5/Iz:.0f} MPa (roll-wrapped carbon tube ~600)')
    print(f'longerons: thrust 250 N x4 shock on 2x(12x10 alu): {1000/240:.0f} MPa; mount screws 2xM5')
    print(f'tip-over when standing: {math.degrees(math.atan(177/(cf+300))):.0f} deg fore-aft, {math.degrees(math.atan(240/(cf+300))):.0f} deg sideways; nozzle exit {300-30} mm above ground')
    rho,Vx=1.2,.47/1.2/(math.pi*.055**2); print(f'intake duct speed {Vx:.0f} m/s at 0.47 kg/s in a 110 mm bore, dynamic head {rho*Vx*Vx/2/1000:.1f} kPa')
    print(f'tailpipe bore 70 mm vs engine nozzle 59 mm (JetCat drawing)')
    off=(-.013*19-.02*3+.035*13-.03*65+.06*20)/dry; print(f'sideways balance: {off:.1f} mm from centre line')
    print('partial-fuel vertical take-off:')
    for L in (2,3,4,Vt):
        m=dry+L*.8; g=(dry*cg+L*.8*yf)/m; h=fl(m*9.81); t=(L*1000*.95*.85-h-fl((dry+.4)*9.81))/fl(m*9.81*.96/8)
        print(f'   {L:.1f} L: {m:.1f} kg, thrust/weight {T/m/9.81:.2f}, stability {100*(g-ac)/mac:.1f} %, cruise ~{t:.0f} min')
