"""Offline public-only interoperability fixture, generated from T1016 primitives."""
import itertools
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from gateway.pet_positive_skill import PetPositiveCast, profile
caster = dict(slot=0, generation=7, resource=278, level=35)
target = dict(kind=3, id=22, entry_generation=7)
orders = []
for order in itertools.permutations(('mp', 'result', 'effect')):
    intent = PetPositiveCast('python-' + '-'.join(order), caster, target, 60, 200, 5)
    states = [intent.public()]
    for seq, channel in enumerate(order, 6):
        if channel == 'mp':
            intent.observe_stats(0, {11: 44}, seq)
        elif channel == 'result':
            intent.observe_alarm(dict(caster_kind=0, target_kind=3, target_id=22, skill=18, raw_result=1), seq)
        else:
            intent.observe_effect(dict(kind=3, entity=22, action=0, effects=[dict(skill=18, effect=5)]), seq)
        states.append(intent.public())
    orders.append(dict(order=order, states=states))
print(json.dumps(dict(profile=profile(caster), orders=orders), ensure_ascii=False, indent=2))
