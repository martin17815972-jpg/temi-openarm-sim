from pathlib import Path
import xml.etree.ElementTree as E,yaml,tempfile,os
from launch.event_handlers import OnShutdown
from launch.actions import OpaqueFunction as CleanupFunction
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument,OpaqueFunction,RegisterEventHandler,EmitEvent
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def setup(context):
 from temi_mujoco.preflight import check
 value=lambda k:LaunchConfiguration(k).perform(context);headless=value('headless')=='true';keyboard=value('keyboard')=='true';mode=value('mode');ns=value('namespace');check(headless)
 if keyboard and (headless or mode!='manual'):raise RuntimeError('Keyboard requires GUI manual mode')
 desc=Path(get_package_share_directory('temi_description'));backend=Path(get_package_share_directory('temi_mujoco'));control=Path(get_package_share_directory('temi_control'));root=E.parse(desc/'urdf/temi_openarm.urdf').getroot()
 hardware=E.SubElement(root,'ros2_control',name='TemiMuJoCo',type='system');hw=E.SubElement(hardware,'hardware');E.SubElement(hw,'plugin').text='mujoco_ros2_control/MujocoSystemInterface'
 model=E.parse(backend/'models/temi.xml').getroot();backend_cfg=yaml.safe_load((backend/'config/backend.yaml').read_text())
 model.find('option').set('timestep',str(backend_cfg['timestep_s']))
 moving=model.find(".//body[@name='lift_moving_preview']")
 for body in [moving,*moving.findall('.//body')]:body.set('gravcomp','1' if backend_cfg['ideal_gravity_compensation'] else '0')
 arm_names=[f'openarm_{side}_joint{k}' for side in ['left','right'] for k in range(1,8)]
 for e in model.findall('actuator/position'):
  joint=e.get('joint')
  if joint in arm_names:
   i=arm_names.index(joint);e.set('kp',str(backend_cfg['arm_kp'][i]));e.set('kv',str(backend_cfg['arm_kd'][i]))
  elif joint=='lift_preview_joint':e.set('kp',str(backend_cfg['lift_kp']));e.set('kv',str(backend_cfg['lift_kv']));e.set('forcerange',' '.join(map(str,backend_cfg['lift_force_range_n'])))
 for e in model.findall('asset/*'):
  if e.get('file'):e.set('file',str(backend/'models'/e.get('file')))
 temp=tempfile.TemporaryDirectory(prefix='temi_mujoco_');model_path=Path(temp.name)/'scene.xml';E.ElementTree(model).write(model_path,encoding='utf-8',xml_declaration=True)
 for name,v in {'mujoco_model':str(model_path),'headless':str(headless).lower(),'sim_speed_factor':'1.0','auto_register_cameras':'false'}.items():E.SubElement(hw,'param',name=name).text=v
 interfaces=yaml.safe_load((desc/'config/control_interfaces.yaml').read_text())['controlled_joints']
 for name,spec in interfaces.items():
  j=E.SubElement(hardware,'joint',name=name);E.SubElement(j,'command_interface',name=spec['command'])
  for field in spec['state']:
   e=E.SubElement(j,'state_interface',name=field)
   if field=='position':E.SubElement(e,'param',name='initial_value').text=str(spec['initial_position'])
 controller_data=yaml.safe_load((control/'config/controllers.yaml').read_text());controller_data={('/'+ns.strip('/')+'/'+name if ns.strip('/') else '/'+name):value for name,value in controller_data.items()};controller_file=Path(temp.name)/'controllers.yaml';controller_file.write_text(yaml.safe_dump(controller_data,sort_keys=False))
 description=E.tostring(root,encoding='unicode');params=[str(control/'config/settings.yaml'),{'control.initial_mode':mode,'use_sim_time':True}];topic_prefix='/'+ns.strip('/') if ns.strip('/') else ''
 plugin={'mujoco_plugins':{'telemetry':{'type':'temi_mujoco_plugins/Telemetry','odom_topic':topic_prefix+'/backend/odom','contacts_topic':topic_prefix+'/backend/contacts','passive_topic':topic_prefix+'/backend/passive_joint_states'}}}
 sim=Node(package='mujoco_ros2_control',executable='ros2_control_node',namespace=ns,parameters=[{'robot_description':description,'use_sim_time':True},str(controller_file),plugin],remappings=[('/clock','clock')],output='screen')
 tf=Node(package='robot_state_publisher',executable='robot_state_publisher',namespace=ns,parameters=[{'robot_description':description,'use_sim_time':True}],remappings=[('/tf','tf'),('/tf_static','tf_static'),('/clock','clock')],output='screen')
 coordinator=Node(package='temi_control',executable='coordinator',namespace=ns,parameters=params,remappings=[('/clock','clock')],output='screen')
 adapter=Node(package='temi_control',executable='controller_adapter',namespace=ns,parameters=params,remappings=[('/tf','tf'),('/clock','clock')],output='screen')
 names=['joint_state_broadcaster','arms_controller','left_gripper_controller','right_gripper_controller','lift_controller','base_controller'];manager=topic_prefix+'/controller_manager';spawner=Node(package='controller_manager',executable='spawner',namespace=ns,arguments=names+['--controller-manager',manager,'--controller-manager-timeout','60','--param-file',str(controller_file)],output='screen')
 nodes=[sim,tf,coordinator,adapter]
 if keyboard:nodes.append(Node(package='temi_control',executable='keyboard',namespace=ns,parameters=params,remappings=[('/clock','clock')],output='screen'))
 handlers=[RegisterEventHandler(OnProcessExit(target_action=n,on_exit=[EmitEvent(event=Shutdown(reason='Required node exited'))])) for n in nodes]
 handlers.append(RegisterEventHandler(OnShutdown(on_shutdown=[CleanupFunction(function=lambda context: (temp.cleanup(),[])[1])])))
 return [*handlers,*nodes,spawner]
def generate_launch_description():
 return LaunchDescription([DeclareLaunchArgument('headless',default_value='false'),DeclareLaunchArgument('keyboard',default_value='false'),DeclareLaunchArgument('mode',default_value='manual'),DeclareLaunchArgument('namespace',default_value=''),OpaqueFunction(function=setup)])
