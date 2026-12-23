"""Offline contracts shared between the isolated restart and the withdrawal review."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from ..lab import BASE, CONTENT, LAB, PINS, ROOT, owned
from ..progression.verify import verify
from server.acceptance.v010.web_audit import web_audit

OUTPUT = ROOT/'var/client11'
HEX = re.compile('[a-f0-9]{64}')
EVENTS = ('activity','levels','network','events')
COMMON = ('run','confirmed','initial','final','result')


def group_name(name):
    assert re.fullmatch('[a-z][a-z0-9-]*',name) and not re.fullmatch('high[0-9]+|perf|source',name)


def restore_name(name):
    assert name in PINS and re.fullmatch(r'restore[1-9][0-9]*',name)


def directory(folder, parent, prefix):
    assert folder.parent==parent and re.fullmatch(prefix+r'-[a-z0-9_]{8}',folder.name)
    return owned(folder,directory=True,private=True)


def read(folder, stem):
    return json.loads(owned(folder/(stem+'.json'),private=True).read_bytes())


def fingerprint(key):
    return sha256(key.encode()).hexdigest()


def verified_run(folder, restored):
    directory(folder,OUTPUT,'progression')
    files = COMMON
    if restored:
        files += ('restore','party','connection','duration','waits')
        for stem in EVENTS:
            owned(folder/(stem+'.jsonl'),private=True)
    for stem in files:
        owned(folder/(stem+'.json'),private=True)
    assert not os.path.lexists(folder/'stopped.json')
    result = verify(folder)
    # JSON normalizes integer quest keys to strings. Recompute the clock before comparison.
    assert json.loads(json.dumps(result,allow_nan=False))==read(folder,'result')
    assert result['mode']==('restored' if restored else 'seed')
    assert result['logins']==1
    if restored:
        assert result['wall']>=result['active']>=7200
    return result


def provenance(site, folder):
    restore_name(site.root.name)
    assert site.root==LAB/site.root.name
    result = verified_run(folder,True)
    meta = read(folder,'run')
    assert read(folder,'confirmed')==dict(site.proof,system_id=site.system_id)
    assert all(meta[k]==v for k,v in site.proof.items())
    assert site.system_id==meta['system_id'] and meta['rules_digest']==site.baseline['rules_digest']
    prior = read(folder,'restore')
    assert re.fullmatch('rc[1-9][0-9]*',prior['source']) and prior['source'] in PINS
    assert prior['package']==PINS[prior['source']]==PINS[site.root.name]==meta['package']
    assert prior['system_id']==site.system_id!=prior['source_system_id']
    seed = OUTPUT/prior['prior']
    verified_run(seed,False)
    from ..progression.main import restore_source
    assert restore_source(site,seed)==prior
    final = read(folder,'final')
    hero = final['assets']['hero']
    assert final['epoch']==result['epoch'] and result['cid']==hero['id']
    assert result['version']==final['assets']['version']
    assert re.fullmatch('[1-9][0-9]{0,18}',hero['id'])
    return result,final


def query(cid, request=None):
    # Never interpolate actor names, account identifiers, cookies, or unvalidated request text.
    assert isinstance(cid,str) and re.fullmatch('[1-9][0-9]{0,18}',cid)
    literal = 'NULL'
    if request is not None:
        assert re.fullmatch('[a-zA-Z0-9_-]{1,80}',request)
        literal = "'"+request+"'"
    return f"""SELECT json_build_object(
      'owner', encode(sha256(convert_to(c.account,'UTF8')),'hex'),
      'epoch', l.epoch, 'released', l.expires_at IS NULL,
      'busy', (SELECT count(*) FROM login_leases WHERE expires_at IS NOT NULL),
      'auto', a.state->'auto', 'version', a.state->'version',
      'unchanged',encode(sha256(convert_to((a.state-ARRAY['version','auto'])::text,'UTF8')),'hex'),
      'games',(SELECT count(*) FROM receipts WHERE character_id=c.id AND kind='game'),
      'receipt',(SELECT json_build_object('version',version,'epoch',epoch,'result',result,
                 'request_sha256',encode(sha256(convert_to(request_id,'UTF8')),'hex'))
                 FROM receipts WHERE account=c.account AND character_id=c.id AND kind='game'
                 AND request_id={literal}),
      'saved',(SELECT version FROM receipts WHERE account=c.account AND epoch=l.epoch
               AND kind='logout'))
      FROM characters c JOIN login_leases l USING(account)
      JOIN character_assets a ON a.character_id=c.id WHERE c.id={cid} AND NOT l.disabled"""


def check_row(row, actor, player, epoch, request, initial, saved):
    assert row['owner']==fingerprint(player) and row['released'] is True and row['busy']==0
    assert row['epoch']==epoch and type(row['auto']) is bool and HEX.fullmatch(row['unchanged'])
    issued = request is not None
    assert row['version']==actor['version']+int(issued)
    assert type(row['saved']) is int and row['saved']>0
    if saved is not None:
        assert row['saved']==saved
    if issued:
        assert row['unchanged']==initial['unchanged'] and row['auto'] is not initial['auto']
        assert row['games']==initial['games']+1
        assert row['receipt']==dict(version=row['version'],epoch=actor['epoch']+1,result=message(row['auto']),
                                     request_sha256=fingerprint(request))
    else:
        assert row['receipt'] is None


def message(enabled):
    assert type(enabled) is bool
    return '自动拾取已开启' if enabled else '自动拾取已关闭'


def verify_projection(before, after):
    assert before['actor']==after['actor'] and before['rules']==after['rules']
    left,right = before['fields'],after['fields']
    assert set(left)==set(right)==set(web_audit.FIELDS)
    assert {k for k in left if left[k]!=right[k]}=={'auto','version'}


def check_action(snapshot, current, payload, ack):
    assert payload['action']=='auto' and payload['epoch']==snapshot['epoch']==current['epoch']
    assert payload['entry_generation']==snapshot['entry_generation']==current['entry_generation']
    old,new = (s['world']['game'] for s in (snapshot,current))
    assert payload['asset_version']==old['version'] and old['auto'] is not new['auto']
    rid = payload['request_id']
    assert re.fullmatch('[a-zA-Z0-9_-]{1,80}',rid)
    assert ack==dict(request_id=rid,version=old['version']+1,result=message(new['auto']))
    assert ack['version']==new['version'] and current['last_event_id']>snapshot['last_event_id']
    receipt, = [r for r in current['receipts'] if r['request_id']==rid]
    assert receipt['character_id']==snapshot['world']['player']['id'] and receipt['kind']=='game'
    assert all(receipt[k]==v for k,v in ack.items())
    return rid


def changed(before, after, allowed):
    assert set(before)==set(after)
    assert {key for key in before if before[key]!=after[key]}==allowed


def difference(before, after, *, increment):
    # Audit hashes only game receipts. Extra covers all receipts, including select/logout.
    (s,a,e,o),(t,b,f,p) = before,after
    assert s==t and s['active']==0 and o==p
    changed(a['hashes'],b['hashes'],{'character_assets','receipts'} if increment else set())
    changed(e,f,{'receipts','login_leases'})
    assert f['receipts']['count']==e['receipts']['count']+(3 if increment else 2)
    assert f['login_leases']['count']==e['login_leases']['count']


def stopped(root):
    profile = root/'var/s1/candidate'
    for path in (profile/'server.pid',profile/'data/postmaster.pid',profile/'socket/.s.PGSQL.55437',
                 profile/'network.json'):
        assert not os.path.lexists(path)


def gate():
    if not __debug__ or ROOT!=Path('/Users/jun/.codex/worktrees/client-11/lrmm-web') or Path.cwd()!=ROOT:
        raise SystemExit('Expected the client-11 worktree and assertions')
    os.umask(0o077)
