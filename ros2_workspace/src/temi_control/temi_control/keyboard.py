#!/usr/bin/env python3
"""Publish simulated Temi drive commands from a focused arrow-key window."""

import tkinter as tk

import rclpy
from geometry_msgs.msg import Twist
from temi_interfaces.msg import RobotStatus
from rclpy.qos import QoSProfile,DurabilityPolicy

from .config import node_config
MAX_LINEAR_SPEED = .4
MAX_YAW_SPEED = .5


class KeyboardPanel:
    ARROWS = {'Up', 'Down', 'Left', 'Right'}

    def __init__(self, root, publisher):
        self.root = root
        self.publisher = publisher
        self.pressed = set()
        self.pending_release = {}
        self.braking = False
        self.status = tk.StringVar(master=root, value='Stopped')
        root.title('Temi arrows | MANUAL simulation mode')
        tk.Label(root, text='Click this panel, then hold the arrow keys.',
                 padx=18, pady=10).pack()
        tk.Label(root, text='Up: Forward    Down: Reverse\n'
                            'Left: Turn left    Right: Turn right\n'
                            'Space: Stop    Esc: Close', padx=18).pack()
        tk.Label(root, textvariable=self.status, padx=18, pady=12).pack()
        root.bind('<KeyPress>', self.press)
        root.bind('<KeyRelease>', self.release)
        root.bind('<FocusOut>', self.stop)
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(50, self.refresh)

    def press(self, event):
        key = event.keysym
        if key == 'space':
            self.braking = bool(self.pressed)
            self.publish()
        elif key == 'Escape':
            self.close()
        elif key in self.ARROWS:
            pending = self.pending_release.pop(key, None)
            if pending is not None:
                self.root.after_cancel(pending)
            self.pressed.add(key)
            self.publish()

    def release(self, event):
        key = event.keysym
        if key in self.pressed and key not in self.pending_release:
            # On X11, key auto-repeat can emit a release immediately followed by a press.
            self.pending_release[key] = self.root.after_idle(self.finish_release, key)

    def finish_release(self, key):
        self.pending_release.pop(key, None)
        self.pressed.discard(key)
        if not self.pressed:
            self.braking = False
        self.publish()

    def publish(self):
        if not rclpy.ok():
            return
        msg = Twist()
        if not self.braking:
            msg.linear.x = MAX_LINEAR_SPEED * (int('Up' in self.pressed) - int('Down' in self.pressed))
            msg.angular.z = MAX_YAW_SPEED * (int('Left' in self.pressed) - int('Right' in self.pressed))
        self.publisher.publish(msg)
        if msg.linear.x or msg.angular.z:
            self.status.set(f'v = {msg.linear.x:+.2f} m/s    yaw = {msg.angular.z:+.2f} rad/s')
        else:
            self.status.set('Stopped')

    def refresh(self):
        if not rclpy.ok():
            self.root.destroy()
            return
        if self.pressed:
            self.publish()
        self.root.after(50, self.refresh)

    def stop(self, _event=None):
        was_active = bool(self.pressed)
        for pending in self.pending_release.values():
            self.root.after_cancel(pending)
        self.pending_release.clear()
        self.pressed.clear()
        self.braking = False
        if was_active:
            self.publish()

    def close(self):
        self.stop()
        self.root.destroy()


def main():
    rclpy.init()
    node = rclpy.create_node('temi_keyboard')
    cfg=node_config(node)
    global MAX_LINEAR_SPEED,MAX_YAW_SPEED
    MAX_LINEAR_SPEED=cfg['manual.max_linear_speed'];MAX_YAW_SPEED=cfg['manual.max_yaw_speed']
    try:
        root = tk.Tk()
        panel = KeyboardPanel(root, node.create_publisher(Twist, 'teleop/cmd_vel', 1))
        control_status=tk.StringVar(master=root,value='Waiting for coordinator...')
        tk.Label(root,textvariable=control_status,padx=18,pady=8).pack()
        def on_status(message):
            control_status.set(f'Mode: {message.mode} | owner: {message.owner or "idle"} | {message.fault_code or message.phase}')
            if not message.ready or message.mode!='manual' or message.owner:panel.stop()
        node.create_subscription(RobotStatus,'robot/status',on_status,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        def spin():
            if rclpy.ok():rclpy.spin_once(node,timeout_sec=0.);root.after(20,spin)
        root.after(20,spin)
        try:
            root.mainloop()
        except KeyboardInterrupt:
            panel.stop()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
