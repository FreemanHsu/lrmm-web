"""Bounds from reported motion, never infer arrival from the movement-start tick.

1707 XHERO::Move writes the current tick into 75; Stop need not send an
arrival packet. A single walkable adjacent segment whose two endpoints are
in interaction range stays in range. Longer/unconfirmed paths fail closed.
"""

def reported_near(motion, destination, radius, flags, width, height):
    if not isinstance(motion, dict):
        return False
    endpoints = [motion.get('cell'), motion.get('target')]
    for cell in endpoints:
        if (not isinstance(cell, (list, tuple)) or len(cell) != 2
                or any(type(n) is not int for n in cell)):
            return False
        x, y = cell
        if not (0 <= x < width and 0 <= y < height) or flags[x * height + y] & 1:
            return False
        if max(abs(cell[i] - destination[i]) for i in (0, 1)) > radius:
            return False
    return max(abs(endpoints[0][i] - endpoints[1][i]) for i in (0, 1)) <= 1
