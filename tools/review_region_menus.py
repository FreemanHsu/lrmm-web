"""Replay only 9a/9b menu contents into a synthetic session. No network or identity export."""
import json
from pathlib import Path
import sys

from review_client_saves import check
from review_trial_menus import RUNTIME

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests/unit'))
from test_region_travel import fixture
from region_travel import DIRECTIONS, prepare_travel, project_region_menu


EXPECTED = {
    1504: [(355, 1, [2])], 1507: [(356, 1, [2])],
    1523: [(355, 1, [2])], 1526: [(356, 1, [2])],
    326: [(218, 1, [2]), (218, 2, [12,13]), (218, 13, []),
          (218, 1, [2]), (218, 2, [12,13]), (218, 12, [22])],
    328: [(254, 1, [2]), (254, 2, [12])],
}


def records(path, epochs):
    with (path/'standalone-events.ndjson').open('rb') as stream:
        for line in stream:
            if b'npc_session' not in line[:158]:
                continue
            event = json.loads(line)
            if event['epoch'] > max(epochs):
                break
            if event['epoch'] not in epochs or event['type'] != 'npc_session':
                continue
            dialog = event['state']['dialog']
            if not dialog or dialog['resource'] not in (218,254,355,356,357):
                continue
            result = event['result']
            check(result['status'] == 'received' and result['request_id'] == dialog['request_id']
                  and (result['resource'], result['npc']) == (dialog['resource'], dialog['npc']), 'reply')
            yield event['epoch'], result['choice'], dialog


def replay(dialog, prior, level):
    rid = dialog['resource']
    route = next(d for d in DIRECTIONS if d.resource == rid)
    b, _ = fixture(route)
    flow = b.dialog_session
    b.world['player']['level'] = level
    speaker = b.world['entities']['5:7']
    # Reuse the original ordered strings and encoding flags, never the old identity.
    flow.dialog.update({key:dialog[key] for key in ('items','options','text','text_encoding_valid')})
    flow.requests['synthetic']['choice'] = prior
    flow.travel_binding = ('synthetic', prepare_travel(b, speaker, 26, 1, None).contact)
    project_region_menu(b, speaker)
    menu = flow.view()['dialog'].get('region_menu')
    choices = menu['choices'] if menu else []
    for choice in choices:
        prepare_travel(b, speaker, 26, choice, 1)
    speaker['entry_generation'] += 1
    project_region_menu(b, speaker)
    check('region_menu' not in flow.dialog and flow.pending is None, 'stale speaker')
    return choices


def review():
    actual = {key:[] for key in EXPECTED}
    for path, epochs in [(RUNTIME, {1504,1507,1523,1526}), (RUNTIME/'expansion/account/runtime', {326,328})]:
        for epoch, prior, dialog in records(path, epochs):
            rid = dialog['resource']
            actual[epoch].append((rid, prior, replay(dialog, prior, 31)))
            if rid == 355:
                for level, expected in [(50,[2]), (51,[3]), (100,[3]), (101,[])]:
                    check(replay(dialog, prior, level) == expected, 'synthetic level boundary')
    check(actual == EXPECTED, 'historical menu sequence')
    print('12 original replies, 8 additional synthetic levels, 20 speaker changes OK')


if __name__ == '__main__':
    review()
