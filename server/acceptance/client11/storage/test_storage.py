"""Offline validation of fixture boundaries and restore provenance."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from server.acceptance.client11 import fixture
from . import main


class StorageTest(unittest.TestCase):
    def test_storage_render_is_exclusive(self):
        site=SimpleNamespace(root=main.ROOT,profile=main.ROOT/'mock',system_id='222')
        for perf,storage in ((True,False),(False,False),(False,True)):
            rendered=fixture.render(site,perf,storage=storage)
            self.assertEqual('i<78' in rendered,storage)
            self.assertEqual('5980,5981,5982' in rendered,storage)
            self.assertIn("system_identifier::text FROM pg_control_system())='222'",rendered)
            self.assertIn("NOT EXISTS(SELECT FROM login_leases WHERE expires_at>now())",rendered)
            self.assertNotIn('"lrmm_s1_e2e"',rendered)
        with self.assertRaises(AssertionError):
            fixture.render(site,True,storage=True)

    def test_storage_group_is_exclusive(self):
        site=Mock()
        with self.assertRaises(AssertionError):
            fixture.high_accounts(site,'high7')
        with self.assertRaises(AssertionError):
            fixture.high_accounts(site,'high6',storage=True)
        site.players.assert_not_called()

    def test_fixture_slots(self):
        roster=[dict(id=str(i),place='vault',slot=i,kind=(2,85)[i%2],bound=True,hp=1,
                     max_hp=1,mp=2,max_mp=2,gear={'kind':0}) for i in range(78)]
        roster.extend(dict(id='team'+str(i),place='team',slot=i) for i in range(3))
        assert main.loadout(list(reversed(roster)))==[str(i) for i in range(78)]
        for key,value in [('kind',85),('hp',0),('bound',False),('slot',1),('id','1')]:
            with self.assertRaises(AssertionError):
                main.loadout([dict(roster[0],**{key:value}),*roster[1:]])

    def test_set_and_belt_availability(self):
        market=json.loads((main.ROOT/'server/content/v010.json').read_text())['catalog']['market']
        shelf,=[v for v in market['shelves'] if v['kind']==1330]
        assert shelf['slot']==5 and shelf['price']=='100' and 160*int(shelf['price'])<25000
        assert market['items']['1330']['limit']==1
        s=market['sets']['garnet']
        assert s['pieces']==3 and s['stats']==[0,5,0,2,0,0]
        gear=[market['gear'][str(i)] for i in (5980,5981,5982)]
        assert all(x['set']=='garnet' and x['level']<=70 and x['template']==-1 for x in gear)
        assert [x+y for x,y in zip(gear[2]['stats'],s['stats'])][:4]==[0,8,11,6]
        assert market['items']['230']['sell']=='5'

    def test_restore_chain(self):
        root=main.LAB
        site=SimpleNamespace(root=root/'withdraw1',system_id='3',proof=dict(binary='binary',package='sample'))
        run=dict(installation=str(root/'rc3'),rules='rules',package='sample',system_id='1')
        archive='b-20261217T120000Z-'+'a'*16
        markers={name+'-source.json':dict(system_id=sid,source=src,archive=archive,
                                          package='sample',sha256='dump')
                 for name,sid,src in [('withdraw1','3','restore1'),('restore1','2','rc3')]}
        markers['metadata.json']=dict(name=archive,database='lrmm_s1_candidate',software_sha256='binary',
                                     sha256='dump',rules_digest='rules')
        def owned(path,**kwargs):
            if path.name=='cluster.id':
                install=path.parents[3]
                m=Mock()
                m.read_text.return_value=str(install)+' '+{'rc3':'1','restore1':'2'}[install.name]
                return m
            return path
        with patch.dict(main.PINS,dict(rc3='sample',restore1='sample',withdraw1='sample')), \
             patch.object(main,'read',side_effect=lambda p:markers[p.name]), \
             patch.object(main,'owned',side_effect=owned),patch.object(main,'digest',return_value='dump'):
            assert len(main.restore_chain(site,run))==2
            first=SimpleNamespace(root=root/'restore1',system_id='2',proof=site.proof)
            with self.assertRaises(AssertionError):
                main.restore_chain(first,run)
            markers['withdraw1-source.json']['source']='rc3'
            with self.assertRaises(AssertionError):
                main.restore_chain(site,run)
            markers['withdraw1-source.json']['source']='restore1'
            with self.assertRaises(AssertionError):
                main.restore_chain(site,dict(run,installation=str(site.root)))
            markers['restore1-source.json']['source']='withdraw1'
            with self.assertRaises(AssertionError):
                main.restore_chain(site,run)


if __name__=='__main__':
    unittest.main()
