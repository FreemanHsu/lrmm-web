"""Observed NPC placement blocking, independent of visibility and raw map flags.

1707 XNPC::Create writes mask7 across the surrounding 3x3. There is no
evidence that a visibility removal clears it. See npc-approach-block.md.
"""
def apply_npc_block(flags, width, height, cell):
    x, y = cell
    for nx in range(max(0, x-1), min(width, x+2)):
        for ny in range(max(0, y-1), min(height, y+2)):
            flags[nx*height+ny] |= 7
