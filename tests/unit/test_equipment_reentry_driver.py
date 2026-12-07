"""T395 pure offline checks. Never execute the live driver or open a socket."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
_spec=importlib.util.spec_from_file_location('t395_driver', ROOT/'tools/check_equipment_reentry.py')
d=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(d)


def fixture():
    prior=d.pinned_prior()
    current=d.copy(prior['after_public']); current['epoch']=53; current['player']['entity_id']=23
    return prior,current


def state(current=None):
    prior,value=fixture()
    if current is not None: value=d.copy(current)
    epoch=value.pop('epoch')
    return dict(mode='standalone',phase='online',epoch=epoch,retry=0,connected=True,ready=True,
                world=value,character_selection=None,transport={'zone_connections':1},packet_counts={},
                equipment_operation=dict(prior['equip']['receipt'],prior_session=True),equipment_operations=[])


class Reply:
    status=200
    def __init__(self,url,data): self.url,self.data=url,data
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def geturl(self): return self.url
    def read(self,size): return self.data


class EquipmentReentryDriverTests(unittest.TestCase):
    def test_pinned_report_proves_only_t392_round_trip(self):
        prior,current=fixture()
        self.assertEqual(prior['after_public']['epoch'],51)
        self.assertEqual(d.selected_assets(current),d.SELECTED)
        raw=(ROOT/d.PRIOR).read_bytes()
        with self.assertRaisesRegex(AssertionError,'SHA'): d.pinned_prior(raw+b' ')

    def test_only_three_posts_even_with_equipment_stage_and_valid_body(self):
        identity=dict(epoch=53,selection_id=9,slot=0,name='arlen1707')
        self.assertTrue(d.permitted('POST',d.ORIGIN+'/api/login',set(),'login',False,{'select_character':True}))
        self.assertTrue(d.permitted('POST',d.ORIGIN+'/api/characters/select',set(),'select',True,identity,identity))
        self.assertTrue(d.permitted('POST',d.ORIGIN+'/api/logout',set(),'logout',True,{}))
        for path in (d.base.EQUIP,d.base.UNEQUIP,'/api/move','/api/attack','/api/shop/sell','/api/pets/summon'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),path.rsplit('/',1)[-1],True,{}))
            with self.assertRaises(AssertionError): d.Budget().claim(path)
        for url in (d.ORIGIN+'/api/state?q=1','https://127.0.0.1:18800/api/state','http://other/api/state'):
            self.assertFalse(d.permitted('GET',url,set(),'bag',True))
        budget=d.Budget()
        for path in d.POSTS:
            budget.claim(path)
            with self.assertRaises(AssertionError): budget.claim(path)

    def test_selected_complete_additions_count_and_return_slot_are_strict(self):
        prior,current=fixture()
        self.assertTrue(d.compare_reentry(prior['after_public'],current)['accepted_scope'])
        for field in d.SELECTED:
            changed=d.copy(current); changed['inventory']['equipment']['6'][field]+=1
            with self.subTest(field=field):
                self.assertFalse(d.compare_reentry(prior['after_public'],changed)['accepted_scope'])
                with self.assertRaises(AssertionError): d.selected_assets(changed)
        for mutation in ('gold','pocket19','equipment11'):
            changed=d.copy(current)
            if mutation=='gold': changed['player']['gold']-=1
            elif mutation=='pocket19': changed['inventory']['pocket']['19']=dict(d.SELECTED,slot=19)
            else: changed['inventory']['equipment']['11']['count']=2
            self.assertFalse(d.compare_reentry(prior['after_public'],changed)['accepted_scope'])
        changed=d.copy(current); changed['inventory']['equipment']['6']['count']=True
        with self.assertRaises(AssertionError): d.selected_assets(changed)

    def test_timer_decrease_retained_without_claiming_full_match_or_semantics(self):
        prior,current=fixture(); old=current['inventory']['pocket']['0']['duration']
        current['inventory']['pocket']['0']['duration']-=93
        result=d.compare_reentry(prior['after_public'],current)
        self.assertTrue(result['accepted_scope']); self.assertFalse(result['all_assets_identical'])
        self.assertFalse(result['all_asset_semantics_verified']); self.assertFalse(result['timer_semantics_verified'])
        row=next(r for r in result['differences'] if r['path']==['inventory','pocket','0','duration'])
        self.assertEqual((row['before'],row['after'],row['classification']),(old,old-93,'timer_decrease_unverified'))
        for slot,new in (('0',old+1),('1',1),('0',0)):
            changed=d.copy(prior['after_public']); changed['epoch']=53
            changed['inventory']['pocket'][slot]['duration']=new
            self.assertFalse(d.compare_reentry(prior['after_public'],changed)['accepted_scope'])

    def test_historical_receipt_never_becomes_new_entry_confirmation(self):
        prior,_=fixture(); s=state()
        self.assertEqual(d.historical_receipt(s,prior)['epoch'],51)
        for mutation in ('new_epoch','changed_item','current_history','no_prior','different_request'):
            bad=d.copy(s)
            if mutation=='new_epoch': bad['equipment_operation']['epoch']=53
            elif mutation=='changed_item': bad['equipment_operation']['item']['synergy']=0
            elif mutation=='current_history': bad['equipment_operations']=[bad['equipment_operation']]
            elif mutation=='no_prior': bad['equipment_operation'].pop('prior_session')
            else: bad['equipment_operation']['request_id']='other'
            with self.assertRaises(AssertionError): d.historical_receipt(bad,prior)

    def test_exact_missing_zero_free_points_is_unavailable_not_persisted(self):
        prior,current=fixture(); del current['player']['free_points']
        result=d.compare_reentry(prior['after_public'],current)
        self.assertTrue(result['accepted_scope']); self.assertFalse(result['free_points_persistence_verified'])
        row=next(r for r in result['differences'] if r['path']==['player','free_points'])
        self.assertEqual(row['classification'],'known_projection_unavailable')
        self.assertTrue(row['before_present']); self.assertFalse(row['after_present'])
        self.assertNotIn('free_points',current['player'])
        for value in (1,False,None):
            current['player']['free_points']=value
            self.assertFalse(d.compare_reentry(prior['after_public'],current)['accepted_scope'])
        del current['player']['free_points']; altered=d.copy(prior['after_public']); altered['player']['free_points']=1
        self.assertFalse(d.compare_reentry(altered,current)['accepted_scope'])

    def test_pet_metadata_is_entry_scoped_but_functional_unknown_stops(self):
        prior,current=fixture(); p=current['pets']['0:0']
        p.update(generation=40,projection_revision=0,provenance='packet')
        raw=bytearray.fromhex(p['origin']['record_hex']); raw[96]^=1
        p['origin'].update(record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
        p.update(record_hex=raw.hex(),raw_hash=p['origin']['raw_hash'])
        checked=d.public_assets(state(current),53)
        result=d.compare_reentry(prior['after_public'],checked)
        self.assertTrue(result['accepted_scope']); self.assertFalse(result['permanent_pet_identity_inferred'])
        self.assertEqual(result['raw_comparison']['0:0']['changed_bytes'],[{'offset':96,'before':44,'after':45}])
        for key in ('resource','level','slot','hp'):
            changed=d.copy(current); changed['pets']['0:0'][key]+=1
            self.assertFalse(d.compare_reentry(prior['after_public'],changed)['accepted_scope'])
        changed=d.copy(current); changed['pets']['0:0']['stats_current']=False
        self.assertFalse(d.compare_reentry(prior['after_public'],changed)['accepted_scope'])
        raw[92]^=1; p['origin'].update(record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
        self.assertTrue(d.compare_reentry(prior['after_public'],current)['unknown_raw_difference'])

    def test_asset_diff_is_saved_before_stop_not_silently_omitted(self):
        prior,current=fixture(); current['player']['gold']-=1
        run=object.__new__(d.Run); run.prior=prior; run.epoch=53; run.budget=d.Budget(); run.report={}; run.baseline=None
        saved=[]; run.save=lambda:saved.append(d.copy(run.report))
        with self.assertRaises(AssertionError): run.inspect(state(current))
        self.assertEqual(saved[-1]['reentry_public']['player']['gold'],4172224834)
        self.assertFalse(saved[-1]['comparison']['accepted_scope'])
        self.assertTrue(saved[-1]['comparison']['blocking_differences'])

    def test_opcode_audit_rejects_asset_or_movement_send(self):
        for opcode in (136,137,107,118,158):
            s=state(); s['packet_counts'][f'zone:send:{opcode}']=1
            with self.assertRaises(AssertionError): d.audit(s,set(d.POSTS))
        s=state(); s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        self.assertEqual(d.audit(s,set(d.POSTS)),s['packet_counts'])

    def test_cleanup_cannot_close_replacement_or_retry_owned_close(self):
        class Opener:
            def __init__(self): self.calls=[]
            def open(self,request,**kwargs):
                self.calls.append(request)
                return Reply(d.ORIGIN+'/api/config',b'{"token":"memory-only"}')
        for phase in ('before','after_config','attempted'):
            opener=Opener(); s=state(); changed=d.copy(s); changed['epoch']=55
            reads=iter([changed] if phase=='before' else [s,changed] if phase=='after_config' else [s,s])
            budget=d.Budget()
            if phase=='attempted': budget.claim('/api/logout')
            with self.assertRaises(AssertionError): d.cleanup_logout(opener,lambda:next(reads),53,budget,lambda _:None)
            self.assertTrue(all(type(call) is str for call in opener.calls))

    def test_failed_comparison_or_cleanup_never_reports_success(self):
        run=object.__new__(d.Run); run.report={'status':'running','errors':[],'ended_offline':False,'requests':[],'closes':[]}
        run.owned=True; run.stage='select'; run.browser=run.playwright=None; run.source={}; run.head='head'
        run.budget=d.Budget(); run.epoch=53; run.save=lambda:None
        run.normal=lambda:(_ for _ in ()).throw(AssertionError('asset mismatch'))
        changed=state(); changed['epoch']=55; run.state=lambda:changed; run.opener=object()
        with patch.object(d,'unchanged'),patch('builtins.print'):
            self.assertEqual(run.execute(),1)
        self.assertEqual(run.report['status'],'failed'); self.assertTrue(run.report['root_action_required'])
        self.assertNotIn('/api/logout',run.budget.used)

    def test_own_execute_uses_t395_freeze_including_new_files(self):
        run=object.__new__(d.Run)
        run.report={'status':'running','errors':[],'assets':{},'ended_offline':True}
        run.owned=False; run.stage='logout'; run.browser=run.playwright=None
        run.source={'tools/check_equipment_reentry.py':'frozen'}; run.head='frozen-head'; run.save=lambda:None
        run.normal=lambda:run.report.update(status='observed')
        with patch.object(d,'unchanged') as own,patch.object(d.base,'unchanged',side_effect=AssertionError('wrong source scope')),patch('builtins.print'):
            self.assertEqual(run.execute(),0)
        own.assert_called_once_with(run.source,run.head)
        self.assertTrue(run.report['source_hashes_stable'])

    def test_report_observed_label_cannot_hide_unverified_or_failed_evidence(self):
        with self.assertRaises(AssertionError): d.validate_report({'tool':'T395','status':'observed','errors':[]})
        prior,current=fixture(); current['inventory']['pocket']['0']['duration']-=5
        comparison=d.compare_reentry(prior['after_public'],current)
        self.assertTrue(comparison['accepted_scope'])
        self.assertFalse(comparison['all_asset_semantics_verified'])
        self.assertFalse(comparison['database_persistence_verified'])

    def test_fresh_output_and_runtime_parameters(self):
        self.assertEqual(d.fresh_output('var/t395-equipment-reentry-offline-never-created').parent,ROOT/'var')
        for path in ('var/t392-equipment-live-bad','/tmp/t395-equipment-reentry-x','var/../wrong'):
            with self.assertRaises(AssertionError): d.fresh_output(path)
        args=d.parser().parse_args(['--expected-offline-epoch','52','--expected-close-epoch','51','--expected-zone-connections','1'])
        run=object.__new__(d.Run); run.args=args
        prior,_=fixture(); terminal=d.copy(prior['last_terminal_state']); terminal.update(character_selection=None,pending=None)
        run.preflight(terminal)
        terminal['epoch']=54
        with self.assertRaises(AssertionError): run.preflight(terminal)


if __name__=='__main__': unittest.main()
