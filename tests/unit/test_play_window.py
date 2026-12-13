"""A recording can support review, but cannot earn play time by itself."""
import json
import unittest
from tools.report_play_window import report


def row(seconds, **more):
    return dict(kind='performance', stamp=1800000000000 + seconds*1000, navigation=1,
                epoch=12, entry=1, visible=True, stream=1, ready=True, map='057',
                input='pointerdown', id='ignored-private-control', **more)


def run(*events):
    events = [dict(kind='lease'), dict(kind='request', path='login'), *events,
              dict(kind='request', path='logout'), dict(kind='release')]
    return report([dict(r, mono=i) for i, r in enumerate(events)])


class PlayWindow(unittest.TestCase):
    def test_world_expansion_requests_are_counts_only(self):
        paths = ['characters/create', 'npc/starter-reward', 'pets/synthesis/query',
                 'pets/synthesis/execute', 'skills/learn']
        window, = run(row(1), *(dict(kind='request', path=path, body='not-public')
                               for path in paths + ['skills/learn/private']), row(5))
        self.assertEqual(window['page_requests'], dict.fromkeys(paths + ['other'], 1))
        self.assertNotIn('private', json.dumps(window))
        self.assertNotIn('not-public', json.dumps(window))

    def test_entry_wait_does_not_count(self):
        window, = run(row(1) | dict(ready=False), row(450) | dict(visible=False),
                      row(460) | dict(stream=2), row(480) | dict(entry=0))
        self.assertEqual((window['inputs'], window['span_s']), (0, 0))

    def test_long_gap_is_explicit_and_empty_segments_remain(self):
        window, = run(row(1), row(606) | dict(input='keydown', map='003', entry=3))
        self.assertEqual([s['inputs'] for s in window['segments']], [1, 0, 1])
        self.assertEqual(window['gaps'][0]['seconds'], 605)
        self.assertNotIn('ignored-private', json.dumps(window))
        self.assertNotIn('passed', window)

    def test_review_deductions_keep_overlapping_gaps_separate(self):
        window, = run(row(1), row(3) | dict(input=None, ready=False),
                      row(8) | dict(input=None, visible=False),
                      row(9.75) | dict(input=None), row(61), row(64))
        self.assertEqual(window['deductions'], dict(input_gap_s=60, unavailable_s=6.75))
        self.assertNotIn('accepted', window)

    def test_no_stitching_logins(self):
        a, b = run(row(0), dict(kind='request', path='logout'), row(80),
                   dict(kind='request', path='login'), row(100), row(137))
        self.assertEqual([a['span_s'], b['span_s']], [0, 37])
        self.assertTrue(a['exit_requested'])

    def test_refresh_changes_and_clock_order(self):
        window, = run(row(1), row(4) | dict(input=None, seq=0, dom=78, p95=18.34),
                      dict(kind='reload'), row(11) | dict(navigation=2),
                      row(7) | dict(visible=False, input=None, event='pagehide'))
        self.assertEqual(window['reloads'], 1)
        self.assertEqual(window['changes'][-1]['navigation_changed'], True)
        self.assertFalse(window['changes'][1]['visible'])
        self.assertEqual(window['segments'][0]['metrics']['p95']['peak'], 18.34)
        self.assertEqual(window['inputs'], 2)

    def test_exclude_secondary_events_and_disconnect(self):
        window, = run(row(1), row(3) | dict(input='change'), row(4) | dict(input='drop'),
                      row(6) | dict(id='live-disconnect'))
        self.assertEqual(window['inputs'], 1)

    def test_request_allowlist_does_not_claim_receipts(self):
        window, = run(row(1), dict(kind='request', path='attack'),
                      dict(kind='request', path='skill/self-effect'),
                      dict(kind='request', path='storage/item'),
                      dict(kind='request', path='storage/item'),
                      dict(kind='request', path='private-name'), row(2))
        self.assertEqual(window['page_requests'], {'attack': 1, 'skill/self-effect': 1,
                                                    'storage/item': 2, 'other': 1})
        self.assertNotIn('private-name', json.dumps(window))

    def test_transition_requires_new_ready_frame(self):
        base = dict(input=None, event='state', phase='ready', collision='active')
        before = row(1) | base
        wait = row(2) | base | dict(phase='transitioning', ready=False)
        after = row(3) | base | dict(map='003', entry=2)
        valid, = run(before, wait, wait | dict(stamp=wait['stamp']+50), after)
        edge, = valid['transitions']
        self.assertEqual((edge['source'], edge['destination'], edge['ready_frame_ms']), ('057','003',1000))
        for changes in (dict(entry=1), dict(map='057'), dict(navigation=3),
                        dict(visible=False), dict(collision='invalid'), dict(phase='reconnecting')):
            invalid, = run(before, wait, after | changes)
            self.assertIsNone(invalid['transitions'][0]['ready_frame_ms'])

    def test_online_can_follow_scene_ready_before_frame(self):
        base = dict(input=None, event='state', phase='online', collision='active')
        before = row(1) | base
        wait = row(2) | base | dict(phase='transitioning', ready=False)
        after = row(3) | base | dict(map='003', entry=2)
        loading = after | dict(ready=False)
        incomplete, = run(before, wait, loading)
        self.assertIsNone(incomplete['transitions'][0]['ready_frame_ms'])
        complete, = run(before, wait, loading, after | dict(stamp=after['stamp']+50))
        self.assertEqual(complete['transitions'][0]['ready_frame_ms'], 1050)

    def test_missing_clock_and_mixed_leases(self):
        window, = run(row(1), row(12) | dict(stamp=None))
        self.assertEqual(window['span_s'], 0)
        with self.assertRaises(ValueError):
            run(dict(kind='release'), dict(kind='lease'))
        with self.assertRaises(ValueError):
            report([dict(kind='lease', mono=10), dict(kind='release', mono=5)])
