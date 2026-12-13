"""Expected ordinary NPC art, independent of builder defaults and service permissions."""

# T721's 31 ordinary resources, before additional towns and guild routes.
MAP111_RESOURCES = (
    9, 10, 16, 17, 18, 19, 28, 32, 33, 39, 57, 70, 80, 84, 89, 90, 91,
    201, 207, 210, 223, 251, 267, 271, 377, 383, 742, 978, 981, 1152, 1577,
)
LATER_RESOURCES = (77, 269, 686, 256, 260, 38, 963, 300, 29, 265, 217, 220, 250, 263, 60, 58, 66)
FRONTIER_RESOURCES = (
    5, 7, 8, 12, 14, 21, 30, 34, 42, 45, 47, 50, 53, 55, 59, 61, 72, 74, 82, 86, 88,
    202, 205, 206, 216, 222, 224, 227, 228, 231, 233, 235, 242, 245, 247, 248, 253, 259,
    264, 266, 268, 286, 287, 292, 294, 296, 298, 306, 308, 309, 310, 311, 313, 314, 319,
    320, 339, 901, 904, 906, 908, 910, 911, 912, 915, 918, 919, 921, 922, 923, 925, 928,
    929, 935, 936, 938, 941, 942, 944, 945, 946, 948, 950, 953, 955, 957, 958, 968, 972,
    1127, 1146, 1149, 1568,
)
LATER_RESOURCES += FRONTIER_RESOURCES
ORDINARY_KEYS = frozenset(f'npc:{r}' for r in MAP111_RESOURCES + LATER_RESOURCES)
