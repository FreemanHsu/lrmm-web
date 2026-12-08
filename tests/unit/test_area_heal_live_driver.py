"""Offline contracts for the finite --heal12 driver; no browser or transport."""
import _paths
from copy import deepcopy
from itertools import permutations
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_area_stun_live as driver


def delta(kind,index,value):
    return bytes([0xbd,kind,index])+struct.pack('<H',value)


def area(rows,*,owner=22,center=22,level=2,result=1):
    return struct.pack('<BHBHBHBH',0x95,(3<<13)|owner,3,center,result,12,level,len(rows))+b''.join(
        struct.pack('<BHHB',r,(k<<13)|i,v,r) for k,i,r,v in rows)


def raw(packets):
    return [dict(epoch=7,data=p.hex()) for p in packets]


class AreaHealDriverTests(unittest.TestCase):
    def setUp(self):
        self.target=dict(kind=3,id=22,generation=0,resource=0)
        self.pet=dict(kind=0,id=22,generation=9,resource=422)
        self.owned=[dict(self.target,hp=400,max_hp=500),dict(self.pet,hp=600,max_hp=600)]
        self.rows=[(3,22,1,150),(0,22,1,180)]

    def receipt(self,rows=None):
        return dict(status='confirmed',raw_result=1,mp_observed=True,area_observed=True,target=self.target,
            results=[dict(kind=k,id=i,raw_result=r,value=v,
                          target=self.target if k==3 and i==22 else self.pet if k==0 and i==22 else None,
                          hp_observed=True if i==22 else None) for k,i,r,v in (self.rows if rows is None else rows)])

    def proof(self,packets,epoch=7):
        return driver.heal12_proofs(raw(packets),epoch,self.target,self.owned,200)

    def state(self):
        stats=[0]*10+[400,200,500,300]
        return dict(epoch=7,connected=True,ready=True,phase='online',pending=None,
            packet_counts={'zone:send:100':1,'zone:send:105':1},area_heal_capability=driver.HEAL12_PROFILE.copy(),
            latest=[dict(slot=0,generation=0,cell=[10,20],target=[10,20],position_valid=True)],
            world=dict(map='113',player=dict(entity_id=22,name='arlen1707',type=0,hp=400,max_hp=500,stats=stats,cell=[10,20]),
                pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True,
                synthesis_techniques_complete=True,synthesis_techniques=[0,2],initial_sections={'0x44':{'opaque':'all'}},
                skills=[dict(skill=12,level=2)],skill_points=90,quests={},inventory={'pocket':{},'equipment':{}},
                pets={},entities={},combat={'target':None},pickup_pending=None))

    def test_fresh_self_select_and_unsafe_entry_guards(self):
        s=self.state();target,owned=driver.select_heal12(s)
        self.assertEqual(target,self.target);self.assertEqual(owned,[self.owned[0]])
        for edit in (lambda s:s['world']['entities'].update({'0:23':dict(kind=0,id=23)}),
                     lambda s:s['world']['entities'].update({'3:23':dict(kind=3,id=23)}),
                     lambda s:s['latest'][0].update(target=[11,20]),
                     lambda s:s['latest'][0].update(position_requires_resync=True),
                     lambda s:s['world']['player']['stats'].__setitem__(11,99),
                     lambda s:s['world']['skills'].append(dict(skill=12,level=1)),
                     lambda s:s['world'].update(synthesis_techniques_complete=False),
                     lambda s:s['world']['player'].update(name='someone_else')):
            state=deepcopy(s);edit(state)
            with self.assertRaises(AssertionError):driver.select_heal12(state)

    def test_independent_hp_order_and_full_hp_same_value(self):
        packets=[delta(3,10,500),delta(0,10,600),delta(3,11,100),area(self.rows)]
        for sequence in permutations(packets):
            proof=self.proof(sequence);driver.verify_heal12_proofs(proof,self.receipt(),self.owned)
            self.assertEqual(proof['area_results'][0]['parsed']['results'][1]['value'],180)
            self.assertEqual([s['observations'][0]['value'] for s in proof['hp_streams']],[500,600])

    def test_natural_mp_before_and_after_debit_not_fixed_result_mp(self):
        packets=[delta(3,11,207),delta(3,10,500),delta(3,11,107),delta(0,10,600),delta(3,11,114),area(self.rows)]
        proof=self.proof(packets);driver.verify_heal12_proofs(proof,self.receipt(),self.owned)
        self.assertEqual([(p['before'],p['after']) for p in proof['adjacent_mp_debits']],[(207,107)])
        self.assertEqual(proof['owner_mp'][-1]['after'],114)
        # A second fall cannot hide behind one correct100MP interval.
        with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof(packets+[delta(3,11,113)]),self.receipt(),self.owned)

    def test_owner33b_and_pet31b_layouts_keep_distinct_tails(self):
        owner=b'\xbc\x03'+struct.pack('<14HHB',*([0]*10+[500,100,500,300]),47,16)
        pet=b'\xbc\x00'+struct.pack('<14HB',*([0]*10+[600,30,600,50]),255)
        proof=self.proof([owner,pet,area(self.rows)])
        driver.verify_heal12_proofs(proof,self.receipt(),self.owned)
        self.assertEqual(bytes.fromhex(proof['hp_streams'][0]['observations'][0]['raw'])[-3:],b'\x2f\x00\x10')
        for packet in (owner[:-2],pet+b'\0\0'):
            with self.assertRaises(AssertionError):self.proof([packet])

    def test_actual_list_zero_and_foreign_same_slot_never_require_own_hp(self):
        for rows in ([],[(0,23,1,65535)]):
            proof=self.proof([delta(3,11,100),area(rows)])
            driver.verify_heal12_proofs(proof,self.receipt(rows),self.owned)
        foreign=self.receipt([(0,23,1,65535)]);foreign['results'][0].update(target=self.pet,hp_observed=True)
        with self.assertRaises(AssertionError):driver.verify_heal12_proofs(proof,foreign,self.owned)

    def test_missing_proofs_rejection_and_changed_generation_are_not_success(self):
        packets=[delta(3,10,500),delta(0,10,600),delta(3,11,100),area(self.rows)]
        for index in range(len(packets)):
            with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof(packets[:index]+packets[index+1:]),self.receipt(),self.owned)
        for edit in (lambda op:op.update(status='rejected',raw_result=2),
                     lambda op:op['results'][1].update(target=dict(self.pet,generation=10)),
                     lambda op:op['results'][1].update(hp_observed=False),
                     lambda op:op['results'][1].update(value=181)):
            op=self.receipt();edit(op)
            with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof(packets),op,self.owned)
        with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof(packets+[b'\x53\0']),self.receipt(),self.owned)

    def test_other_epoch_source_center_level_and_duplicate_lists_do_not_confirm(self):
        stats=[delta(3,10,500),delta(0,10,600),delta(3,11,100)]
        for packet in (area(self.rows,owner=23),area(self.rows,center=23),area(self.rows,level=1)):
            with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof(stats+[packet]),self.receipt(),self.owned)
        with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof(stats+[area(self.rows)],epoch=8),self.receipt(),self.owned)
        repeated=self.rows+self.rows[:1]
        with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof(stats+[area(repeated)]),self.receipt(repeated),self.owned)

    def test_no_predicted_members_and_unknown_own_slot_fails(self):
        rows=[(3,22,1,150)]
        driver.verify_heal12_proofs(self.proof([delta(3,10,500),delta(3,11,100),area(rows)]),self.receipt(rows),self.owned)
        rows=[(1,22,1,150)]
        with self.assertRaises(AssertionError):driver.verify_heal12_proofs(self.proof([delta(1,10,500),delta(3,11,100),area(rows)]),self.receipt(rows),self.owned)

    def test_assets_allow_recorded_cross_entry_hp_rollback_but_not_asset_loss(self):
        before=self.state();after=deepcopy(before)
        after['world']['player'].update(hp=500);after['world']['player']['stats'][10]=500
        after['world']['player']['stats'][11]=107
        driver.heal12_assets(before,after,before,1)
        recovered=deepcopy(after);recovered['epoch']=8
        recovered['world']['player']['hp']=395;recovered['world']['player']['stats'][10]=395
        report=driver.heal12_assets(before,recovered,after,2)
        self.assertTrue(report['crossed_epoch']);self.assertEqual(report['vitals'][0]['after'],395)
        recovered['world']['skill_points']=89
        with self.assertRaises(AssertionError):driver.heal12_assets(before,recovered,after,2)
        with self.assertRaises(AssertionError):driver.heal12_assets(before,before,after,2)

    def test_asset_difference_arrays_survive_normalization_and_caller_mutation(self):
        from pet_view import PetView
        from test_owner_pet_session import packet
        before=self.state()
        before['world']['pets']['0:0']=dict(PetView(packet(storage=0,slot=0)).public()['view'],stats_current=True,generation=9)
        after=deepcopy(before)
        pet=next(p for p in after['world']['pets'].values() if p['storage']==0)
        key=next(k for k,p in after['world']['pets'].items() if p is pet)
        old=pet['stats'][10];pet['stats'][10]+=1;pet['hp']=pet['stats'][10]
        report=driver.heal12_assets(before,after,before,1)
        change=next(r for r in report['differences'] if r['path']==f'/pets/{key}/stats')
        self.assertEqual(change['before'][10],old)
        self.assertEqual(change['after'][10],old+1)
        after['world']['pets'][key]['stats'][10]=0
        self.assertEqual(change['after'][10],old+1)

    def test_original_entry_single98_budget_is_reused(self):
        before=self.state();after=deepcopy(before);after['packet_counts']['zone:send:152']=1
        driver.check_cast_counts(before,after)
        for edit in (lambda s:s['packet_counts'].update({'zone:send:152':2}),
                     lambda s:s['packet_counts'].update({'zone:send:114':1}),lambda s:s.update(epoch=8)):
            state=deepcopy(after);edit(state)
            with self.assertRaises(AssertionError):driver.check_cast_counts(before,state)


if __name__=='__main__':unittest.main()
