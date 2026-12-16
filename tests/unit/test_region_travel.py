"""Cross-check static travel hypotheses and synthetic dialog/transition records."""
import csv
import json
import unittest
from copy import deepcopy
from dataclasses import FrozenInstanceError
from types import SimpleNamespace

import _paths
from dialogs import DialogSession
from npc import npc_dialog
from region_travel import DIRECTIONS, arrival_matches, direction, menu_current, menu_plan


def rows(name):
    with (_paths.ROOT / 'research/s0' / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t' if name.endswith('.tsv') else ','))


class EvidenceTests(unittest.TestCase):
    def test_directions_have_independent_npc_script_and_zone_rows(self):
        npcs = rows('d/npcs.tsv')
        functions = {r['id']: r for r in rows('d/functions.tsv')}
        calls = rows('d/calls.tsv')
        zones = {int(r['idx']): r for r in rows('c/zone.csv')}
        maps = {r['id']: r for r in rows('c/maps.csv')}
        self.assertEqual(len(DIRECTIONS), 6)
        self.assertEqual({(d.resource, d.destination) for d in DIRECTIONS},
                         {(355, '183'), (355, '184'), (356, '057'), (357, '057'),
                          (218, '115'), (254, '059')})
        for route in DIRECTIONS:
            with self.subTest(route=route):
                self.assertIs(direction(route.source, route.resource, route.destination), route)
                self.assertIs(route.write_enabled, False)
                npc, = [n for n in npcs if int(n['id']) == route.resource]
                self.assertEqual((npc['status'], npc['type'], int(npc['zone'])),
                                 ('verified', '51', int(route.source)))
                self.assertEqual((int(npc['x']), int(npc['y'])), route.npc_cell)
                fn = functions[npc['functions']]
                self.assertEqual(int(fn['npc']), route.resource)
                tests = [(int(pc), int(value)) for pc, value in
                         (s.split('=') for s in fn['req'].split(','))]
                ops = [r for r in calls if r['function'] == fn['id']]
                self.assertEqual({o['api'] for o in ops},
                                 {'MoveZone', 'GetHeroLv'} if route.resource == 355 else {'MoveZone'})
                move, = [o for o in ops if o['api'] == 'MoveZone'
                         and o['args'] == f'%cnum,{int(route.destination)},{route.layer}']
                # Nearest preceding comparison only. This is not a control-flow proof.
                self.assertEqual(max((pc, v) for pc, v in tests if pc < int(move['positions']))[1],
                                 route.candidate)
                self.assertEqual(json.loads(maps[route.destination]['layers'])[str(route.layer)],
                                 [list(route.bounds)])
                z = zones[int(route.destination)]
                self.assertEqual((z['min_level'], z['max_level'], z['restriction'], z['item_idx']),
                                 ('1', '1000', '0', '0'))

    def test_no_fallback_or_implicit_reverse(self):
        for args in [('057', 355, '185'), ('057', 355, '115'), ('059', 254, '115'),
                     ('183', 357, '057'), ('184', 356, '057'), ('057', 355.0, '183'),
                     ('57', 355, '183'), ('057', 355, 183), ('057', 283, '111')]:
            with self.assertRaises(ValueError):
                direction(*args)
        with self.assertRaises(FrozenInstanceError):
            DIRECTIONS[0].write_enabled = True


def collision(b):
    return dict(status='active', map=b.world['map'], epoch=b.epoch,
                entry_generation=b.entry_generation, revision=0)


def fixture(d, options=None):
    flow = DialogSession()
    flow.request('synthetic', 7, d.resource)
    # Content is deliberately neutral. No assertion of a real menu path.
    choices = [d.candidate] if options is None else options
    body = bytes((0xa7, 7, 0, len(choices)+1)) + b'\0\0dialog\0'
    body += b''.join(i.to_bytes(2, 'little') + b'example\0' for i in choices)
    flow.receive(npc_dialog(body), d.resource)
    x, y = d.npc_cell
    npc = dict(key='5:7', kind=5, id=7, resource=d.resource, entry_generation=26, cell=[x, y])
    identity = dict(name='fixture', type=1)
    player = dict(**identity, entity_id=29, level=31, hp=100)
    world = dict(map=d.source, player=player, entities={'5:7': npc},
                 pickup_pending={}, combat={'target': None})
    b = SimpleNamespace(world=world, epoch=4, entry_generation=6, loaded=True, ready=True,
                        phase='online', pending=None, inventory_intent=None, dialog_session=flow,
                        client=SimpleNamespace(character=dict(**identity, slot=1), zone=object()),
                        motion_proof=True, motion_attack_tainted=False, width=256, height=256,
                        flags=bytearray(65536), transition=None,
                        latest={0: dict(cell=[x-3, y], target=[x-3, y], position_valid=True)})
    world['map_collision'] = collision(b)
    return b, dict(npc_key='5:7', expected_resource=d.resource, npc_generation=26,
                   revision=1, destination=d.destination)


def arrived(b, d):
    b.epoch += 1
    b.entry_generation += 1
    b.client.zone = object()  # cross-zone reconnection can replace just the zone
    cell = [d.bounds[0], d.bounds[2]]
    b.world = dict(map=d.destination, player=dict(b.world['player'], cell=cell, entity_id=43))
    b.world['map_collision'] = collision(b)
    b.transition = dict(previous_epoch=4, epoch=5, from_map=d.source, to_map=d.destination,
                        cell=cell, completed_ms=1500.875)


class ObservationTests(unittest.TestCase):
    def test_all_six_are_read_only_and_allow_new_zone_identity_on_arrival(self):
        for d in DIRECTIONS:
            with self.subTest(route=d):
                b, args = fixture(d)
                before = deepcopy((b.world, b.latest, vars(b.dialog_session)))
                obs = menu_plan(b, **args)
                self.assertFalse(obs.route.write_enabled)
                self.assertNotIn('fixture', repr(obs))
                self.assertTrue(menu_current(b, obs))
                self.assertFalse(arrival_matches(b, obs))
                self.assertEqual((b.world, b.latest, vars(b.dialog_session)), before)
                arrived(b, d)
                self.assertTrue(arrival_matches(b, obs))
                self.assertFalse(menu_current(b, obs))
                for stamp in (False, None, -1, float('nan'), float('inf')):
                    b.transition['completed_ms'] = stamp
                    self.assertFalse(arrival_matches(b, obs))
                b.transition['completed_ms'] = 1501
                b.transition['cell'] = [d.bounds[1], d.bounds[3]]
                self.assertTrue(arrival_matches(b, obs))
                b.transition['cell'][0] += 1
                self.assertFalse(arrival_matches(b, obs))

    def test_reject_missing_duplicate_option_or_old_selection(self):
        for options in ([], [1], [3], [2, 2], [2, 0]):
            b, args = fixture(DIRECTIONS[0], options)
            with self.assertRaises(ValueError):
                menu_plan(b, **args)
        for patch in (dict(revision=True), dict(revision=2), dict(npc_generation=25),
                      dict(npc_key='5:355'), dict(expected_resource=356), dict(destination='184')):
            b, args = fixture(DIRECTIONS[0])
            with self.assertRaises(ValueError):
                menu_plan(b, **{**args, **patch})

    def test_menu_lifetime_and_synchronization(self):
        for change in (
            lambda b: b.dialog_session.close(),
            lambda b: setattr(b.dialog_session, 'uncertain', True),
            lambda b: b.dialog_session.dialog['items'][1].update(text_encoding_valid=False),
            lambda b: b.dialog_session.dialog['items'][1].update(text='changed'),
            lambda b: b.world['entities']['5:7'].update(entry_generation=27),
            lambda b: b.world['entities']['5:7'].update(cell=[158, 104]),
            lambda b: b.world['entities'].clear(),
            lambda b: b.world['player'].update(level=32),
            lambda b: b.world['player'].update(hp=0),
            lambda b: b.world['combat'].update(target='4:33'),
            lambda b: b.world['map_collision'].update(revision=9),
            lambda b: b.latest[0].update(cell=[100, 90], target=[100, 90]),
            lambda b: b.latest[0].update(position_requires_resync=True),
            lambda b: setattr(b, 'motion_attack_tainted', True),
            lambda b: setattr(b, 'pending', {}),
            lambda b: setattr(b, 'inventory_intent', object()),
            lambda b: setattr(b.client, 'zone', object()),
            lambda b: setattr(b, 'ready', False),
        ):
            b, args = fixture(DIRECTIONS[0])
            obs = menu_plan(b, **args)
            change(b)
            self.assertFalse(menu_current(b, obs))

    def test_matching_coordinates_do_not_prove_transition(self):
        for change in (
            lambda b: setattr(b, 'ready', False),
            lambda b: setattr(b, 'epoch', 6),
            lambda b: setattr(b, 'entry_generation', 9),
            lambda b: b.client.character.update(slot=2),
            lambda b: b.world['map_collision'].update(status='unavailable'),
            lambda b: b.transition.update(previous_epoch=3),
            lambda b: b.transition.update(from_map='059'),
            lambda b: b.transition.pop('completed_ms'),
            lambda b: b.transition.update(cell=[True, 129]),
            lambda b: b.world.update(map='184'),
            lambda b: b.transition.update(to_map='184'),
        ):
            b, args = fixture(DIRECTIONS[0])
            obs = menu_plan(b, **args)
            arrived(b, DIRECTIONS[0])
            change(b)
            self.assertFalse(arrival_matches(b, obs))

class TravelGateTests(unittest.TestCase):
    def test_display_only_receipt_keeps_private_contact_out_of_six_routes(self):
        import hashlib
        from region_travel import PAGES, project_region_menu
        from unittest.mock import patch
        for route in DIRECTIONS:
            ranch = route.resource == 355
            levels = (1, 50, 51, 100, 101) if ranch else (31,)
            for level in levels:
                with self.subTest(route=route, level=level):
                    b, _ = fixture(route, [2, 3, 4] if ranch else [route.candidate])
                    flow = b.dialog_session
                    b.world['player']['level'] = level
                    speaker = b.world['entities']['5:7']
                    flow.travel_binding = ('synthetic', self.guarded(b, 1).contact)
                    before = flow.view()
                    project_region_menu(b, speaker)
                    self.assertEqual(before, flow.view())  # synthetic, unpinned text
                    items = tuple((i['id'], i['text']) for i in flow.dialog['items'])
                    with patch.dict(PAGES[route.resource], {1: hashlib.sha256(repr(items).encode()).hexdigest()}):
                        project_region_menu(b, speaker)
                        expected = None if ranch and level > 100 else dict(
                            level=level, map=route.source, generation=26,
                            choices=[(2 if level <= 50 else 3) if ranch else route.candidate])
                        view = flow.view()
                        self.assertEqual(view['dialog'].pop('region_menu', None), expected)
                        self.assertEqual(view, before)
                        if expected:
                            self.guarded(b, expected['choices'][0], 1)
                        b.world['player']['level'] += 1
                        project_region_menu(b, speaker)
                        self.assertEqual(before, flow.view())
                        b.world['player']['level'] = level
                        speaker['entry_generation'] += 1
                        project_region_menu(b, speaker)
                        self.assertEqual(before, flow.view())

    def guarded(self, b, choice, revision=None):
        from region_travel import prepare_travel
        entity = b.world['entities']['5:7']
        return prepare_travel(b, entity, 26, choice, revision)

    def test_trace_is_bound_before_and_during_send(self):
        import hashlib
        from region_travel import PAGES
        from unittest.mock import patch
        for d in DIRECTIONS:
            with self.subTest(d=d):
                b, _ = fixture(d)
                if d.destination == '184':
                    b.world['player']['level'] = 51
                flow = b.dialog_session
                first = self.guarded(b, 1)
                flow.travel_binding = ('synthetic', first.contact)
                # A plausible ID with a non-original page cannot authorize travel.
                with self.assertRaises(ValueError):
                    self.guarded(b, d.candidate, 1)
                items = tuple((i['id'], i['text']) for i in flow.dialog['items'])
                with patch.dict(PAGES[d.resource], {1: hashlib.sha256(repr(items).encode()).hexdigest()}):
                    ticket = self.guarded(b, d.candidate, 1)
                    self.assertEqual(ticket.observation.route, d)
                    flow.request('once', 7, d.resource, d.candidate, 1)
                    flow.travel_binding = ('once', ticket.contact)
                    self.assertTrue(ticket.current(b, 'once'))
                    self.assertFalse(ticket.current(b, 'twice'))
                    b.world['entities']['5:7']['entry_generation'] += 1
                    self.assertFalse(ticket.current(b, 'once'))
                    b.world['entities']['5:7']['entry_generation'] -= 1
                    b.latest[0]['position_valid'] = False
                    self.assertFalse(ticket.current(b, 'once'))
                    b.latest[0]['position_valid'] = True
                    flow.close()
                    self.assertFalse(ticket.current(b, 'once'))

    def test_prior_menu_generation_position_and_level(self):
        import hashlib
        from region_travel import PAGES
        from unittest.mock import patch
        b, _ = fixture(DIRECTIONS[1])
        flow = b.dialog_session
        items = tuple((i['id'], i['text']) for i in flow.dialog['items'])
        with patch.dict(PAGES[355], {1: hashlib.sha256(repr(items).encode()).hexdigest()}):
            with self.assertRaises(ValueError):
                self.guarded(b, 3, 1)
            flow.travel_binding = ('synthetic', self.guarded(b, 1).contact)
            with self.assertRaisesRegex(ValueError, '等级'):
                self.guarded(b, 3, 1)
            b.world['player']['level'] = 51
            with self.assertRaisesRegex(ValueError, '已变化'):
                self.guarded(b, 3, 1)
            with self.assertRaises(ValueError):
                self.guarded(b, 4, 1)
