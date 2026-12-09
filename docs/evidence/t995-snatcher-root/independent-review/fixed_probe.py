"""T996 snapshot-only offline probes; all file output stays in this directory."""
import sys,tempfile,json,unittest,struct
from pathlib import Path
HERE=Path('/private/tmp/t996-exclusive')
tempfile.tempdir=str(HERE)
sys.dont_write_bytecode=True
sys.path.insert(0,'/Users/jun/Repos/lrmm-web/tests/unit')
import _paths
sys.path.insert(0,str(HERE/'fixed-modules'))
from test_owner_snatcher_session import OwnerSnatcherSessionTests as Base
from client import GameClient
from monster_stun_profiles import profile as stun_profile
from protocol import crypt

findings=[]
class IndependentProbes(Base):
    async def test_history_fireball_id_reused_for_snatcher_after_reset(self):
        obj=self.obj|{'request_id':'earlier-fireball','expected':dict(skill=8,level=5,mp=100)}
        await self.b.cast_fireball(obj)
        await self.alarm(result=3,skill=8)
        self.assertEqual(self.result()['status'],'rejected')
        await self.submit(request_id='intervening-snatcher')
        await self.alarm(result=3)
        self.b.reset_skill_entry() # Same production new-entry cache/history reset.
        self.assertEqual(self.b._fireball_history['request_id'],'earlier-fireball')
        before=len(self.frames)
        with self.assertRaises(ValueError):
            await self.submit(request_id='earlier-fireball')
        self.assertEqual(len(self.frames),before)
        findings.append(dict(case='fireball history to skill5',rejected=True,new_writes=0))

    async def test_history_snatcher_id_reused_for_stun_after_reset(self):
        rows=((1,1,4),(4,6,105),(5,7,75),(6,5,70),(8,5,65))
        await self.receive(b'\x4a\x05'+b''.join(struct.pack('<BBH4x',*r) for r in rows))
        self.b._monster_stun_profile=lambda:stun_profile(6)
        c=self.b.client
        c.send_monster_stun_guarded=lambda *a:GameClient.send_monster_stun_guarded(c,*a)
        await self.submit(request_id='earlier-snatcher')
        await self.alarm(result=3)
        await self.b.cast_fireball(self.obj|{'request_id':'intervening-fireball','expected':dict(skill=8,level=5,mp=100)})
        await self.alarm(result=3,skill=8)
        self.b.reset_skill_entry()
        self.assertEqual(self.b._owner_snatcher_history['request_id'],'earlier-snatcher')
        before=len(self.frames)
        with self.assertRaises(ValueError):
            await self.b.cast_monster_stun(self.obj|{'request_id':'earlier-snatcher','expected':dict(skill=4,level=6,mp=100)})
        self.assertEqual(len(self.frames),before)
        findings.append(dict(case='skill5 history to skill4',rejected=True,new_writes=0))

if __name__=='__main__':
    suite=unittest.TestSuite()
    suite.addTest(IndependentProbes('test_history_fireball_id_reused_for_snatcher_after_reset'))
    suite.addTest(IndependentProbes('test_history_snatcher_id_reused_for_stun_after_reset'))
    with (HERE/'fixed-probe.log').open('w') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    report=dict(tests=result.testsRun,errors=len(result.errors),failures=len(result.failures),findings=findings,network=False,configuration_reads=False,sql=False)
    (HERE/'fixed-probe-result.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    sys.exit(not result.wasSuccessful())
