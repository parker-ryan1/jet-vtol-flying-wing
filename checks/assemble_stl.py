"""Refresh stl/ from CAD exports: python assemble_stl.py <export folder>. Centre sections are rebuilt from their sliced pieces."""
import sys,glob,os,shutil; sys.path.insert(0,'checks'); src=sys.argv[1]
import numpy as np
def raw(f):
    b=open(f,'rb').read(); return b[84:84+50*int.from_bytes(b[80:84],'little')]
for out,ps in {'Center_Front':('Center_Front','C3L'),'Center_Mid':('Center_Mid','C2L','C2Ra','C2La'),'Center_Rear':('Center_Rear','C1L','C1Ra','C1La')}.items():
    d=b''.join(raw(f'{src}/pc_{p}.stl') for p in ps); open(f'stl/{out}.stl','wb').write(b'jet vtol'.ljust(80,b'\0')+(len(d)//50).to_bytes(4,'little')+d)
for f in glob.glob(src+'/jet_*.stl'):
    n=os.path.basename(f)[4:]
    if n[:-4] in ('REF_Turbojet_P220_class','REF_Engine_ECU','REF_Header_Tank','REF_Fuel_Pump'): continue
    if n not in ('Elevon_R1.stl','Elevon_L.stl') and not n.startswith('Center_'): shutil.copy(f,'stl/'+n)
for old in ('REF_Turbojet_P220_class','REF_Engine_ECU','REF_Header_Tank','REF_Fuel_Pump'):   # replaced parts
    if os.path.exists(f'stl/{old}.stl'): os.remove(f'stl/{old}.stl')
