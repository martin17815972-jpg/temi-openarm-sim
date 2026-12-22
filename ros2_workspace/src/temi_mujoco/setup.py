from setuptools import setup,find_packages
from pathlib import Path
files=[('share/ament_index/resource_index/packages',['resource/temi_mujoco']),('share/temi_mujoco',['package.xml','LICENSE'])]
for folder in ['config', 'models', 'launch']:
 for d in [Path(folder),*(p for p in Path(folder).rglob('*') if p.is_dir())]:
  fs=[str(p) for p in d.iterdir() if p.is_file()]
  if fs:files.append(('share/temi_mujoco/'+str(d),fs))
setup(name='temi_mujoco',version='3.0.0',packages=find_packages(),data_files=files,install_requires=['setuptools','PyYAML'],zip_safe=False,maintainer='Project maintainers',maintainer_email='handoff@example.invalid',description='temi_mujoco',license='Apache-2.0',entry_points={'console_scripts':['preflight=temi_mujoco.preflight:main']})
