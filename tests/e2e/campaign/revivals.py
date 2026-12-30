"""Read only the two S6 characters' fees and concurrent kill credits."""
import json
import os
import re
import subprocess

from tests.integration import audit


def query(ids):
    assert len(ids)==2 and len(set(ids))==2
    assert all(type(i) is str and re.fullmatch(r'[1-9][0-9]{0,18}',i) for i in ids)
    return """
    SELECT json_build_object('id',c.id::text,
      'fees',COALESCE((SELECT json_agg(json_build_object(
        'version',r.version,'fee',r.fee,'wallet_before',r.wallet_before,'wallet_after',r.wallet_after)
        ORDER BY r.version) FROM revival_ledger r WHERE r.character_id=c.id),'[]'),
      'kills',COALESCE((SELECT json_agg(json_build_array(k.version,k.gain) ORDER BY k.version)
        FROM (SELECT version,SUM(gp-forfeit_gp) AS gain FROM kill_settlements
          WHERE character_id=c.id GROUP BY version) k),'[]'))
    FROM characters c
    WHERE current_database()='lrmm_s1_e2e' AND c.id IN (%s) ORDER BY c.id
    """ % ','.join(ids)


def read(ids):
    sql=query(ids)
    env={k:v for k,v in os.environ.items() if not k.startswith('PG')}
    env['PGOPTIONS']='-c default_transaction_read_only=on'
    result=subprocess.run(['psql','-XAt','-v','ON_ERROR_STOP=1','-w','-h',str(audit.SOCKET),
        '-U','lrmm_s1','-p','55447','-d','lrmm_s1_e2e','-c',sql],
        env=env,check=True,text=True,capture_output=True,timeout=30)
    rows=[json.loads(line) for line in result.stdout.splitlines()]
    assert len(rows)==2 and {r['id'] for r in rows}==set(ids)
    return {r['id']:r for r in rows}


def verify_revivals(r,observed,book):
    """The fee applies after all same-version credits, even at net zero."""
    assert type(r['id']) is str and r['id']==book['id'] and re.fullmatch(r'[1-9][0-9]{0,18}',r['id'])
    assert all(type(n) is int and n>0 and type(g) is int for n,g in book['kills'])
    credits=dict(book['kills'])
    assert len(credits)==len(book['kills']) and all(g>=0 for g in credits.values())
    messages={}
    amounts={}
    for version,result in r['operations']:
        assert type(version) is int and version>0 and type(result) is str
        if '已在马吉利塔复活' in result:
            assert version not in messages
            messages[version]=result
        earned=re.findall(r'获得 \d+ 经验，宠物合计 \d+，(\d+) GP',result)
        if earned:amounts[version]=sum(map(int,earned))
    assert credits==amounts
    fees=book['fees']
    for row in fees:
        assert all(type(row[k]) is int and row[k]>=0 for k in ('version','fee','wallet_before','wallet_after'))
    for event in observed:
        assert all(type(event[k]) is int and event[k]>=0 for k in ('version','fee','gold'))
        for k in ('seat','xp','rest_version','fare_version'):
            if k in event:assert type(event[k]) is int and event[k]>=0
    for row in r['gp']:
        assert type(row['version']) is int and row['version']>0
        for k in ('balance_before','balance_after','delta'):
            if k in row:assert type(row[k]) is int
    versions=[row['version'] for row in fees]
    assert versions==sorted(messages)==[event['version'] for event in observed]
    gp={row['version']:row for row in r['gp']}
    assert len(gp)==len(r['gp'])
    charged=set()
    for row,event in zip(fees,observed):
        v,fee,before,after=(row[k] for k in ('version','fee','wallet_before','wallet_after'))
        result=messages[v]
        assert event['result']==result and f'已在马吉利塔复活，支付 {fee} GP，经验、物品与宠物保留' in result
        assert event['gold']==after and event['fee']==fee
        if 'rest_version' in event:
            # Validate the second visible line at the actual revival version.
            # The single newer receipt must be a financially inert rest toggle.
            rest=event['rest_version']
            assert event['seat']==0 and event['origin']==event['dest']=='025'
            assert 'resume' not in event and 'fare_version' not in event and rest==v+1
            assert [text for n,text in r['operations'] if n==rest]==['开始休息']
            for table in ('gp','items','pets','pet_progress','techniques','adventure','trades'):
                assert all(type(e['version']) is int and e['version']!=rest for e in r[table]),(table,rest)
            assert all(type(n) is int and n!=rest for n,_ in r['rewards'])
            xp=sum(int(x) for n,text in r['operations'] if n<=v for x in re.findall(r'获得 (\d+) 经验',text))
            xp+=sum({'quest:138':600,'quest:139':8000}.get(k,0) for n,k in r['rewards'] if n<=v)
            assert event['xp']==xp
        prior=max((version for version in gp if version<v),default=None)
        wallet=gp[prior]['balance_after'] if prior is not None else 0
        assert before==wallet+credits.get(v,0)
        assert fee==min(30,before//2) and before-fee==after
        if after==wallet:
            assert v not in gp
        else:
            assert v in gp,('missing revival GP change',v)
            change=gp[v]
            assert change['reason']=='revival' and change['delta']==after-wallet
            assert (change['balance_before'],change['balance_after'])==(wallet,after)
            charged.add(v)
    assert charged=={v for v,row in gp.items() if row['reason']=='revival'}
