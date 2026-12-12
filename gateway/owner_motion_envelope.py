"""Pure fixed-eight geometry for a reported, nonstationary owner segment.

A result is not arrival evidence or permission to send a skill. The caller
must separately bind/recheck motion commands, target stationarity, collision
revision and the complete session lifecycle. See T960 and T969.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class MotionEnvelope:
    mode: str
    cell: tuple[int, int]
    target: tuple[int, int]
    destination: tuple[int, int]
    native_score: int
    bound: int
    checked_cells: int


def _cell(value, width, height):
    if (type(value) not in (list, tuple) or len(value) != 2
            or any(type(n) is not int for n in value)
            or not (0 <= value[0] < width and 0 <= value[1] < height)):
        return None
    return tuple(value)


def _distance(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def motion_envelope(motion, destination, flags, attrs, width, height):
    """Return immutable geometry or None; never normalize C to T.

    Grids are x-major (x * height + y). Only C/T need be walkable; all
    candidate cells must be inside the map with attrs < 100. Dynamic blocks
    may remove native candidates but cannot increase their allowed score.
    """
    if (type(width) is not int or type(height) is not int
            or not 1 <= width <= 256 or not 1 <= height <= 256
            or type(flags) not in (bytes, bytearray)
            or type(attrs) not in (list, tuple)
            or len(flags) != width * height or len(attrs) != width * height
            or any(type(n) is not int or not 0 <= n <= 65535 for n in attrs)
            or type(motion) is not dict):
        return None
    cell = _cell(motion.get('cell'), width, height)
    target = _cell(motion.get('target'), width, height)
    destination = _cell(destination, width, height)
    if cell is None or target is None or destination is None or cell == target:
        return None
    for point in (cell, target):
        index = point[0] * height + point[1]
        if flags[index] & 1 or attrs[index] >= 100 or _distance(point, destination) > 8:
            return None
    dx, dy = abs(cell[0] - target[0]), abs(cell[1] - target[1])
    distance = max(dx, dy)
    if distance <= 1:
        score, bound, checked = distance, distance, 2
    else:
        # Same sufficient range condition as movement_guard.reported_near.
        score = distance + dx + dy
        bound = score // 2
        if _distance(target, destination) + bound > 8:
            return None
        left, right = target[0] - bound, target[0] + bound
        top, bottom = target[1] - bound, target[1] + bound
        if left < 0 or right >= width or top < 0 or bottom >= height:
            return None
        for x in range(left, right + 1):
            for y in range(top, bottom + 1):
                if attrs[x * height + y] >= 100:
                    return None
        checked = (2 * bound + 1) ** 2
    return MotionEnvelope('reported_motion_envelope', cell, target, destination,
                          score, bound, checked)


def skill_range_snapshot(self, owner, cell, target_cell, max_distance):
    """Freeze the active command and collision revision for a ranged skill.

    Both target cells must already be validated by the skill. An owner
    segment is only usable against a stationary target, never as arrival.
    """
    from copy import deepcopy
    from pet_summon_session import strict_equal

    owner_cell=owner.get('cell');owner_target=owner.get('target')
    if (type(owner_cell)is not list or len(owner_cell)!=2 or any(type(v)is not int or not 0<=v<=255 for v in owner_cell)):
        raise ValueError('主人位置尚未完整同步')
    proof=getattr(self,'owner_motion_state',lambda:None)()
    motion=dict(mode='reported_stationary',motion_revision=owner.get('motion_revision'),
                command_generation=(proof or {}).get('generation'))
    if not strict_equal(owner_cell,owner_target):
        if not strict_equal(cell, target_cell):
            raise ValueError('移动目标需要主人权威静止位置')
        collision=(self.world or {}).get('map_collision') or {}
        if (not proof or proof.get('confirmed')is not True or proof.get('epoch')!=self.epoch
                or proof.get('entry_generation')!=self.entry_generation
                or proof.get('motion_revision')!=owner.get('motion_revision')
                or not strict_equal(proof.get('target'),owner_target)
                or collision.get('status')!='active' or collision.get('epoch')!=self.epoch
                or collision.get('entry_generation')!=self.entry_generation
                or collision.get('map')!=self.world['map']):
            raise ValueError('请等待当前主人移动命令与位置确认')
        envelope=motion_envelope(owner,cell,self.flags,self.attrs,self.width,self.height)
        if envelope is None:raise ValueError('当前报告剩余运动范围尚未全部进入8格内图区域')
        motion.update(mode=envelope.mode,command=deepcopy(proof),collision_revision=collision.get('revision'),
                      collision_hash=collision.get('map_sha256'),target=deepcopy(owner_target),
                      native_score=envelope.native_score,bound=envelope.bound,checked_cells=envelope.checked_cells)
    elif max(abs(a-b)for a,b in zip(owner_cell,cell))>max_distance:
        raise ValueError('目标怪物超出技能距离')
    return motion
