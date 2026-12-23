"""Verify both adapter interfaces, fixed attachment and sampled mesh clearance."""
from pathlib import Path
import json
import hashlib
import struct
import numpy as np
import mujoco
import xml.etree.ElementTree as ET
from verify_d405_mounts import mesh_world, mesh_edges, urdf_frames, transform

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT/'ros2_workspace'
OUT = ROOT/'development/results/d405_mount'
CAD = ROOT/'development/model_sources/d405_wrist_adapter'


def read_stl(path):
    raw = path.read_bytes()
    count = struct.unpack_from('<I', raw, 80)[0]
    assert len(raw) == 84+50*count
    dtype = np.dtype([('n', '<f4', (3,)), ('v', '<f4', (3, 3)), ('a', '<u2')])
    return np.frombuffer(raw, dtype, count, 84)['v'].astype(float)


def top_holes(triangles, level):
    v, indices = np.unique(np.round(triangles.reshape(-1, 3), 4), axis=0, return_inverse=True)
    faces = indices.reshape(-1, 3)
    f = faces[np.max(abs(v[faces, 2]-level), axis=1) < .001]
    edges = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    edges, counts = np.unique(edges, axis=0, return_counts=True)
    graph = {}
    for a, b in edges[counts == 1]:
        graph.setdefault(int(a), set()).add(int(b))
        graph.setdefault(int(b), set()).add(int(a))
    seen, holes = set(), []
    for start in graph:
        if start in seen:
            continue
        todo, component = [start], []
        while todo:
            vertex = todo.pop()
            if vertex in seen:
                continue
            seen.add(vertex)
            component.append(vertex)
            todo.extend(graph[vertex]-seen)
        if len(component) < 12:
            continue
        xy = v[component, :2]
        span = np.ptp(xy, axis=0)
        if np.all((span > 3.2) & (span < 3.6)):
            x, y = xy.T
            p = np.linalg.lstsq(np.c_[2*x, 2*y, np.ones(len(x))], x*x+y*y, rcond=None)[0]
            holes.append([float(p[0]), float(p[1])])
    return np.array(holes)


def axis_error(first, second):
    return float(np.max(np.min(np.linalg.norm(np.asarray(first)[:, None, :]-np.asarray(second)[None, :, :], axis=2), axis=1)))


def surface_crossings(model, data, first, second, edges_cache, contact_planes=(), contact_axis=2):
    """Bidirectional segment/triangle checks; ignore only declared mating planes.

    This tests actual meshes, avoiding false intersections across annular holes
    or concave camera pockets introduced by convex hull distance queries.
    """
    bid = int(model.geom_bodyid[first])
    r, o = data.xmat[bid].reshape(3, 3), data.xpos[bid]
    for source, target in ((first, second), (second, first)):
        points = mesh_world(model, data, source)
        target_points = mesh_world(model, data, target)
        lower, upper = target_points.min(axis=0)-3e-6, target_points.max(axis=0)+3e-6
        edges = edges_cache.setdefault(source, mesh_edges(model, source))
        a, b = points[edges[:, 0]], points[edges[:, 1]]
        select = np.all(np.maximum(a, b) >= lower, axis=1) & np.all(np.minimum(a, b) <= upper, axis=1)
        for start, end in zip(a[select], b[select]):
            delta = end-start
            length = np.linalg.norm(delta)
            if length < 1e-10:
                continue
            distance = mujoco.mj_rayMesh(model, data, target, start, delta/length)
            if 3e-6 < distance < length-3e-6:
                point = start + delta/length*distance
                local_z = ((point-o) @ r)[contact_axis]
                if any(abs(local_z-z) < 4e-6 for z in contact_planes):
                    continue
                return (point.tolist(), model.geom(source).name, model.geom(target).name)
    return None

