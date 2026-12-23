"""Offline invariants. No browser, service or account initialization."""
import unittest

from .checks import fresh, roster, guild_guard, reject, prefix, check_writes, group_name, transition, reply_fields


class Checks(unittest.TestCase):
    def test_fresh(self):
        rows={k:['c11_'+k,'dummy'] for k in 'ABC'}
        fresh('relations',rows)
        for g,players in [('social',rows),('relations',dict(rows,C=rows['A'])),('relations',dict(rows,D=rows['A']))]:
            with self.assertRaises((AssertionError,ValueError)):
                fresh(g,players)

    def test_reservation(self):
        a=dict(id='1',online=True,map='057',hp=15,max_hp=16,mp=1,max_mp=7)
        b=dict(id='2',online=False,until=90,cell=[0,0])
        group=dict(id='t',leader='1',members=[a,b])
        view=dict(team=True,team_scope='new',party=group)
        self.assertEqual(roster(view,['1','2'],'1',['2']),'t')
        for field,value in [('hp',1),('cell',[1,2]),('map','057'),('online',True),('until',0)]:
            with self.assertRaises(AssertionError):
                roster(dict(view,party=dict(group,members=[a,dict(b,**{field:value})])),['1','2'],'1',['2'])
        roster(dict(team=False,team_scope='',party=dict(id='',leader='',members=[])),[],'')

    def test_groups(self):
        for valid in ('relations','relations2','relations12'):
            self.assertEqual(group_name(valid),valid)
        for bad in ('relations0','relations1','relations02','social','relations/2','relations2x'):
            with self.assertRaises(ValueError):
                group_name(bad)

    def test_party_transition(self):
        before=dict(party=dict(id='X',version=1))
        transition(dict(party=dict(id='X',version=2)),before)
        for key,v in [('X',1),('X',0),('Y',2)]:
            with self.assertRaises(AssertionError):
                transition(dict(party=dict(id=key,version=v)),before)

    def test_reply_diagnostics(self):
        fields=reply_fields('one',409,dict(code='PARTY_STALE',committed=False,text='secret'))
        self.assertEqual(fields,dict(request_id='one',received_id=None,
                                     status=409,code='PARTY_STALE',committed=False))
        self.assertEqual(reply_fields('two',200,dict(request_id='two'))['received_id'],'two')

    def test_guard(self):
        ids=['1','2','3']
        members=[dict(id=uid,role='leader' if uid=='2' else 'member',online=True) for uid in ids]
        g=dict(name='新组',id='our',members=members,version=5,invited=[],applicants=[])
        self.assertEqual(guild_guard(g,'our','新组',ids,'2'),5)
        for change in [dict(name='旧组'),dict(id='other'),dict(invited=[{}]),dict(applicants=[{}]),
                       dict(members=members[:2]),dict(members=members[:2]+[dict(members[2],id='4')]),
                       dict(members=[dict(members[0],role='leader'),*members[1:]])]:
            with self.assertRaises(AssertionError):
                guild_guard(dict(g,**change),'our','新组',ids,'2')

    def test_rejections(self):
        for code,status in [('STALE_GUILD',409),('SOCIAL_STATE',409),('SOCIAL_DENIED',403)]:
            reject(status,dict(code=code,committed=False),code)
            for k,v in [('code','RATE_LIMITED'),('committed',True)]:
                with self.assertRaises(AssertionError):
                    reject(status,dict(dict(code=code,committed=False),**{k:v}),code)

    def test_prefix(self):
        prefix(['9','11'],['8','9','11'])
        for bad in [['9','11'],['9','9','11'],['10','9','11'],['8','11','9']]:
            with self.assertRaises(AssertionError):
                prefix(['9','11'],bad)

    def test_receipts(self):
        check_writes(['a','b'],['b','a'])
        for req,res in [(['a','a'],['a','a']),(['a','b'],['a']),(['a'],['a','a'])]:
            with self.assertRaises(AssertionError):
                check_writes(req,res)
