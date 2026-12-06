"""Read-only T002 evidence: no config, network, rendering or cache writes.

Run with PYTHONDONTWRITEBYTECODE=1. Output contains only selected historical
appearance/equipment fields and hashes, never a complete session snapshot.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "gateway"))
from protocol import crypt, TABLE
from gameplay import inventory_entry
from ina import parse_ina, resolve


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def an_metadata(path):
    data = path.read_bytes()
    count = struct.unpack_from("<I", data)[0]
    pos, nonempty = 4, []
    for index in range(count):
        if data[pos:pos + 2] == b"\x30\x75":
            pos += 2
        else:
            _, _, _, _, size = struct.unpack_from("<hhHHI", data, pos)
            pos += 12 + size
            nonempty.append(index)
        if pos > len(data):
            raise ValueError(f"Truncated AN: {path.name}")
    assert pos == len(data), (path.name, pos, len(data))
    return count, set(nonempty)


def pe_reader(data):
    pe = struct.unpack_from("<I", data, 60)[0]
    n = struct.unpack_from("<H", data, pe + 6)[0]
    optional = struct.unpack_from("<H", data, pe + 20)[0]
    sections = [struct.unpack_from("<IIII", data, pe + 24 + optional + i * 40 + 8)
                for i in range(n)]

    def read(va, size):
        for _, rva, length, raw in sections:
            offset = va - 0x400000 - rva
            if 0 <= offset and offset + size <= length:
                return data[raw + offset:raw + offset + size]
        raise ValueError(f"VA outside raw sections: {va:x}")
    return read


def inspect_effect(path):
    """Read declared records; report, never silently accept, extra bytes."""
    data = path.read_bytes()
    assert struct.unpack_from("<I", data)[0] == 0x10000001
    enabled = list(data[4:12])
    names = [data[12 + i * 50:62 + i * 50].split(b"\0")[0].decode("cp949")
             for i in range(8)]
    strides = struct.unpack_from("<8I", data, 412)
    count, directions = struct.unpack_from("<II", data, 444)
    banks = struct.unpack_from("<8I", data, 452)
    pos, actions = 484, []
    for _ in range(count):
        aid, steps = struct.unpack_from("<II", data, pos)
        pos += 8 + 4 * directions
        frames = []
        for _ in range(steps):
            pos += 10
            frame = struct.unpack_from("<h", data, pos + directions)[0]
            frames.append(frame)
            pos += 8 * (directions + 7)
        actions.append({"id": aid, "steps": steps, "layer0_frames": sorted(set(frames))})
    assert pos <= len(data)
    return {"enabled": enabled, "names": names, "strides": strides,
            "banks": banks, "directions": directions, "actions": actions,
            "parsed_bytes": pos, "file_bytes": len(data), "trailer_hex": data[pos:].hex()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-root", type=Path, required=True)
    parser.add_argument("--disassembly", type=Path)
    args = parser.parse_args()
    root = args.client_root
    sources = [root / "MixMaster.exe", root / "data/script/item.sct", root / "data/script/hero.sct",
               PROJECT / "docs/evidence/gameplay-before-final-logout.json",
               PROJECT / "tests/fixtures/entry-packets.json", PROJECT / "tests/fixtures/gameplay-fixture.json",
               PROJECT / "gateway/entry.py", PROJECT / "gateway/gameplay.py", PROJECT / "tools/ina.py"]
    if args.disassembly:
        sources.append(args.disassembly)
    read = pe_reader((root / "MixMaster.exe").read_bytes())
    strings = {hex(va): read(va, 32).split(b"\0")[0].decode("ascii")
               for va in [0x51bf00, 0x51bf1c, 0x51d314, 0x51d320, 0x51d32c]}
    switch = struct.unpack("<23I", read(0x45b72c, 92))
    assert switch[0] == 0x45aeb0 and switch[1] == 0x45aebb and switch[19] == 0x45aea5
    assert strings["0x51bf00"] == "hb%d%02d" and strings["0x51bf1c"] == "hw%d%02d"
    rows = [line.split("\t") for line in crypt((root / "data/script/item.sct").read_bytes(),
            123, TABLE[500]).decode("gb18030").splitlines()]
    catalog = {int(row[0]): row for row in rows if row[0].isdigit()}
    state = json.loads((PROJECT / "docs/evidence/gameplay-before-final-logout.json").read_text())["world"]
    player, equipment = state["player"], state["inventory"]["equipment"]
    assert player["type"] == 0 and player["appearance"] == 17
    inventory_checks = 0
    for packet in json.loads((PROJECT / "tests/fixtures/gameplay-fixture.json").read_text()):
        data = bytes.fromhex(packet["data"])
        if data[0] == 0x68:
            captured = inventory_entry(data)["equipment"]
            assert {slot: r["item"] for slot, r in captured.items()} == {
                slot: r["item"] for slot, r in equipment.items()}
            inventory_checks += 1
    assert inventory_checks
    selected = []
    for slot, value in equipment.items():
        r = catalog[value["item"]]
        selected.append({"slot": int(slot), "item": value["item"], "name": r[1],
                         "item_type_col5": int(r[5]), "item_imgNum_col6": int(r[6]),
                         "equip_type_col13": int(r[13])})
    weapon, body = catalog[equipment["1"]["item"]], catalog[equipment["3"]["item"]]
    assert weapon[5:7] == ["1", "25"] and body[5:7] == ["1", "18"]
    sprite = root / "data/sprite"
    ina_path = sprite / "hg000.ina"
    sources.append(ina_path)
    ina = parse_ina(ina_path)
    verified = []
    # 0x458e40 copies stride/banks from layer 2. 0x45b958 uses layer 2's
    # frame/rotation/flags for injected layers; ordering still uses target layer.
    for layer, name, injected in [(0, "hw024.an", True), (1, "hb018.an", True),
                                  (2, "he000.an", False), (4, "hh000.an", False),
                                  (5, "hw024.an", True)]:
        path = sprite / name
        sources.append(path)
        count, nonempty = an_metadata(path)
        effective = copy.deepcopy(ina)
        if injected:
            effective["strides"][layer] = ina["strides"][2]
            effective["banks"][layer] = ina["banks"][2]
        refs = []
        for action in effective["actions"]:
            for direction in range(effective["directions"]):
                for step in action["steps"]:
                    if injected:
                        step["layers"][layer] = dict(step["layers"][2])
                    rec = step["layers"][layer]
                    if rec["frame"] < 0 or (rec["flags"] & 0xf0) <= 0x10:
                        continue
                    index, _ = resolve(effective, action, step, layer, direction)
                    assert 0 <= index < count, (layer, action["id"], direction, index, count)
                    refs.append(index)
        verified.append({"layer": layer, "source": name, "frame_count": count,
                         "references_checked": len(refs), "index_min": min(refs), "index_max": max(refs),
                         "empty_references": sum(index not in nonempty for index in refs),
                         "timeline_layer": 2 if injected else layer})
    effect_path = sprite / "es017.ina"
    sources.extend([effect_path, sprite / "es017.an"])
    effect = inspect_effect(effect_path)
    effect_an = (sprite / "es017.an").read_bytes()
    effect["an_declared_frame_count"] = struct.unpack_from("<I", effect_an)[0]
    effect["an_first_frame_marker_hex"] = effect_an[4:6].hex()
    try:
        effect["an_checked_frame_count"], _ = an_metadata(sprite / "es017.an")
    except (ValueError, struct.error) as error:
        effect["existing_an_layout_check"] = str(error)
    entries = []
    for packet in json.loads((PROJECT / "tests/fixtures/entry-packets.json").read_text()):
        data = bytes.fromhex(packet["data"])
        if data[0] == 0x66:
            entries.append({"body_bytes": len(data), "type_offset20": data[20],
                            "appearance_offset113": int.from_bytes(data[113:115], "little"),
                            "record24_raw_u16": int.from_bytes(data[31:33], "little")})
    print(json.dumps({"scope": "offline historical evidence only; not a live session check",
                     "strings": strings, "loader_switch": {str(i): hex(switch[i]) for i in (0, 1, 19)},
                     "entries": entries, "equipment": selected, "layers": verified, "effect": effect,
                     "captured_inventory_snapshots_matched": inventory_checks,
                     "source_sha256": {str(path): sha(path) for path in sorted(set(sources))}},
                    ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
