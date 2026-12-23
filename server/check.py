"""Verify the Web contract, starter area and published map catalog offline."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from tests.e2e.client.entry.entries import STYLES, verify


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
    web = ROOT.parent/"web"
    scripts = verify((web/"index.html").read_text())
    for asset in (*scripts, *STYLES):
        assert asset in files or (web/asset).is_file(), asset
    for zone in zones.values():
        for path, digest in zone["assets"].items():
            assert files[path] == digest, path
    print("81 maps, asset digests and starter spawn OK")


if __name__ == "__main__":
    main()
