from copy import deepcopy
from unittest import TestCase

from .checks import analyze, same_machine, EXPECTED, FILES, MAP


def sample():
    cold=dict(nav=dict(type='navigate',response=10,dom=20,load=25,decoded=900,transferred=1200),
              marks=dict(lobby=40,select=50,usable=80,center=90),events=[],active=True,colors=650,
              world=dict(EXPECTED,player='12',entry='1'),
              resources=[dict(path=MAP+name,status=200,start=52,end=70,decoded=65536,
                              transferred=65836,delivery='') for name in FILES])
    hot=deepcopy(cold)
    hot['nav']['type']='reload'
    hot['marks']=dict(usable=71,center=76)
    for r in hot['resources'][:3]:
        r.update(transferred=0,delivery='cache')
    return dict(cold=cold,hot=hot,process_ms=dict(launch=9,before_navigation=19,observed_usable=106),
                login=1,select=1,logout=1,clean=True,restored=True,errors=[],streams=dict(cold=2,hot=1))


class Cache(TestCase):
    def test_complete(self):
        result=analyze(sample())
        self.assertEqual(result['review'],[])
        self.assertEqual(result['selected_to_usable_ms'],30)
        self.assertEqual(result['hot']['zero_transfer'],list(FILES[:3]))
        self.assertEqual(result['hot']['map_bytes'],65836)

    def test_empty_cache_is_not_assumed(self):
        data=sample()
        for r in data['hot']['resources']:
            r['transferred']=400
        data['hot']['events'].append(dict(active=False))
        self.assertEqual(len(analyze(data)['review']),2)

    def test_no_store_and_stale(self):
        for key,value in [('transferred',0),('decoded',1),('end',1000),('status',404)]:
            data=sample()
            data['hot']['resources'][-1][key]=value
            with self.assertRaises(AssertionError):
                analyze(data)
        for key in ('entry','player','cell','map','pets','peers','layer'):
            data=sample()
            data['hot']['world'][key]='9'
            with self.assertRaises(AssertionError):
                analyze(data)

    def test_login_and_cleanup(self):
        for key,value in [('clean',False),('login',2),('select',2),('logout',0),('errors',['error']),('restored',False)]:
            with self.assertRaises(AssertionError):
                analyze(dict(sample(),**{key:value}))

    def test_identity(self):
        a=dict(host='local',chrome='1',platform='test',viewport={},screen={},args=[],scripts={},
               origin='loopback',catalog='fixture',schema=15,rules='same')
        same_machine(a,dict(a))
        for k in a:
            with self.assertRaises(AssertionError):
                same_machine(a,dict(a,**{k:None}))
