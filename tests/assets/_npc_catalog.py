"""Expected ordinary NPC art, independent of builder defaults and service permissions."""

# T721's 31 ordinary resources, before additional towns and guild routes.
MAP111_RESOURCES = (
    9, 10, 16, 17, 18, 19, 28, 32, 33, 39, 57, 70, 80, 84, 89, 90, 91,
    201, 207, 210, 223, 251, 267, 271, 377, 383, 742, 978, 981, 1152, 1577,
)
LATER_RESOURCES = (77, 269, 686, 256, 260, 38, 963, 300, 29, 265, 217, 220, 250, 263, 60, 58, 66)
ORDINARY_KEYS = frozenset(f'npc:{r}' for r in MAP111_RESOURCES + LATER_RESOURCES)
