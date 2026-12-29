"""Verify the Web contract, starter area and published map catalog offline."""
import json
import posixpath
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from server.contract.entry import STYLES, verify


def load(name):
    return json.loads((ROOT/name).read_text())


def main():
    if not __debug__:
        raise SystemExit("Run without -O")
    for path in ("world/check.py", "contract/check.py"):
        subprocess.run([sys.executable, "-B", path], cwd=ROOT, check=True)
    area = load("world/057.json")
    cases = {x["case"]: x for x in load("contract/examples.json")}
    world = cases["refresh"]["response"]["world"]
    assert int(world["map"]) == area["zone"] and world["player"]["cell"] == area["spawn"]
    zones = load("internal/maps/atlas.json")["zones"]
    assert len(zones) == 81 and world["map"] in zones
    files = load("../assets-manifest.json")
    portraits = {key for key in files if key.startswith(("appearance/", "character-creation/"))}
    assert len(portraits) == 105 and sum(k.startswith("character-creation/") for k in portraits) == 15
    classic = {key: value for key, value in files.items() if key.startswith(("ui/", "npc-"))
               or key in portraits or key in {"avatar-assets.js", "gear-motion.js"}}
    assert classic == load("internal/httpapi/classic.json"), "NPC, UI or character publication differs"
    web = ROOT.parent/"web"
    scripts = verify((web/"index.html").read_text())
    for asset in (*scripts, *STYLES):
        if asset.startswith(("src/", "styles/")):
            assert (web/asset).is_file() and asset not in files, asset
        else:
            assert asset in files, asset
    # Relative CSS URLs resolve against the stylesheet's public path.
    for style in STYLES:
        for ref in re.findall(r"url\(([^)]+)\)", (web/style).read_text()):
            ref = ref.strip().strip("'\"")
            if ref.startswith(("data:", "#")):
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(style), ref))
            assert path.removeprefix("/") in files, (style, ref)
    for zone in zones.values():
        for path, digest in zone["assets"].items():
            assert files[path] == digest, path
    print("81 maps, asset digests and starter spawn OK")


if __name__ == "__main__":
    main()
