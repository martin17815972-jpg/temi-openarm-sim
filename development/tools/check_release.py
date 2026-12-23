"""Check portable model references without starting ROS or opening a window."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
import mujoco
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'ros2_workspace'
DESC = WORK / 'src/temi_description'
MODEL = WORK / 'src/temi_mujoco/models/temi.xml'


def main():
    urdf = ET.parse(DESC / 'urdf/temi_openarm.urdf').getroot()
    meshes = urdf.findall('.//mesh')
    for mesh in meshes:
        uri = mesh.get('filename')
        assert uri.startswith('package://temi_description/'), uri
        path = DESC / uri.removeprefix('package://temi_description/')
        assert path.is_file(), path
    links = {e.get('name') for e in urdf.findall('link')}
    joints = {e.get('name') for e in urdf.findall('joint')}
    assert len(links) == 50
    assert sum(e.get('type') != 'fixed' for e in urdf.findall('joint')) == 29
    profile = yaml.safe_load((DESC / 'config/robot_profile.yaml').read_text())
    assert set(profile['joints']) == joints
    model = mujoco.MjModel.from_xml_path(str(MODEL))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    assert model.nu == 19 and model.njnt == 30
    assert np.isfinite(data.xpos).all()
    cameras = []
    for name in ('central_d455', 'left_d405', 'right_d405'):
        assert name + '_link' in links and name + '_optical_frame' in links
        for suffix in ('_preview', '_rgb_preview'):
            assert model.camera(name + suffix).id >= 0
            cameras.append(name + suffix)
    result = dict(passed=True, links=len(links), active_joints=29,
                  actuators=model.nu, mujoco_joints=model.njnt,
                  mesh_references=len(meshes), preview_cameras=cameras)
    print(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    main()
