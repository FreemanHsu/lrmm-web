"""T974 finite synthetic driver tests: no browser, server, account or network."""
import _paths
import base64
from copy import deepcopy
import json
import subprocess
import unittest
from unittest.mock import Mock, patch

import test_owner_weaken_live_driver as old
d=old.d


def state(skill=9, *, moved=True):
    s=old.state(skill);s['world']['map']='003'
    owner=s['latest'][0]
    owner.update(generation=0,motion_revision=2 if moved else 0,
                 cell=[20,30],target=[21,30] if moved else [20,30])
    s['world']['owner_motion_eligibility']=dict(epoch=s['epoch'],entry_generation=2,
        generation=1 if moved else 0,kind='move' if moved else 'entry',confirmed=moved,
        target=owner['target'][:],motion_revision=owner['motion_revision'] if moved else None)
    s['world']['map_collision']=dict(status='active',epoch=s['epoch'],entry_generation=2,
        map='003',revision=1,map_sha256='a'*64,width=256,height=256,
        flags_b64=base64.b64encode(bytes(65536)).decode(),
        metadata_b64=base64.b64encode(bytes(131072)).decode(),complete=False)
    return s


def transport(skill=9):
    before=state(skill,moved=False);after=state(skill)
    x=Mock();x.report={'requests':[],'errors':[]};x.page.evaluate.return_value=True
    flow=d.Flow(x,before,prepared=True,skill=skill,moving=True)
    flow.check=Mock(side_effect=lambda s,*a,**k:s)
    x.report['requests'].append(dict(path='/api/move',http_status=200,
        body=dict(epoch=after['epoch'],actors=[dict(slot=0,generation=0,target=[21,30])])))
    after['packet_counts']['zone:send:114']=before['packet_counts'].get('zone:send:114',0)+1
    x.state.return_value=after;x.snapshot.return_value=after
    return x,flow,after


class OwnerMotionLiveTests(unittest.TestCase):
    def test_explicit_prepared_cast_only_and_legacy_static_unchanged(self):
        for kw in (dict(),dict(prepared=True,stationary_only=True),dict(prepared=True,stop_after='allocation')):
            with self.assertRaisesRegex(AssertionError,'Moving prepared requires'):
                d.validate_mode(moving=True,**kw)
        d.validate_mode(moving=True,prepared=True)
        s=state()
        with self.assertRaisesRegex(AssertionError,'Fresh stationary owner'):d.cast_intent(s)
        for skill in (9,10):
            body=d.cast_intent(state(skill),skill,moving=True)
            self.assertEqual(set(body),{'epoch','expected','target'})
            expected=dict(skill=skill,level=1,mp=100)
            if skill==9:expected['target_motion_revision']=0
            self.assertEqual(body['expected'],expected)
            self.assertEqual(body['target']['key'],'4:22')
        for skill in (4,8,True,'10'):
            with self.assertRaises(AssertionError):d.cast_intent(s,skill,moving=True)

    def test_cli_invalid_combination_stops_before_output_or_execution(self):
        base=['--execute','--output','var/t937-weaken-actual-test','--gateway-pid','1','--moving-prepared']
        for extra in ([],['--prepared-cast','--stationary-only'],['--prepared-cast','--stop-after','allocation']):
            with patch.object(d,'run') as run, self.assertRaisesRegex(AssertionError,'Moving prepared requires'):
                d.main(base+extra)
            run.assert_not_called()

    def test_current_nonstationary_command_and_collision_required(self):
        edits=[lambda s:s['latest'][0].update(target=[20,30]),
               lambda s:s['latest'][0].update(position_valid=False),
               lambda s:s['latest'][0].update(generation=1),
               lambda s:s['latest'][0].update(motion_revision=1)]
        for field,value in (('confirmed',False),('kind','stop'),('epoch',9),('entry_generation',3),
                            ('motion_revision',1),('generation',0),('target',[22,30])):
            edits.append(lambda s,k=field,v=value:s['world']['owner_motion_eligibility'].update({k:v}))
        for field,value in (('epoch',9),('entry_generation',3),('map','057'),('status','inactive'),
                            ('revision',None),('flags_b64','!'),('metadata_b64',''),('width',255)):
            edits.append(lambda s,k=field,v=value:s['world']['map_collision'].update({k:v}))
        for index,edit in enumerate(edits):
            with self.subTest(index=index):
                s=state();edit(s)
                with self.assertRaises(AssertionError):d.cast_intent(s,moving=True)

    def test_complete_geometry_rejects_far_c_near_t_and_off_route_exit(self):
        for c,t,m in (([10,30],[18,30],[19,30]),([14,30],[22,30],[22,30])):
            s=state();s['latest'][0].update(cell=c,target=t)
            s['world']['owner_motion_eligibility']['target']=t
            s['world']['entities']['4:22'].update(cell=m,target=m)
            if c==[14,30]:
                # Endpoints fit; native full square contains an off-route exit.
                meta=bytearray(131072);i=2*(30*256+38);meta[i:i+2]=(100).to_bytes(2,'little')
                s['world']['map_collision']['metadata_b64']=base64.b64encode(meta).decode()
            with self.assertRaisesRegex(AssertionError,d.NO_TARGET):d.cast_intent(s,moving=True)
        for edit in (dict(hp=0),dict(status=1),dict(target=[23,30]),dict(entry_generation=0),dict(kind=3)):
            s=state();s['world']['entities']['4:22'].update(edit)
            with self.assertRaises(AssertionError):d.cast_intent(s,moving=True)
        s=state();frozen=deepcopy(s);d.cast_intent(s,moving=True);self.assertEqual(s,frozen)

    def test_selection_requires_actual_this_run_move_and_current_ui(self):
        x,flow,s=transport();self.assertEqual(d.moving_selection(x,flow,s)['target']['key'],'4:22')
        for mutation in ('no_move','failed_http','old_epoch','different_target','no_ui','old_revision'):
            with self.subTest(mutation=mutation):
                x,flow,s=transport()
                if mutation=='no_move':x.report['requests']=[];s['packet_counts'].pop('zone:send:114')
                if mutation=='failed_http':x.report['requests'][0]['http_status']=409
                if mutation=='old_epoch':x.report['requests'][0]['body']['epoch']=9
                if mutation=='different_target':x.report['requests'][0]['body']['actors'][0]['target']=[22,30]
                if mutation=='no_ui':x.page.evaluate.return_value=False
                if mutation=='old_revision':flow.initial['latest'][0]['motion_revision']=2
                with self.assertRaises(AssertionError):d.moving_selection(x,flow,s)
                x.click.assert_not_called();x.write.assert_not_called()

    def test_moving_flow_forbids_economy_other_skill_and_extra_writes(self):
        for skill in (9,10):
            x,flow,s=transport(skill)
            for stage in ('returned','learned','allocated'):
                with self.assertRaises(AssertionError):flow.once(stage,'#x',{})
            for path,code in (('/api/skills/learn',166),('/api/skills/allocate',72),
                              ('/api/resync',100),('/api/skill/owner-'+('bind' if skill==9 else 'weaken'),152)):
                x.report['requests'].append(dict(path=path));bad=deepcopy(s)
                bad['packet_counts']['zone:send:'+str(code)]=bad['packet_counts'].get('zone:send:'+str(code),0)+1
                with self.assertRaises(AssertionError):flow.budget(bad)
                x.report['requests'].pop()
            bad=deepcopy(s);bad['packet_counts']['zone:send:152']=1
            with self.assertRaises(AssertionError):flow.budget(bad)
            x.click.assert_not_called()

    def test_movement_and_time_caps_stop_before_write(self):
        x,flow,s=transport()
        with patch.object(d.time,'monotonic',return_value=flow.started+1801):
            with self.assertRaisesRegex(AssertionError,'time budget'):flow.moving_limits()
        x.report['requests']*=140
        flow.moving_limits()
        with self.assertRaisesRegex(AssertionError,'movement budget'):flow.moving_limits(before_move=True)
        x.report['requests'].append(x.report['requests'][0])
        with self.assertRaises(AssertionError):flow.moving_limits()

    def test_near_fresh_target_still_walks_once_and_never_resyncs(self):
        x,flow,after=transport();before=state(moved=False)
        x.snapshot.return_value=before;x.page.evaluate.return_value=dict(cell=[21,30],key='4:22')
        with patch.object(d,'checked_walk',return_value=after) as walk, \
             patch.object(d,'moving_selection',return_value={}) as selection, \
             patch.object(d,'recover_target_position') as resync,patch.object(d,'approach_visible_monster') as approach:
            # Start this preparation before its synthetic ordinary move.
            x.report['requests']=[]
            d.prepare_moving_target(x,flow)
        walk.assert_called_once_with(x,flow,[21,30],limit=2)
        selection.assert_called_once_with(x,flow,after)
        approach.assert_not_called();resync.assert_not_called();x.click.assert_not_called()

    def test_far_target_uses_existing_single_approach_then_short_segment(self):
        x,flow,after=transport();before=state(moved=False)
        before['world']['entities']['4:22'].update(cell=[31,30],target=[31,30])
        x.report['requests']=[];x.snapshot.return_value=before
        x.page.evaluate.return_value=dict(cell=[25,30],key='4:22')
        with patch.object(d,'approach_visible_monster',return_value=after) as approach, \
             patch.object(d,'checked_walk',return_value=after) as walk,patch.object(d,'moving_selection'), \
             patch.object(d,'recover_target_position') as resync:
            d.prepare_moving_target(x,flow)
        approach.assert_called_once();self.assertIn('walker',approach.call_args.kwargs)
        walk.assert_called_once_with(x,flow,[25,30],limit=2);resync.assert_not_called()

    def test_missing_short_goal_stops_without_cast_or_fallback(self):
        x,flow,s=transport();x.report['requests']=[];x.snapshot.return_value=state(moved=False)
        x.page.evaluate.return_value=None
        with patch.object(d,'checked_walk') as walk,patch.object(d,'recover_target_position') as resync:
            with self.assertRaisesRegex(AssertionError,'No bounded safe'):d.prepare_moving_target(x,flow)
        walk.assert_not_called();resync.assert_not_called();x.click.assert_not_called()

    def test_short_goal_waits_readonly_once_for_current_target(self):
        x,flow,after=transport();before=state(moved=False)
        x.report['requests']=[];x.snapshot.return_value=before
        x.page.evaluate.side_effect=[None,dict(cell=[21,30],key='4:22')]
        def wait(predicate,timeout):
            self.assertEqual(timeout,30);self.assertTrue(predicate(before));return before
        x.wait.side_effect=wait
        with patch.object(d,'checked_walk',return_value=after)as walk,patch.object(d,'moving_selection'),patch.object(d,'recover_target_position')as resync:
            d.prepare_moving_target(x,flow)
        x.wait.assert_called_once();walk.assert_called_once_with(x,flow,[21,30],limit=2)
        resync.assert_not_called();x.write.assert_not_called();x.click.assert_not_called()

    def test_readonly_short_goal_timeout_never_moves_or_casts(self):
        x,flow,_=transport();x.report['requests']=[];x.snapshot.return_value=state(moved=False)
        x.page.evaluate.return_value=None;x.wait.side_effect=AssertionError('bounded readonly timeout')
        with patch.object(d,'checked_walk')as walk,patch.object(d,'recover_target_position')as resync:
            with self.assertRaisesRegex(AssertionError,'bounded readonly timeout'):d.prepare_moving_target(x,flow)
        self.assertEqual(x.wait.call_args.kwargs,dict(timeout=30));walk.assert_not_called();resync.assert_not_called();x.click.assert_not_called()

    def test_cancel_reselects_current_target_and_unknown_cast_is_never_retried(self):
        for skill in (9,10):
            x,flow,before=transport(skill);fresh=deepcopy(before)
            target=fresh['world']['entities'].pop('4:22');target.update(key='4:23',id=23,entry_generation=4)
            fresh['world']['entities']['4:23']=target;x.state.return_value=fresh
            x.click.side_effect=RuntimeError('Unknown send; no retry')
            with patch.object(d,'prepare_moving_target',return_value=before), \
                 patch.object(d,'recover_target_position') as resync:
                with self.assertRaisesRegex(RuntimeError,'Unknown send'):
                    d.cast_and_recover(x,flow,before,Mock())
            body=x.click.call_args.args[2]
            self.assertEqual(body['target']['key'],'4:23')
            self.assertEqual(body['expected']['skill'],skill)
            self.assertEqual(set(body),{'epoch','expected','target'})
            self.assertEqual(flow.attempted,{'cast'})
            self.assertEqual(x.report['zero_post_cancels'],[flow.mode['label']+'-preview'])
            with self.assertRaises(AssertionError):flow.once('cast','#x',body)
            x.click.assert_called_once();resync.assert_not_called()

    def test_cancel_or_preconfirm_motion_drift_stops_with_zero98(self):
        for after_cancel in (True,False):
            x,flow,s=transport();bad=deepcopy(s);bad['world']['owner_motion_eligibility']['confirmed']=False
            # cancel_preview reads twice, then reselect, then final before confirm.
            x.state.side_effect=[s,s,bad if after_cancel else s,bad]
            with patch.object(d,'prepare_moving_target',return_value=s),patch.object(d,'recover_and_relogin') as recovery:
                with self.assertRaises(AssertionError):d.cast_and_recover(x,flow,s,Mock())
            x.click.assert_not_called();recovery.assert_not_called();self.assertFalse(flow.attempted)

    def test_confirmed_moving_cast_retains_actual99_mp_and_recovery(self):
        for skill in (9,10):
            x,flow,before=transport(skill);after,_,alarm,mp=old.cast_fixture(skill)
            after['packet_counts']=dict(before['packet_counts'],**{'zone:send:152':1})
            x.wait.return_value=after
            x.click.side_effect=lambda selector,path,body,**kw:x.report['requests'].append(dict(path=path,body=dict(body,request_id='rid')))
            with patch.object(d,'prepare_moving_target',return_value=before), \
                 patch.object(d,'read_rows',return_value=old.rows(alarm,mp)), \
                 patch.object(d,'recover_and_relogin') as recovery:
                d.cast_and_recover(x,flow,before,Mock())
            self.assertEqual(x.report['status'],'confirmed_flow_recovery_relogin')
            self.assertTrue(x.report['receipts']['cast']['exact_initial_debit'])
            self.assertEqual(x.click.call_count,1);recovery.assert_called_once_with(x,flow)

    def test_readonly_ui_match_rejects_local_and_projection_drift(self):
        s=state();expected=dict(epoch=s['epoch'],owner=s['latest'][0],proof=s['world']['owner_motion_eligibility'],
            collision=s['world']['map_collision'],target=s['world']['entities']['4:22'],ui='ownerWeakenUI')
        script='''const assert=require('assert');const input=JSON.parse(require('fs').readFileSync(0,'utf8')),e=input.expected;
const check=eval('('+input.check+')');const clone=x=>JSON.parse(JSON.stringify(x));
let progress='reached';global.window={ownerWeakenUI:{v:{ownerMotionEnvelope:()=>({mode:'reported_motion_envelope'})}}};
function reset(){progress='reached';global.worldPreview={live:{ready:true,epoch:e.epoch,pending:new Set(),motion:new Map([[0,clone(e.owner)]]),collision:{current:{projection:clone(e.collision)}}},liveWorld:{owner_motion_eligibility:clone(e.proof),map_collision:clone(e.collision),entities:{[e.target.key]:clone(e.target)}},moveProgress:()=>progress};}
reset();assert.strictEqual(check(e),true);
for(const mutate of [()=>progress='moving',()=>progress='invalidated',()=>worldPreview.live.epoch++,()=>worldPreview.live.pending.add('move'),()=>worldPreview.live.motion.get(0).motion_revision++,()=>worldPreview.liveWorld.owner_motion_eligibility.confirmed=false,()=>worldPreview.live.collision.current.projection.revision++,()=>worldPreview.liveWorld.entities[e.target.key].entry_generation++]){reset();mutate();assert.ok(!check(e));}
console.log('current UI match: 9 finite cases passed');'''
        result=subprocess.run(['node','-e',script],input=json.dumps(dict(expected=expected,check=d.MOVING_UI_MATCH)),capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_short_goal_uses_finite_current_data_and_shared_geometry(self):
        script='''const assert=require('assert'),input=JSON.parse(require('fs').readFileSync(0,'utf8'));
const choose=eval('('+input.choose+')');global.window={OwnerMotionEnvelope:require(input.helper)};
const metadata=Buffer.alloc(131072).toString('base64'),actor={cell:{x:20,y:30},serverSlot:0,generation:0,action:null,route:[],segment:null};
let plans=0;const world={live:{ready:true,pending:new Set(),motion:new Map([[0,{cell:[20,30],generation:0}]])},liveWorld:{map_collision:{metadata_b64:metadata}},sim:{player:actor,pets:[]},nav:{flags:new Uint8Array(65536),findNative:(from,to)=>({status:'ok',path:[from,to]})},planMove:goal=>{plans++;return {status:'ok',shortened:false,path:[actor.cell,goal],actors:[{slot:0,generation:0,target:[goal.x,goal.y]}]}}};
global.worldPreview=world;
const entity={key:'4:22',kind:4,hp:100,status:0,resource:269,entry_generation:3,cell:[22,30]};world.liveWorld.entities={'4:22':entity};assert.deepStrictEqual(choose([entity]),{cell:[21,30],key:'4:22'});
const far={...entity,key:'4:99',cell:[100,100]};world.liveWorld.entities[far.key]=far;
plans=0;assert.strictEqual(choose([far]),null);assert.strictEqual(plans,16);
plans=0;assert.strictEqual(choose([{...entity,entry_generation:2}]),null);assert.strictEqual(plans,0);
plans=0;world.planMove=()=>{plans++;return {status:'blocked'}};assert.strictEqual(choose([entity]),null);assert.strictEqual(plans,16);
plans=0;world.live.pending.add('move');assert.strictEqual(choose([entity]),null);assert.strictEqual(plans,0);
console.log('short current goal: 5 finite cases passed');'''
        result=subprocess.run(['node','-e',script],input=json.dumps(dict(choose=d.SHORT_MOTION_GOAL,
            helper=str(_paths.ROOT/'web/owner-motion-envelope.js'))),capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)


if __name__=='__main__':unittest.main()
