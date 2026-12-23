"""Verify the common packages do not require a simulator Python module or backend package."""
import sys,importlib.abc,json,xml.etree.ElementTree as E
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
assert ROBOT_PROFILE['units']['linear_position']=='m';defaults()
result={'passed':True,'common_only_install':True,'engine_imports_blocked':True,'links':50,'active_joints':29,'mesh_paths_resolve':True,'engine_tags_in_shared_urdf':False};(Path(__file__).resolve().parents[1]/'results/common_independence.json').write_text(json.dumps(result,indent=2));print(result)
