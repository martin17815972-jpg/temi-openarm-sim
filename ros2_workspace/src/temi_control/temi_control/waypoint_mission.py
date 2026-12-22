"""State machine for a clear-floor waypoint and arm demonstration."""

from dataclasses import dataclass, replace
import json
import math
from pathlib import Path

from .config import SHARE,ROBOT_PROFILE
DEFAULT_ROUTE = SHARE/'config/waypoints.json'
# Frontmost point on the chassis collision cylinder, in temi_base_link.
FRONT_POINT_OFFSET = ROBOT_PROFILE['convention']['navigation_reference']['xyz_m'][0]  # m
ARRIVAL_RADIUS = 0.025  # m, measured from the front point
APPROACH_STOP_DISTANCE = 0.020  # m, leaves room for settling
BASE_SPEED_LIMIT = 0.025  # m/s, for arrival
YAW_SPEED_LIMIT = 0.06  # rad/s, for arrival

SWING_HALVES = 2  # two complete left/right cycles per waypoint
WAVE_HALVES = 3  # two complete outward/inward waves of the right hand
ACTIONS = ('swing', 'wave', 'left', 'right', 'none')
DEMO_SHOULDER=.6
DEMO_SIDE=.12
DEMO_ELBOW=.68
WAVE_ELBOW=1.8
WAVE_WRIST=.45
PHASE_TIMEOUT=45.
ARM_POSITION_TOLERANCE=.035
ARM_VELOCITY_TOLERANCE=.08
def configure(cfg):
    global DEMO_SHOULDER,DEMO_SIDE,DEMO_ELBOW,WAVE_ELBOW,WAVE_WRIST,PHASE_TIMEOUT
    DEMO_SHOULDER=cfg['arm.demo_shoulder'];DEMO_SIDE=cfg['arm.demo_side'];DEMO_ELBOW=cfg['arm.demo_elbow'];WAVE_ELBOW=cfg['arm.wave_elbow'];WAVE_WRIST=cfg['arm.wave_wrist'];PHASE_TIMEOUT=cfg['mission.phase_timeout']
    global ARRIVAL_RADIUS,BASE_SPEED_LIMIT,YAW_SPEED_LIMIT,ARM_POSITION_TOLERANCE,ARM_VELOCITY_TOLERANCE
    ARRIVAL_RADIUS=cfg['mission.arrival_radius'];BASE_SPEED_LIMIT=cfg['mission.base_stopped_linear'];YAW_SPEED_LIMIT=cfg['mission.base_stopped_yaw'];ARM_POSITION_TOLERANCE=cfg['arm.position_tolerance'];ARM_VELOCITY_TOLERANCE=cfg['arm.velocity_tolerance']
ARM_HOME = {f'openarm_{side}_joint{joint}': 0.0
            for side in ('left', 'right') for joint in range(1, 8)}

def swing_goal(raised_side):
    goal = dict(ARM_HOME)
    for side, sign in (('left', -1), ('right', 1)):
        raised = side == raised_side
        # The old backward swing intersects the new battery enclosure.
        goal[f'openarm_{side}_joint1'] = sign * DEMO_SHOULDER if raised else 0.
        goal[f'openarm_{side}_joint2'] = sign * DEMO_SIDE if raised else 0.
        goal[f'openarm_{side}_joint4'] = DEMO_ELBOW if raised else 0.
    return goal

def wave_goal(index):
    """Raise the right forearm and wave the wrist; keep the left arm home."""
    goal = dict(ARM_HOME)
    goal['openarm_right_joint1'] = DEMO_SHOULDER
    goal['openarm_right_joint2'] = DEMO_SIDE
    goal['openarm_right_joint4'] = WAVE_ELBOW
    goal['openarm_right_joint6'] = WAVE_WRIST if index % 2 == 0 else -WAVE_WRIST
    return goal


@dataclass(frozen=True)
class Waypoint:
    name: str
    x: float
    y: float
    arm: str
    color: tuple
    action: str = 'swing'


def load_route(path=DEFAULT_ROUTE):
    items = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(items, list) or not items:
        raise ValueError('The route must contain at least one waypoint')
    route = []
    for item in items:
        point = Waypoint(item['name'], float(item['x']), float(item['y']),
                         item['arm'], tuple(map(float, item['color'])))
        if (not point.name.isalnum() or point.arm not in ('left', 'right')
                or not all(math.isfinite(x) for x in (point.x, point.y))
                or len(point.color) != 4 or not all(0 <= x <= 1 for x in point.color)):
            raise ValueError(f'Invalid waypoint: {point}')
        route.append(point)
    if len({p.name for p in route}) != len(route):
        raise ValueError('Waypoint names must be unique')
    return route


def parse_request(request, route):
    """Return the requested waypoint, or None for an explicit cancel."""
    if not isinstance(request, dict):
        raise ValueError('Command must be a JSON object')
    if set(request) == {'cancel'} and request['cancel'] is True:
        return None
    action = request.get('action', 'swing')
    if action not in ACTIONS:
        raise ValueError('Choose action: ' + ', '.join(ACTIONS))
    fields = set(request) - {'action'}
    if fields == {'target'}:
        target = request['target']
        if isinstance(target, str):
            for point in route:
                if point.name.casefold() == target.strip().casefold():
                    return replace(point, action=action)
        raise ValueError(f'Unknown waypoint: {target!r}')
    if fields == {'x', 'y'}:
        x, y = request['x'], request['y']
        if not all(type(v) in (int, float) and math.isfinite(v) for v in (x, y)):
            raise ValueError('x and y must be finite numbers in metres')
        return Waypoint('XY', float(x), float(y), 'right', (1.0, 1.0, 1.0, 1.0), action)
    raise ValueError('Send target OR x and y, with an optional action')


@dataclass(frozen=True)
class BaseFeedback:
    stamp: float  # simulation seconds
    x: float
    y: float
    yaw: float
    speed: float
    yaw_rate: float

    @property
    def front_xy(self):
        return (self.x + FRONT_POINT_OFFSET * math.cos(self.yaw),
                self.y + FRONT_POINT_OFFSET * math.sin(self.yaw))

    def front_error(self, point):
        x, y = self.front_xy
        return point.x - x, point.y - y

    @property
    def stopped(self):
        return self.speed < BASE_SPEED_LIMIT and abs(self.yaw_rate) < YAW_SPEED_LIMIT


@dataclass(frozen=True)
class JointFeedback:
    stamp: float
    position: dict
    velocity: dict

    def at(self, goal, since):
        return self.stamp > since and all(
            abs(self.position.get(name, math.inf) - target) < ARM_POSITION_TOLERANCE
            and abs(self.velocity.get(name, math.inf)) < ARM_VELOCITY_TOLERANCE
            for name, target in goal.items()
        )


@dataclass(frozen=True)
class Output:
    forward: float = 0.0
    yaw: float = 0.0
    arm: dict | None = None


class Mission:
    def __init__(self, route, wall_now, sim_now):
        self.route = route
        self.index = 0
        self.swing_index = 0
        self.wave_index = 0
        self.phase = 'INITIAL_HOME'
        self.phase_wall = wall_now
        self.phase_sim = sim_now
        self.station_wall = wall_now
        self.stable_since = None

    @property
    def point(self):
        return self.route[self.index]

    @property
    def swing_side(self):
        if self.swing_index % 2 == 0:
            return self.point.arm
        return 'left' if self.point.arm == 'right' else 'right'

    def transition(self, phase, wall_now, sim_now):
        self.phase = phase
        self.phase_wall = wall_now
        self.phase_sim = sim_now
        self.stable_since = None

    def stable(self, condition, sim_now, duration):
        if not condition:
            self.stable_since = None
            return False
        if self.stable_since is None:
            self.stable_since = sim_now
        return sim_now - self.stable_since >= duration

    def next_point(self, wall_now, sim_now):
        if self.index + 1 == len(self.route):
            self.transition('DONE', wall_now, sim_now)
        else:
            self.index += 1
            self.station_wall = wall_now
            self.transition('NAVIGATE', wall_now, sim_now)

    def update(self, base, joints, wall_now):
        now = base.stamp
        if self.phase in ('DONE', 'CANCELLED'):
            return Output()
        if self.phase == 'CANCEL_HOME':
            if wall_now - self.phase_wall > PHASE_TIMEOUT:
                raise RuntimeError('Cancel: stop / arm home timed out')
            if not base.stopped:
                self.stable_since = None
                return Output()
            if self.stable(joints.at(ARM_HOME, self.phase_sim), now, 0.3):
                self.transition('CANCELLED', wall_now, now)
            return Output(arm=ARM_HOME)
        dx, dy = base.front_error(self.point)
        distance = math.hypot(dx, dy)

        if self.phase == 'INITIAL_HOME':
            if self.stable(base.stopped and joints.at(ARM_HOME, self.phase_sim), now, 0.3):
                self.station_wall = wall_now
                self.transition('NAVIGATE', wall_now, now)
            elif wall_now - self.phase_wall > PHASE_TIMEOUT:
                raise RuntimeError('Initial stop / arm home timed out')
            return Output(arm=ARM_HOME)

        if self.phase in ('NAVIGATE', 'SETTLE'):
            if wall_now - self.station_wall > PHASE_TIMEOUT:
                raise RuntimeError(f'{self.point.name}: waypoint timed out')
            if self.phase == 'NAVIGATE':
                if distance <= APPROACH_STOP_DISTANCE:
                    self.transition('SETTLE', wall_now, now)
                    return Output()
                c, s = math.cos(base.yaw), math.sin(base.yaw)
                longitudinal = c * dx + s * dy
                lateral = -s * dx + c * dy
                if distance > 0.30:
                    # Turn towards a distant goal before driving forward.
                    heading = math.atan2(lateral, longitudinal + FRONT_POINT_OFFSET)
                    forward = min(0.24, 0.9 * longitudinal) if abs(heading) < 0.50 else 0.0
                    turn = 1.8 * heading
                else:
                    # Yaw moves the front point sideways. Reverse slowly if it overshoots.
                    forward = max(-0.12, min(0.20, 1.3 * longitudinal))
                    turn = 1.3 * lateral / FRONT_POINT_OFFSET
                return Output(forward, max(-0.50, min(0.50, turn)))
            if self.stable(base.stopped, now, 0.35):
                if distance <= ARRIVAL_RADIUS:
                    self.swing_index = 0
                    if self.point.action == 'none':
                        self.next_point(wall_now, now)
                    else:
                        phase = {'swing': 'ARM_SWING', 'wave': 'ARM_WAVE'}.get(
                            self.point.action, 'ARM_LIFT')
                        self.wave_index = 0
                        self.transition(phase, wall_now, now)
                else:
                    self.transition('NAVIGATE', wall_now, now)
            return Output()

        if distance > 0.06 or base.speed > 0.08 or abs(base.yaw_rate) > 0.18:
            raise RuntimeError(f'{self.point.name}: base moved during the arm action')
        if wall_now - self.phase_wall > PHASE_TIMEOUT:
            raise RuntimeError(f'{self.point.name}: {self.phase} timed out')

        if self.phase == 'ARM_SWING':
            goal = swing_goal(self.swing_side)
            if self.stable(joints.at(goal, self.phase_sim), now, 0.10):
                self.swing_index += 1
                self.transition('ARM_HOME' if self.swing_index == SWING_HALVES else 'ARM_SWING',
                                wall_now, now)
            return Output(arm=goal)

        if self.phase == 'ARM_WAVE':
            goal = wave_goal(self.wave_index)
            if self.stable(joints.at(goal, self.phase_sim), now, 0.15):
                self.wave_index += 1
                self.transition('ARM_HOME' if self.wave_index == WAVE_HALVES else 'ARM_WAVE',
                                wall_now, now)
            return Output(arm=goal)

        if self.phase == 'ARM_LIFT':
            goal = dict(ARM_HOME)
            side = self.point.action
            goal.update((name, value) for name, value in swing_goal(side).items()
                        if name.startswith(f'openarm_{side}_'))
            if self.stable(joints.at(goal, self.phase_sim), now, 0.8):
                self.transition('ARM_HOME', wall_now, now)
            return Output(arm=goal)

        if self.stable(base.stopped and joints.at(ARM_HOME, self.phase_sim), now, 0.25):
            if distance > ARRIVAL_RADIUS:
                raise RuntimeError(f'{self.point.name}: front point drifted after the arm action')
            self.next_point(wall_now, now)
        return Output(arm=ARM_HOME)
