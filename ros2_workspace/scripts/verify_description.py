from pathlib import Path
import xml.etree.ElementTree as E,json,hashlib
W=Path(__file__).resolve().parents[1];D=W/'src/temi_description';r=E.parse(D/'urdf/temi_openarm.urdf').getroot()
for e in r.findall('.//mesh'):
 assert (D/e.get('filename').split('package://temi_description/')[1]).is_file()
profile=__import__('yaml').safe_load((D/'config/robot_profile.yaml').read_text());assert set(profile['joints'])=={e.get('name') for e in r.findall('joint')}
result={'passed':True,'links':len(r.findall('link')),'active_joints':sum(e.get('type')!='fixed' for e in r.findall('joint')),'mesh_references':len(r.findall('.//mesh')),'joint_metadata_matches':True};(W/'results/description_verification.json').write_text(json.dumps(result,indent=2));print(result)
