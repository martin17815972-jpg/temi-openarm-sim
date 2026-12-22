import argparse,uuid,json,sys
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from temi_interfaces.action import MoveLift,RunMission
from temi_interfaces.srv import SetMode,Stop,CheckLift
from temi_interfaces.msg import CommandEvent
import time
from datetime import datetime
from zoneinfo import ZoneInfo

def system_timestamp():
 return datetime.now(ZoneInfo("Asia/Taipei")).strftime("%H:%M:%S")

PHASE_LABELS = {
 'PREPARE_HOME': '雙臂與夾爪回原位',
 'LIFT_REFERENCE': '升降回參考位置',
 'NAVIGATE': '前往指定座標並停穩',
 'LIFT_POSITION': '升降至指定高度',
 'ARM_ACTION': '執行手臂動作',
 'ARM_HOME': '手臂回原位',
 'LIFT_HOME': '升降回零',
 'MOVING': '升降移動中',
}
class PhaseOutput:
 def __init__(self, verbose=False):self.previous=None;self.verbose=verbose
 def __call__(self, message):
  feedback=message.feedback
  if self.verbose:print(feedback,flush=True);return
  if feedback.phase!=self.previous:
   print(f'[{system_timestamp()}] '+PHASE_LABELS.get(feedback.phase,feedback.phase),flush=True)
   self.previous=feedback.phase

def main(args=None):
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
 q=sub.add_parser('lift');q.add_argument('position',type=float);q.add_argument('--timeout',type=float,default=0.);q.add_argument('--verbose',action='store_true')
 q=sub.add_parser('mission');q.add_argument('x',type=float);q.add_argument('y',type=float);q.add_argument('--lift',type=float,default=-.02);q.add_argument('--arm',default='right',choices=['none','left','right','swing','wave']);q.add_argument('--keep-height',action='store_true');q.add_argument('--timeout',type=float,default=0.);q.add_argument('--verbose',action='store_true')
 q=sub.add_parser('mode');q.add_argument('mode',choices=['manual','auto'])
 q=sub.add_parser('stop');q.add_argument('--clear-fault',action='store_true')
 q=sub.add_parser('check-lift');q.add_argument('position',type=float)
 argv,ros_args=p.parse_known_args(args);rclpy.init(args=ros_args);n=Node('temi_action_client');handle=None;events=[]
 n.create_subscription(CommandEvent,'control/events',events.append,100)
 try:
  if argv.command in ['mode','stop','check-lift']:
   typ,name= {'mode':(SetMode,'control/set_mode'),'stop':(Stop,'control/stop'),'check-lift':(CheckLift,'lift/check')}[argv.command];c=n.create_client(typ,name)
   if not c.wait_for_service(timeout_sec=10):raise RuntimeError('Service unavailable')
   req=typ.Request()
   if argv.command=='mode':req.mode=argv.mode
   elif argv.command=='stop':req.clear_fault=argv.clear_fault
   else:req.position=argv.position
   f=c.call_async(req);rclpy.spin_until_future_complete(n,f,timeout_sec=10)
   if not f.done():raise RuntimeError('Service timed out')
   response=f.result()
   if not getattr(response,'success',getattr(response,'accepted',False)):raise RuntimeError(response.message)
   if argv.command=='mode':print('模式已切換：'+{'manual':'手動','auto':'自動'}[argv.mode],flush=True)
   elif argv.command=='stop':print('底盤停車，雙臂與升降保持位置',flush=True)
   else:print('升降指令可接受',flush=True)
   return
  typ,name=(MoveLift,'lift/move') if argv.command=='lift' else (RunMission,'mission/run');c=ActionClient(n,typ,name)
  if not c.wait_for_server(timeout_sec=10):raise RuntimeError('Action server unavailable')
  goal=typ.Goal();goal.request_id=uuid.uuid4().hex;goal.timeout=argv.timeout
  if argv.command=='lift':goal.position=argv.position
  else:goal.x=argv.x;goal.y=argv.y;goal.lift_position=argv.lift;goal.arm_action=argv.arm;goal.return_lift_home=not argv.keep_height
  if argv.verbose:print('request_id',goal.request_id,flush=True)
  started_at=time.monotonic()
  f=c.send_goal_async(goal,feedback_callback=PhaseOutput(argv.verbose));rclpy.spin_until_future_complete(n,f);handle=f.result()
  if not handle.accepted:
   end=time.monotonic()+.5
   while time.monotonic()<end:rclpy.spin_once(n,timeout_sec=.02)
   matching=[e for e in events if e.request_id==goal.request_id]
   raise RuntimeError((matching[-1].code+': '+matching[-1].message) if matching else 'Goal rejected; use lift/check or monitor control/events')
  result=handle.get_result_async();rclpy.spin_until_future_complete(n,result)
  response=result.result().result
  if argv.verbose:print(response,flush=True)
  if not response.success:raise RuntimeError(response.code+': '+response.message)
  elapsed=time.monotonic()-started_at
  label='任務完成' if argv.command=='mission' else '升降完成'
  print(f'[{system_timestamp()}] {label}（總耗時 {elapsed:.1f} 秒）',flush=True)
 except RuntimeError as error:
  print('執行失敗：'+str(error),file=sys.stderr,flush=True)
  raise SystemExit(1)
 except KeyboardInterrupt:
  if handle and handle.accepted:
   f=handle.cancel_goal_async();rclpy.spin_until_future_complete(n,f,timeout_sec=3);print('Cancellation requested',flush=True)
 finally:
  n.destroy_node()
  if rclpy.ok():rclpy.shutdown()
