"""Single command owner, closed-loop actions and fault/cancel handling."""
import math,time,json,threading,uuid
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer,ActionClient,GoalResponse,CancelResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor,ExternalShutdownException
from rclpy.qos import QoSProfile,DurabilityPolicy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import JointState
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
from std_msgs.msg import Empty,Float64,String
from temi_interfaces.action import MoveLift,RunMission
from control_msgs.action import FollowJointTrajectory
from .config import DESCRIPTION_SHARE
import xml.etree.ElementTree as E
from temi_interfaces.msg import CommandEvent,RobotStatus
from temi_interfaces.srv import SetMode,Stop,CheckLift
from .config import node_config
from .waypoint_mission import configure,ARM_HOME,Mission,Waypoint,BaseFeedback,JointFeedback,swing_goal,wave_goal
class Failure(Exception):
 def __init__(self,code,message):self.code=code;super().__init__(message)
class Coordinator(Node):
 def __init__(self):
  super().__init__('coordinator');self.cfg=node_config(self);configure(self.cfg);self.lock=threading.RLock();self.group=ReentrantCallbackGroup();self.owner='';self.phase='IDLE';self.goal_id='';self.mode=self.cfg['control.initial_mode'];self.fault='';self.fault_message='';self.stop_requested=False;self.joints={};self.velocities={};self.base=None;self.sim_time=0.;self.last_clock_change=0.;self.joint_wall=0.;self.base_wall=0.;self.clock_wall=0.;self.collision_wall=0.;self.collision_message='';self.ever_ready=False;self.seen=set();self.limits={e.get('name'):(float(e.find('limit').get('lower')),float(e.find('limit').get('upper'))) for e in E.parse(DESCRIPTION_SHARE/'urdf/temi_openarm.urdf').getroot().findall('joint') if e.get('name','').startswith('openarm_') and e.find('limit') is not None}
  command_qos=QoSProfile(depth=1);state_qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL)
  self.drive=self.create_publisher(Twist,'internal/drive',command_qos);self.manual_drive_pub=self.create_publisher(Twist,'internal/manual_drive',command_qos);self.arm=self.create_publisher(JointState,'internal/joints',command_qos);self.lift=self.create_publisher(Float64,'internal/lift',command_qos);self.hold=self.create_publisher(Empty,'internal/hold',command_qos);self.heartbeat=self.create_publisher(Empty,'control/heartbeat',command_qos);self.status=self.create_publisher(RobotStatus,'robot/status',state_qos);self.events=self.create_publisher(CommandEvent,'control/events',100)
  self.create_subscription(JointState,'joint_states',self.on_joints,command_qos,callback_group=self.group);self.create_subscription(Odometry,'temi/odom',self.on_odom,command_qos,callback_group=self.group);self.create_subscription(Clock,'clock',self.on_clock,command_qos,callback_group=self.group);self.create_subscription(String,'sim/contacts',self.on_contacts,command_qos,callback_group=self.group)
  self.create_subscription(Twist,'teleop/cmd_vel',self.manual_drive,command_qos,callback_group=self.group);self.create_subscription(Twist,'temi/cmd_vel',self.manual_drive,command_qos,callback_group=self.group);self.create_subscription(JointState,'openarm/command_joint_positions',self.manual_arm,command_qos,callback_group=self.group)
  self.create_service(SetMode,'control/set_mode',self.set_mode,callback_group=self.group);self.create_service(Stop,'control/stop',self.stop,callback_group=self.group);self.create_service(CheckLift,'lift/check',self.check_lift,callback_group=self.group)
  self.lift_server=ActionServer(self,MoveLift,'lift/move',execute_callback=self.execute_lift,goal_callback=lambda g:self.reserve('lift',g),cancel_callback=lambda _:CancelResponse.ACCEPT,callback_group=self.group)
  self.mission_server=ActionServer(self,RunMission,'mission/run',execute_callback=self.execute_mission,goal_callback=lambda g:self.reserve('mission',g),cancel_callback=lambda _:CancelResponse.ACCEPT,callback_group=self.group)
  self.standard_arms=ActionClient(self,FollowJointTrajectory,'arms_controller/follow_joint_trajectory',callback_group=self.group)
  self.trajectory_server=ActionServer(self,FollowJointTrajectory,'arms/follow_joint_trajectory',execute_callback=self.execute_trajectory,goal_callback=self.reserve_trajectory,cancel_callback=lambda _:CancelResponse.ACCEPT,callback_group=self.group)
  self.create_timer(1/self.cfg['control.tick_hz'],self.tick,callback_group=self.group)
 def emit(self,subsystem,code,message,request_id=''):
  if not rclpy.ok():return
  e=CommandEvent();e.stamp=self.get_clock().now().to_msg();e.request_id=request_id;e.subsystem=subsystem;e.code=code;e.message=message;self.events.publish(e)
 def ready(self):
  now=time.monotonic();t=self.cfg['control.feedback_timeout'];return bool(self.base and self.joints and now-self.joint_wall<t and now-self.base_wall<t and now-self.clock_wall<t and now-self.last_clock_change<self.cfg['control.clock_stall_timeout'])
 def on_joints(self,m):
  with self.lock:self.joints=dict(zip(m.name,m.position));self.velocities=dict(zip(m.name,m.velocity));self.joint_wall=time.monotonic()
 def on_odom(self,m):
  with self.lock:
   p=m.pose.pose.position;q=m.pose.pose.orientation;v=m.twist.twist;stamp=m.header.stamp.sec+m.header.stamp.nanosec*1e-9;yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z));self.base=BaseFeedback(stamp,p.x,p.y,yaw,math.hypot(v.linear.x,v.linear.y),v.angular.z);self.base_wall=time.monotonic()
 def on_clock(self,m):
  with self.lock:
   t=m.clock.sec+m.clock.nanosec*1e-9;now=time.monotonic()
   if t<self.sim_time-1e-6:self.trip('CLOCK_RESET','Simulation clock moved backwards')
   if t>self.sim_time:self.last_clock_change=now
   self.sim_time=t;self.clock_wall=now
 def on_contacts(self,m):
  with self.lock:
   contacts=json.loads(m.data)
   if any(c['force']>self.cfg['control.collision_force_abort'] for c in contacts):
    if not self.collision_wall:self.collision_wall=time.monotonic()
    self.collision_message=m.data
   else:self.collision_wall=0.
 def trip(self,code,message):
  if not rclpy.ok():return
  if not self.fault:self.emit('control',code,message)
  self.fault=code;self.fault_message=message;self.drive.publish(Twist());self.hold.publish(Empty())
 def tick(self):
  if not rclpy.ok():return
  with self.lock:
   self.heartbeat.publish(Empty())
   if self.ready():self.ever_ready=True
   if self.ever_ready and not self.ready():self.trip('FEEDBACK_LOST','Joint/odom/clock feedback missing or clock stalled')
   if self.collision_wall and time.monotonic()-self.collision_wall>.1:self.trip('COLLISION','Arm/structure contact exceeded force threshold: '+self.collision_message)
   s=RobotStatus();s.stamp=self.get_clock().now().to_msg();s.ready=self.ready() and not self.fault;s.mode=self.mode;s.owner=self.owner;s.phase='FAULT' if self.fault else self.phase;s.goal_id=self.goal_id;s.fault_code=self.fault;s.fault_message=self.fault_message;self.status.publish(s)
 def stopped(self):return self.base and self.base.speed<self.cfg['mission.base_stopped_linear'] and abs(self.base.yaw_rate)<self.cfg['mission.base_stopped_yaw']
 def arm_at(self,goal):return all(abs(self.joints.get(n,math.inf)-q)<self.cfg['arm.position_tolerance'] and abs(self.velocities.get(n,math.inf))<self.cfg['arm.velocity_tolerance'] for n,q in goal.items())
 def lift_at(self,q):return abs(self.joints.get('lift_preview_joint',math.inf)-q)<self.cfg['lift.position_tolerance'] and abs(self.velocities.get('lift_preview_joint',math.inf))<self.cfg['lift.velocity_tolerance']
 def lift_reason(self,q,require_home=True):
  if not math.isfinite(q) or not self.cfg['lift.lower']<=q<=self.cfg['lift.upper']:return 'LIMIT','Lift target outside configured limits'
  if not self.ready():return 'NOT_READY','Fresh joint, odom and clock feedback required'
  if self.fault:return self.fault,self.fault_message
  if not self.stopped():return 'BASE_MOVING','Stop chassis before lift motion'
  if require_home:
   if any(abs(self.joints.get(n,math.inf))>self.cfg['arm.home_tolerance'] or abs(self.velocities.get(n,math.inf))>self.cfg['arm.velocity_tolerance'] for n in ARM_HOME):return 'ARM_NOT_HOME','Return both arms home before lift motion'
   if any(abs(self.joints.get(f'openarm_{side}_finger_joint{k}',math.inf)-self.cfg['lift.finger_home'])>self.cfg['lift.finger_tolerance'] for side in ['left','right'] for k in [1,2]):return 'GRIPPER_NOT_HOME','Set every finger to configured 0.025 m home'
  return 'OK','Accepted'
 def check_lift(self,req,res):
  with self.lock:
   code,msg=self.lift_reason(req.position)
   if self.owner:code,msg='BUSY','Controller owned by '+self.owner
   res.accepted=code=='OK';res.code=code;res.message=msg;return res
 def reserve(self,kind,g):
  with self.lock:
   code,msg='OK','Accepted'
   if self.owner:code,msg='BUSY','Another action owns the controller'
   elif not self.ready():code,msg='NOT_READY','Fresh feedback required'
   elif self.fault:code,msg=self.fault,self.fault_message
   elif g.request_id and g.request_id in self.seen:code,msg='DUPLICATE_ID','Use a new request_id for each goal'
   elif not math.isfinite(g.timeout) or g.timeout<0:code,msg='INVALID_TIMEOUT','Timeout must be finite and nonnegative'
   elif kind=='lift':code,msg=self.lift_reason(g.position)
   elif self.mode!='auto':code,msg='WRONG_MODE','Set auto mode for missions'
   elif not all(math.isfinite(x) for x in [g.x,g.y,g.lift_position]):code,msg='INVALID_GOAL','Coordinates must be finite'
   elif not self.cfg['lift.lower']<=g.lift_position<=self.cfg['lift.upper']:code,msg='LIMIT','Lift target outside configured limits'
   elif g.arm_action not in ['none','right','left','swing','wave']:code,msg='INVALID_ACTION','Unknown arm_action'
   if code!='OK':self.emit(kind,code,msg,g.request_id);return GoalResponse.REJECT
   self.owner=kind;self.phase='ACCEPTED';self.stop_requested=False
   if g.request_id:self.seen.add(g.request_id)
   if len(self.seen)>1000:self.seen={g.request_id}
   return GoalResponse.ACCEPT
 def set_mode(self,req,res):
  with self.lock:
   if req.mode not in ['manual','auto']:res.success=False;res.message='Choose manual or auto'
   elif self.owner:res.success=False;res.message='Busy: cancel current action first'
   elif not self.ready() or self.fault:res.success=False;res.message='Fresh feedback and cleared fault required'
   elif not self.stopped():res.success=False;res.message='Stop chassis before changing mode'
   else:self.mode=req.mode;self.drive.publish(Twist());res.success=True;res.message=self.mode
   return res
 def stop(self,req,res):
  with self.lock:
   self.stop_requested=True;self.drive.publish(Twist());self.hold.publish(Empty())
   if req.clear_fault and not self.owner and self.ready():self.fault='';self.fault_message='';self.stop_requested=False
   res.success=True;res.message='Holding arm/lift and braking chassis'+('; fault remains: '+self.fault if self.fault else '');return res
 def manual_drive(self,m):
  with self.lock:
   if self.mode!='manual' or self.owner or self.fault or not self.ready():
    if m.linear.x or m.angular.z:self.emit('drive','NOT_OWNER','Manual control requires manual mode, idle and fresh feedback')
    return
   if not math.isfinite(m.linear.x) or not math.isfinite(m.angular.z):self.emit('drive','INVALID_GOAL','Nonfinite twist');return
   self.manual_drive_pub.publish(m)
 def manual_arm(self,m):
  with self.lock:
   if self.mode!='manual' or self.owner or self.fault or not self.ready():self.emit('arm','NOT_OWNER','Manual joint control unavailable');return
   if len(m.name)!=len(m.position) or not m.name or len(set(m.name))!=len(m.name) or any(not math.isfinite(q) for q in m.position):self.emit('arm','INVALID_GOAL','Invalid joint target');return
   code,msg=self.joint_reason(list(m.name),list(m.position))
   if code!='OK':self.emit('arm',code,msg);return
   self.arm.publish(m);self.emit('arm','ACCEPTED','Manual joint target accepted')
 def joint_reason(self,names,positions):
  if any(n not in self.limits for n in names):return 'UNKNOWN_JOINT','Joint name is not part of the OpenArm controller'
  if any(not self.limits[n][0]<=q<=self.limits[n][1] for n,q in zip(names,positions)):return 'LIMIT','Joint target outside limits'
  if not self.lift_at(self.joints.get('lift_preview_joint',0.)):return 'LIFT_MOVING','Wait for lift to settle before arm motion'
  for side in ['left','right']:
   a=f'openarm_{side}_finger_joint1';b=f'openarm_{side}_finger_joint2'
   if a in names and b in names and abs(positions[names.index(a)]-positions[names.index(b)])>1e-8:return 'GRIPPER_COUPLING','Paired fingers need equal positions'
  return 'OK','Accepted'
 def _begin(self,h):
  with self.lock:self.goal_id=bytes(h.goal_id.uuid).hex();self.emit(self.owner,'ACCEPTED',self.goal_id,h.request.request_id)
 def _check(self,h,deadline):
  if h.is_cancel_requested:raise Failure('CANCELLED','Goal cancelled; hold current arm/lift and brake base')
  with self.lock:
   if self.stop_requested:raise Failure('STOPPED','Stop service requested')
   if self.fault:raise Failure(self.fault,self.fault_message)
   if not self.ready():raise Failure('FEEDBACK_LOST','Fresh feedback unavailable')
  if time.monotonic()>deadline:raise Failure('TIMEOUT','Goal exceeded wall-clock deadline')
 def _wait(self,h,deadline,condition,feedback,duration=None,phase=None):
  stable=None;last=-1.
  if phase:
   with self.lock:self.phase=phase
  while rclpy.ok():
   self._check(h,deadline)
   with self.lock:
    ok=condition();now=self.sim_time
    if ok:
     if stable is None:stable=now
     if now-stable>=(self.cfg['lift.settle_time'] if duration is None else duration):return
    else:stable=None
    if now-last>=.1:feedback();last=now
   time.sleep(.02)
  raise Failure('SHUTDOWN','ROS shutting down')
 def _joint(self,goal):self.arm.publish(JointState(name=list(goal),position=list(goal.values())))
 def _lift(self,q):self.lift.publish(Float64(data=float(q)))
 def _home(self):
  return {**ARM_HOME,**{f'openarm_{s}_finger_joint{k}':self.cfg['lift.finger_home'] for s in ['left','right'] for k in [1,2]}}
 def _end(self,h,result,failure=None):
  with self.lock:
   self.drive.publish(Twist())
   if failure:
    self.hold.publish(Empty());result.success=False;result.code=failure.code;result.message=str(failure)
    if failure.code=='CANCELLED':h.canceled()
    else:h.abort()
   else:result.success=True;result.code='SUCCESS';result.message='Goal completed from settled feedback';h.succeed()
   self.emit(self.owner,result.code,result.message,h.request.request_id);self.owner='';self.phase='IDLE';self.goal_id='';self.stop_requested=False
  return result
 def reserve_trajectory(self,g):
  with self.lock:
   names=list(g.trajectory.joint_names);reason=''
   if self.owner or self.fault or not self.ready():reason='Busy, faulted, or feedback unavailable'
   elif not self.stopped():reason='Stop chassis before arm trajectory'
   elif not self.standard_arms.server_is_ready():reason='Standard arms controller unavailable'
   elif not names or len(set(names))!=len(names) or any(n not in ARM_HOME for n in names):reason='Specify unique arm joint names'
   elif not g.trajectory.points:reason='Trajectory is empty'
   else:
    for point in g.trajectory.points:
     if len(point.positions)!=len(names) or any(not math.isfinite(v) for v in point.positions):reason='Invalid position array';break
     code,msg=self.joint_reason(names,list(point.positions))
     if code!='OK':reason=msg;break
   if reason:self.emit('trajectory','REJECTED',reason);return GoalResponse.REJECT
   self.owner='trajectory';self.phase='ACCEPTED';self.stop_requested=False;return GoalResponse.ACCEPT
 def execute_trajectory(self,h):
  with self.lock:self.goal_id=bytes(h.goal_id.uuid).hex();self.phase='ARM_TRAJECTORY'
  result=FollowJointTrajectory.Result();remote=None;deadline=time.monotonic()+self.cfg['mission.timeout']
  try:
   pending=self.standard_arms.send_goal_async(h.request,feedback_callback=lambda m:h.publish_feedback(m.feedback))
   while not pending.done():self._check(h,deadline);time.sleep(.02)
   remote=pending.result()
   if not remote.accepted:raise Failure('CONTROLLER_REJECTED','Standard controller rejected trajectory')
   pending=remote.get_result_async()
   while not pending.done():self._check(h,deadline);time.sleep(.02)
   response=pending.result();result=response.result
   if response.status==4:h.succeed()
   elif response.status==5:h.canceled()
   else:h.abort()
  except Failure as e:
   if remote:remote.cancel_goal_async()
   self.hold.publish(Empty());result.error_code=FollowJointTrajectory.Result.GOAL_TOLERANCE_VIOLATED;result.error_string=e.code+': '+str(e)
   if e.code=='CANCELLED':h.canceled()
   else:h.abort()
  except Exception as e:
   if remote:remote.cancel_goal_async()
   self.hold.publish(Empty());h.abort();result.error_code=FollowJointTrajectory.Result.INVALID_GOAL;result.error_string=str(e)
  finally:
   with self.lock:self.emit('trajectory','SUCCESS' if result.error_code==0 else 'FAILED',result.error_string,self.goal_id);self.owner='';self.phase='IDLE';self.goal_id='';self.stop_requested=False
  return result
 def execute_lift(self,h):
  self._begin(h);result=MoveLift.Result();g=h.request;deadline=time.monotonic()+(g.timeout or self.cfg['lift.timeout'])
  def feedback():
   f=MoveLift.Feedback();f.phase='MOVING';f.current_position=self.joints.get('lift_preview_joint',0.);f.target_position=g.position;f.velocity=self.velocities.get('lift_preview_joint',0.);f.progress=max(0.,min(1.,1-abs(g.position-f.current_position)/max(abs(g.position-start),1e-9)));h.publish_feedback(f)
  try:
   with self.lock:start=self.joints['lift_preview_joint'];self._lift(g.position)
   self._wait(h,deadline,lambda:self.lift_at(g.position) and self.stopped(),feedback,phase='LIFT_MOVING');result.final_position=self.joints['lift_preview_joint'];return self._end(h,result)
  except Failure as e:result.final_position=self.joints.get('lift_preview_joint',0.);return self._end(h,result,e)
  except Exception as e:return self._end(h,result,Failure('INTERNAL_ERROR',str(e)))
 def execute_mission(self,h):
  self._begin(h);g=h.request;result=RunMission.Result();deadline=time.monotonic()+(g.timeout or self.cfg['mission.timeout']);home=self._home();point=Waypoint('GOAL',g.x,g.y,'right',(0.,.5,1.,1.),'none')
  def feedback():
   f=RunMission.Feedback();f.phase=self.phase;f.front_error=math.hypot(*self.base.front_error(point)) if self.base else math.inf;f.lift_position=self.joints.get('lift_preview_joint',0.);f.progress={'PREPARE_HOME':0.,'LIFT_REFERENCE':.1,'NAVIGATE':.2,'LIFT_POSITION':.5,'ARM_ACTION':.65,'ARM_HOME':.8,'LIFT_HOME':.9}.get(self.phase,0.);h.publish_feedback(f)
  try:
   self.drive.publish(Twist());self._joint(home)
   self._wait(h,min(deadline,time.monotonic()+self.cfg['mission.phase_timeout']),lambda:self.stopped() and self.arm_at(home),feedback,phase='PREPARE_HOME')
   self._lift(0.);self._wait(h,deadline,lambda:self.lift_at(0.) and self.stopped(),feedback,phase='LIFT_REFERENCE')
   nav=Mission([point],time.monotonic(),self.sim_time)
   def navigate():
    out=nav.update(self.base,JointFeedback(self.sim_time,self.joints,self.velocities),time.monotonic());cmd=Twist();cmd.linear.x=out.forward;cmd.angular.z=out.yaw;self.drive.publish(cmd)
    if out.arm:self._joint({**home,**out.arm})
    return nav.phase=='DONE'
   self._wait(h,deadline,navigate,feedback,duration=0.,phase='NAVIGATE');self.drive.publish(Twist())
   self._lift(g.lift_position);self._wait(h,deadline,lambda:self.lift_at(g.lift_position) and self.stopped(),feedback,phase='LIFT_POSITION')
   goals=[]
   if g.arm_action in ['left','right']:goals=[{**ARM_HOME,f'openarm_{g.arm_action}_joint4':self.cfg['arm.demo_single_elbow']}]
   elif g.arm_action=='swing':goals=[swing_goal('right'),swing_goal('left')]
   elif g.arm_action=='wave':goals=[wave_goal(i) for i in range(3)]
   for goal in goals:
    self._joint(goal);self._wait(h,min(deadline,time.monotonic()+self.cfg['mission.phase_timeout']),lambda:self.arm_at(goal) and self.stopped(),feedback,duration=.35,phase='ARM_ACTION')
   self._joint(home);self._wait(h,deadline,lambda:self.arm_at(home) and self.stopped(),feedback,phase='ARM_HOME')
   if g.return_lift_home:self._lift(0.);self._wait(h,deadline,lambda:self.lift_at(0.) and self.stopped(),feedback,phase='LIFT_HOME')
   return self._end(h,result)
  except Failure as e:return self._end(h,result,e)
  except Exception as e:return self._end(h,result,Failure('INTERNAL_ERROR',str(e)))
def main(args=None):
 rclpy.init(args=args);node=Coordinator();executor=MultiThreadedExecutor(num_threads=4);executor.add_node(node)
 try:executor.spin()
 except (KeyboardInterrupt,ExternalShutdownException):pass
 finally:
  if rclpy.ok():node.drive.publish(Twist());node.hold.publish(Empty())
  executor.shutdown(timeout_sec=2.);node.destroy_node()
  if rclpy.ok():rclpy.shutdown()
