import os,json,xml.etree.ElementTree as E
from pathlib import Path
from ament_index_python.packages import get_package_share_directory
from temi_control.config import DESCRIPTION_SHARE,defaults
def check(headless=False):
 packages=['temi_description','temi_control','temi_interfaces','temi_mujoco','mujoco_ros2_control','controller_manager','joint_state_broadcaster','joint_trajectory_controller','diff_drive_controller','temi_mujoco_plugins']
 for name in packages:get_package_share_directory(name)
 domain=int(os.environ.get('ROS_DOMAIN_ID','80'))
 if not 0<=domain<=232:raise RuntimeError('Invalid ROS domain')
 for e in E.parse(DESCRIPTION_SHARE/'urdf/temi_openarm.urdf').getroot().findall('.//mesh'):
  assert (DESCRIPTION_SHARE/e.get('filename').split('package://temi_description/')[1]).is_file()
 if not headless and not(os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):raise RuntimeError('GUI display unavailable')
 print(json.dumps({'ready':True,'domain':domain,'description_independent_of_mujoco':True,'controllers':'ros2_control','backend':'mujoco_ros2_control'},indent=2),flush=True)
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--headless',action='store_true');a=p.parse_args();check(a.headless)
