from pathlib import Path
import math,yaml
from ament_index_python.packages import get_package_share_directory
SHARE=Path(get_package_share_directory('temi_control'))
DESCRIPTION_SHARE=Path(get_package_share_directory('temi_description'))
ROBOT_PROFILE=yaml.safe_load((DESCRIPTION_SHARE/'config/robot_profile.yaml').read_text())
def defaults(path=None):
 cfg=yaml.safe_load(Path(path or SHARE/'config/settings.yaml').read_text())['/**']['ros__parameters']
 return validate(cfg)
def validate(c):
 for k,v in c.items():
  if isinstance(v,(int,float)) and not isinstance(v,bool) and not math.isfinite(v):raise ValueError(f'{k} must be finite')
 for k in ['manual.max_linear_speed','manual.max_yaw_speed','base.max_linear_speed','base.max_yaw_speed','base.wheel_acceleration','base.command_timeout','arm.speed','arm.finger_speed','lift.speed','lift.position_tolerance','lift.velocity_tolerance','lift.settle_time','lift.timeout','control.feedback_timeout','control.clock_stall_timeout','control.tick_hz','control.collision_force_abort','mission.timeout','mission.phase_timeout','mission.stable_time']:
  if c[k]<=0:raise ValueError(k+' must be positive')
 if not -.17<=c['lift.lower']<=0<=c['lift.upper']<=.008:raise ValueError('Lift limits exceed verified preview envelope [-.17,.008]m')
 if c['lift.speed']>.008:raise ValueError('Lift speed exceeds verified preview cap .008 m/s')
 if c['control.initial_mode'] not in ['manual','auto']:raise ValueError('Mode must be manual or auto')
 return c
def node_config(node):
 cfg=defaults()
 for k,v in cfg.items():node.declare_parameter(k,v)
 return validate({k:node.get_parameter(k).value for k in cfg})
