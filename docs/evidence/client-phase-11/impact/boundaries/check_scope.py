"""Read one scope.main report offline. Output only public metadata and checked aggregates."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from server.acceptance.client11.scope import catalog
from server.acceptance.client11.boundaries.contracts import contracts

PACKAGE = '06e3cc0a9e160bbb7bb17701ee87aa045ebb68711f556fea06ea37e71320773d'
CONTENT = 'dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa'
PROOF = dict(package=PACKAGE, binary='ffc5d6abff7d4b3b3f08439cfdc920435c58096c3625a377889f0750adfff07a',
             installation='/Users/jun/Documents/lrmm/c11lab/rc7', catalog=CONTENT,
             origin='http://[::1]:18974', schema=15, headless=True)
SETS = dict(A='game/grant:gold game/grant:equipment game/grant:supplies game/quest_start:401 '
              'game/pet_grant:2 game/pet_team guild/create guild/approve party/create party/invite',
            B='guild/apply party/accept')
HINT = re.compile('只|仅|未开放|未支持|不可|不允许|无法|限制|不提供|禁止|最多|需|尚未|暂不|不支持|上限|未学习')


def scripts():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path(catalog.__file__).parent.glob('*.py')}


def sequence(k):
    return ['login','characters/create','characters/select',*SETS[k].split(),
            'logout','login','characters/select','logout']


def check_accounts(before, after, observed):
    assert before.keys() == after.keys() == SETS.keys()
    assert len(observed['accounts']) == 2
    assert after['A']['guild'] and after['A']['guild'] == after['B']['guild']
    ids = set()
    for k, wallet, n, role, account in zip('AB', (1000,0), (6,0), ('leader','member'), observed['accounts']):
        assert after[k]['role'] == role and after[k]['epoch'] > before[k]['epoch']
        data = after[k]['assets']
        assert data == before[k]['assets'] and data['version'] == account['receipts'] == n
        assert {'bag','grants','bound','points','gear','pets','pity','quests'} <= data.keys()
        hero = data['hero']
        assert hero['id'] and hero['id'] not in ids
        ids.add(hero['id'])
        assert hero['cell'] == account['cell'] == [91,110] and hero['map'] == account['map'] == '057'
        assert int(hero['gold']) == int(account['wallet']) == wallet and int(account['bank']) == 0
        assert account['kills'] == account['picks'] == 0 and account['trades'] == []
        if k == 'A':
            pet, = data['pets']
            assert pet['id'] and pet['place'] == 'team' and data['quests']['401'] == 1
            assert data['bag'] and all(data['grants'][x] for x in ('gold','equipment','supplies','pet'))
        else:
            assert not data['pets'] and not data['bag']


def verify(read):
    assert __debug__
    run = read('run')
    assert all(run[key] == value for key,value in PROOF.items())
    assert run['scripts'] == scripts() and run['source'] == contracts()
    assert run['chrome'] and run['system']
    observed = read('observed')
    assert observed['verdict'] is None and observed['counts'] == catalog.COUNTS
    assert sorted(observed['screens']) == sorted(catalog.SCREENS)
    start, end = run['baseline'], observed['after']
    assert start['active'] == 0 and start['schema'] == 15 and start['manifest'] == CONTENT
    assert start['rules_version'] and start['rules_digest']
    assert end == dict(start, characters=start['characters']+2, gold=start['gold']+1000)
    assert start['accounts'] >= 2 and start['bank'] >= 0
    requests = read('requests')
    assert requests.keys() == SETS.keys()
    for k,r in requests.items():
        assert r['sent'] == sequence(k) and r['blocked'] == 0 and r['remaining'] == []
        assert r['reads'].keys() <= {'characters/templates','social/view'}
        assert all(type(n) is int and n > 0 for n in r['reads'].values())
    check_accounts(read('before'), read('after'), observed)
    snaps = {}
    for label, expected in catalog.SCREENS.items():
        snap = snaps[label] = read(label)
        assert (snap['root'],snap['anchor'],snap['role']) == expected
        assert snap['controls'] and all(c['state'] in ('enabled','disabled','hidden') for c in snap['controls'])
        assert snap['hints'] == [i for i,t in enumerate(snap['lines']) if HINT.search(t)]
    rows = [catalog.observe(row, snaps) for row in catalog.rows()]
    assert rows == read('rows')
    return draft(rows, snaps)


def draft(rows, snaps):
    with (catalog.DATA/'matrix/items.tsv').open(encoding='utf8') as f:
        matrix = {r['id']:r for r in csv.DictReader(f,delimiter='\t')}
    out = []
    for row in rows:
        key = row['id']
        if key not in catalog.PATTERNS:
            continue
        m = matrix[key]
        assert m['package'] == PACKAGE
        marks, flags = [], set()
        for obs in row['observations']:
            label = obs['screen']
            hit = dict(obs['matches'], copy=obs['copy'], hints=obs['hints'])
            indices = [k+'='+','.join(map(str,v)) for k,v in hit.items() if v]
            if indices:
                flags.add('核对命中语义')
            if hit['enabled']:
                flags.add('优先核可用控件')
            if not hit['hints']:
                flags.add('部分或全部状态未命中限制提示')
            marks.append(f"{label}({obs['role']},控件{len(snaps[label]['controls'])}) "
                         + (' '.join(indices) or '无关键词命中'))
        out.append(dict(id=key, name=row['name'], policy=row['policy'], cases=row['cases'],
                        original=m['source'], entry=row['entry'], basis=row['static_scope'],
                        code=row['file'], server=row['server'], expected=row['expected'],
                        screens=' / '.join(marks),
                        requests='整场两端各建角一次、登录选角退出两轮。A 六次游戏动作、建会审批、建队邀请，B 申请入会、接受组队。白名单拦截零次',
                        ledger='整场 A/B 游戏回执 6/0，余额 1000/0 GP，银行、击杀、拾取、交易均零',
                        relogin='两端 epoch 上升，资产各自一致，同会会长与会员，结束活跃为零',
                        gap='，'.join(sorted(flags))+ '。未尝试'+row['name']+'，不能证明后端拒绝或该动作零写入',
                        recheck=row['check'], status='待人工复核'))
    assert len(out) == 75
    return out


def unique(pairs):
    obj = dict(pairs)
    assert len(obj) == len(pairs)
    return obj


def load(directory):
    def read(stem):
        path = directory/(stem+'.json')
        assert path.is_file() and not path.is_symlink()
        return json.loads(path.read_bytes(), object_pairs_hook=unique)
    assert directory.is_dir() and not directory.is_symlink()
    return verify(read)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    if not __debug__:
        sys.exit('需要启用断言')
    try:
        result = load(args.directory)
    except Exception as exc:
        trace = exc.__traceback__
        while trace.tb_next and trace.tb_next.tb_frame.f_code.co_filename == __file__:
            trace = trace.tb_next
        sys.exit(f'核验中止，核对器第 {trace.tb_lineno} 行。未输出样本内容')
    writer = csv.DictWriter(sys.stdout,fieldnames=list(result[0]),delimiter='\t',lineterminator='\n')
    writer.writeheader()
    writer.writerows(result)
