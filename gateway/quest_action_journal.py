"""Durable, per-slot quest barrier. A write reservation is never a receipt."""
from copy import deepcopy
from hashlib import sha256
import json
import re

from durable_json_store import AtomicJSONStore
from pet_summon_session import SAFE_INTEGER, strict_equal
from quest_action_profile import intent
from quest_guild import AWARD_TEXT
from quest_guild_late import COSTS, EXPERIENCE, FRUIT, REWARDS, addition, stacks
from quest_guild_hunt import REWARD_PETS, _first_free
from quest_guild_tracks import SILENT_ACCEPT, PET_DELIVERY, pet_slot

NOTICE = '上次任务结果待核对。请保留原记录，核对任务、物品和奖励，不要再次提交。'
OPEN = ('pending', 'unconfirmed', 'conflict')
ACTIONS = ('accept', 'submit', 'gather', 'inspect')


def require(ok):
    if not ok:
        raise ValueError(NOTICE)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')).hexdigest()


def number(value):
    return type(value) is int and 0 < value <= SAFE_INTEGER


def summary(result):
    return dict(request=digest(result['request_id']), quest=result['quest'],
                action=result['action'], status=result['status'])


def check_items(r):
    key = r['quest'], r['action']
    seen = r['observed']
    pocket = dict(r['expected']['inventory']['pocket'])
    if key == (2, 'accept') or key == (2, 'submit'):
        required = (354, 355, 356) if key[1]=='accept' else (357,)
        used = seen.get('consumed')
        require(type(used) is list and len(used)==len(required))
        for item in required:
            first = min((v for v in pocket.values() if v['item']==item), key=lambda v:v['slot'])
            after = dict(first,count=first['count']-1) if first['count']>1 else None
            plan = dict(item=item,quantity=1,slot=first['slot'],before=first,after=after)
            require(any(strict_equal(row,plan) for row in used))
        return
    cost = (4418,10) if key==(139,'submit') else COSTS.get(key)
    if cost:
        rows = stacks(pocket,cost[0])
        require(sum(v['count'] for v in rows)==cost[1] and strict_equal(rows,seen.get('consumed')))
        for row in rows:
            del pocket[str(row['slot'])]
    else:
        require(seen.get('consumed',[])==[])
    award = 4417 if key==(138,'submit') else REWARDS.get(key)
    if key==(140,'gather'):
        require(type(seen.get('item')) is dict)
        award = seen['item'].get('item')
        require(award in FRUIT and seen['dialog']['text']==FRUIT[award])
    require(strict_equal(seen.get('item'),addition(pocket,award) if award else None))


def check_pet(r):
    quest, expected = r['quest'], r['expected']
    pet = r['observed'].get('pet')
    if r['action'] != 'submit' or quest not in PET_DELIVERY:
        require(pet is None)
        return
    require(type(pet) is dict)
    if quest == 143:
        require(strict_equal(pet, expected['source']))
        return
    slot = _first_free(expected['roster']) if quest == 139 else pet_slot(quest, expected)
    resource, level = REWARD_PETS[quest]
    # The journal retains the observed digest, not the original packet.
    raw_hash = pet.get('raw_hash')
    require(type(raw_hash) is str and re.fullmatch('[0-9a-f]{64}', raw_hash))
    require(strict_equal(pet, dict(storage=1, slot=slot, resource=resource,
                                  level=level, variant=1, raw_hash=raw_hash)))


def check_terminal(r):
    status, action, quest, seen = r['status'],r['action'],r['quest'],r['observed']
    if status in OPEN:
        return
    if status=='sent':
        require(quest==141 and action=='inspect' and seen is None)
        return
    require(type(seen) is dict)
    dialog = seen.get('dialog')
    if action!='accept' or quest not in SILENT_ACCEPT:
        require(type(dialog) is dict and strict_equal(dialog.get('npc'),r['npc'])
                and dialog.get('text_encoding_valid') is True)
    if status=='rejected':
        require(action=='submit' and seen.get('quest') is None and not seen.get('consumed')
                and all(seen.get(k) is None for k in ('experience','growth','item','pet')))
        return
    check_items(r)
    check_pet(r)
    if action=='gather':
        require(quest==140 and seen.get('item') and seen.get('quest') is None)
        return
    require(action in ('accept','submit') and strict_equal(seen.get('quest'),
            dict(quest=quest,state=1 if action=='accept' else 2)))
    if action=='submit':
        if quest==138:
            require(dialog.get('text')==AWARD_TEXT.format(name=r['expected']['hero']['name']))
        xp = {138:600,139:8000,**EXPERIENCE}.get(quest)
        if xp:
            require(seen.get('experience')==str(int(r['expected']['hero']['experience'])+xp))


def validate(data):
    require(type(data) is dict and set(data)=={'slots','checksum'} and type(data['slots']) is dict)
    slots = data['slots']
    require(slots and set(slots)<={'0','1','2'} and digest(slots)==data['checksum'])
    ids = set()
    for slot,row in slots.items():
        require(type(row) is dict and set(row)=={'owner','history','entry','resource','result'})
        owner,history,r = row['owner'],row['history'],row['result']
        require(type(owner) is list and len(owner)==3 and type(owner[0]) is int and str(owner[0])==slot
                and type(owner[1]) is str and 0<len(owner[1])<=12
                and type(owner[2]) is int and 0<=owner[2]<=3 and number(row['entry']))
        require(type(history) is list and history and type(r) is dict and set(r)=={
            'epoch','npc_key','revision','write_started','kind','request_id','quest','npc',
            'action','expected','status','observed'})
        require(r['kind']=='quest_action' and r['write_started'] is True and number(r['epoch'])
                and number(r['revision']) and r['npc_key']=='5:'+str(r['npc'])
                and type(r['expected']) is dict and (r['observed'] is None or type(r['observed']) is dict))
        # Reuse the menu adapter's item, roster, cost and stage checks. No transport.
        initial = intent(row['resource'],r['request_id'],r['action'],r['expected'],npc=r['npc'],sequence=0).public()
        require(all(strict_equal(initial[k],r[k]) for k in ('request_id','quest','action','npc','expected')))
        if 'hero' in r['expected']:
            require(r['expected']['hero']['name']==owner[1])
        require(strict_equal(history[-1],summary(r)))
        check_terminal(r)
        for i,h in enumerate(history):
            require(type(h) is dict and set(h)=={'request','quest','action','status'}
                    and type(h['request']) is str and re.fullmatch('[0-9a-f]{64}',h['request'])
                    and h['request'] not in ids and number(h['quest']) and h['action'] in ACTIONS
                    and (h['status'] in ('confirmed','rejected') or
                         h['status']=='sent' and h['action']=='inspect' or
                         i==len(history)-1 and h['status'] in OPEN))
            ids.add(h['request'])
    return data


class QuestActionJournal:
    """Keep the latest full result and ordered one-shot history, not raw packets."""
    def __init__(self, path):
        self.store = AtomicJSONStore(path, validate, max_bytes=1024*1024)
        self.slots = (self.store.value or {}).get('slots',{})
        self.epoch = max((r['result']['epoch'] for r in self.slots.values()),default=0)
        self.failed = False
        self.active = None

    def _write(self, row):
        slots = {**self.slots,str(row['owner'][0]):row}
        try:
            self.store.write(dict(slots=slots,checksum=digest(slots)))
        except (ValueError,KeyError,TypeError,OSError,OverflowError,IndexError):
            self.failed = True
            raise ValueError(NOTICE) from None
        self.slots = slots

    def lookup(self, character):
        slot = str(character[0])
        row = self.slots.get(slot)
        if row:
            require(strict_equal(row['owner'],list(character)))
        return row

    def previous(self, character):
        row = self.lookup(character)
        if row:
            r = deepcopy(row['result'])
            if r['status']=='pending':
                r['status'] = 'unconfirmed'
            return r

    def check(self, character):
        row = self.lookup(character)
        require(not self.failed and (not row or row['result']['status'] not in OPEN))
        return row['history'] if row else []

    def check_request(self, request_id):
        request = digest(request_id)
        require(not self.failed and not any(h['request']==request
                for row in self.slots.values() for h in row['history']))

    def reserve(self, operation):
        who = operation['character']
        history = self.check(who)
        r = dict(deepcopy(operation['receipt']['result']),write_started=True)
        item = summary(r)
        require(self.active is None)
        self.check_request(r['request_id'])
        self._write(dict(owner=list(who),history=[*history,item],entry=operation['context'][4],
                         resource=operation['resource'],result=r))
        self.active = operation

    def record(self, operation, result):
        require(self.active is operation and not self.failed)
        row = self.lookup(operation['character'])
        if not strict_equal(row['result'],result):
            require(result['request_id']==row['result']['request_id'])
            self._write(dict(row,result=deepcopy(result),history=[*row['history'][:-1],summary(result)]))
        if result['status']!='pending':
            self.active = None
