"""Build one pure creation intention from the public UI request.

The caller supplies the current complete 02/03 snapshots and verified policy.
This validates values against those snapshots, not their live provenance. The
owner still needs the shared request lock, current Manager/phase checks, write
and await guards, and durable-result verification. No I/O or transport here.
"""
from character_creation_draft import CharacterCreationDraft, STATS
from character_creation_intent import CharacterCreationIntent


_FIELDS = {'epoch', 'selection_id', 'slot', 'type', 'head',
           'attributes', 'name', 'request_id'}


def build_creation_intent(obj, *, epoch, selection_id, characters, templates, policy):
    """Return a prepared intent; reject invalid input without changing inputs.

    ``attributes`` contains final values, including the observed template base.
    The request cannot supply a base, budget, or remaining-point assertion.
    Identity bounds, complete snapshots, original heads and allocation rules
    come from CharacterCreationDraft; name/ID rules come from the existing
    CharacterCreationIntent. This function neither sends nor begins the intent.
    """
    if type(obj) is not dict or set(obj) != _FIELDS:
        raise ValueError('角色创建请求字段不匹配')
    if any(type(obj[field]) is not int
           for field in ('epoch', 'selection_id', 'slot', 'type', 'head')):
        raise ValueError('角色创建身份和选项必须为整数')
    attributes = obj['attributes']
    if (type(attributes) is not dict or set(attributes) != set(STATS)
            or any(type(attributes[stat]) is not int
                   or not 0 <= attributes[stat] <= 65535 for stat in STATS)):
        raise ValueError('角色创建属性必须为四个u16整数')

    draft = CharacterCreationDraft(epoch, selection_id, obj['slot'],
                                   characters, templates)
    draft.assert_context(obj['epoch'], obj['selection_id'])
    draft.select_type(obj['type'])
    draft.select_head(obj['head'])
    base = draft.public()['base']
    for stat in STATS:
        draft.allocate(stat, attributes[stat] - base[stat])
    return CharacterCreationIntent(obj['request_id'], draft, obj['name'], policy)
