"""Validate the installed camera frames, source geometry and existing dynamics."""
import copy,json,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import mujoco
from camera_geometry import read_stl
from verify_d405_mounts import mesh_world,mesh_edges,urdf_frames,transform
from verify_d405_adapter import surface_crossings
ROOT=Path(__file__).resolve().parents[2];W=ROOT/'ros2_workspace';OUT=ROOT/'development/results/camera_installation'
scene=W/'src/temi_mujoco/models/temi.xml';desc=W/'src/temi_description'
m=mujoco.MjModel.from_xml_path(str(scene));d=mujoco.MjData(m)
before=ET.parse(OUT/'before/temi.xml').getroot();before.find('compiler').set('meshdir',str(scene.parent))
old=mujoco.MjModel.from_xml_string(ET.tostring(before,encoding='unicode'))
assert (m.nu,m.njnt)==(old.nu,old.njnt)==(19,30)
for b in range(1,old.nbody):
 target=m.body(old.body(b).name).id
 for field in ['body_mass','body_inertia','body_ipos','body_iquat']:
  assert np.allclose(getattr(m,field)[target],getattr(old,field)[b],atol=1e-12), (field,old.body(b).name)
for g in range(old.ngeom):
 if old.geom_contype[g] or old.geom_conaffinity[g]:
  target=m.geom(old.geom(g).name).id
  for field in ['geom_type','geom_size','geom_pos','geom_quat','geom_contype','geom_conaffinity','geom_friction']:
   assert np.array_equal(getattr(m,field)[target],getattr(old,field)[g]),(field,old.geom(g).name)
urdf=ET.parse(desc/'urdf/temi_openarm.urdf').getroot();assert len(urdf.findall('link'))==50
frames=json.loads((OUT/'installation.json').read_text())['fixed_camera_frames']
visuals=[]
for link in urdf.findall('link'):
 for visual in link.findall('visual'):
  name=visual.get('name','')
  if name.startswith(('left_official_d405','right_official_d405','left_d405_','right_d405_','central_d455_','d455_')):
   mesh=visual.find('geometry/mesh');path=desc/mesh.get('filename').split('package://temi_description/')[1]
   source=read_stl(path).reshape(-1,3)*np.fromstring(mesh.get('scale'),sep=' ')
   visuals.append((link.get('name'),visual,source))
poses=[{}];rng=np.random.default_rng(455405)
for i in range(18):
 pose={'lift_preview_joint':[-.17,0,.008][i%3]}
 for side in ('left','right'):
  for k in range(1,8):
   name=f'openarm_{side}_joint{k}';lo,hi=m.joint(name).range
   pose[name]=rng.uniform(max(lo,-.5),min(hi,.5))
  for k in (1,2):pose[f'openarm_{side}_finger_joint{k}']=[0,.044][i%2]
 poses.append(pose)
max_frame=0.;max_mesh=0.
for pose in poses:
 d.qpos[:]=m.qpos0
 for name,value in pose.items():d.qpos[m.joint(name).qposadr]=value
 mujoco.mj_forward(m,d)
 positions={m.joint(j).name:float(d.qpos[m.jnt_qposadr[j]]) for j in range(m.njnt) if m.jnt_type[j]!=mujoco.mjtJoint.mjJNT_FREE}
 fk=urdf_frames(urdf,positions)
 for name in frames:
  b=m.body(name).id;T=np.eye(4);T[:3,3]=d.xpos[b];T[:3,:3]=d.xmat[b].reshape(3,3)
  err=np.max(abs(T-fk[name]));max_frame=max(max_frame,float(err));assert err<1e-9,(name,err)
 for link,visual,source in visuals:
  T=fk[link]@transform(visual.find('origin'));expected=source@T[:3,:3].T+T[:3,3]
  g=m.geom(visual.get('name')).id;actual=mesh_world(m,d,g)
  err=max(np.max(abs(expected.min(axis=0)-actual.min(axis=0))),np.max(abs(expected.max(axis=0)-actual.max(axis=0))))
  max_mesh=max(max_mesh,float(err));assert err<2e-7,(visual.get('name'),err)
  assert m.geom_contype[g]==m.geom_conaffinity[g]==0
 root=m.body('openarm_body_link0').id;b=m.body('central_d455_optical_frame').id
 F=d.xmat[root].reshape(3,3).T@d.xmat[b].reshape(3,3)[:,2]
 pitch=np.rad2deg(np.arctan2(-F[2],np.hypot(F[0],F[1])));assert abs(pitch-47)<1e-10
# Actual mesh segment intersections at representative assembled poses.
cache={};checks=[]
for opening in (0,.044):
 d.qpos[:]=m.qpos0
 for side in ('left','right'):
  for k in (1,2):d.qpos[m.joint(f'openarm_{side}_finger_joint{k}').qposadr]=opening
 mujoco.mj_forward(m,d)
 pairs=[('central_d455_body_visual','d455_supplied_mount_visual')]
 for side in ('left','right'):
  for part in ('body','window'):
   pairs.append((f'{side}_d405_{part}_visual',f'{side}_official_d405_support_visual'))
  for part in ('support','base'):
   for g in range(m.ngeom):
    name=m.geom(g).name
    if name.startswith(f'openarm_{side}_') and 'finger_visual' in name:
     pairs.append((f'{side}_official_d405_{part}_visual',name))
 for first,second in pairs:
  crossing=surface_crossings(m,d,m.geom(first).id,m.geom(second).id,cache)
  assert crossing is None,(opening,first,second,crossing)
  checks.append([opening,first,second])
info=json.loads((OUT/'installation.json').read_text());z=info['d455']
assert abs((z['upper_plate_top_z_m']-z['mount_top_z_m'])*1000-137)<1e-10
assert 'd455_photo_receiver_visual' not in [m.geom(g).name for g in range(m.ngeom)]
root=m.body('openarm_body_link0').id
bracket=(mesh_world(m,d,m.geom('d455_supplied_mount_visual').id)-d.xpos[root])@d.xmat[root].reshape(3,3)
column=(mesh_world(m,d,m.geom('cad_central_column').id)-d.xpos[root])@d.xmat[root].reshape(3,3)
assert abs(bracket[:,2].max()-z['mount_top_z_m'])<1e-7
assert bracket[:,2].max()<column[:,2].min()
assert z['base_extension_upward_mm']==40
for i in range(2):
 nut=(mesh_world(m,d,m.geom(f'd455_slot_nut_{i}').id)-d.xpos[root])@d.xmat[root].reshape(3,3)
 assert nut[:,2].min()>=column[:,2].min()-1e-6 and nut[:,2].max()<=column[:,2].max()+1e-6
 assert abs(z['slot_fasteners'][i]['column_face_xyz_m'][0]-.030)<1e-6
 assert abs(z['slot_fasteners'][i]['column_face_xyz_m'][1]-(-.015,.015)[i])<1e-6
 assert z['slot_fasteners'][i]['nominal_thread_engagement_mm']>=5
nut_vertices=[(mesh_world(m,d,m.geom(f'd455_slot_nut_{i}').id)-d.xpos[root])@d.xmat[root].reshape(3,3) for i in range(2)]
nut_gap=nut_vertices[1][:,1].min()-nut_vertices[0][:,1].max()
assert nut_gap>.0184,('Slot nuts overlap or have insufficient separation',nut_gap)
assert surface_crossings(m,d,m.geom('d455_slot_nut_0').id,m.geom('d455_slot_nut_1').id,cache) is None
assert abs(z['slot_fasteners'][0]['column_face_xyz_m'][2]-z['slot_fasteners'][1]['column_face_xyz_m'][2])<1e-10
assert abs(z['pivot_xyz_m'][1])<1e-10 and abs(z['camera_xyz_m'][1])<1e-10
base_id=m.geom('d455_companion_base').id
for item in z['slot_fasteners']:
 local=np.array(item['column_face_xyz_m'])+np.array([.020,0,0])
 origin=d.xpos[root]+d.xmat[root].reshape(3,3)@local
 direction=d.xmat[root].reshape(3,3)@np.array([-1.,0,0])
 assert mujoco.mj_rayMesh(m,d,base_id,origin,direction)<0,'Column hole blocked or misaligned'
fastener_clearance_checks=0
for a,b in [('d455_pivot_bolt','d455_slot_bolt_0'),('d455_pivot_bolt','d455_slot_bolt_1'),('d455_pivot_nut','d455_slot_bolt_0'),('d455_pivot_nut','d455_slot_bolt_1'),('d455_companion_base','d455_slot_bolt_0'),('d455_companion_base','d455_slot_bolt_1'),('d455_companion_base','d455_pivot_bolt'),('d455_supplied_mount_visual','d455_slot_bolt_0'),('d455_supplied_mount_visual','d455_slot_bolt_1')]:
 contact = {'contact_planes':(.010,), 'contact_axis':1} if (a,b)==('d455_companion_base','d455_pivot_bolt') else {}
 assert surface_crossings(m,d,m.geom(a).id,m.geom(b).id,cache,**contact) is None,(a,b)
 fastener_clearance_checks+=1
# Whole installed assembly versus existing robot, at home and displayed arm pose.
clearance_pairs=0
new=[g for g in range(m.ngeom) if m.geom(g).name.startswith(('d455_','central_d455_'))]
old_geoms=[g for g in range(m.ngeom) if m.geom_group[g]==2 and g not in new]
for displayed in (False,True):
 d.qpos[:]=m.qpos0
 if displayed:
  for side,sign in [('left',-1),('right',1)]:
   for k,value in [(2,sign*.32),(4,.55),(6,.22)]:d.qpos[m.joint(f'openarm_{side}_joint{k}').qposadr]=value
 mujoco.mj_forward(m,d)
 vertices={g:mesh_world(m,d,g) for g in new+old_geoms if m.geom_type[g]==mujoco.mjtGeom.mjGEOM_MESH}
 for first in new:
  va=vertices[first]
  for second in old_geoms:
   if second not in vertices:continue
   vb=vertices[second]
   if np.any(va.max(0)<vb.min(0)-1e-6) or np.any(vb.max(0)<va.min(0)-1e-6):continue
   crossing=surface_crossings(m,d,first,second,cache)
   assert crossing is None,(displayed,m.geom(first).name,m.geom(second).name,crossing)
   clearance_pairs+=1
# Prove that the camera and its original bracket are unchanged from the user's live 137mm review.
previous=mujoco.MjModel.from_xml_path(str(OUT/'user_d455_base_137mm_review.xml'));pd=mujoco.MjData(previous);mujoco.mj_forward(previous,pd)
d.qpos[:]=m.qpos0;mujoco.mj_forward(m,d)
camera_pose_error=0.
for name in ('central_d455_link','central_d455_optical_frame'):
 a=m.body(name).id;b=previous.body(name).id
 error=max(np.max(abs(d.xpos[a]-pd.xpos[b])),np.max(abs(d.xmat[a]-pd.xmat[b])))
 camera_pose_error=max(camera_pose_error,float(error));assert error<1e-12
for name in ('d455_supplied_mount_visual','d455_pivot_bolt','d455_pivot_nut'):
 a=mesh_world(m,d,m.geom(name).id);b=mesh_world(previous,pd,previous.geom(name).id)
 assert np.max(abs(a.min(0)-b.min(0)))<1e-7 and np.max(abs(a.max(0)-b.max(0)))<1e-7
# Original column holes are closed in the modified real base.
for y in (-.015,.015):
 local=np.array([.045,y,z['pivot_xyz_m'][2]])
 origin=d.xpos[root]+d.xmat[root].reshape(3,3)@local
 direction=d.xmat[root].reshape(3,3)@np.array([-1.,0,0])
 assert mujoco.mj_rayMesh(m,d,base_id,origin,direction)>0,'Old column hole was not filled'
# The bar and companion clevis meet at the two nominal planar bearing faces.
contact_count=0;largest_contact_residual=0.
first=m.geom('d455_supplied_mount_visual').id;second=m.geom('d455_companion_base').id
for source,target in ((first,second),(second,first)):
 points=mesh_world(m,d,source);target_points=mesh_world(m,d,target)
 edges=mesh_edges(m,source);a,b=points[edges[:,0]],points[edges[:,1]]
 select=np.all(np.maximum(a,b)>=target_points.min(0)-3e-6,1)&np.all(np.minimum(a,b)<=target_points.max(0)+3e-6,1)
 for start,end in zip(a[select],b[select]):
  delta=end-start;length=np.linalg.norm(delta)
  if length<1e-10:continue
  distance=mujoco.mj_rayMesh(m,d,target,start,delta/length)
  if 3e-6<distance<length-3e-6:
   point=start+distance*delta/length
   local=(point-d.xpos[root])@d.xmat[root].reshape(3,3)
   residual=min(abs(local[1]-(z['pivot_xyz_m'][1]-.005)),abs(local[1]-(z['pivot_xyz_m'][1]+.005)))
   assert residual<5e-6,('Non-mating bar/base crossing',local,residual)
   contact_count+=1;largest_contact_residual=max(largest_contact_residual,float(residual))
result={'passed':True,'model':'ros2_workspace','links':50,'active_joints':29,'actuators':m.nu,'fixed_camera_frames':frames,
 'urdf_mjcf_poses':len(poses),'max_frame_error':max_frame,'max_mesh_bounds_error_m':max_mesh,
 'd455_optical_downward_deg':pitch,'vertical_arrow_distance_mm':137,'nominal_mechanical_assembly_present':True,'physical_fit_certified':False,'custom_receiver_removed':True,'robot_clearance_mesh_pairs':clearance_pairs,'slot_nut_gap_mm':float(nut_gap*1000),'column_hole_pitch_mm':30,'column_screws_same_height':True,'camera_center_y_m':float(z['camera_xyz_m'][1]),'camera_pose_change_from_user_137mm_review':camera_pose_error,'base_extension_upward_mm':40,'column_holes_shifted_up_mm':40,'old_column_holes_filled':True,'fastener_clearance_checks':fastener_clearance_checks,'bar_clevis_planar_contacts':contact_count,'largest_bearing_plane_contact_residual_m':largest_contact_residual,'existing_mass_inertia_collision_retained':True,
 'actual_mesh_surface_checks':len(checks),'finger_openings_m':[0,.044],
 'limits':'Nominal visual assembly with the actual user-supplied base extended upward 40mm, preserving the reviewed 137mm camera pose. No sensor streams, accessory dynamics, certified physical fit or full motion-space collision validation.'}
(OUT/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
