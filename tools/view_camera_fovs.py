"""Kinematic full-robot viewer with nominal depth/RGB sensor previews."""
import os
os.environ['MUJOCO_GL']='glfw'
from pathlib import Path
import time,queue
import mujoco,mujoco.viewer
ROOT=Path(__file__).resolve().parents[1]
def main():
 m=mujoco.MjModel.from_xml_path(str(ROOT/'ros2_handoff_v3/src/temi_mujoco/models/temi.xml'));d=mujoco.MjData(m)
 for side,sign in [('left',-1),('right',1)]:
  for k,value in [(2,sign*.32),(4,.55),(6,.22)]:d.qpos[m.joint(f'openarm_{side}_joint{k}').qposadr]=value
  for k in (1,2):d.qpos[m.joint(f'openarm_{side}_finger_joint{k}').qposadr]=.025
 mujoco.mj_forward(m,d);commands=queue.SimpleQueue();mode='depth';selected=None;cones=True
 def key(code):commands.put(code)
 with mujoco.viewer.launch_passive(m,d,key_callback=key,show_left_ui=False,show_right_ui=True) as viewer:
  def overview():
   viewer.cam.type=mujoco.mjtCamera.mjCAMERA_FREE;viewer.cam.lookat[:]=[.27,0,.76];viewer.cam.distance=2.70;viewer.cam.azimuth=138;viewer.cam.elevation=-18;viewer.opt.geomgroup[1]=int(cones)
  def sensor():
   viewer.cam.type=mujoco.mjtCamera.mjCAMERA_FIXED;viewer.cam.fixedcamid=m.camera(selected+('_preview' if mode=='depth' else '_rgb_preview')).id;viewer.opt.geomgroup[1]=0
   print('VIEW:',selected,mode,flush=True)
  with viewer.lock():
   viewer.opt.geomgroup[:]=0;viewer.opt.geomgroup[0:3]=1;viewer.opt.flags[mujoco.mjtVisFlag.mjVIS_CAMERA]=0;overview()
  viewer.sync();print('VIEWER_READY: full model + depth/RGB frusta | F6 D455, F7 left D405, F8 right D405, F9 overview, F10 frusta, F11 depth/RGB',flush=True)
  while viewer.is_running():
   with viewer.lock():
    while not commands.empty():
     code=commands.get()
     if code in [295,296,297]:selected=['central_d455','left_d405','right_d405'][code-295];sensor()
     elif code==298:selected=None;overview()
     elif code==299:cones=not cones;viewer.opt.geomgroup[1]=int(cones and selected is None)
     elif code==300:
      mode='rgb' if mode=='depth' else 'depth'
      if selected:sensor()
    mujoco.mj_forward(m,d)
   viewer.sync();time.sleep(1/60)
if __name__=='__main__':main()
