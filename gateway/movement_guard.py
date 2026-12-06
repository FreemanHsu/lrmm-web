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
    dx,dy=(abs(endpoints[0][i]-endpoints[1][i]) for i in (0,1))
    if max(dx,dy)<=1:
        return True
    # Native score for distance>1 is D+dx+dy and must strictly decrease.
    # Every later grid cell is within floor(start_score/2) of the target
    # (apart from D<=1, already inside that bound). If this whole square is
    # in the interaction range, even alternative blocked-route steps are safe.
    # This permits ordinary in-range NPC travel without pretending arrival.
    bound=(max(dx,dy)+dx+dy)//2
    return max(abs(endpoints[1][i]-destination[i]) for i in (0,1))+bound<=radius
