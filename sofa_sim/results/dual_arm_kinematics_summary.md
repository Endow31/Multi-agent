# Task 3: Dual-Arm Kinematics, Sliding RCM, and Extracorporeal Collision Verification

- Registration `p_roi_world`: `[-0.82, -0.84, 0.34]` m; UR trocar: `[-0.86, -0.6599999999999999, 0.46]` m
- Trajectories / IK frames: **20** / **310**
- IK pass (<0.5 mm tip & RCM): KUKA **20/20**, UR5+420048 **20/20**
- KUKA tip error mean / max: **0.0000 / 0.0002 mm**
- KUKA sliding-RCM error mean / max: **0.0000 / 0.0002 mm**
- UR5+420048 tip error mean / max: **0.0000 / 0.0006 mm**
- UR5+420048 sliding-RCM error mean / max: **0.0000 / 0.0002 mm**
- Min joint-limit margin: KUKA **7.24°**, UR5+420048 **27.13°**
- Max joint velocity ratio @ 20 Hz: KUKA **0.376**, UR5+420048 **1.440**
- Min Yoshikawa manipulability: KUKA **0.0894**, UR5+420048 **0.0018**
- Min extracorporeal link clearance: **6.23 mm** (`['kuka_scope', 'ur_instr_wrist']`)
