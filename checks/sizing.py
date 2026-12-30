"""First-order sizing of the turbojet tail-sitter. y = mm forward of the tail face."""
import numpy as np, math
X =np.array([0,50,90,130,180,260,380,500,600,670,710])
LE=np.array([560,545,490,420,362,300,229,160,98,42,-15.]); TE=np.array([0,0,3,6,5,-10,-45,-80,-112,-137,-152.])
TH=np.array([140,132,112,88,64,43,30,22,16.5,11.5,7.5])
def wing(k):
    x=np.linspace(0,710,2841); le=np.interp(x,X,LE); c=le-np.interp(x,X,TE); dx=x[1]-x[0]
    S=2*c.sum()*dx; mac=2*(c*c).sum()*dx/S; ac=2*((le-c/4)*c).sum()*dx/S
    skin=2.05*S; V=2*(c*np.interp(x,X,TH)*.68).sum()*dx
    return S*k*k/1e6, mac*k, ac*k, skin*k*k/1e6, V*k**3/1e6
T=220.; TSFC_full=725; idle=130
if __name__=="__main__":
  for k in (1.6,1.8,2.0):
      S,mac,ac,sk,V=wing(k)
      core=V*.03*1.0*.70+sk*.9*.70        # litres->kg: 3 % infill + 0.9 mm walls foaming PLA
      skin=sk*.33                           # 163 g/m2 glass + epoxy, reinforced
      items={'cores':(core,190*k),'skin':(skin,190*k),'engine':(1.85,395),'mount+frames':(.7,430),'liner+pipe+vanes':(.9,190),'intake+duct':(.65,760),
        'tanks (empty)':(.6,ac+.08*mac+15),'ECU/pump/lines':(.45,700),'batteries':(.7,850),'computer+sensors':(.35,850),'servos 6':(.42,170),'spars':(.45,280),'legs':(.7,-40),'hardware':(.5,350)}
      dry=sum(m for m,_ in items.values()); cgd=sum(m*y for m,y in items.values())/dry
      tgt=ac+.08*mac; fuel=5.4*.80; full=dry+fuel; cgf=(dry*cgd+fuel*(tgt+15))/full
      W=full*9.81; hov=idle+(TSFC_full-idle)*W/T
      D=W/9; cr=idle+(TSFC_full-idle)*D/T
      usable=5400*.95; vt=2*hov*1.0; res=usable*.15
      print(f'k={k}: span {1.42*k:.2f} m S {S:.2f} MAC {mac:.0f} NP y={ac:.0f} target CG y={tgt:.0f}')
      print(f'   core {core:.2f} skin {skin:.2f} dry {dry:.1f} kg CG {cgd:.0f} ({100*(cgd-ac)/mac:.1f}%)  full {full:.1f} kg CG {cgf:.0f} ({100*(cgf-ac)/mac:.1f}%)')
      print(f'   T/W full {T/W:.2f} landing {T/((dry+fuel*.2)*9.81):.2f}; stall {math.sqrt(2*W/(1.225*S*.9)):.0f} m/s; hover burn {hov:.0f} ml/min; cruise burn {cr:.0f} ml/min -> {(usable-vt-res)/cr:.0f} min cruise after 1 min up + 1 min down + 15% reserve')
