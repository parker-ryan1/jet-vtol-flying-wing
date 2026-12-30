"""Positive controls: the overlap test must report clashes that we create on purpose."""
import sys; sys.argv=['x','stl']
sys.path.insert(0,'checks')
from check_fit import *
import numpy as np
def box(lo,hi):
    v=np.array([[(lo,hi)[i>>k&1][k] for k in range(3)] for i in range(8)],float)
    f=[(0,2,3),(0,3,1),(4,5,7),(4,7,6),(0,1,5),(0,5,4),(2,6,7),(2,7,3),(0,4,6),(0,6,2),(1,3,7),(1,7,5)]
    return np.array([v[list(t)] for t in f])
print('box overlap, expect 1000:',overlap(box((0,0,0),(20,20,20)),box((10,10,10),(40,40,40)),1.0))
sh=lambda T,*d:T+np.array(d,float)
E=P['REF_Turbojet_P250_PRO_S'];T=P['Fuel_Tank_R'];N=P['Hot_Gimbal_Nozzle']
print('engine alone, volume by rays vs mesh:',overlap(E,E,1.0)[0],vol(E))
print('engine shifted 15 mm sideways into liner:',overlap(sh(E,15,0,0),P['Hot_Liner_Stainless'],1.0))
print('tank shifted 6 mm inward into body:',overlap(sh(T,-6,0,0),P['Center_Mid'],1.0))
print('nozzle shifted 3 mm into ball:',overlap(sh(N,3,0,0),P['Hot_Tailpipe_Ball'],.6))
for d in (12,14,17,20): print(f'nozzle tilted {d} deg: ring',overlap(rot(N,'x',d),P['Hot_Gimbal_Ring'],.6)[0],' carrier',overlap(rot(rot(N,'x',d),'z',d),P['Hot_Gimbal_Carrier'],.6)[0],' body',overlap(rot(rot(N,'x',d),'z',d),P['Center_Rear'],.6)[0])
