"""T1250 selected1027 raw/full-asset checks; synthetic model packets only."""
from copy import deepcopy
import struct
import unittest
import test_synergy_upgrade_assets as f
from test_equipment_intent import delta
from synergy_upgrade import synergy_capability,synergy_capabilities

a=f.a


class BlessedSynergyAssetsTests(unittest.TestCase):
    def proof(self,base,previous,state,records,rows):
        return a.synergy_asset_observation(base,previous,state,records,rows,material_item=1027)

    def test_closed_mode_and_detached_exact_five_fields(self):
        old=a.synergy_mode();new=a.synergy_mode(1027)
        self.assertEqual(set(new),{'material_item','target_item','equipment_slot','equipment_capability','capability'})
        self.assertEqual((old['material_item'],old['target_item'],old['equipment_slot']),(1018,9004,6))
        self.assertEqual((new['material_item'],new['target_item'],new['equipment_slot']),(1027,9003,2))
        self.assertEqual(old['equipment_capability'],a.CAP);self.assertEqual(new['capability'],synergy_capability(1027))
        new['capability']['target_items'].append(9004);new['equipment_capability']['allowed_slots'].append(6)
        self.assertEqual(a.synergy_mode(1027)['equipment_capability']['allowed_slots'],[2])
        self.assertEqual(a.synergy_mode(1027)['capability']['target_items'],[9003])
        for value in (True,False,1027.0,'1027',9003,875,None,[]):
            with self.assertRaises(AssertionError):a.synergy_mode(value)

    def test_full_fixed_success_clean_refusal_and_recovery(self):
        for code in (0,5,6):
            base,end,records,rows=f.chain(code,material_item=1027);unchanged=deepcopy((base,end,records,rows))
            result=self.proof(base,records[1]['after'],end,records,rows)
            self.assertEqual(result['selection']['equipment_slot'],2)
            self.assertEqual(end['world']['inventory']['equipment']['2']['synergy_level'],25 if code==0 else 24)
            self.assertEqual(result['proofs'][1]['outcome'],'upgraded'if code==0 else'rejected')
            self.assertEqual(end['world']['inventory']['equipment']['6'],base['world']['inventory']['equipment']['6'])
            self.assertEqual(end['world']['inventory']['pocket']['14'],base['world']['inventory']['pocket']['14'])
            self.assertEqual((base,end,records,rows),unchanged)
            recovered,entry=f.recovery(end);self.proof(base,end,recovered,records,rows+entry)

    def test_dynamic_source_first_empty_and_last_item(self):
        base=f.fresh(material_item=1027);p=base['world']['inventory']['pocket']
        p['79']=dict(p.pop('13'),slot=79,count=1)
        selection=a.synergy_selection(base,material_item=1027)
        self.assertEqual((selection['material_slot'],selection['empty_slot']),(79,13))
        one,r1,rows=f.equipment(base,'unequip',material_item=1027)
        two,r2,more=f.upgrade(one,material_item=1027);rows+=more
        end,r3,more=f.equipment(two,'equip',material_item=1027);rows+=more
        self.proof(base,base,end,[r1,r2,r3],rows);self.assertNotIn('79',end['world']['inventory']['pocket'])

    def test_capability_removal_pollution_cross_mode_rejected(self):
        base=f.fresh(material_item=1027)
        for change in ('missing','single','duplicate','unknown','bool','slot','other_target'):
            bad=deepcopy(base)
            if change=='missing':del bad['synergy_upgrade_capabilities']
            elif change=='single':bad['synergy_upgrade_capabilities']={'profiles':[synergy_capability()]}
            elif change=='duplicate':bad['synergy_upgrade_capabilities']['profiles'].append(synergy_capability(1027))
            elif change=='unknown':bad['synergy_upgrade_capabilities']['profiles'][1]['material_item']=1028
            elif change=='bool':bad['synergy_upgrade_capabilities']['profiles'][1]['quantity']=True
            elif change=='slot':bad['equipment_capabilities']['items']['9003']['allowed_slots']=[6]
            else:bad['world']['inventory']['equipment']['2']['item']=9004
            with self.subTest(change=change),self.assertRaises(AssertionError):a.synergy_selection(bad,material_item=1027)
        with self.assertRaises(AssertionError):a.synergy_selection(base) # Old9004 now25 remains ineligible.
        _,end,rs,rows=f.chain(material_item=1027);bad=deepcopy(rs[1]['after']);bad['synergy_upgrade_capabilities']['profiles'].pop()
        with self.assertRaises(AssertionError):a.synergy_upgrade_proof(rs[1]['before'],bad,rs[1]['body'],rows,material_item=1027)
        with self.assertRaises(AssertionError):a.synergy_upgrade_proof(rs[1]['before'],rs[1]['after'],rs[1]['body'],rows)

    def test_wrong_equipment_slot_remote_actor_full_source_and_uuid(self):
        base,end,records,rows=f.chain(material_item=1027)
        for change in ('slot','actor','source','uuid','before_capability'):
            r=deepcopy(records[0]);raw=deepcopy(rows)
            if change=='slot':
                packet=bytearray.fromhex(raw[2]['data']);packet[5]=6;raw[2]['data']=packet.hex()
            elif change=='actor':
                packet=bytearray.fromhex(raw[2]['data']);packet[1:3]=(base['world']['player']['entity_id']+1).to_bytes(2,'little');raw[2]['data']=packet.hex()
            elif change=='source':r['body']['expected_item']['option_level']+=1
            elif change=='uuid':r['body']['request_id']='different-request'
            else:r['before']['synergy_upgrade_capabilities']['profiles'].pop()
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):
                a.synergy_equipment_proof(r['before'],r['after'],r['body'],raw,'unequip',material_item=1027)

    def test_code2_and_late85_never_supply_continuation_proof(self):
        base=f.fresh(material_item=1027);one,r1,rows=f.equipment(base,'unequip',material_item=1027)
        after,r2,rr=f.upgrade(one,2,material_item=1027);rows+=rr
        self.assertEqual(r2['receipt']['status'],'conflict');self.assertIsNone(r2['receipt']['expected_after']['target'])
        with self.assertRaises(AssertionError):a.synergy_upgrade_proof(one,after,r2['body'],rows,material_item=1027)
        pocket=after['world']['inventory']['pocket'];ms,ts=r2['body']['material_slot'],r2['body']['target_slot']
        pocket[str(ms)]['count']-=1;pocket[str(ts)]['synergy_level']-=1
        for offset,slot in enumerate((ms,ts),1):
            rows.append(dict(epoch=after['epoch'],received_ms=one['bridge_ms']+100+offset*100,data=delta(slot,pocket[str(slot)]).hex()))
        r2['after']=deepcopy(after)
        with self.assertRaises(AssertionError):self.proof(base,one,after,[r1,r2],rows)

    def test_complete_nontarget_assets_and_nine_timers_remain_strict(self):
        base,end,records,rows=f.chain(material_item=1027)
        for change in ('old1018','old9004','gold','pet','quests','budget','effects','timer'):
            bad=deepcopy(end);w=bad['world']
            if change=='old1018':w['inventory']['pocket']['14']['count']-=1
            elif change=='old9004':w['inventory']['equipment']['6']['synergy_level']-=1
            elif change=='gold':w['player']['gold']-=1
            elif change=='pet':w['pets']['1:0']['stats'][1]+=1
            elif change=='quests':w['quests']['169']=2
            elif change=='budget':w['player']['budget']+=1;bad['latest'][0]['budget']+=1
            elif change=='effects':w['skill_effects']['known_absent']=[1]
            else:w['inventory']['equipment']['1']['duration']-=1
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):self.proof(base,end,bad,records,rows)
        recovered,_=f.recovery(end)
        for group,items in recovered['world']['inventory'].items():
            for item in items.values():
                if (group,item['item'])in a.EXISTING_TIMERS:item['duration']-=1
        proof=self.proof(base,end,recovered,records,rows+f.entry_rows(recovered))
        self.assertEqual(sum(len(o['timers'])for o in proof['observations']),9)

    def test_old_and_new_bd_restore_full66_without_hiding_rollback(self):
        base,end,records,rows=f.chain(material_item=1027);advanced=deepcopy(end)
        advanced['world']['player']['stats'][10]+=1;advanced['world']['player']['hp']+=1
        recovered,entry=f.recovery(advanced)
        old_tail=dict(epoch=end['epoch'],received_ms=end['bridge_ms']+10,
                      data=(b'\xbd\x03\x0a'+struct.pack('<H',advanced['world']['player']['hp'])).hex())
        p=recovered['world']['player'];p['stats'][10]+=1;p['hp']+=1
        new_tail=dict(epoch=recovered['epoch'],received_ms=recovered['bridge_ms']-1,
                      data=(b'\xbd\x03\x0a'+struct.pack('<H',p['hp'])).hex())
        raw=rows+[old_tail]+entry+[new_tail];self.proof(base,end,recovered,records,raw)
        for change in ('missing_old','missing_new','rollback66','late_old','early_bd'):
            bad=deepcopy(raw)
            if change=='missing_old':bad.remove(old_tail)
            elif change=='missing_new':bad.remove(new_tail)
            elif change=='rollback66':
                row=next(r for r in bad if r['data'].startswith('66'))
                packet=bytearray.fromhex(row['data']);struct.pack_into('<H',packet,7+51+20,end['world']['player']['hp']);row['data']=packet.hex()
            elif change=='late_old':bad[len(rows)]['received_ms']=entry[0]['received_ms']+1
            else:bad[-1]['received_ms']=entry[0]['received_ms']-1
            with self.subTest(change=change),self.assertRaises(AssertionError):self.proof(base,end,recovered,records,bad)

    def test_cancel_and_refresh_do_not_grant_extra_write(self):
        base=f.fresh(material_item=1027);later=deepcopy(base);later['bridge_ms']+=10
        self.proof(base,base,later,[],[])
        base,end,records,rows=f.chain(material_item=1027);later=deepcopy(end);later['bridge_ms']+=10
        self.proof(base,end,later,records,rows)
        later['packet_counts']['zone:send:195']+=1
        with self.assertRaises(AssertionError):self.proof(base,end,later,records,rows)


if __name__=='__main__':unittest.main()
