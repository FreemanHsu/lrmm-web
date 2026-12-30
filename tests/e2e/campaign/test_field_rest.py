"""S6 regression. A full HP bar in town is not the end of a field rest."""
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock,Mock,patch

from tests.e2e.campaign import campaign,explore,practice,revivals,verify


class FieldRest(unittest.TestCase):
    def test_toggle_requires_original_visit_and_direction(self):
        for moved in (False,True):
            with self.subTest(moved=moved):
                p=Mock()
                same='#world[data-map="025"][data-entry="17"]'
                start=Mock()
                end=Mock()
                start.count.return_value=1
                end.count.return_value=int(not moved)
                label=Mock()
                label.inner_text.return_value='休息'
                p.locator.side_effect={
                    '#game-rest':label,
                    f'body:has({same}) #game-rest:text-is("休息")':start,
                    f'body:has({same}) #game-rest:text-is("起身")':end,
                }.__getitem__
                def reply(v,msg):
                    response=MagicMock()
                    op=response.__enter__.return_value.value
                    op.status=200
                    op.json.return_value=dict(result=msg,version=v)
                    return response
                p.expect_response.side_effect=[reply(6806,'开始休息'),reply(6808,'结束休息')]
                with patch.object(practice,'expose'),patch.object(practice.battle,'health',return_value=[55,280]), \
                        patch.object(practice.world,'state',return_value=dict(map='025',entry='17')):
                    if moved:
                        with self.assertRaisesRegex(AssertionError,'practice rest interrupted'):practice.field_rest(p)
                        end.click.assert_not_called()
                    else:
                        practice.field_rest(p)
                        end.click.assert_called_once()
                start.click.assert_called_once()
                self.assertEqual(p.expect_response.call_count,1 if moved else 2)
                self.assertEqual(p.wait_for_function.call_args_list[1].kwargs,dict(arg=same,timeout=30000))

    def test_never_begin_in_town_or_change_other_fights(self):
        p=Mock()
        with patch.object(campaign.battle,'health',return_value=[50,280]), \
                patch.object(campaign.world,'state',return_value=dict(map='057')), \
                patch.object(campaign.battle,'rest',side_effect=AssertionError('shared rest')) as shared:
            with self.assertRaisesRegex(AssertionError,'practice interrupted'):
                campaign.fight(SimpleNamespace(a=p,practice_field='025'),101)
            p.expect_response.assert_not_called()
            shared.assert_not_called()
            for field in ('023',None):
                with self.assertRaisesRegex(AssertionError,'shared rest'):
                    campaign.fight(SimpleNamespace(a=p,practice_field=field),197)
            self.assertEqual(shared.call_count,2)


class RestAfterRevival(unittest.TestCase):
    def setUp(self):
        p=self.p=Mock()
        self.g=SimpleNamespace(a=p,pages=[p,Mock()],ids=['7','8'],epoch=[11,12],practice_field='025',
                               mark=Mock(),pending_routes={})
        self.state=dict(map='057',layer='254',cell='91,110',entry='18',moving='false',player='7')
        self.lines=['开始休息','受到攻击 · 已在马吉利塔复活，支付 30 GP，经验、物品与宠物保留']
        self.log=Mock()
        self.log.all_text_contents.return_value=self.lines
        self.log.evaluate_all.return_value=True
        button=Mock()
        button.inner_text.return_value='起身'
        p.locator.side_effect={'#combat-log':Mock(),'#combat-log div':self.log,'#game-rest':button}.__getitem__
        self.hero=dict(id='7',slot=0,map='057',cell=[91,110],entry_layer=254,
                       gold='29214',experience='26824',stats=dict(hp=280))
        self.game=dict(version=6808,message=self.lines[0],rest=True,target='',max_hp=280)
        self.ops=[dict(kind='game',version=6808-i,character_id='7',slot=0,selection_id=3,result=line,
                       request_id='tick-combat' if i else 'rest') for i,line in enumerate(self.lines)]
        self.snap=dict(phase='online',ready=True,epoch=11,entry_generation=18,selection_id=3,
                       receipts=self.ops,world=dict(map='057',motion=dict(moving=False),player=self.hero,game=self.game))
        response=p.context.request.get.return_value
        response.status=200
        response.json.return_value=self.snap
        self.read_version=self.enterContext(patch.object(explore,'version',return_value=6808))
        self.enterContext(patch.object(explore.world,'state',return_value=self.state))
        self.enterContext(patch.object(explore.market,'gold',return_value=29214))
        self.enterContext(patch.object(explore.battle,'health',return_value=[280,280]))
        self.enterContext(patch.object(explore.battle,'xp',return_value=26824))
        self.shot=self.enterContext(patch.object(explore.ui,'shot'))
        self.enterContext(patch.object(explore,'expose'))
        self.enterContext(patch.object(explore,'dismiss'))

    def record(self):
        return explore.record_revival(self.g,self.p,'025','025')

    def test_observed_pair_and_retry_before_departure(self):
        row=self.record()
        self.assertEqual(row,dict(seat=0,origin='025',dest='025',version=6807,rest_version=6808,
                                  fee=30,gold=29214,xp=26824,result=self.lines[1]))
        self.assertEqual([call.args[1] for call in self.shot.call_args_list],
                         ['revival-0-6807-position','revival-0-6807-log'])
        self.g.pending_routes[self.p]=row
        self.assertIs(self.record(),row)
        self.g.mark.assert_called_once_with('field revival',**row)
        self.p.context.request.get.assert_called_once_with(explore.ui.BASE+'/api/state',max_redirects=0)
        self.g.pending_routes.clear()
        with self.assertRaises(AssertionError):self.record()

    def test_first_line_rule_survives_elsewhere(self):
        self.lines.pop(0)
        row=explore.record_revival(self.g,self.p,'086','087')
        self.assertEqual((row['version'],row['origin'],row['dest']),(6808,'086','087'))
        self.assertNotIn('rest_version',row)
        self.p.context.request.get.assert_not_called()

    def test_restore_full_mainland_walk_once_after_pair(self):
        g=self.g
        g.clock=SimpleNamespace(pause=False,prev={})
        g.travel=Mock()
        path=['057']
        with patch.object(explore,'zone',side_effect=lambda p:path[-1]), \
                patch.object(explore,'approach_gate') as approach, \
                patch.object(explore.world,'nav',side_effect=lambda p,z:path.append(z)), \
                patch.object(explore,'arrival',side_effect=[dict(layer=k) for k in (103,103,104,103,103)]):
            explore.rejoin(g,[self.p],'025','025')
        self.assertEqual(path,['057','003','006','023','014','025'])
        self.assertEqual(approach.call_count,5)
        self.assertFalse(g.pending_routes or g.restoring or g.clock.pause)
        self.assertEqual([r['version'] for r in g.road_revivals],[6807])
        g.travel.assert_not_called()

    def test_reject_older_or_impostor_and_stale_hud(self):
        for obj,k,v in [(self.ops[1],'version',6806),(self.ops[1],'character_id','8'),
                        (self.ops[0],'kind','trade'),(self.ops[0],'version',6809),
                        (self.ops[0],'slot',1),(self.ops[1],'selection_id',2),
                        (self.ops[1],'request_id','user'),(self.ops[0],'request_id','tick-a'),
                        (self.ops[1],'result',self.lines[1]+' '),(self.snap,'epoch',12),
                        (self.snap,'entry_generation',17),(self.state,'layer','253'),
                        (self.snap['world']['motion'],'moving',True),(self.state,'moving','true'),
                        (self.state,'cell','91,111'),(self.hero,'experience','26825'),
                        (self.hero,'gold','29215'),(self.hero,'id','8'),(self.hero,'slot',1),
                        (self.game,'version',6809),(self.game,'rest',False),(self.game,'max_hp',281),
                        (self.game,'version',6808.0),(self.game,'max_hp',280.0),(self.game,'target',None),
                        (self.hero,'slot',False),(self.hero,'entry_layer',254.0),(self.hero,'gold',29214),
                        (self.snap,'ready',1),(self.snap,'epoch',11.0),(self.snap,'selection_id',3.0),
                        (self.ops[0],'version',6808.0),(self.ops[1],'version',6807.0),
                        (self.ops[1],'slot',False),(self.ops[0],'selection_id',3.0)]:
            with self.subTest(field=k,value=v),patch.dict(obj,{k:v}),self.assertRaises(AssertionError):self.record()
        for lines in ([],['开始休息'],['结束休息',self.lines[1]],['开始休息','攻击',self.lines[1]]):
            self.log.all_text_contents.return_value=lines
            with self.assertRaises(AssertionError):self.record()
        self.log.all_text_contents.return_value=self.lines
        self.log.evaluate_all.return_value=False
        with self.assertRaises(AssertionError):self.record()
        self.log.evaluate_all.return_value=True
        self.read_version.side_effect=[6808,6809]
        with self.assertRaises(AssertionError):self.record()
        self.g.mark.assert_not_called()

    def test_only_lead_in_025_without_another_recovery(self):
        for src,dest in [('086','087'),('025','014'),('014','025')]:
            with self.assertRaises(AssertionError):explore.record_revival(self.g,self.p,src,dest)
        self.g.pages.reverse()
        with self.assertRaises(AssertionError):self.record()
        self.g.pages.reverse()
        self.g.pending_routes[self.p]=dict(version=6801)
        with self.assertRaises(AssertionError):self.record()
        self.g.mark.assert_not_called()

    def test_cannot_register_the_same_fee_as_a_plain_earlier_snapshot(self):
        self.record()
        self.read_version.return_value=6807
        self.lines.pop(0)
        with self.assertRaises(AssertionError):self.record()
        self.g.mark.assert_called_once()

    def test_verify_rest_is_unique_and_has_no_asset_changes(self):
        # Small arithmetic fixture, independent of the 6807/6808 UI regression.
        # Two settlement.go XP/GP fragments and two separate quest grants.
        result=self.lines[1]
        event=dict(seat=0,origin='025',dest='025',version=5,rest_version=6,fee=30,gold=130,xp=8760,result=result)
        rabbit='击败拳击兔 · 获得 80 经验，宠物合计 0，80 GP'
        r=dict(id='7',operations=[[1,'已完成「勇士工会任务第1阶段」 · 勇士工会认证书 ×1 · 600 XP · 0 GP'],
               [2,'已完成「勇士工会任务第2阶段」 · 拳击兔核心 ×1（待复活） · 8000 XP · 0 GP'],
               [3,rabbit],[4,rabbit],[5,result],[6,'开始休息']],
               rewards=[[1,'quest:138'],[2,'quest:139']],items=[],pets=[],pet_progress=[],
               techniques=[],adventure=[],trades=[],gp=[
               dict(version=3,reason='combat',balance_before=0,delta=80,balance_after=80),
               dict(version=4,reason='combat',balance_before=80,delta=80,balance_after=160),
               dict(version=5,reason='revival',balance_before=160,delta=-30,balance_after=130)])
        book=dict(id='7',fees=[dict(version=5,fee=30,wallet_before=160,wallet_after=130)],kills=[[3,80],[4,80]])
        def check():revivals.verify_revivals(r,[event],book)
        check()
        for table in ('gp','items','pets','pet_progress','techniques','adventure','trades','rewards','operations'):
            r[table].append([6,'开始休息'] if table in ('operations','rewards') else dict(version=6))
            with self.subTest(table=table),self.assertRaises(AssertionError):check()
            r[table].pop()
        for key,val in [('rest_version',7),('xp',8761),('fee',29),('gold',160),('seat',1),('resume','025'),
                        ('version',5.0),('rest_version',6.0),('xp',8760.0),('seat',False)]:
            with self.subTest(field=key),patch.dict(event,{key:val}),self.assertRaises(AssertionError):check()
        for obj in [book['fees'][0],r['gp'][-1]]:
            for key,value in obj.items():
                if type(value) is int:
                    with self.subTest(field=key),patch.dict(obj,{key:float(value)}),self.assertRaises(AssertionError):check()
        for pair,i in [(r['operations'][0],0),(r['operations'][-1],0),(book['kills'][0],0),(book['kills'][0],1)]:
            n=pair[i]
            pair[i]=True if n==1 else float(n)
            with self.assertRaises(AssertionError):check()
            pair[i]=n
        r['operations'].pop()
        with self.assertRaises(AssertionError):check()


class RevivalReports(unittest.TestCase):
    def setUp(self):
        self.row=dict(seat=0,origin='025',dest='025',version=1,rest_version=2,fee=0,gold=0,xp=0,
                      result='已在马吉利塔复活，支付 0 GP，经验、物品与宠物保留')
        self.event=dict(self.row,event='field revival',wall=30.5,active=22.5,excluded=8.0,samples=27)

    def check(self):
        verify.verify_revival_events([self.row],[self.event])

    def test_neither_copy_can_lose_a_key(self):
        self.check()
        verify.verify_revival_events([],[])
        with self.assertRaises(AssertionError):verify.verify_revival_events({},[])
        for side in (self.row,self.event):
            for key in list(self.row):
                with self.subTest(key=key),patch.dict(side),self.assertRaises(AssertionError):
                    del side[key]
                    self.check()
        with patch.dict(self.event,rest_version=3),self.assertRaises(AssertionError):self.check()
        with patch.dict(self.row,rest_version=3),patch.dict(self.event,rest_version=3),self.assertRaises(AssertionError):
            self.check()

    def test_reject_numerically_equal_wrong_types_in_one_or_both_copies(self):
        for key,bad in [('seat',False),('version',True),('version',1.0),('rest_version',2.0),
                        ('fee',False),('gold',0.0),('xp',False)]:
            with self.subTest(key=key),patch.dict(self.event,{key:bad}):
                with self.assertRaises(AssertionError):self.check()
                with patch.dict(self.row,{key:bad}),self.assertRaises(AssertionError):self.check()
        for key,bad in [('gold',1),('fee',1),('origin','023'),('dest','006'),('seat',1),('result','开始休息')]:
            with self.subTest(key=key),patch.dict(self.event,{key:bad}),self.assertRaises(AssertionError):self.check()

    def test_ordinary_recovery_and_post_departure_fare(self):
        for side in (self.row,self.event):
            del side['rest_version']
            side.update(origin='086',dest='085',seat=1)
        self.check()
        for side in (self.row,self.event):side.update(origin='006',dest='025',seat=0)
        self.event['resume']='025'
        with self.assertRaises(AssertionError):self.check()
        self.row['resume']='025'
        self.check()
        for side in (self.row,self.event):
            del side['resume']
            side.update(origin='113',dest='114',seat=1,gold=90,fee=30,result='已在马吉利塔复活，支付 30 GP，经验、物品与宠物保留')
        self.row['fare_version']=2
        fare=dict(event='island reentry',seat=1,revival=1,version=2,cost=40)
        def check():verify.verify_revival_events([self.row],[self.event,fare])
        check()
        with self.assertRaises(AssertionError):self.check()
        with patch.dict(self.event,fare_version=2),self.assertRaises(AssertionError):check()
        for obj,k,v in [(fare,'seat',True),(fare,'version',2.0),(self.row,'fare_version',2.0)]:
            with patch.dict(obj,{k:v}),self.assertRaises(AssertionError):check()

    def test_bind_seat_to_hero_and_both_ledgers(self):
        saved=dict(hero=dict(id='7',gold='130',experience='8760'),version=6)
        ledger=dict(id='7',wallet='130',experience='8760',state=dict(version=6),receipts=6)
        book=dict(id='7')
        def check():verify.verify_actor('7',saved,ledger,book)
        check()
        for obj,key,bad in [(saved['hero'],'id','8'),(ledger,'id','8'),(book,'id','8'),
                            (saved['hero'],'gold','160'),(ledger,'wallet',130),(ledger,'experience','8759'),
                            (saved,'version',6.0),(ledger,'receipts',6.0),(ledger['state'],'version',7)]:
            with self.subTest(key=key),patch.dict(obj,{key:bad}),self.assertRaises(AssertionError):check()
        self.assertFalse(verify.identical([ledger],[dict(ledger,state=dict(version=6.0))]))
