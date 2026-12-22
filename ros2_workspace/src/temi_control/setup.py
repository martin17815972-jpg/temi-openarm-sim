from setuptools import setup,find_packages
from pathlib import Path
files=[('share/ament_index/resource_index/packages',['resource/temi_control']),('share/temi_control',['package.xml','LICENSE'])]
for folder in ['config','launch']:
 for d in [Path(folder),*(p for p in Path(folder).rglob('*') if p.is_dir())]:
  fs=[str(p) for p in d.iterdir() if p.is_file()]
  if fs:files.append(('share/temi_control/'+str(d),fs))
setup(name='temi_control',version='3.0.0',packages=find_packages(),data_files=files,install_requires=['setuptools','PyYAML'],zip_safe=False,maintainer='Project maintainers',maintainer_email='handoff@example.invalid',description='temi_control',license='Apache-2.0',entry_points={'console_scripts':['coordinator=temi_control.coordinator:main', 'keyboard=temi_control.keyboard:main', 'client=temi_control.client:main', 'controller_adapter=temi_control.controller_adapter:main']})
