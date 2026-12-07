"""T392 offline safety checks. No live endpoint, browser, credential or SQL IO."""
import importlib.util
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t392_driver', ROOT/'tools/check_equipment_live.py')
d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d)


def item(slot=6):
    return dict(slot=slot,item=9004,count=1,option=8,option_level=10,duration=0,synergy=194,synergy_level=24)


def public():
    raw = bytearray(120); raw[:4] = bytes((0,0,208,0))
    origin = dict(storage=0,slot=0,record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
    values = [10]*14
    pet = dict(storage=0,slot=0,resource=208,name='own pet',level=16,generation=1,origin=origin,
        stats=values,hp=10,max_hp=10,synergy=0,projection_revision=0,provenance='packet',stats_current=True,
        equipment_slots=0,equipment_items=[0,0,0],equipment_durations=[0,0,0],record_hex=raw.hex(),raw_hash=origin['raw_hash'])
    return dict(epoch=51,map='111',player=dict(name='arlen1707',type=0,level=200,entity_id=23,gold=4172224835,
        stats=values[:],hp=10,max_hp=10,cell=[176,116],appearance=3),pets={'0:0':pet},
        inventory=dict(pocket={'0':dict(item(0),item=8115,count=3)},equipment={'6':item()}),
        skills=[],skill_points=0,quests=[],pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True)


def state(value=None):
    value = d.copy(value or public()); epoch=value.pop('epoch')
    return dict(mode='standalone',phase='online',epoch=epoch,retry=0,connected=True,ready=True,world=value,
        character_selection=None,transport={'zone_connections':1},packet_counts={},equipment_operation=None,equipment_operations=[],
        equipment_capabilities={'items':{'9004':dict(item=9004,required_level=140,allowed_slots=[6],ordinary=True,can_equip_type=True)}})


def body(before, kind='unequip', request_id='fresh-1', slot=1):
    result=dict(epoch=51,request_id=request_id,equipment_slot=6)
    if kind=='equip': result.update(pocket_slot=slot,expected_item=d.copy(before['inventory']['pocket'][str(slot)]))
    else: result['expected_item']=d.copy(before['inventory']['equipment']['6'])
    return result


def confirmed(before=None, kind='unequip', request_id='fresh-1'):
    before = before or public(); request=body(before,kind,request_id)
    after=d.copy(before); after['inventory']=d.inventory_after(before,kind,1)
    s=state(after)
    s['equipment_operation']=dict(kind=kind,request_id=request_id,epoch=51,actor=23,pocket_slot=1,equipment_slot=6,
        item=request['expected_item'],status='confirmed',assets_status='assets_confirmed',inventory_observed=True,
        equipment_observed=True,assets_confirmed=True,stats_observed=True)
    s['equipment_operations']=[d.copy(s['equipment_operation'])]
    s['packet_counts']={f'zone:send:{137 if kind=="unequip" else 136}':1,'zone:receive:133':1,
        f'zone:receive:{139 if kind=="unequip" else 138}':1,'zone:receive:188':1}
    return before,request,s


class Reply:
    status=200
    def __init__(self,url,data): self.url,self.data=url,data
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def geturl(self): return self.url
    def read(self,size): return self.data


class EquipmentLiveDriverTests(unittest.TestCase):
    def test_allowlist_only_current_normal_paths_and_complete_source(self):
        before=public(); request=body(before)
        self.assertTrue(d.permitted('POST',d.ORIGIN+d.UNEQUIP,set(),'unequip',True,request,before=before))
        for url in (d.ORIGIN+d.UNEQUIP+'?x=1',d.ORIGIN+d.UNEQUIP+'#x',d.ORIGIN+'/api/move','http://localhost:18800'+d.UNEQUIP):
            self.assertFalse(d.permitted('POST',url,set(),'unequip',True,request,before=before))
        for change in ({'equipment_slot':5},{'pocket_slot':1},{'expected_item':dict(item(),synergy=0)},
                       {'expected_item':dict(item(),count=True)}):
            self.assertFalse(d.permitted('POST',d.ORIGIN+d.UNEQUIP,set(),'unequip',True,dict(request,**change),before=before))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.UNEQUIP,set(),'preview',True,request,before=before))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.UNEQUIP,set(),'unequip',False,request,before=before))
        self.assertFalse(d.permitted('POST',d.ORIGIN+'/api/characters/cancel',set(),'cleanup',True,{}))
        self.assertTrue(d.permitted('POST',d.ORIGIN+'/api/login',set(),'login',False,{'select_character':True}))
        self.assertFalse(d.permitted('POST',d.ORIGIN+'/api/login',set(),'login',False,{}))

    def test_fresh_candidate_uses_current_complete_additional_fields(self):
        s=state(); before=d.public_assets(s,51)
        before['inventory']['equipment']['6'].update(option=7,option_level=2,synergy=3,synergy_level=4)
        self.assertEqual(d.candidate(s,before)['option'],7)
        for field,value in (('item',6162),('duration',10),('count',2),('option',256),('count',True)):
            changed=d.copy(before); changed['inventory']['equipment']['6'][field]=value
            with self.assertRaisesRegex(AssertionError,'needs_current_candidate'): d.candidate(s,changed)
        self.assertEqual(d.Budget().used,set())

    def test_full_equipment_snapshot_retains_special_slots_without_authorizing_them(self):
        s=state()
        s['world']['inventory']['equipment']['11']=dict(item(11),item=9485,duration=31920)
        before=d.public_assets(s,51)
        self.assertEqual(before['inventory']['equipment']['11']['duration'],31920)
        self.assertEqual(d.candidate(s,before),item())
        request=body(before)
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.UNEQUIP,set(),'unequip',True,
            dict(request,equipment_slot=11,expected_item=before['inventory']['equipment']['11']),before=before))
        s['world']['inventory']['equipment']['15']=item(15)
        with self.assertRaisesRegex(AssertionError,'Invalid complete inventory record'):
            d.public_assets(s,51)

    def test_fresh_lobby_accepts_other_slots_without_historical_asset_hash(self):
        s=state(); s.update(phase='selecting',ready=False,world=None,
            character_selection=dict(epoch=51,selection_id=5,status='waiting',characters=[dict(d.selection.TARGET,other='fresh'),dict(slot=1,name='other')]))
        s['transport']['zone_connections']=0
        self.assertEqual(d.lobby(s,51),dict(epoch=51,selection_id=5,slot=0,name='arlen1707'))
        s['character_selection']['characters'][0]['level']=199
        with self.assertRaisesRegex(AssertionError,'needs_current_candidate'): d.lobby(s,51)

    def test_two_independent_intents_only_after_confirmed_first(self):
        budget=d.Budget(); budget.claim(d.UNEQUIP)
        with self.assertRaises(AssertionError): budget.claim(d.EQUIP)
        self.assertNotIn(d.EQUIP,budget.used)
        before,request,s=confirmed(); result=d.confirmation(s,before,request,'unequip',{})
        budget.confirmed_unequip=True; budget.claim(d.EQUIP)
        second=body(result['public'],'equip','fresh-2',result['receipt']['pocket_slot'])
        self.assertEqual(d.intent(d.EQUIP,second,result['public'])['expected_item'],item(1))
        for path in (d.UNEQUIP,d.EQUIP):
            with self.assertRaises(AssertionError): budget.claim(path)
        self.assertEqual(budget.used,{d.UNEQUIP,d.EQUIP})

    def test_stale_unknown_single_side_and_missing_bc_do_not_confirm(self):
        before,request,s=confirmed()
        for change in ({'request_id':'old'},{'epoch':49},{'actor':24},{'prior_session':True},
                       {'status':'unconfirmed'},{'status':'conflict'},{'stats_observed':False},
                       {'equipment_observed':False},{'item':dict(item(),option=0)}, {'epoch':True}):
            with self.subTest(change=change):
                changed=d.copy(s); changed['equipment_operation'].update(change)
                with self.assertRaises(AssertionError): d.confirmation(changed,before,request,'unequip',{})
        changed=d.copy(s); changed['packet_counts'].pop('zone:receive:188')
        with self.assertRaises(AssertionError): d.confirmation(changed,before,request,'unequip',{})
        changed=d.copy(s); changed['world']['inventory']=d.copy(before['inventory'])
        with self.assertRaises(AssertionError): d.confirmation(changed,before,request,'unequip',{})

    def test_actual_return_slot_full_layout_and_two_step_restore(self):
        before,request,s=confirmed(); result=d.confirmation(s,before,request,'unequip',{})
        self.assertEqual(result['receipt']['pocket_slot'],1)
        mid=result['public']; _,request2,s2=confirmed(mid,'equip','fresh-2')
        restored=d.confirmation(s2,mid,request2,'equip',{})
        self.assertEqual(restored['public']['inventory'],before['inventory'])
        for mutation in ('gold','other','source'):
            bad=d.copy(s)
            if mutation=='gold': bad['world']['player']['gold']+=1
            elif mutation=='other': bad['world']['inventory']['pocket']['0']['count']-=1
            else: bad['world']['inventory']['pocket']['1']['synergy']+=1
            with self.assertRaises(AssertionError): d.confirmation(bad,before,request,'unequip',{})

    def test_server_stats_allowed_but_pet_identity_origin_and_level_stable(self):
        before,request,s=confirmed(); p=s['world']['player']; p['stats'][10]=5; p['hp']=5; p['free_points']=2
        pet=s['world']['pets']['0:0']; pet['stats'][10]=4; pet['hp']=4; pet['synergy']=6
        pet.update(projection_revision=1,provenance='stats',stats_current=True)
        self.assertEqual(d.confirmation(s,before,request,'unequip',{})['public']['player']['hp'],5)
        for key in ('level','generation','resource','slot'):
            bad=d.copy(s); bad['world']['pets']['0:0'][key]+=1
            with self.assertRaises(AssertionError): d.confirmation(bad,before,request,'unequip',{})
        bad=d.copy(s); bad['world']['pets']['0:0']['origin']['raw_hash']='0'*64
        with self.assertRaises(AssertionError): d.confirmation(bad,before,request,'unequip',{})

    def test_unknown_flow_exits_without_equip_and_keeps_observation(self):
        # Execute orchestration only; all browser/HTTP/source IO are replaced.
        run=object.__new__(d.Run); run.report={'status':'running','errors':[],'ended_offline':False,'requests':[],'closes':[]}
        run.owned=True; run.stage='unequip'; run.browser=run.playwright=None; run.source={}; run.head='head'
        run.budget=d.Budget(); run.budget.claim(d.UNEQUIP); run.epoch=51
        run.normal=lambda: (_ for _ in ()).throw(AssertionError('unknown'))
        run.state=lambda: state(); run.opener=object(); run.save=lambda:None
        run.post_record=lambda path:run.report['requests'].append({'path':path})
        def close(opener,read,epoch,budget,record):
            budget.claim('/api/logout'); record('/api/logout'); return {'complete':True}
        with patch.object(d,'cleanup_logout',side_effect=close),patch.object(d,'unchanged'),patch('builtins.print'):
            self.assertEqual(run.execute(),1)
        self.assertNotIn(d.EQUIP,run.budget.used)
        self.assertEqual(run.report['requests'],[{'path':'/api/logout'}])
        self.assertTrue(run.report['ended_offline'])

    def test_cleanup_never_closes_replacement_or_retries_attempted_close(self):
        class Opener:
            def __init__(self): self.calls=[]
            def open(self,request,**kwargs):
                self.calls.append(request)
                return Reply(d.ORIGIN+'/api/config',b'{"token":"memory-only"}')
        for phase in ('before','after_config','attempted'):
            opener=Opener(); s=state(); changed=d.copy(s); changed['epoch']=52
            budget=d.Budget(); reads=iter([changed] if phase=='before' else [s,changed] if phase=='after_config' else [s,s])
            if phase=='attempted': budget.claim('/api/logout')
            with self.assertRaises(AssertionError): d.cleanup_logout(opener,lambda:next(reads),51,budget,lambda _:None)
            self.assertTrue(all(isinstance(v,str) for v in opener.calls))  # No POST Request reached opener.
        opener=Opener(); changed=state(); changed['world']['player']['name']='replacement'
        with self.assertRaises(AssertionError): d.cleanup_logout(opener,lambda:changed,51,d.Budget(),lambda _:None)
        self.assertEqual(opener.calls,[])

    def test_fresh_epoch_and_output_guards(self):
        args=d.parser().parse_args(['--expected-offline-epoch','87','--fresh-start','--expected-zone-connections','0'])
        run=object.__new__(d.Run); run.args=args
        s=dict(mode='standalone',phase='offline',connected=False,ready=False,epoch=87,retry=0,world=None,
            character_selection=None,pending=None,transport={'zone_connections':0,'last_close':None})
        run.preflight(s)
        for patch_value in ({'epoch':86},{'retry':1},{'connected':True},{'world':{}}):
            with self.assertRaises(AssertionError): run.preflight(dict(s,**patch_value))
        self.assertEqual(d.fresh_output('var/t392-equipment-live-offline-test-never-created').parent,d.ROOT/'var')
        for path in ('var/t391-wrong','var/../wrong','/tmp/t392-equipment-live-no','var/t392-equipment-live-a/nested'):
            with self.assertRaises(AssertionError): d.fresh_output(path)

    def test_source_tree_separates_generated_assets_from_committed_sources(self):
        raw=b'fixed'; source={n:hashlib.sha256(raw).hexdigest() for n in d.REQUIRED|set(d.OWN)|{'web/generated.js'}}
        names='\n'.join(sorted(d.REQUIRED|set(d.OWN)))
        def output(args,**kwargs): return names if args[1]=='ls-tree' else raw
        with patch.object(d.subprocess,'check_output',side_effect=output):
            tracked=d.tree_sources(source,'a'*40)
        self.assertNotIn('web/generated.js',tracked)
        self.assertIn('web/equipment-ui.js',tracked)


if __name__=='__main__': unittest.main()
