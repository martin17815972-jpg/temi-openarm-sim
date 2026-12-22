from pathlib import Path
import tkinter as tk,json,rclpy,time
from temi_control.keyboard import KeyboardPanel
import temi_control.keyboard as keyboard
from temi_control.config import defaults
cfg=defaults();keyboard.MAX_LINEAR_SPEED=cfg['manual.max_linear_speed'];keyboard.MAX_YAW_SPEED=cfg['manual.max_yaw_speed']
class Publisher:
 def __init__(self):self.sent=[]
 def publish(self,m):self.sent.append((m.linear.x,m.angular.z))
rclpy.init();root=tk.Tk();pub=Publisher();panel=KeyboardPanel(root,pub);root.update();root.focus_force();root.update();time.sleep(.2);root.update();root.focus_force();root.update()
try:
 for key,expected in [('Up',(.8,0.)),('Left',(.8,1.))]:root.event_generate('<KeyPress-'+key+'>',when='now');assert pub.sent[-1]==expected
 root.event_generate('<KeyRelease-Up>',when='now');root.event_generate('<KeyRelease-Left>',when='now');root.update_idletasks();assert pub.sent[-1]==(0.,0.)
 root.event_generate('<KeyPress-Down>',when='now');assert pub.sent[-1]==(-.8,0.)
 root.event_generate('<FocusOut>',when='now');assert pub.sent[-1]==(0.,0.)
 root.focus_force();root.update();root.event_generate('<KeyPress-Right>',when='now');root.event_generate('<KeyPress-space>',when='now');assert pub.sent[-1]==(0.,0.)
 print('PASS actual Tk key events, release, focus loss, space stop')
finally:panel.close();rclpy.shutdown()
