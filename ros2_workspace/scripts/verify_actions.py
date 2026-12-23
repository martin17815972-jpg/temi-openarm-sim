"""Live ROS acceptance on an isolated domain; owns and cleans up its launch."""
import os,signal,subprocess,time,uuid,json,re
from pathlib import Path
os.environ['AMR_DOMAIN_ID']=os.environ['ROS_DOMAIN_ID']=os.environ.get('TEMI_TEST_DOMAIN','175');os.environ['ROS_LOCALHOST_ONLY']='1'
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile,DurabilityPolicy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import JointState
from tf2_msgs.msg import TFMessage
from rosgraph_msgs.msg import Clock
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint
from temi_interfaces.action import MoveLift,RunMission
from temi_interfaces.srv import SetMode,Stop,CheckLift
from temi_interfaces.msg import RobotStatus,CommandEvent
from controller_manager_msgs.srv import ListControllers,ListHardwareComponents
from rcl_interfaces.srv import GetParameters
from temi_control.config import defaults
W=Path(__file__).resolve().parents[1];out=W/'results';out.mkdir(exist_ok=True);log=(out/'action_launch.log').open('w');namespace=os.environ.get('TEMI_TEST_NAMESPACE','');process=subprocess.Popen(['bash',str(W/'run.sh'),'headless',*(['namespace:='+namespace] if namespace else [])],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
rclpy.init();n=Node('temi_acceptance',namespace=namespace);status=[];states={};odom=[];events=[];clock=[];frames=set();report={};paused=None
n.create_subscription(RobotStatus,'robot/status',status.append,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL));n.create_subscription(JointState,'joint_states',lambda m:states.update(zip(m.name,m.position)),1);n.create_subscription(Odometry,'temi/odom',odom.append,1);n.create_subscription(CommandEvent,'control/events',events.append,100);n.create_subscription(Clock,'clock',lambda m:clock.append(m.clock.sec+m.clock.nanosec*1e-9),1)
def tf(m):frames.update(t.child_frame_id for t in m.transforms)
n.create_subscription(TFMessage,'tf',tf,100);n.create_subscription(TFMessage,'tf_static',tf,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
drive=n.create_publisher(Twist,'teleop/cmd_vel',1)
lift=ActionClient(n,MoveLift,'lift/move');mission=ActionClient(n,RunMission,'mission/run');trajectory=ActionClient(n,FollowJointTrajectory,'arms/follow_joint_trajectory')
mode=n.create_client(SetMode,'control/set_mode');stop=n.create_client(Stop,'control/stop');check=n.create_client(CheckLift,'lift/check')
def spin(t):
 end=time.monotonic()+t
 while time.monotonic()<end:
  if process.poll() is not None:raise RuntimeError('Launch exited: see action_launch.log')
  rclpy.spin_once(n,timeout_sec=.02)
def until(cond,t=10):
 end=time.monotonic()+t
 while not cond():
  if time.monotonic()>end:raise AssertionError('Timed out')
  spin(.05)
def future(f,t=10):until(f.done,t);return f.result()
def goal(client,g,feedback=None):return future(client.send_goal_async(g,feedback_callback=feedback))
def lift_goal(q,timeout=0.):return MoveLift.Goal(request_id=uuid.uuid4().hex,position=q,timeout=timeout)
def service(c,req):assert c.wait_for_service(timeout_sec=5);return future(c.call_async(req))
def idle():until(lambda:status and not status[-1].owner,5)
try:
 until(lambda:status and status[-1].ready and len(states)==29 and len(frames)>=50,30)
 assert lift.wait_for_server(timeout_sec=5) and mission.wait_for_server(timeout_sec=5) and trajectory.wait_for_server(timeout_sec=5)
 report['bringup_29_joints_50_tf']=True
 cm=n.create_client(ListControllers,'controller_manager/list_controllers');controllers=service(cm,ListControllers.Request()).controller
 assert len(controllers)==6 and all(c.state=='active' for c in controllers)
 expected={'joint_state_broadcaster/JointStateBroadcaster','joint_trajectory_controller/JointTrajectoryController','diff_drive_controller/DiffDriveController'}
 assert expected<={c.type for c in controllers}
 hw=n.create_client(ListHardwareComponents,'controller_manager/list_hardware_components');hardware=service(hw,ListHardwareComponents.Request()).component
 assert any(c.name=='TemiMuJoCo' and c.state.label=='active' for c in hardware)
 report['actual_standard_controllers']=[{'name':c.name,'type':c.type,'state':c.state} for c in controllers]
 report['actual_hardware_components']=[{'name':c.name,'state':c.state.label} for c in hardware]
 parameters=n.create_client(GetParameters,'lift_controller/get_parameters')
 lift_stop=service(parameters,GetParameters.Request(names=['constraints.stopped_velocity_tolerance'])).values[0].double_value
 assert 0<lift_stop<=defaults()['lift.velocity_tolerance']<defaults()['lift.speed'],lift_stop
 report['lift_stopped_velocity_tolerance_m_s']=lift_stop
 assert service(check,CheckLift.Request(position=.009)).code=='LIMIT'
 bad=lift_goal(.009);assert not goal(lift,bad).accepted;until(lambda:any(e.request_id==bad.request_id and e.code=='LIMIT' for e in events));report['rejection_reason_correlated']=True
 fb=[];h=goal(lift,lift_goal(-.06),lambda m:fb.append(m.feedback));assert h.accepted
 assert not goal(lift,lift_goal(0.)).accepted
 x0=odom[-1].pose.pose.position.x
 for _ in range(6):cmd=Twist();cmd.linear.x=.2;drive.publish(cmd);spin(.05)
 assert abs(odom[-1].pose.pose.position.x-x0)<.01
 assert fb;assert future(h.cancel_goal_async()).goals_canceling
 result=future(h.get_result_async());assert result.status==5 and result.result.code=='CANCELLED';idle();spin(.3);held=states['lift_preview_joint'];spin(.7);assert abs(states['lift_preview_joint']-held)<.0005
 report['lift_feedback_cancel_hold_busy_and_manual_exclusion']=True
 h=goal(lift,lift_goal(0.));assert h.accepted;assert future(h.get_result_async(),10).result.success;idle()
 assert service(mode,SetMode.Request(mode='manual')).success
 x0=odom[-1].pose.pose.position.x
 for _ in range(25):cmd=Twist();cmd.linear.x=.1;drive.publish(cmd);spin(.05)
 assert odom[-1].pose.pose.position.x-x0>.05
 spin(1.5);assert abs(odom[-1].twist.twist.linear.x)<.02;report['manual_drive_and_watchdog']=True
 assert service(mode,SetMode.Request(mode='auto')).success
 g=FollowJointTrajectory.Goal();g.trajectory.joint_names=['openarm_right_joint4'];p=JointTrajectoryPoint();p.positions=[.12];p.time_from_start.sec=1;g.trajectory.points=[p];h=goal(trajectory,g);assert h.accepted;assert future(h.get_result_async(),8).result.error_code==0;idle()
 g.trajectory.points[0].positions=[0.];h=goal(trajectory,g);assert future(h.get_result_async(),8).result.error_code==0;idle();report['follow_joint_trajectory']=True
 phases=set();x=odom[-1].pose.pose.position.x+.203459+.15;g=RunMission.Goal(request_id=uuid.uuid4().hex,x=x,y=0.,lift_position=-.02,arm_action='right',return_lift_home=True)
 h=goal(mission,g,lambda m:phases.add(m.feedback.phase));assert h.accepted
 result=future(h.get_result_async(),35);assert result.result.success,(result.result,phases);idle()
 assert abs(states['lift_preview_joint'])<.0003 and abs(states['openarm_right_joint4'])<.035
 assert {'NAVIGATE','LIFT_POSITION','ARM_ACTION','ARM_HOME','LIFT_HOME'}<=phases,phases
 report['complete_navigation_lift_arm_home_mission']=sorted(phases)
 g=RunMission.Goal(request_id=uuid.uuid4().hex,x=3.,y=0.,lift_position=0.,arm_action='none',return_lift_home=True);h=goal(mission,g);assert h.accepted;spin(.5);future(h.cancel_goal_async());assert future(h.get_result_async(),5).status==5;idle();spin(1.5);assert abs(odom[-1].twist.twist.linear.x)<.02;report['mission_cancel']=True
 h=goal(lift,lift_goal(-.06,timeout=.2));assert h.accepted;r=future(h.get_result_async(),5);assert r.result.code=='TIMEOUT';idle();report['action_timeout_holds']=True
 h=goal(lift,lift_goal(0.));assert future(h.get_result_async(),8).result.success;idle()
 # Freeze only this launch's simulator process: coordinator must detect missing feedback and abort.
 h=goal(lift,lift_goal(-.06));assert h.accepted;spin(.3)
 text=(out/'action_launch.log').read_text();match=re.search(r'\[ros2_control_node-\d+\].*process started with pid \[(\d+)\]',text);assert match,text[:1500];paused=int(match[1]);os.kill(paused,signal.SIGSTOP)
 r=future(h.get_result_async(),7);assert r.result.code in ['FEEDBACK_LOST','CLOCK_RESET'];os.kill(paused,signal.SIGCONT);paused=None;spin(1);idle();assert service(stop,Stop.Request(clear_fault=True)).success;until(lambda:status[-1].ready);report['feedback_loss_abort_and_recovery']=True
 assert len(clock)>100 and all(b>=a for a,b in zip(clock,clock[1:]));report['clock_monotonic_asserted']=True
 report['passed']=True;(out/'actions_acceptance.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2),flush=True)
finally:
 if paused:
  try:os.kill(paused,signal.SIGCONT)
  except ProcessLookupError:pass
 drive.publish(Twist());n.destroy_node()
 if rclpy.ok():rclpy.shutdown()
 if process.poll() is None:os.killpg(process.pid,signal.SIGINT)
 try:process.wait(timeout=10)
 except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
 log.close()
