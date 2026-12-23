import unittest
from .checks import expired, group, invitation, outside, sequence


class Cases(unittest.TestCase):
    def test_group(self):
        self.assertEqual(group('partyexpiry1'),'partyexpiry1')
        for name in ('partyexpiry','partyexpiry0','party1','../partyexpiry2'):
            with self.assertRaises(ValueError):
                group(name)

    def test_deadline(self):
        r={'id':'K','group':'T','from':'A','target':'B','expires':61000}
        self.assertEqual(invitation(r,r,'A','B','T',[],998,1010),'K')
        for other,previous in [(dict(r,target='C'),[]),(r,['K']),(dict(r,expires=59000),[])]:
            with self.assertRaises(AssertionError):
                invitation(other,other,'A','B','T',previous,998,1010)

    def test_real_request(self):
        cmd=dict(action='accept',key='K',request_id='same',party_version=0)
        fields=dict(key='K',deadline=60000,captured=55000,released=60800,elapsed=60801,cmd=cmd,
                    resubmitted=cmd.copy(),status=409,body=dict(code='PARTY_INVITE',committed=False))
        expired(**fields)
        for update in [dict(released=59999),dict(captured=60001),dict(elapsed=59999),
                       dict(resubmitted=dict(cmd,request_id='new')),dict(status=200),
                       dict(body=dict(code='TRADE_STALE',committed=False))]:
            with self.assertRaises(AssertionError):
                expired(**dict(fields,**update))

    def test_no_access(self):
        page=dict(team=False,team_scope='',messages=[],
                  party=dict(id='',leader='',members=[],incoming=[],outgoing=[]))
        outside(page)
        for change in [dict(team=True),dict(team_scope='X'),dict(messages=[dict(channel='team')]),
                       dict(party=dict(page['party'],incoming=[{}]))]:
            with self.assertRaises(AssertionError):
                outside(dict(page,**change))

    def test_no_retry(self):
        steps='create invite cancel invite reject invite accept invite accept leave leave'.split()
        rows=[dict(action=step,actor=who,key=i,status=409 if i==6 else 200,request_id=str(i))
              for i,(step,who) in enumerate(zip(steps,'AAAABABABBA'))]
        sequence(rows)
        with self.assertRaises(AssertionError):
            sequence(rows+[rows[6]])
        rows[8]['key']=rows[6]['key']
        with self.assertRaises(AssertionError):
            sequence(rows)
