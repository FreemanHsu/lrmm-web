"""Public 1707 player and companion projections. No inventory or pet ownership writes."""

# ZoneServer (T682 fingerprint), MakeNewHero / MakeMovingHero / MakeNormalHero
# at 080cf540 / 080cf830 / 080cfb40. After the name, the six AddWord paths
# use XHERO + 1a0a4 + 40*slot (present), +4 (item), zero when absent.
# Compare SendMyItemData 0809f875. Color (+1aeec), type (+1a) and appearance
# (+210) are the same fields as 66 MakeHeroPacketData / MakeMyInfoPacket.
VISIBLE_SLOTS = (1, 3, 11, 12, 13, 14)


def read_remote_entry(reader, opcode, entity):
    """Validate the full variable tail before projecting any appearance."""
    if entity['kind'] < 3:
        # Make{New,Moving,Normal}HenchPacket: a name and one opaque byte.
        name = reader.string(25)
        reader.u8()
        reader.finish()
        return {'name': name}

    name = reader.string(13)
    equipment = {}
    for slot in VISIBLE_SLOTS:
        item = reader.u16()
        if item:
            equipment[str(slot)] = {'slot': slot, 'item': item}
    color, appearance = reader.u16(), reader.u16()
    reader.u16()  # guild id, name and rank are outside this projection
    reader.string(17)
    reader.u8()
    if opcode == 0x6a:
        # Normal only, 080cfd4d..080cfd8c / 080cfe61. Do not infer meanings.
        if reader.u8() in (1, 4):
            reader.string(len(reader.data) - reader.pos - 34)
        reader.u16()
    reader.take(16 * 2)  # Always 16 pairs, unlike the counted 66 trailer.
    reader.finish()
    return {'name': name, 'type': entity['resource'], 'color': color,
            'appearance': appearance, 'equipment_observed': equipment}


def remote_equipment_delta(event, entity):
    """Never expose the private item record or the reason for its removal."""
    slot = event['slot']
    item = event['item']
    return {'actor': event['actor'], 'slot': slot, 'appearance': event['appearance'],
            'entry_generation': entity.get('entry_generation'),
            'item': None if item is None else {'slot': slot, 'item': item['item']}}


def capture_allowed(packet, world):
    """Exclude player/pet introductions and non-owner gear from raw fixtures."""
    if packet[0] in (0x6a, 0x6b, 0x6c):
        return len(packet) >= 3 and packet[2] >> 5 in (4, 5)
    if packet[0] in (0x8a, 0x8b):
        return (world is not None and len(packet) >= 3
                and int.from_bytes(packet[1:3], 'little') == world['player'].get('entity_id'))
    return True
