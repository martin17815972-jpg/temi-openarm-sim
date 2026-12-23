"""Small, explicit geometry helpers for millimeter camera assets."""
from pathlib import Path
import struct
import re
import numpy as np
import mujoco


def read_stl(path):
    raw = Path(path).read_bytes()
    count = struct.unpack_from('<I', raw, 80)[0]
    if len(raw) == 84+50*count:
        dtype = np.dtype([('normal', '<f4', (3,)), ('v', '<f4', (3, 3)), ('a', '<u2')])
        return np.frombuffer(raw, dtype, count, 84)['v'].astype(float)
    vertices = re.findall(rb'\bvertex\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)', raw)
    return np.array(vertices, dtype=float).reshape(-1, 3, 3)


def write_stl(path, triangles):
    path = Path(path)
    normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-30)
    records = np.zeros(len(triangles), dtype=[('n', '<f4', (3,)), ('v', '<f4', (3, 3)), ('a', '<u2')])
    records['n'], records['v'] = normals, triangles
    path.write_bytes(b'Camera installation; millimeters'.ljust(80, b' ')+struct.pack('<I', len(records))+records.tobytes())


def quaternion(matrix):
    result = np.zeros(4)
    mujoco.mju_mat2Quat(result, np.asarray(matrix).ravel())
    return result


def rpy(matrix):
    pitch = np.arcsin(np.clip(-matrix[2, 0], -1, 1))
    if abs(np.cos(pitch)) > 1e-8:
        return np.array([np.arctan2(matrix[2, 1], matrix[2, 2]), pitch, np.arctan2(matrix[1, 0], matrix[0, 0])])
    return np.array([0, pitch, np.arctan2(-matrix[0, 1], matrix[1, 1])])


def fmt(values):
    return ' '.join(f'{float(value):.15g}' for value in values)


def split_camera_faces(triangles):
    centers = triangles.mean(axis=1)
    # Keep the actual source geometry; only split front window faces for color.
    glass = (centers[:, 2] > -1.0) & (abs(centers[:, 1]) < 11.2)
    return triangles[~glass], triangles[glass]


def d405_camera_in_support(triangles):
    normals = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
    area2 = np.linalg.norm(normals, axis=1)
    normals /= np.maximum(area2[:, None], 1e-30)
    select = (abs(normals[:, 0]) < .001) & (normals[:, 1] > .55) & (normals[:, 1] < .65) & (normals[:, 2] > .75)
    groups, inverse = np.unique(np.round(normals[select], 4), axis=0, return_inverse=True)
    dominant = groups[np.argmax(np.bincount(inverse, weights=area2[select]))]
    select &= np.linalg.norm(normals-dominant, axis=1) < .0002
    normal = np.average(normals[select], axis=0, weights=area2[select])
    normal /= np.linalg.norm(normal)
    distance = triangles[select].mean(axis=1) @ normal
    levels = np.round(distance, 3)
    unique = np.unique(levels)
    best = max(unique, key=lambda value: area2[select][levels == value].sum())
    faces = triangles[select][levels == best]
    horizontal = np.array([1., 0., 0.])
    horizontal -= normal*(horizontal @ normal)
    horizontal /= np.linalg.norm(horizontal)
    vertical = np.cross(normal, horizontal)
    points = faces.reshape(-1, 3)
    center = (horizontal*(np.max(points @ horizontal)+np.min(points @ horizontal))/2
              +vertical*(np.max(points @ vertical)+np.min(points @ vertical))/2
              +normal*np.mean(points @ normal))
    matrix = np.column_stack([horizontal, vertical, normal])
    # Official mesh back is z=-23 mm; its asymmetric X bounds center at -.045.
    position = center + normal*23.05 + horizontal*.045
    return matrix, position, {'inner_back_plane_point_mm': center.tolist(), 'inner_normal': normal.tolist(), 'back_clearance_mm': .05}
