"""Reopen synthetic completed deliveries with a valid checksum but wrong pet evidence."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from quest_action_journal import QuestActionJournal, digest


def check_pet_history(case, quest):
    slots = case.b.quest_action_journal.slots
    source = slots['0']['result']
    case.assertEqual((source['quest'], source['status']), (quest, 'confirmed'))
    pet = source['observed']['pet']
    with TemporaryDirectory() as folder:
        path = Path(folder).resolve()/'history.json'

        def reopen(observation):
            rows = deepcopy(slots)
            rows['0']['result']['observed']['pet'] = observation
            path.write_text(json.dumps(dict(slots=rows, checksum=digest(rows))))
            return QuestActionJournal(path)

        case.assertEqual(reopen(pet).slots, slots)
        invalid = [{}, dict(pet, slot=0 if pet['slot'] else 1), dict(pet, resource=278),
                   dict(pet, level=pet['level']+1), dict(pet, variant=True), dict(pet, extra=0)]
        if quest == 143:
            invalid.extend([dict(pet, name='wrong'), dict(pet, sex=1-pet['sex'])])
        else:
            invalid.extend([dict(pet, raw_hash='x'*64), dict(pet, storage=0), dict(pet, slot=False)])
        for changed in invalid:
            with case.subTest(quest=quest, mutation=changed), case.assertRaises(ValueError):
                reopen(changed)
