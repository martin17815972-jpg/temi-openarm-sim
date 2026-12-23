"""Verify the common packages do not require a simulator Python module or backend package."""
import sys,importlib.abc,json,xml.etree.ElementTree as E
import math,yaml
from pathlib import Path
class BlockEngines(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in ['mujoco','temi_mujoco','isaacsim','omni','gz']:raise RuntimeError('Engine dependency found in common layer: '+fullname)
sys.meta_path.insert(0,BlockEngines())
from ament_index_python.packages import get_package_share_directory,PackageNotFoundError
from temi_control.config import DESCRIPTION_SHARE,defaults,ROBOT_PROFILE
import temi_control.client,temi_control.coordinator,temi_control.controller_adapter,temi_control.waypoint_mission
try:get_package_share_directory('temi_mujoco')
except PackageNotFoundError:pass
else:raise AssertionError('This check must source only install_common')
r=E.parse(DESCRIPTION_SHARE/'urdf/temi_openarm.urdf').getroot();assert r.find('ros2_control') is None and r.find('gazebo') is None
for e in r.findall('.//mesh'):
 uri=e.get('filename');assert uri.startswith('package://temi_description/');assert (DESCRIPTION_SHARE/uri.split('package://temi_description/')[1]).is_file()
assert len(r.findall('link'))==50
assert len([j for j in r.findall('joint') if j.get('type')!='fixed'])==29
assert ROBOT_PROFILE['units']['linear_position']=='m';cfg=defaults()
control_share=Path(get_package_share_directory('temi_control'))
controllers=yaml.safe_load((control_share/'config/controllers.yaml').read_text())
lift_stop=controllers['lift_controller']['ros__parameters']['constraints']['stopped_velocity_tolerance']
lift_limit=float(ROBOT_PROFILE['joints']['lift_preview_joint']['limit']['velocity'])
assert math.isfinite(lift_stop) and 0<lift_stop<=cfg['lift.velocity_tolerance']<cfg['lift.speed']<=lift_limit, 'Lift controller stopping tolerance must not exceed the coordinator threshold or lift speed'
result={'passed':True,'common_only_install':True,'engine_imports_blocked':True,'links':50,'active_joints':29,'mesh_paths_resolve':True,'engine_tags_in_shared_urdf':False,'lift_stopped_velocity_tolerance_m_s':lift_stop};(Path(__file__).resolve().parents[1]/'results/common_independence.json').write_text(json.dumps(result,indent=2));print(result)
