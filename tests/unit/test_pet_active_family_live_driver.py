"""T919 offline only: archived T881 state, explicitly synthetic capabilities/results."""
import _paths
from argparse import Namespace
from contextlib import redirect_stderr
from copy import deepcopy
import io
import json
import unittest
from unittest.mock import Mock, patch
from test_pet_family_live_driver import d, rows, alarm, mp, broadcast, receipt

P15 = 'own-pet15-level7-v1'
P21 = 'own-pet21-level7-v1'


def state(profile_id=P21):
    report = json.loads((d.ROOT/'docs/evidence/t881-area-damage-actual03/report.json').read_text())
    s = deepcopy(next(r['state'] for r in report['steps'] if r['step'] == 'fresh_entry'))
    # Historical normal owned snapshot; new capabilities and target are synthetic.
    s['world']['entities'] = {'4:37':dict(kind=4,id=37,key='4:37',entry_generation=71,resource=385,status=0,hp=100,cell=[42,200])}
    s['pet_target_operation'] = None
    s['pet_target_capabilities'] = {'casters':[]}
    for profile in (P15,P21):
        p = d.fixed_profile(profile); pet = s['world']['pets']['0:'+str(p['active_slot'])]
        caster = {k:pet[k] for k in ('slot','generation','resource','level')}
        s['pet_target_capabilities']['casters'].append(dict(caster=caster,profile=d.expected_profile(p,caster),cooldown_until=0))
    return s


def session(s, profile=P21):
    x = Mock(); x.report = dict(active_initial_state=deepcopy(s),fixed_profile=d.fixed_profile(profile),requests=[],protected_initial_assets=d.active_assets(s['world']))
    return x


class ActiveFamilyLiveDriverTests(unittest.TestCase):
    def test_archived_state_is_historical_not_current_capability(self):
        report = json.loads((d.ROOT/'docs/evidence/t881-area-damage-actual03/report.json').read_text())
        s = next(r['state'] for r in report['steps'] if r['step']=='fresh_entry')
        self.assertEqual(d.source(s,P21,active=True)['slot'],2)
        with self.assertRaises(AssertionError):d.intent(s,P21)
        with self.assertRaises(AssertionError):d.source(s,P21)

    def test_fixed_slots_costs_and_distinct_cooldowns(self):
        for profile,slot,skill,cd in ((P15,1,15,5500),(P21,2,21,5000)):
            s=state(profile); body=d.intent(s,profile)
            self.assertEqual(body['caster']['slot'],slot)
            self.assertEqual(body['expected'],dict(skill=skill,level=7,mp_cost=50))
            self.assertEqual(d.expected_profile(d.fixed_profile(profile),body['caster'])['cooldown_ms'],cd)
            self.assertEqual(set(body),{'epoch','caster','target','expected'})
            for mutate in (
                lambda q:q['world']['pets']['0:'+str(slot)]['stats'].__setitem__(11,49),
                lambda q:q['world']['pets']['0:'+str(slot)].update(generation=999),
                lambda q:q['world']['pets']['0:'+str(slot)].update(variant=1),
                lambda q:q['world']['pets'].pop('1:4'),
                lambda q:q['world']['combat'].update(target='4:37'),
                lambda q:q['pet_target_capabilities']['casters'][slot-1]['profile'].update(cooldown_ms=5000 if cd==5500 else 5500),
                lambda q:q['pet_target_capabilities']['casters'][slot-1]['profile'].update(level=3),
                lambda q:q['pet_target_capabilities']['casters'][slot-1]['profile'].update(mp_cost=16)):
                bad=deepcopy(s);mutate(bad)
                with self.assertRaises(AssertionError):d.intent(bad,profile)
            body['caster']['slot']=0
            with self.assertRaises(AssertionError):d.body_profile(body)

    def test_target_distance_is_current_pet_not_owner(self):
        s=state();s['latest'][3].update(cell=[29,200],target=[29,200])
        with self.assertRaisesRegex(AssertionError,'within8'):d.intent(s,P21)
        s['latest'][3].update(cell=[34,200],target=[34,200]);d.intent(s,P21)
        s['latest'][0]['target']=[39,200]
        with self.assertRaisesRegex(AssertionError,'stationary'):d.intent(s,P21)

    def test_profile_proof_uses_same_pet_adjacent_50mp_not_other_slot_or_3level(self):
        for profile in (P15,P21):
            s=state(profile);body=d.intent(s,profile);slot=body['caster']['slot'];skill=body['expected']['skill']
            for result in (0,1,14,2):
                packets=[alarm(skill,result,caster=slot)]
                if result in (1,14):packets=[mp(713,slot),mp(663,slot)]+packets
                proof=d.proofs(rows(*packets,epoch=s['epoch']),s['epoch'],body,712,22)
                self.assertEqual(d.verify_receipt(receipt(body,result),body,'rid',proof),receipt(body,result)['status'])
            for packets in ([mp(696,slot),alarm(skill,caster=slot)],
                            [mp(662,0),alarm(skill,caster=slot)],
                            [mp(662,slot),alarm(skill,caster=0)]):
                with self.assertRaises(AssertionError):
                    d.verify_receipt(receipt(body),body,'rid',d.proofs(rows(*packets,epoch=s['epoch']),s['epoch'],body,712,22))
            proof=d.proofs(rows(broadcast(skill,7,caster=slot,owner=22),broadcast(skill,3,caster=slot,owner=22),epoch=s['epoch']),s['epoch'],body,712,22)
            self.assertEqual(len(proof['broadcasts9A']),1)

    def test_asset_timers_vitals_and_rollback_remain_distinct_from_identity(self):
        s=state();x=session(s);after=deepcopy(s);after['bridge_ms']+=2000
        after['world']['inventory']['equipment']['1']['duration']-=2
        after['world']['pets']['0:0']['stats'][11]+=1
        d.check_active_assets(x,after,'natural')
        record=x.report['active_asset_observations']['natural']
        self.assertEqual(len(record['timers']),1);self.assertFalse(record['protected_differences'])
        recovered=deepcopy(after);recovered['epoch']+=1;recovered['world']['pets']['0:0']['stats'][11]-=10
        d.check_active_assets(x,recovered,'recovered')
        self.assertTrue(x.report['partial_reasons'])
        self.assertIn('cross_entry',x.report['active_asset_observations']['recovered']['vitals'][0]['category'])
        for mutate in (lambda q:q['world']['player'].update(gold=1),
                       lambda q:q['world']['pets']['0:2'].update(name='replacement'),
                       lambda q:q['world']['pets']['0:2'].update(generation=999),
                       lambda q:q['world']['pets']['0:2']['stats'].__setitem__(1,999),
                       lambda q:q['world']['inventory']['equipment']['1'].update(item=9316),
                       lambda q:q['world']['pets']['1:0']['stats'].__setitem__(11,105)):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):d.check_active_assets(session(s),bad,'bad')

    def test_recovery_and_cast_only_once_without_lifecycle_or_fabricated_ack(self):
        s=state();body=d.intent(s,P21);fresh=deepcopy(s);fresh['epoch']+=1
        x=session(s);x.wait.return_value=fresh;x.state.return_value=s
        x.report['protected_initial_assets']=d.active_assets(s['world'])
        x.report['requests']=[dict(path=d.CAST_PATH,body=body)]
        d.recover_cast_error(x);d.recover_cast_error(x)
        self.assertEqual(x.write.call_count,1);x.click.assert_not_called()
        self.assertEqual(x.write.call_args.args[:2],('/api/resync',{'epoch':s['epoch']}))
        with self.assertRaises(AssertionError):d.cast_once(x,body)
        fresh['packet_counts']['zone:send:152']=1
        with self.assertRaises(AssertionError):d.recover_unknown(x,fresh,{},body)

    def test_shared_preparation_has_finite_map_and_recoverable_guard(self):
        s=state();x=session(s)
        with patch.object(d,'prepare_monster_target',return_value=s) as prepare:
            self.assertIs(d.prepare_active_target(x,P21),s)
        args=prepare.call_args
        self.assertEqual(args.kwargs['allowed_start_maps'],('111','112','113','114'))
        recover=args.kwargs['recoverable_selection']
        self.assertTrue(recover(AssertionError('No fresh stationary living monster within8; no cast')))
        self.assertFalse(recover(AssertionError('Fresh exact active profile/state0 and sufficient MP required')))
        self.assertEqual(args.args[1](s),d.intent(s,P21))

    def test_normal_ui_flow_uses_selected_slot_once_then_recovers_and_relogs(self):
        for profile in (P15,P21):
            for result in (0,1):
                with self.subTest(profile=profile,result=result):
                    s=state(profile);body=d.intent(s,profile);slot=body['caster']['slot'];skill=body['expected']['skill']
                    x=session(s,profile);x.source={};x.extra_sources=();x.report.update(errors=[],terminal_state={'phase':'offline'})
                    after=deepcopy(s);after['packet_counts']['zone:send:152']=1
                    after['pet_target_operation']=receipt(body,result)
                    if result==1:after['world']['pets']['0:'+str(slot)]['stats'][11]-=50
                    recovered=deepcopy(after);recovered['epoch']+=1;recovered['packet_counts'].pop('zone:send:152')
                    relogged=deepcopy(recovered);relogged['epoch']+=1
                    x.wait.side_effect=[after,recovered,relogged]
                    x.state.return_value=s
                    x.snapshot.side_effect=lambda label,current=None:s if current is None else current
                    def click(selector,path,payload,**kw):
                        x.report['requests'].append(dict(path=path,body=dict(payload,request_id='rid')))
                    x.click.side_effect=click
                    packets=[alarm(skill,result,caster=slot)]
                    if result==1:packets.insert(0,mp(662,slot))
                    with patch.object(d,'prepare_active_target',return_value=s),patch.object(d,'source_hashes',return_value={}),patch.object(d,'read_rows',return_value=rows(*packets,epoch=s['epoch'])):
                        d.run_active(x,Mock(),profile)
                    self.assertEqual(x.click.call_count,1)
                    self.assertEqual(x.click.call_args.args[0:2],('#pet-target-confirm',d.CAST_PATH))
                    choices=x.page.locator('#pet-target-caster').select_option.call_args_list
                    self.assertIn(((str(slot),),{}),choices)
                    self.assertEqual(x.write.call_args.args[:2],('/api/resync',{'epoch':s['epoch']}))
                    x.select_owned_character.assert_called_once_with(0,'arlen1707',label='relogin')
                    self.assertEqual(x.close.call_count,2)
                    self.assertTrue(x.report['source_hashes_stable'])
                    self.assertEqual(x.report['actual_outcome'],'failed' if result==0 else 'confirmed')

    def test_cli_fresh_t919_paths_and_no_revival(self):
        for profile,skill in ((P15,15),(P21,21)):
            argv=['--execute','--gateway-pid','123','--profile',profile,'--output',f'var/t919-pet{skill}-actual01']
            a=d.arguments(argv);self.assertEqual(d.output_path(a).name,f't919-pet{skill}-actual01')
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.arguments(argv+['--revive-first'])
            a.output=f'var/t915-pet{skill}-actual01'
            with self.assertRaises(AssertionError):d.output_path(a)


if __name__=='__main__':unittest.main()
