"""Profession dialogue projection. No transport, timers or host writes.

The host supplies already-applied snapshots and DialogSession events. A replay
marker is never a send authorization. ProfessionLive owns the durable ledger,
write guard and exclusive dialog/asset channels.
"""
from copy import deepcopy
from hashlib import sha256
import math
import re

from gameplay import inventory_delta
from movement_guard import reported_near
from npc import npc_dialog
from pet_summon_session import strict_equal
from pet_view import PetView
from player_growth import player_growth_notice
from profession_chain import MENTORS, compare_action, plan
from quest_action import _integer, _SEQUENCE_CAP
from quest_guild import HERO_FIELDS
from quest_guild_hunt import roster_preimage
from quest_level_reward import advance_level
from quest_state import parse_quest_update

# D009.0.1, verified static paths. A fresh choice 1 may grant 120 directly.
_PATHS = {
    (115, 'accept'): (1, 2, 3),
    (115, 'deliver'): (1, 12),
    (115, 'claim'): (1, 22),
    (120, 'accept'): (1, 2, 12, 22, 32, 42, 52),
    (120, 'submit'): (1,),
    (121, 'accept'): (1, 62, 72),
    (121, 'submit'): (1, 150, 151),
    (126, 'accept'): (1, 2, 12, 22, 32, 42),
    (126, 'submit'): (1,),
    (127, 'accept'): (1, 52, 62, 72, 82),
    (127, 'submit'): (1, 92),
}
_DITT_TEXT = {2: '65120a2d0ae63794', 3: '79fc05e0b1f449cf', 'accept115': '7759acd8d56d9085',
              12:'df997ccee75efff1',22:'293670a05a26b68b'}
_DITT_LABELS = {2: '你的大馋嘴？', 3: '怎么才能使它足够强大？',
                12:'给你1级红蝙蝠龙',22:'好的'}
_FINN_TEXT = {
    2:'b5cd31c5711e8063', 12:'2a82c97e2fc3e57a', 22:'b748f2ee45ae2f37',
    32:'a38c31e00cad3c9c', 42:'bf8a9e3af6378535', 'accept126':'6065ddd993f3f4bf',
    'end126':'724726a4e1e18415', 52:'413bae3f0c7a271c', 62:'015a17129ce9b35c',
    72:'45eb40648ea3a53f', 82:'79b58f5bd702e3b7', 'accept127':'1a79fec900c4c11e',
    92:'626e167efdad8a8f', 'end127':'411fa68a983a7d27',
}
_FINN_LABELS = {
    2:'是的，我做到了。对我来说太容易了。', 12:'谢谢你，叔叔。但是，你为什么在这里？',
    22:'哦。谢谢！.', 32:'好吧。我该怎么做？', 42:'好吧。这很容易的。',
    52:'希望如此。', 62:'哦，我看到过。', 72:'....', 82:'嗯......好吧。', 92:'是。我收集全了',
}
# First 16 hex digits of the reviewed UTF-8 dialog text hash, keyed by
# offered choice or the terminal script branch. Not an authenticity proof.
_TEXT = {
    2: '8950fc8634984132', 12: '063667944e9773ec', 22: 'a1bda852b0b35ba8',
    32: 'a85a4b711d472c48', 42: 'f4fdb76f7374adf9', 52: '2eeec4351d3c2dc6',
    62: 'fce51729026a35ea', 72: 'e8c5419cd9731818', 150: '7122b20df881cb0a',
    151: 'a5b9bc8cd0df3193', 'end120': '6f351be1cb65422d', 'end121': '7151d163508c4513',
}
_LABELS = {52: '好的，我明白了', 72: '好吧', 150: '我不想要这个宠物蛋', 151: '谢谢。'}
_INVALID = (ValueError, TypeError, KeyError, AttributeError, IndexError)


def _require(ok):
    if not ok:
        raise ValueError('职业任务角色、菜单、位置或资产已变化，请重新核对')


def _capture(host, key, operation=None):
    """Re-use the host barriers, without admitting 265 to generic NPC policy."""
    context, owner = host._quest_action_context, host.owner_pet_context
    _require(context is not None and owner is not None and host._quest_action_current(context)
             and host._owner_pet_current() and host.quest_action_pending is None
             and host._quest_action_uncertain is False and host.dialog_session.uncertain is False)
    host.check_shop_idle()
    frozen = host._quest_action_snapshot(operation)
    world, role = host.world, frozen['role']
    identity = host._bound_quest_identity()
    slot, name, kind = identity
    _integer(slot, 2, 'character slot')
    _require(type(kind) is int and kind in MENTORS and role['name'] == name
             and type(role['type']) is int and role['type'] == kind
             and type(role['hp']) is int and role['hp'] > 0
             and strict_equal(role.get('status', 0), 0)
             and world['map'] == frozen['entry_map'] == '057'
             and world['quests_snapshot_complete'] is True
             and world['synthesis_techniques_complete'] is True
             and strict_equal(world['pet_roster_revision'], frozen['snapshot']['revision']))
    _require(type(key) is str and key in world['entities'])
    entity, motion = world['entities'][key], host.latest[0]
    resource, cell = MENTORS[kind]
    _integer(entity['id'], 63, 'npc')
    _require(key == f"5:{entity['id']}"
             and strict_equal(entity['kind'], 5) and strict_equal(entity['resource'], resource)
             and strict_equal(entity['cell'], list(cell)) and motion['position_valid'] is True
             and strict_equal(motion['cell'], motion['target'])
             and motion.get('position_requires_resync', False) is False
             and host.motion_proof is True and host.motion_attack_tainted is False
             and reported_near(motion, entity['cell'], 16, host.flags, host.width, host.height))
    for n in (host.epoch, host.entry_generation, host.skill_rx_seq, host.dialog_session.revision):
        _integer(n, _SEQUENCE_CAP, 'session counter')
    frozen.update(synthesis_techniques=deepcopy(world['synthesis_techniques']),
                  skill_effects=deepcopy(world['skill_effects']))
    binding = (host, context, owner, host.dialog_session, entity)
    speaker = deepcopy(entity)
    if 'received_ms' in speaker:
        ms = speaker['received_ms']
        _require(type(ms) in (int, float) and 0 <= ms < 2**53 and math.isfinite(ms))
        if type(ms) is float:
            speaker['received_ms'] = ms.hex()
    stamp = dict(epoch=host.epoch, entry=host.entry_generation, identity=list(identity),
                 entity=speaker, position=list(motion['cell']))
    return dict(binding=binding, stamp=stamp, frozen=frozen, sequence=host.skill_rx_seq)


def _same(previous, current):
    _require(all(a is b for a, b in zip(previous['binding'], current['binding']))
             and strict_equal(previous['stamp'], current['stamp'])
             and current['sequence'] >= previous['sequence'])


def _expected(frozen, *, roster=None):
    role = frozen['role']
    value = dict(role_type=role['type'], hero={k: role[k] for k in HERO_FIELDS},
                 inventory=frozen['inventory'], quests=frozen['quests'], gold=role['gold'],
                 growth=dict(base_experience=role['base_experience'], free_points=role['free_points'],
                             skill_points=frozen['points']))
    final = '127' if role['type'] == 2 else '121'
    if role['type'] == 0:
        snapshot = frozen['snapshot']
        pocket, active = {}, {}
        for key, record in snapshot['records'].items():
            p = record['projection']
            view = p['view']
            _require(view['resource'] != 488 or value['quests'].get('115') == 1)
            if view['storage'] == 0:
                _require(key == f"0:{view['slot']}")
                active[key] = [record['generation'], p['revision'], p['origin']['raw_hash']]
            else:
                pocket[key] = record
        value['roster'] = roster_preimage(dict(records=pocket, revision=snapshot['revision']))
        value['deployed'] = active
    elif roster is True or (roster is None and value['quests'].get(final) == 1):
        value['roster'] = roster_preimage(frozen['snapshot'])
    return value


def _dialog(flow, op, body):
    """Require a current applied A7 owned by the exact pending request."""
    parsed, request = npc_dialog(body), op['request']
    step = op['view']
    finn = request['resource'] == 322
    terminal = step['action'] != 'read'
    _require((finn or request['resource'] == 269 or step['action'] != 'accept') and parsed['npc'] == request['npc']
             and len(parsed['items']) == (1 if terminal else 2)
             and parsed['items'][0]['id'] == 0
             and all(row['text_encoding_valid'] and row['text'] for row in parsed['items']))
    prefix = 'accept' if step['action'] == 'accept' else 'end'
    target = prefix + str(step['quest']) if terminal else op['path'][op['index'] + 1]
    texts, labels = (_FINN_TEXT, _FINN_LABELS) if finn else (_TEXT, _LABELS)
    if request['resource'] == 269:
        texts, labels = _DITT_TEXT, _DITT_LABELS
    _require(sha256(parsed['text'].encode('utf-8')).hexdigest()[:16] == texts[target])
    if not terminal:
        option = parsed['options'][0]
        _require(option['id'] == target and (target not in labels or option['text'] == labels[target]))
    _require(flow.revision == op['dialog_revision'] + 1 and flow.pending is None
             and strict_equal(flow.requests[request['request_id']], dict(request, status='received'))
             and strict_equal(flow.dialog, dict(parsed, resource=request['resource'], revision=flow.revision,
                                                 request_id=request['request_id'])))


def _reserved(flow, op):
    request = op['request']
    if op['index']:
        _require(strict_equal(op['prior_menu'], op['prior_reply'])
                 and strict_equal(flow.requests[op['prior_reply']['request_id']], op['prior_received']))
    _require(flow.dialog is None and flow.revision == op['dialog_revision']
             and strict_equal(flow.pending, dict(request, closed=False))
             and strict_equal(flow.requests.get(request['request_id']), request))


class ProfessionSession:
    """One adapter per host. Keep the same adapter over map and owner changes."""

    def __init__(self):
        self._preview = self._pending = self._menu = None
        self._revision = 0
        self._used = set()
        self._uncertain = set()
        self._attempted = set()

    def review(self, host, body, action):
        """Only the current applied reply to the read-only D008 opening."""
        flow = host.dialog_session
        menu = flow.dialog
        received = flow.requests[menu['request_id']]
        _require(received['status']=='received' and received['choice']==1
                 and received['requested_revision'] is None and menu['resource']==269
                 and action in ('deliver','claim'))
        path = _PATHS[115,action]
        _dialog(flow,dict(request=dict(received,status='pending'),view=dict(action='read'),
                          path=path,index=0,dialog_revision=flow.revision-1),body)
        key = f"5:{menu['npc']}"
        current = _capture(host,key)
        self._menu = dict(current,path=path,index=0,menu=menu,reply=deepcopy(menu),received=deepcopy(received))
        return self.preview(host,key,review=action)

    def preview(self, host, npc_key, *, review=None):
        self._preview = None
        _require(self._pending is None and host.dialog_session.pending is None)
        current = _capture(host, npc_key)
        expected = _expected(current['frozen'])
        if review is not None:
            _require(host.dialog_session.dialog and self._menu and expected['role_type']==0
                     and expected['quests'].get('115')==1)
            records = current['frozen']['snapshot']['records']
            targets = [r['projection'] for r in records.values()
                       if r['projection']['view']['resource'] in (488,489)]
            expected['ditt_source'] = None
            if review=='deliver':
                _require(len(targets)==1)
                p = targets[0]
                raw = p['origin']['record_hex']
                _require(strict_equal(p,PetView.from_packet(b'\x67'+bytes.fromhex(raw)).public()))
                expected['ditt_source'] = raw
            else:
                _require(review=='claim' and not targets)
        step = plan(expected, current['stamp']['entity']['resource'])
        character = tuple(current['stamp']['identity'])
        stage = (step['quest'], step['action'])
        _require(step['ready'] and character not in self._uncertain
                 and (character, stage) not in self._attempted)
        flow, path = host.dialog_session, _PATHS[stage]
        index = 0
        if flow.dialog is not None:
            prior = self._menu
            _require(prior is not None and prior['menu'] is flow.dialog)
            _same(prior, current)
            _require(strict_equal(prior['frozen'], current['frozen']) and prior['path'] == path
                     and flow.revision == prior['reply']['revision']
                     and strict_equal(prior['reply'], flow.dialog)
                     and strict_equal(flow.requests[flow.dialog['request_id']], prior['received']))
            index = prior['index'] + 1
        else:
            self._menu = None
        self._revision += 1
        _integer(self._revision, _SEQUENCE_CAP, 'candidate revision')
        action = step['action'] if index == len(path) - 1 else 'read'
        view = dict(epoch=host.epoch, revision=self._revision, npc_key=npc_key,
                    expected_resource=step['resource'], quest=step['quest'], action=action,
                    choice=path[index], menu_revision=flow.revision if index else None,
                    write_enabled=False)
        self._preview = dict(current, expected=expected, step=step, path=path, index=index,
                             menu=flow.dialog, reply=deepcopy(flow.dialog), dialog_revision=flow.revision,
                             character=character, stage=stage, view=view)
        return deepcopy(view)

    def reserve(self, host, request_id, revision):
        """Consume one local preview. Caller owns any subsequent dialog reservation."""
        op = self._preview
        _require(op is not None and self._pending is None and strict_equal(revision, op['view']['revision'])
                 and type(request_id) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', request_id)
                 and len(self._used) < 256 and request_id not in self._used)
        self._preview = None
        flow, view = host.dialog_session, op['view']
        current = _capture(host, view['npc_key'])
        _same(op, current)
        _require(strict_equal(op['frozen'], current['frozen']) and flow.pending is None
                 and flow.revision == op['dialog_revision'] and flow.dialog is op['menu']
                 and strict_equal(flow.dialog, op['reply']) and request_id not in flow.requests)
        if op['index']:
            _require(strict_equal(flow.requests[op['reply']['request_id']], self._menu['received']))
            op.update(prior_menu=op['menu'], prior_reply=op['reply'], prior_received=self._menu['received'])
        request = dict(request_id=request_id, npc=op['stamp']['entity']['id'], resource=view['expected_resource'],
                       choice=view['choice'], requested_revision=view['menu_revision'], status='pending')
        op.update(request=request, context=host._quest_action_context, sequence=current['sequence'],
                  replay=False, evidence=set(), progress=deepcopy(op['frozen']), growth=None, pet=None)
        self._used.add(request_id)
        self._pending = op
        return deepcopy(request)

    def preflight(self, host, request_id):
        """Validate an existing host reservation. Does not grant write permission."""
        op = self._pending
        if not op or op['replay'] or op['request']['request_id'] != request_id:
            return False
        try:
            current = _capture(host, op['view']['npc_key'], op)
            _same(op, current)
            _reserved(host.dialog_session, op)
            _require(strict_equal(current['frozen'], op['frozen']))
            op['sequence'] = current['sequence']
            return True
        except _INVALID:
            self.invalidate()
            return False

    def write_guard(self, host, request_id):
        """Fail closed. Never leave a denied write available for replay."""
        if self.preflight(host, request_id):
            self.invalidate()
        return False

    def begin_replay(self, host, request_id):
        self.begin_observation(host, request_id)

    def begin_observation(self, host, request_id):
        """Fence out everything received before this point."""
        _require(self.preflight(host, request_id))
        op = self._pending
        op['replay'] = True
        self._menu = None
        if op['view']['action'] != 'read':
            self._attempted.add((op['character'], op['stage']))

    def invalidate(self):
        """Call on cancellation, departure, timeouts, disconnect or NPC replacement."""
        op = self._pending
        self._pending = self._preview = self._menu = None
        if op and op['replay']:
            self._uncertain.add(op['character'])
            return 'unconfirmed'
        return 'not_sent'

    def observe(self, host, request_id, body):
        """After host projection, consume a single fresh packet."""
        op = self._pending
        if op is None or not op['replay'] or op['request']['request_id'] != request_id:
            return None
        try:
            current = _capture(host, op['view']['npc_key'], op)
            _same(op, current)
            if current['sequence'] == op['sequence']:
                return None
            op['sequence'] = current['sequence']
            _require(type(body) in (bytes, bytearray) and body)
            flow = host.dialog_session
            if body[0] == 0xa7:
                _require('dialog' not in op['evidence'] and op['view']['action'] not in ('deliver','claim'))
                _dialog(flow, op, body)
                op['evidence'].add('dialog')
                op.update(menu=flow.dialog, reply=deepcopy(flow.dialog),
                          received=deepcopy(flow.requests[request_id]))
            elif 'dialog' not in op['evidence']:
                _reserved(flow, op)
            else:
                _require(flow.dialog is op['menu'] and strict_equal(op['reply'], flow.dialog)
                         and flow.revision == op['reply']['revision'] and flow.pending is None
                         and strict_equal(flow.requests[request_id], op['received']))
            if op['view']['action'] == 'read':
                _require(strict_equal(current['frozen'], op['frozen']))
                if 'dialog' not in op['evidence']:
                    _require(body[0] not in (0x42, 0x43, 0x67, 0x68, 0x85, 0xb6, 0xb8, 0x46))
                    return None
                self._pending, self._menu = None, op
                return 'menu_observed'
            _apply(op, body)
            _require(strict_equal(current['frozen'], op['progress']))
            if not _complete(op):
                return None
            after = _expected(op['progress'], roster='roster' in op['expected'])
            result = compare_action(op['expected'], after, resource=op['request']['resource'],
                                    choice=op['request']['choice'], reward_packet=op['pet'])
            _require(result['candidate_match'])
            self._pending = None
            return 'effects_observed'
        except _INVALID:
            return self.invalidate()


def _apply(op, body):
    """Replay only the expected asset delta. All untouched fields must stay equal."""
    marks, state, step = op['evidence'], op['progress'], op['step']
    code = body[0]
    if code == 0x42:
        if step['action']=='claim' and parse_quest_update(body)==dict(quest=116,state=1):
            _require('next' not in marks)
            state['quests']['116'] = 1
            marks.add('next')
            return
        _require(step['action']!='deliver')
        value = 1 if step['action'] == 'accept' else 2
        _require('log' not in marks and parse_quest_update(body) == dict(quest=step['quest'], state=value))
        state['quests'][str(step['quest'])] = value
        marks.add('log')
    elif code == 0x85:
        slot, row = inventory_delta(body)
        key, pocket = str(slot), state['inventory']['pocket']
        if row is None:
            old = pocket.pop(key)
            _require(step['consumes'].get(old['item']) == old['count'])
            marks.add(old['item'])
        else:
            _require(key not in pocket and row['item'] == step['reward_item']
                     and row['count'] == 1 and 'reward' not in marks
                     and step['consumes'].keys() <= marks)
            pocket[key] = row
            marks.add('reward')
    elif code in (0xb8, 0x46):
        _require(step['target_level'] > op['expected']['hero']['level'] and 'xp' not in marks)
        op['growth'] = advance_level(body, op['expected'], step['target_level'], op['growth'])
        if code == 0xb8:
            state['role'].update(player_growth_notice(body))
        else:
            state['points'] = op['growth']['skill_points']
    elif code == 0xb6:
        hero = state['role']
        notice = player_growth_notice(body)
        _require(step['experience'] and 'xp' not in marks and hero['level'] == step['target_level']
                 and (not op['growth'] or op['growth']['skill_points'] is not None)
                 and notice == dict(experience=str(int(hero['experience']) + step['experience'])))
        hero.update(notice)
        marks.add('xp')
    elif code == 0x67:
        pet = PetView.from_packet(body).public()
        view, snapshot = pet['view'], state['snapshot']
        key = f"1:{view['slot']}"
        _require(view['resource'] == step['reward_pet'] and view['storage'] == 1
                 and op['pet'] is None and key not in snapshot['records'])
        snapshot['records'][key] = dict(generation=snapshot['next_generation'], projection=pet)
        snapshot['next_generation'] += 1
        snapshot['revision'] += 1
        snapshot['last_sequence'] = op['sequence']
        op['pet'] = bytes(body)
        marks.add('pet')
    elif code==0x91 and step['action']=='deliver':
        key = step['remove']
        _require('removed' not in marks and body==bytes((0x91,int(key[2:]))))
        snapshot = state['snapshot']
        del snapshot['records'][key]
        snapshot['revision'] += 1
        snapshot['last_sequence'] = op['sequence']
        marks.add('removed')
    elif code in (0x43, 0x68, 0x91):
        raise ValueError('任务期间出现完整重入或移除宠物')


def _complete(op):
    if op['step']['action']=='deliver':
        return op['evidence']=={'removed'}
    if op['step']['action']=='claim':
        return op['evidence']=={'log','next','pet','xp'}
    required = {'log'}
    if op['step']['resource'] == 269:
        required.update(('dialog', 'pet', 'xp'))
    elif op['step']['resource'] == 322:
        required.add('dialog')
    if op['step']['action'] == 'submit':
        required.update(('dialog', 'reward', 'xp'))
        required.update(op['step']['consumes'])
        if op['step']['reward_pet']:
            required.add('pet')
    return required == op['evidence']
