"""Synthetic COPY evidence only. Never invoke pg_restore or inspect a deployment."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from . import petledger as p


def sample(level=2, xp=1, prior_xp=0):
    rows=['COPY public.pet_ledger (character_id, version, pet_id, prior, current_state) FROM stdin;']
    pets=[]
    for slot in range(3):
        uid=f'pet{slot}'
        before=dict(id=uid,kind=10+slot,bonus=0,level=1,xp=prior_xp,slot=slot,
                    place='team',hp=20,mp=10,max_hp=20,max_mp=10)
        after=dict(before,level=level,xp=xp)
        pets.append(dict(after,effective_level=level))
        rows.append(f'7\t2\t{uid}\t\\N\t{json.dumps(before)}')
        rows.append(f'7\t4\t{uid}\t{json.dumps(before)}\t{json.dumps(after)}')
    return dict(hero=dict(id='7',level=50),version=4,pets=pets),'\n'.join(rows)+'\n\\.\n'


class TestGrowth(unittest.TestCase):
    def test_copy(self):
        assets,raw=sample()
        pets,groups=p.reconcile(assets,raw,True)
        self.assertEqual(len(pets),3)
        self.assertEqual([row[0] for row in groups['pet1']],[2,4])
        for bad in (raw+raw,raw[:-3],raw.replace('7\t','8\t'),raw.replace('\t4\t','\t5\t'),
                    raw.replace('\t4\t','\t2\t'),raw.replace('"xp": 0','"xp": 1',1),
                    raw.replace('"kind": 10','"kind": 11'),raw.replace('"hp": 20','"hp": 18')):
            with self.assertRaises(AssertionError):
                p.reconcile(assets,bad,True)
        for args in [(3,0),(2,-1),(2,10**6),(2,0,10**6)]:
            with self.assertRaises(AssertionError):
                p.reconcile(*sample(*args),strict=True)

    def test_routes(self):
        for argv in (['audit'],['audit','rc6']):
            with patch('sys.argv',argv),patch.object(p,'audit') as audit:
                p.main()
                audit.assert_called_once_with()
        with patch.object(p,'owned',side_effect=lambda x,**kw:x),patch.object(p,'digest',return_value='a'*64):
            with self.assertRaises(AssertionError):
                p.audit()

    def test_two_hops(self):
        assets,raw=sample()
        run=dict(installation=str(p.LAB/'rc7'),mode='lv50',package=p.PINS['rc7'],system_id='1',rules_digest='r')
        result=dict(level=50,cid='7',version=4)
        inputs=(Path('sample'),Path('restore'),Path('withdrawal'),'a'*64)
        a,b=[(Path(v),dict(sha256=v*64,system_id=v)) for v in ('2','3')]
        with (patch.object(p.checks,'directory'),patch.object(p,'owned'),patch.object(p,'display'),patch('builtins.print'),
              patch.object(p,'digest',return_value=inputs[-1]),patch.object(p.checks,'verify',return_value=result),
              patch.object(p.checks,'read',side_effect=lambda _,name:run if name=='run' else dict(assets=assets)),
              patch.object(p,'backup') as backup,patch.object(p,'extract') as extract):
            backup.side_effect=[a,b,a,b]
            extract.side_effect=[raw,raw,raw,sample(prior_xp=1)[1]]
            p.audit_rc7(*inputs)
            backup.assert_called_with(inputs[2],'restore3','withdraw3','2','r')
            with self.assertRaises(AssertionError):
                p.audit_rc7(*inputs)
            with self.assertRaises(AssertionError):
                p.audit_rc7(*inputs[:3],'b'*64)
            result['version']=3
            with self.assertRaises(AssertionError):
                p.audit_rc7(*inputs)

    def test_marker(self):
        report=dict(source='rc7',target='restore3',package=p.PINS['rc7'],system_id='2',
                    archive='b-20261218T103210Z-0b098593ed057ce0',sha256='a'*64)
        fields={k:v for k,v in report.items() if k!='target'}
        for marker in (dict(fields,sha256='b'*64),dict(fields,archive='../other')):
            with (patch.object(p.checks,'directory'),patch.object(p.checks,'read',side_effect=[report,marker]),
                  patch.object(p.restart,'load',side_effect=RuntimeError('unverified marker')),
                  self.assertRaises(AssertionError)):
                p.backup(Path('evidence'),'rc7','restore3','1','r')

    def test_backup_chain(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            lab=Path(tmp).resolve()
            with patch.object(p,'LAB',lab),patch.object(p.checks,'LAB',lab),patch.object(p.restart,'LAB',lab):
                self.check_hop(lab,'rc7','restore3','1','2')
                self.check_hop(lab,'restore3','withdraw3','2','3')

    def check_hop(self,lab,source,target,old,new):
        def write(path,value):
            path.write_text(json.dumps(value))
            path.chmod(0o600)
        folder=lab/('rehearsal-'+new*8)
        folder.mkdir(mode=0o700)
        archive='b-20261218T103210Z-'+new*16
        path=lab/source/'var/s1/candidate/backups'/archive
        path.mkdir(parents=True,mode=0o700)
        dump=path/'database.dump'
        write(dump,new)
        package=p.PINS['rc7']
        rules=p.linked.revision(1,p.checks.CONTENT)['digest']
        totals=dict(active=0,rules_digest=rules)
        marker=dict(source=source,system_id=new,package=package,archive=archive,sha256=p.digest(dump))
        report=dict(marker,target=target,totals=totals)
        write(folder/'result.json',report)
        write(lab/(target+'-source.json'),marker)
        write(path/'metadata.json',dict(name=archive,database='lrmm_s1_candidate',schema=15,
              software_sha256=p.linked.binary_for(package),manifest=p.checks.CONTENT,
              sha256=marker['sha256'],rules_version=1,rules_digest=rules))
        op=dict(seq=2,local=True,at=2,end=3,action='backup',status='success',dest='',archive=archive)
        before=(totals,{}, {},[])
        closed=(*before[:3],[op,dict(op,seq=3,dest='r1234abcd',action='restore')])
        adopted=(*before[:3],[dict(op,status='pending',archive='',end=0)])
        stages=dict(before=before,drained=before,closed=closed,fallback=closed,adopted=adopted)
        meta=dict(installation=str(lab/source),system_id=old,package=package)
        if source=='rc7':
            with self.assertRaises(AssertionError):
                p.restart.match_withdraw(meta,report,before,stages)
        with patch.object(p.restart,'load',side_effect=lambda folder,key:stages[key]):
            self.assertEqual(p.backup(folder,source,target,old,rules),(dump,marker))
            with self.assertRaises(AssertionError):
                p.backup(folder,source,target,new,rules)
            write(dump,'corrupt')
            with self.assertRaises(AssertionError):
                p.backup(folder,source,target,old,rules)

    def test_pet_bounds(self):
        assets,raw=sample()
        for change in (dict(hp=0),dict(hp=21),dict(mp=-1),dict(slot=4),dict(effective_level=3)):
            with patch.dict(assets['pets'][0],change),self.assertRaises(AssertionError):
                p.reconcile(assets,raw,True)
