"""Check the D405 bracket placement and optionally render the actual model.

Run from the project using .venv/bin/python. No ROS imports or live robot commands.
The bracket is a fixed visual: mechanical bolt fit and sensor physics are excluded.
"""
import argparse
import copy
import json
import os
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

os.environ.setdefault('MUJOCO_GL', 'egl')
import mujoco
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT / 'ros2_workspace'
DESCRIPTION = WORKSPACE / 'src/temi_description'
SCENE = WORKSPACE / 'src/temi_mujoco/models/temi.xml'
OUT = ROOT / 'development/results/d405_mount'
SIDES = ('left', 'right')


def rotation(rpy):
    r, p, y = rpy
    cr, sr, cp, sp, cy, sy = np.cos(r), np.sin(r), np.cos(p), np.sin(p), np.cos(y), np.sin(y)
    return np.array([[cy*cp, cy*sp*sr-sy*cr, cy*sp*cr+sy*sr],
                     [sy*cp, sy*sp*sr+cy*cr, sy*sp*cr-cy*sr],
                     [-sp, cp*sr, cp*cr]])


def transform(origin):
    t = np.eye(4)
    if origin is not None:
        t[:3, 3] = np.fromstring(origin.get('xyz', '0 0 0'), sep=' ')
        t[:3, :3] = rotation(np.fromstring(origin.get('rpy', '0 0 0'), sep=' '))
    return t


def urdf_frames(urdf, positions):
    joints = urdf.findall('joint')
    children = {j.find('child').get('link') for j in joints}
    frames = {link.get('name'): np.eye(4) for link in urdf.findall('link') if link.get('name') not in children}
    pending = list(joints)
    while pending:
        advanced = False
        for joint in pending[:]:
            parent = joint.find('parent').get('link')
            if parent not in frames:
                continue
            t, motion = transform(joint.find('origin')), np.eye(4)
            q = positions.get(joint.get('name'), 0.)
            if joint.get('type') != 'fixed':
                axis = np.fromstring(joint.find('axis').get('xyz'), sep=' ')
                if joint.get('type') == 'prismatic':
                    motion[:3, 3] = axis*q
                else:
                    axis = axis / np.linalg.norm(axis)
                    x, y, z = axis
                    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
                    motion[:3, :3] = np.eye(3)*np.cos(q)+(1-np.cos(q))*np.outer(axis, axis)+np.sin(q)*skew
            frames[joint.find('child').get('link')] = frames[parent] @ t @ motion
            pending.remove(joint)
            advanced = True
        assert advanced, 'Disconnected URDF tree'
    return frames


def mesh_world(model, data, geom):
    mid = model.geom_dataid[geom]
    a, n = model.mesh_vertadr[mid], model.mesh_vertnum[mid]
    return model.mesh_vert[a:a+n].astype(float) @ data.geom_xmat[geom].reshape(3, 3).T + data.geom_xpos[geom]


def mesh_edges(model, geom):
    mid = model.geom_dataid[geom]
    a, n = model.mesh_faceadr[mid], model.mesh_facenum[mid]
    f = model.mesh_face[a:a+n]
    return np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0)


def canonical(root):
    root = copy.deepcopy(root)
    for element in root.iter():
        element.text = (element.text or '').strip() or None
        element.tail = None
    return ET.tostring(root)

