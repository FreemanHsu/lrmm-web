"""Four extra offline session boundaries; actual dispatcher + fake transport fixture.
No browser, network, SQL, credentials, or running service. No product writes.
"""
import asyncio
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,'/Users/jun/Repos/lrmm-web/tests/unit')
from test_owner_snatcher_session import OwnerSnatcherSessionTests as Fixture

async def exercise(name, fn):
    t=Fixture('test_full_hp_three_proofs_and_no_synthetic_healing')
    await t.asyncSetUp()
    try:
        await fn(t)
        return name
    finally:
        await t.asyncTearDown()

async def distant_target(t):
    await t.move_target([255,255])
    t.obj['expected']['target_motion_revision']=t.entity()['motion_revision']
    await t.submit()
    assert len(t.frames)==1
    assert max(abs(a-b) for a,b in zip(t.cell,[255,255]))>8

async def identical_queued(t):
    lock,task=await t.queued()
    await t.stop_monster()
    lock.release();await task
    assert not t.frames and t.result()['status']=='unconfirmed'

async def refusal(t):
    await t.move_target()
    t.obj['expected']['target_motion_revision']=t.entity()['motion_revision']
    await t.submit();await t.alarm(result=t.probe_code)
    assert t.result()['status']=='rejected' and len(t.frames)==1
    assert not t.result()['mp_observed'] and not t.result()['success_observed']

async def static_entry(t):
    await t.receive(t.spawn_packet)
    t.obj['target']={k:t.entity()[k] for k in ('key','resource','entry_generation')}
    t.obj['expected']['target_motion_revision']=0
    assert 'target' not in t.entity() and 'deadline' not in t.entity()
    await t.submit();assert len(t.frames)==1

async def invalid_http(t):
    expected=dict(t.obj['expected'])
    for value in (True,None,1.0,-1,9007199254740992):
        t.obj['expected']=expected|{'target_motion_revision':value}
        try: await t.submit()
        except ValueError: pass
        else: raise AssertionError('Bad revision accepted')
    t.obj['expected']={k:v for k,v in expected.items() if k!='target_motion_revision'}
    try: await t.submit()
    except ValueError: pass
    else: raise AssertionError('Missing revision accepted')
    assert not t.frames

async def main():
    passed=[]
    for name,fn in [('reported_C_near_T_far_writes_once',distant_target),('identical78_while_queued_revokes_zero_write',identical_queued),('static6A_no_T_still_writes_once',static_entry),('bad_or_missing_HTTP_revision_zero_write',invalid_http)]:
        passed.append(await exercise(name,fn))
    for code in (3,5,7,8):
        async def check(t,code=code):
            t.probe_code=code
            await refusal(t)
        passed.append(await exercise('moving_candidate_result_'+str(code)+'_rejected_one_write',check))
    result={'passed':passed,'count':len(passed),'offline_only':True}
    Path('/private/tmp/t1003-exclusive/implementation-probe-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

asyncio.run(main())
