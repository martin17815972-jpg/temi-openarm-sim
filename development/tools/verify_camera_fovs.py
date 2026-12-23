"""Check rendered projections and ensure visual overlays preserve the robot."""
import os
os.environ.setdefault('MUJOCO_GL','egl')
from pathlib import Path
import xml.etree.ElementTree as ET
import json,math
import mujoco,numpy as np,yaml
ROOT=Path(__file__).resolve().parents[2];SCENE=ROOT/'ros2_workspace/src/temi_mujoco/models/temi.xml';OUT=ROOT/'development/results/camera_fov'
old=ET.parse(OUT/'before/temi.xml').getroot();old.find('compiler').set('meshdir',str(SCENE.parent))
a=mujoco.MjModel.from_xml_string(ET.tostring(old,encoding='unicode'));b=mujoco.MjModel.from_xml_path(str(SCENE));d=mujoco.MjData(b)
assert (a.nbody,a.njnt,a.nu,a.nq,a.nv)==(b.nbody,b.njnt,b.nu,b.nq,b.nv)
for attr in ['body_mass','body_inertia','body_pos','body_quat','body_ipos','body_iquat','jnt_pos','jnt_axis','jnt_range','dof_damping','actuator_gainprm','actuator_biasprm']:
 assert np.array_equal(getattr(a,attr),getattr(b,attr)),attr
for i in range(a.ngeom):
 name=a.geom(i).name;j=b.geom(name).id
 for attr in ['geom_pos','geom_quat','geom_size','geom_contype','geom_conaffinity','geom_friction','geom_group']:
  assert np.allclose(getattr(a,attr)[i],getattr(b,attr)[j],atol=1e-12),name+' '+attr
uold=ET.parse(OUT/'before/temi.urdf').getroot();unew=ET.parse(ROOT/'ros2_workspace/src/temi_description/urdf/temi_openarm.urdf').getroot()
for l in unew.findall('link'):
 for v in list(l):
  if v.get('name','').startswith('fov_'):l.remove(v)
def structure(e):return (e.tag,sorted(e.attrib.items()),[structure(c) for c in e])
assert structure(uold)==structure(unew),'URDF changed outside visualization'
cfg=yaml.safe_load((ROOT/'ros2_workspace/src/temi_description/config/camera_fovs.yaml').read_text());checks=[]
opt=mujoco.MjvOption();opt.geomgroup[1]=0
with mujoco.Renderer(b,360,640) as renderer:
 for name,c in cfg['cameras'].items():
  for mode,p in [('depth',c['depth']),('rgb',c['rgb'])]:
   camera=name+('_preview' if mode=='depth' else '_rgb_preview');cid=b.camera(camera).id
   assert np.allclose(b.cam_pos[cid],p['origin_in_nominal_optical_frame_m'])
   w,h=p['resolution'];renderer.close();renderer=mujoco.Renderer(b,height=h//2,width=w//2)
   mujoco.mj_forward(b,d);renderer.update_scene(d,camera=camera,scene_option=opt);gl=renderer.scene.camera[0]
   hf=2*math.degrees(math.atan(gl.frustum_width/gl.frustum_near))
   vf=math.degrees(math.atan(gl.frustum_top/gl.frustum_near)-math.atan(gl.frustum_bottom/gl.frustum_near))
   assert abs(hf-p['hfov_deg'])<1e-4,(camera,hf)
   assert abs(vf-p['vfov_deg'])<1e-4,(camera,vf)
   checks.append(dict(camera=camera,hfov=hf,vfov=vf))
 renderer.close()
# Multiple joint poses: cones and previews stay attached to each physical sensor frame.
rng=np.random.default_rng(42)
for k in range(19):
 d.qpos[:]=b.qpos0
 for j in range(b.njnt):
  if b.jnt_type[j]==mujoco.mjtJoint.mjJNT_HINGE:
   lo,hi=b.jnt_range[j];d.qpos[b.jnt_qposadr[j]]=rng.uniform(max(lo,-.6),min(hi,.6)) if lo<hi else 0
 mujoco.mj_forward(b,d)
 for name,c in cfg['cameras'].items():
  frame=b.body(name+'_optical_frame').id;R=d.xmat[frame].reshape(3,3)
  for mode,p in [('depth',c['depth']),('rgb',c['rgb'])]:
   cid=b.camera(name+('_preview' if mode=='depth' else '_rgb_preview')).id
   assert np.allclose(d.cam_xpos[cid],d.xpos[frame]+R@p['origin_in_nominal_optical_frame_m'])
   assert np.allclose(-d.cam_xmat[cid].reshape(3,3)[:,2],R[:,2])
report=dict(passed=True,mechanical_model_unchanged=True,urdf_only_added_visuals=True,body_joint_actuator_counts=[b.nbody,b.njnt,b.nu],pose_checks=19,projections=checks,nominal_not_calibrated=True)
(OUT/'verification.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
