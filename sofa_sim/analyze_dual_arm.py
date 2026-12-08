#!/usr/bin/env python3
import json,os,sys,math,numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HERE=os.path.dirname(os.path.abspath(__file__)); RES=os.path.join(HERE,'results')
sys.path.insert(0,os.path.join(ROOT,'touchx_sim_bundle_20261205','scripts')); from fk import Urdf,link_position
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Nimbus Roman','DejaVu Serif'],'mathtext.fontset':'stix','font.size':8.5,'axes.titlesize':9.5,'axes.labelsize':8.5,'legend.fontsize':7,'pdf.fonttype':42,'ps.fonttype':42})
B=json.load(open(os.path.join(RES,'dual_arm_kinematics_check.json'))); u=Urdf(os.path.join(ROOT,'touchx_sim_bundle_20261205','scene_dual_arm.urdf'))
KJ=[f'kuka_lbr_A{i}' for i in range(1,8)]; UJ=['ur_shoulder_pan_joint','ur_shoulder_lift_joint','ur_elbow_joint','ur_wrist_1_joint','ur_wrist_2_joint','ur_wrist_3_joint']; IJ=['instr_roll','instr_pitch','instr_yaw']
LIM={j.name:(j.limit['lower'],j.limit['upper']) for j in u.joints if j.limit}
KVEL=np.array([1.71,1.71,1.745,2.269,2.443,math.pi,math.pi]); UVEL=np.array([math.pi]*6)
def margins(q): return np.array([min(q[i]-LIM[k][0],LIM[k][1]-q[i]) for i,k in enumerate(KJ+UJ+IJ)])
def fk(qk,qu): 
 q={j.name:0.0 for j in u.joints}; q.update({k:float(v) for k,v in zip(KJ,qk)}); q.update({k:float(v) for k,v in zip(UJ,qu[:6])}); q.update({k:float(v) for k,v in zip(IJ,qu[6:])}); q['instr_jaw']=1.0472; return u.fk(q)
def manip(jac): return float(np.sqrt(max(np.linalg.det(jac@jac.T),0.0)))
def jac_tip(qk,qu,which='kuka'):
 base=np.r_[qk,qu]; J=np.zeros((3,7 if which=='kuka' else 9)); eps=1e-5
 for j in range(J.shape[1]):
  qp=np.r_[qk,qu].copy(); qp[j]+=eps; w=fk(qp[:7],qp[7:]); p=link_position(w,'kuka_scope_tip' if which=='kuka' else 'instr_tip')
  qm=np.r_[qk,qu].copy(); qm[j]-=eps; w=fk(qm[:7],qm[7:]); m=link_position(w,'kuka_scope_tip' if which=='kuka' else 'instr_tip')
  J[:,j]=(p-m)/(2*eps)
 return J
rows=[]; minmarg=[]; maxvel=[]; mank=[]; manu=[]; clearmin=[]
for r in B['rows']:
 qk=np.array(r['q_kuka']); qu=np.array(r['q_ur_instr']); m=np.array([margins(np.r_[a,b]) for a,b in zip(qk,qu)])
 velK=np.max(np.abs(np.diff(qk,axis=0))/0.05,axis=0)/KVEL
 velU=max(float(np.max(np.max(np.abs(np.diff(qu[:,:6],axis=0))/0.05,axis=0)/UVEL)), float(np.max(np.max(np.abs(np.diff(qu[:,6:],axis=0))/0.05,axis=0))/math.pi))
 mk=[manip(jac_tip(a,b,'kuka')) for a,b in zip(qk,qu)]; mu=[manip(jac_tip(a,b,'ur')) for a,b in zip(qk,qu)]
 r['min_joint_margin_deg']=float(np.min(m)*180/math.pi); r['max_joint_velocity_ratio']=float(max(np.max(velK),np.max(velU)))
 r['min_manipulability_kuka']=float(min(mk)); r['min_manipulability_ur']=float(min(mu)); r['min_clearance_mm']=float(min(r['clearance_mm']))
 minmarg.append(r['min_joint_margin_deg']); maxvel.append(r['max_joint_velocity_ratio']); mank.append(r['min_manipulability_kuka']); manu.append(r['min_manipulability_ur']); clearmin.append(r['min_clearance_mm'])
 ktip=np.array([x['tip_err_mm'] for x in r['kuka']]); krcm=np.array([x['rcm_err_mm'] for x in r['kuka']]); utip=np.array([x['tip_err_mm'] for x in r['ur']]); urcm=np.array([x['rcm_err_mm'] for x in r['ur']])
 r['ik_success_kuka']=bool(np.all(ktip<=.5)&np.all(krcm<=.5)); r['ik_success_ur']=bool(np.all(utip<=.5)&np.all(urcm<=.5))
 rows.append(r)
B['summary_metrics']={'min_joint_margin_deg':float(min(minmarg)),'max_joint_velocity_ratio':float(max(maxvel)),'min_manipulability_kuka':float(min(mank)),'min_manipulability_ur':float(min(manu)),'min_clearance_mm':float(min(clearmin)),'ik_success_kuka':sum(r['ik_success_kuka'] for r in rows),'ik_success_ur':sum(r['ik_success_ur'] for r in rows)}
json.dump(B,open(os.path.join(RES,'dual_arm_kinematics_check.json'),'w'),ensure_ascii=False,indent=2,default=lambda o:o.tolist() if isinstance(o,np.ndarray) else str(o))
md=['# Task 3 dual-arm kinematics / RCM / collision','',f"- trajectories: {B['trajectories']}, frames: {B['ik_frames']}",
f"- KUKA tip error mean/max: {B['kuka_tip_err_mean_mm']:.3f}/{B['kuka_tip_err_max_mm']:.3f} mm; RCM mean/max: {B['kuka_rcm_err_mean_mm']:.3f}/{B['kuka_rcm_err_max_mm']:.3f} mm",
f"- UR tip error mean/max: {B['ur_tip_err_mean_mm']:.3f}/{B['ur_tip_err_max_mm']:.3f} mm; instrument RCM mean/max: {B['ur_rcm_err_mean_mm']:.3f}/{B['ur_rcm_err_max_mm']:.3f} mm",
f"- IK pass KUKA/UR: {B['summary_metrics']['ik_success_kuka']}/{B['trajectories']}, {B['summary_metrics']['ik_success_ur']}/{B['trajectories']}",
f"- min joint margin: {B['summary_metrics']['min_joint_margin_deg']:.2f} deg",
f"- max joint speed ratio: {B['summary_metrics']['max_joint_velocity_ratio']:.3f}",
f"- min manipulability KUKA/UR: {B['summary_metrics']['min_manipulability_kuka']:.4f}/{B['summary_metrics']['min_manipulability_ur']:.4f}",
f"- min extracorporeal clearance: {B['summary_metrics']['min_clearance_mm']:.3f} mm"]
open(os.path.join(RES,'dual_arm_kinematics_summary.md'),'w').write('\n'.join(md)+'\n')
# figure
r0=next(r for r in B['rows'] if r['port']=='L_low' and r['seed']==0)
qk=np.array(r0['q_kuka'][-1]); qu=np.array(r0['q_ur_instr'][-1]); w=fk(qk,qu)
fig=plt.figure(figsize=(7.16,5.0)); ax=fig.add_subplot(2,2,1,projection='3d')
kp=[link_position(w,f'kuka_lbr_link_{i}') for i in range(8)]; up=[link_position(w,['ur_base_link','ur_shoulder_link','ur_upper_arm_link','ur_forearm_link','ur_wrist_1_link','ur_wrist_2_link','ur_wrist_3_link','ur_tool0'][i]) for i in range(8)]
ax.plot([p[0] for p in kp],[p[1] for p in kp],[p[2] for p in kp],'-o',ms=2,color='#0072B2',label='KUKA')
ax.plot([p[0] for p in up],[p[1] for p in up],[p[2] for p in up],'-o',ms=2,color='#D55E00',label='UR5')
ax.scatter(*B['registration']['p_roi_world'],s=20,c='k',label='ROI')
ax.set_title('(a) Arm skeleton (L_low s0)'); ax.legend(fontsize=6); ax.tick_params(labelsize=6)
km=[np.mean([x['rcm_err_mm'] for x in r['kuka']]) for r in B['rows']]; um=[np.mean([x['rcm_err_mm'] for x in r['ur']]) for r in B['rows']]
ax=fig.add_subplot(2,2,2); ax.bar(np.arange(len(rows))-.18,km,.36,color='#0072B2',label='KUKA'); ax.bar(np.arange(len(rows))+.18,um,.36,color='#D55E00',label='UR'); ax.set_yscale('log'); ax.set_ylabel('mean RCM error (mm, log)'); ax.set_title('(b) RCM error per trajectory'); ax.legend(fontsize=6); ax.tick_params(labelsize=5)
ax=fig.add_subplot(2,2,3); ax.plot([r['min_joint_margin_deg'] for r in rows],'-o',ms=2,color='#009E73'); ax.set_ylabel('min joint margin (deg)'); ax.set_title('(c) Joint limit margin'); ax.grid(alpha=.2,lw=.4)
ax=fig.add_subplot(2,2,4); ax.plot(clearmin,'-o',ms=2,color='#CC79A7'); ax.set_ylabel('min clearance (mm)'); ax.set_title('(d) Extracorporeal clearance'); ax.grid(alpha=.2,lw=.4)
fig.tight_layout()
for ext in ('png','pdf'): fig.savefig(os.path.join(HERE,'figures',f'fig_v7_dual_arm_kinematics.{ext}'),dpi=300,bbox_inches='tight')
print('[saved]',B['summary_metrics'])
