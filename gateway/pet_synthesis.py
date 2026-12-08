"""T646 bounded read-only codecs. No synthesis execution encoder."""


def _int(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('Invalid synthesis integer')
    return value


def synthesis_open_request(npc):
    return bytes((0x9b, _int(npc, 63), 1))


def synthesis_query_request(npc, main_slot, sub_slot):
    npc, main_slot, sub_slot = _int(npc, 63), _int(main_slot, 19), _int(sub_slot, 19)
    if main_slot == sub_slot:
        raise ValueError('Synthesis requires distinct pocket slots')
    return bytes((0xc1, npc, main_slot, sub_slot, 80, 80))


def parse_synthesis_service(body):
    if (not isinstance(body, (bytes, bytearray)) or len(body) != 4
            or body[0] != 0x9c or body[2] != 1):
        raise ValueError('Invalid synthesis service response')
    return dict(npc=_int(body[1], 63), mode=1, tax_ratio_raw=body[3])


def parse_synthesis_result(body):
    if not isinstance(body, (bytes, bytearray)) or len(body) != 6 or body[0] != 0xc2:
        raise ValueError('Invalid synthesis query response')
    return dict(zip(('effective_rate', 'skill_level', 'base_rate', 'min_loss', 'loss_span'), body[1:]))
