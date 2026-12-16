"""Verify terminal direction replies from pinned S0-D sources without running Lua."""
import csv
from hashlib import sha256
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'gateway'))
sys.path.insert(0, str(ROOT/'research/s0/d'))
from scan import DIR, debug
from dialogs import DialogSession
from npc import npc_dialog
from npc_policy import INQUIRIES, INQUIRY_ROUTES, inquiry_choices, inquiry_route


# Source, line, speaker, request, expected route. No original text in reports.
CASES = (
    ('D118', 12, 266, 1, 'odin'),
    ('D119', 11, 270, 1, 'shira'),
    ('D115', 28, 259, 1, 'heri'),
    ('D115', 35, 259, 1, 'manpis'),
    ('D115', 53, 259, 1, 'elder'),
    ('D115', 58, 259, 3, 'odin'),
    ('D125', 15, 319, 1, 'gordon'),
    ('D125', 20, 319, 2, 'shira'),
    ('D113', 12, 224, 1, 'shira'),
    ('D120', 20, 286, 1, 'preda'),
    ('D123', 7, 314, 1, 'elder'),
)


def source(script, resource, registry):
    path = f'{DIR}/任务quest_{resource}.lua'
    row = registry[script]
    if (row['source'] != 'SNAP:'+path or row['status'] != 'verified'
            or row['format'] != 'source' or INQUIRIES[resource][1] != script+'.1'):
        raise ValueError('Unverified original source')
    raw = debug('cat '+path)
    if len(raw) != int(row['bytes']) or sha256(raw).hexdigest() != row['sha256']:
        raise ValueError('Original source changed')
    return raw.decode('gb18030').splitlines()


def reply(resource, choice, text):
    (zone,x,y), _, _, menus = INQUIRIES[resource]
    npc = dict(id=6,resource=resource,entry_generation=29,cell=[x,y])
    flow = DialogSession()

    def receive(request, step, title, options):
        revision = None if step == 1 else flow.revision
        _, send = flow.request(request,6,resource,step,revision)
        if not send:
            raise ValueError('Duplicate request in synthetic dialog')
        flow.inquiry_speaker = (request,29)
        entries = [(0,title),*options]
        body = bytes([0xa7,6,0,len(entries)]) + b''.join(
            key.to_bytes(2,'little')+label.encode('gb18030')+b'\0' for key,label in entries)
        flow.receive(npc_dialog(body),resource)

    if choice != 1:
        receive('first',1,'离线首轮',menus[0])
        if choice not in inquiry_choices(flow,npc):
            raise ValueError('Unavailable question')
    receive('terminal',choice,text,[])
    destination = inquiry_route(flow,npc,dict(map=zone))
    if inquiry_choices(flow,npc):
        raise ValueError('A route cannot grant a dialog option')
    return destination


def reviewed():
    with (ROOT/'research/s0/d/scripts.tsv').open(encoding='utf8') as f:
        registry = {row['id']:row for row in csv.DictReader(f,delimiter='\t')}
    scripts, results, seen = {}, [], set()
    for script, line, rid, step, destination in CASES:
        if script not in scripts:
            scripts[script] = source(script,rid,registry)
        lines = scripts[script]
        match = re.fullmatch('return 1,0,"([^"]+)"',lines[line-1].strip())
        branches = re.findall(r'\breq\s*==\s*(\d+)', '\n'.join(lines[:line-1]))
        if not match or not branches or int(branches[-1]) != step:
            raise ValueError(f'Unexpected branch in {script} at {line}')
        text = match[1]
        if reply(rid,step,text) != destination or reply(rid,step,text+' ') is not None:
            raise ValueError(f'Unmatched direction in {script} at {line}')
        seen.add((rid,step,sha256(text.encode('utf8')).hexdigest()))
        results.append((rid,text,destination))
    if len(seen) != len(CASES) or seen != set(INQUIRY_ROUTES):
        raise ValueError('Unexpected direction coverage')
    return results


if __name__ == '__main__':
    rows = reviewed()
    print(f'{len(rows)} original clues and {len(rows)} altered replies verified offline')
