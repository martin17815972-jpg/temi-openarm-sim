"""ROS message adapter to standard ros2_control controllers. No MuJoCo API or PD loop."""
import time,math
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from geometry_msgs.msg import Twist,TransformStamped
from sensor_msgs.msg import JointState
from nav_msgs.msg import Odometry
from std_msgs.msg import Float64,Empty,String
from trajectory_msgs.msg import JointTrajectory,JointTrajectoryPoint
from tf2_ros import TransformBroadcaster
from temi_interfaces.msg import RobotStatus
from controller_manager_msgs.srv import ListControllers
from rclpy.qos import QoSProfile,DurabilityPolicy
from temi_control.config import node_config,ROBOT_PROFILE
ARMS=[f'openarm_{s}_joint{k}' for s in ['left','right'] for k in range(1,8)]
class Adapter(Node):
 def __init__(self):
  super().__init__('control_adapter');self.cfg=node_config(self);self.positions={};self.passive={};self.passive_velocity={};self.last_targets={};self.controllers_ready=False;self.cm_pending=None;self.cm=self.create_client(ListControllers,'controller_manager/list_controllers');self.last_heartbeat=time.monotonic();self.holding=False
  self.base=self.create_publisher(Twist,'base_controller/cmd_vel_unstamped',1);self.joints=self.create_publisher(JointState,'joint_states',1);self.lift=self.create_publisher(Float64,'lift/position',1);self.odom=self.create_publisher(Odometry,'temi/odom',1);self.contacts=self.create_publisher(String,'sim/contacts',1);self.tf=TransformBroadcaster(self)
  self.groups={'arms_controller':ARMS,'left_gripper_controller':['openarm_left_finger_joint1'],'right_gripper_controller':['openarm_right_finger_joint1'],'lift_controller':['lift_preview_joint']};self.group_pubs={name:self.create_publisher(JointTrajectory,name+'/joint_trajectory',1) for name in self.groups}
  self.create_subscription(JointState,'joint_state_broadcaster/joint_states',self.on_joints,1);self.create_subscription(JointState,'backend/passive_joint_states',self.on_passive,1);self.create_subscription(Odometry,'backend/odom',self.on_odom,1);self.create_subscription(String,'backend/contacts',lambda m:self.contacts.publish(m),1)
  self.create_subscription(Twist,'internal/drive',self.drive,1);self.create_subscription(Twist,'internal/manual_drive',lambda m:self.drive(m,True),1);self.create_subscription(JointState,'internal/joints',self.arm,1);self.create_subscription(Float64,'internal/lift',self.move_lift,1);self.create_subscription(Empty,'internal/hold',lambda _:self.hold(),1);self.create_subscription(Empty,'control/heartbeat',self.heartbeat,1);self.create_subscription(RobotStatus,'robot/status',self.on_status,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL));self.create_timer(.05,self.watchdog);self.create_timer(.25,self.controller_health)
 def controller_health(self):
  if not rclpy.ok():return
  if self.cm_pending is not None:
   if not self.cm_pending.done():return
   try:
    active={c.name for c in self.cm_pending.result().controller if c.state=='active'};self.controllers_ready={'joint_state_broadcaster','arms_controller','left_gripper_controller','right_gripper_controller','lift_controller','base_controller'}<=active
   except Exception:self.controllers_ready=False
   self.cm_pending=None
  if self.cm.service_is_ready():self.cm_pending=self.cm.call_async(ListControllers.Request())
  else:self.controllers_ready=False
 def on_status(self,m):
  if m.owner=='trajectory':self.last_targets.pop('arms_controller',None)
 def heartbeat(self,_):self.last_heartbeat=time.monotonic();self.holding=False
 def watchdog(self):
  if not rclpy.ok():return
  if time.monotonic()-self.last_heartbeat>self.cfg['control.feedback_timeout'] and not self.holding:self.hold();self.holding=True
 def drive(self,m,manual=False):
  cmd=Twist();v=self.cfg['manual.max_linear_speed'] if manual else self.cfg['base.max_linear_speed'];w=self.cfg['manual.max_yaw_speed'] if manual else self.cfg['base.max_yaw_speed'];cmd.linear.x=max(-v,min(v,m.linear.x));cmd.angular.z=max(-w,min(w,m.angular.z));self.base.publish(cmd)
 def on_passive(self,m):self.passive=dict(zip(m.name,m.position));self.passive_velocity=dict(zip(m.name,m.velocity))
 def on_joints(self,m):
  self.positions=dict(zip(m.name,m.position))
  if not self.controllers_ready:return
  result=JointState();result.header=m.header;result.name=list(m.name)+[n for n in self.passive if n not in m.name];result.position=list(m.position)+[self.passive[n] for n in self.passive if n not in m.name];velocity=dict(zip(m.name,m.velocity));result.velocity=[velocity.get(n,self.passive_velocity.get(n,0.)) for n in result.name];self.joints.publish(result)
  if 'lift_preview_joint' in self.positions:self.lift.publish(Float64(data=self.positions['lift_preview_joint']))
 def on_odom(self,m):
  self.odom.publish(m);q=m.pose.pose.orientation;p=m.pose.pose.position;tf=TransformStamped();tf.header=m.header;tf.header.frame_id='odom';tf.child_frame_id='base_footprint';z=ROBOT_PROFILE['convention']['base_origin_height_m']
  # Same fixed URDF root offset, rotated by the measured base quaternion.
  rz=(2*(q.x*q.z+q.w*q.y),2*(q.y*q.z-q.w*q.x),1-2*(q.x*q.x+q.y*q.y));tf.transform.translation.x=p.x-z*rz[0];tf.transform.translation.y=p.y-z*rz[1];tf.transform.translation.z=p.z-z*rz[2];tf.transform.rotation=q;self.tf.sendTransform(tf)
 def send(self,controller,target,force=False):
  names=self.groups[controller]
  if any(n not in self.positions for n in names):return
  positions=[target.get(n,self.positions[n]) for n in names]
  if not force and self.last_targets.get(controller)==positions:return
  duration=.08
  # Preserve the right-joint6 wave-demo timing. Left joint6 retains arm.speed;
  # changing this selection also requires matching the URDF/profile limits.
  for n,q in zip(names,positions):
   speed=self.cfg['lift.speed'] if n=='lift_preview_joint' else self.cfg['arm.finger_speed'] if 'finger' in n else self.cfg['arm.waypoint_shoulder_elbow_speed'] if n.endswith(('joint1','joint4')) else self.cfg['arm.waypoint_wrist_speed'] if n=='openarm_right_joint6' else self.cfg['arm.speed']
   duration=max(duration,abs(q-self.positions[n])/speed)
  msg=JointTrajectory();msg.joint_names=names;point=JointTrajectoryPoint();point.positions=positions;ns=round(duration*1e9);point.time_from_start.sec,point.time_from_start.nanosec=divmod(ns,10**9);msg.points=[point];self.group_pubs[controller].publish(msg);self.last_targets[controller]=positions
 def arm(self,m):
  target=dict(zip(m.name,m.position))
  for controller,names in self.groups.items():
   if controller!='lift_controller' and any(n in target for n in names):self.send(controller,target)
 def move_lift(self,m):self.send('lift_controller',{'lift_preview_joint':m.data})
 def hold(self):
  self.base.publish(Twist())
  for controller in self.groups:self.send(controller,self.positions,force=True)
def main(args=None):
 rclpy.init(args=args);node=Adapter()
 try:rclpy.spin(node)
 except (KeyboardInterrupt,ExternalShutdownException):pass
 finally:
  if rclpy.ok():node.hold()
  node.destroy_node()
  if rclpy.ok():rclpy.shutdown()
