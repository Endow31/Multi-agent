import sys, numpy as np
sys.path.insert(0, r"sim")
import scene_v5 as s5
for beta,az,slen in [(28,0,235),(30,0,250),(25,0,220),(28,-15,235),(28,15,235)]:
    b=np.deg2rad(beta); a=np.deg2rad(az)
    u=np.array([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),-np.sin(b)])
    P=s5.ROI0-slen*u
    print('\nport beta%d az%d s%d -> %s'%(beta,az,slen,np.round(P,1)))
    for L in (0,16,24,32,40,44):
      Pm=s5.mesh(L)
      zf,ins=s5.flap_height(Pm,38,0)
      print('  L%d flapz %.0f'%(L,float(zf)))
