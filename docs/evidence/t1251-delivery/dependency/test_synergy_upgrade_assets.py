"""T1225 synthetic three-stage receipts on historical793 full assets, never live1018.

Exported builders are shared only for offline driver integration. Every receipt
comes from the actual pure model; all generated raw packets are synthetic.
"""
from copy import deepcopy
import struct
import unittest
import test_refined_attack_assets as old
import synergy_upgrade_assets as a
from test_equipment_intent import record,delta,full
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from synergy_upgrade import SynergyUpgrade,synergy_capability,synergy_capabilities,synergy_result
from equipment_intent import EquipmentIntent


def fresh(*,material_item=1018):
    mode=a.synergy_mode(material_item)
    s=old.fixture();s['map']=s['world']['map']='057'
    s['world']['map_collision']['map']='057'
    s['world']['player']['effects']=[]
    s['world']['skill_effects']['effects']=[]
    s['world']['skill_effects']['known_absent']=[]
    s['synergy_upgrade_capability']=synergy_capability()
    if material_item==1027:
        s['synergy_upgrade_capabilities']=synergy_capabilities()
        s['equipment_capabilities']['items']['9003']=deepcopy(mode['equipment_capability'])
        # Explicit synthetic next-mode baseline; preserve the previous family's assets.
        s['world']['inventory']['pocket']['14']['count']=93
        s['world']['inventory']['equipment']['6']['synergy_level']=25
    s['equipment_operation']=None;s['world']['inventory_operation']=None
    s['world']['inventory_previous']=None
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
    return s


def _rows_for(before,packets):
    return [dict(epoch=before['epoch'],received_ms=before['bridge_ms']+100*(i+1),data=b.hex()) for i,b in enumerate(packets)]


def equipment(before,kind,*,material_item=1018):
    mode=a.synergy_mode(material_item);equipment_slot=mode['equipment_slot']
    after=deepcopy(before);inv=before['world']['inventory'];actor=before['world']['player']['entity_id']
    slot=(next(i for i in range(80) if str(i) not in inv['pocket']) if kind=='unequip' else
          next(r['slot']for r in inv['pocket'].values()if r['item']==mode['target_item']))
    item=inv['equipment'][str(equipment_slot)] if kind=='unequip' else inv['pocket'][str(slot)]
    body=dict(epoch=before['epoch'],equipment_slot=equipment_slot,expected_item=deepcopy(item),request_id='synthetic-'+kind)
    if kind=='equip':body['pocket_slot']=slot
    model=EquipmentIntent(kind,body['request_id'],before['epoch'],actor=actor,pocket_slot=slot if kind=='equip' else None,equipment_slot=equipment_slot,inventory=inv,sequence=0)
    p=after['world']['player'];p['stats'][1]+=((-11 if kind=='unequip' else 13) if material_item==1018 else (-5 if kind=='unequip' else 9))
    p['stats'][10]-=2;p['hp']=p['stats'][10];p['budget']+=(-1 if kind=='unequip' else 1)
    p['appearance']+=(-1 if kind=='unequip' else 2);after['latest'][0]['budget']=p['budget']
    packets=[delta(slot,dict(item,slot=slot) if kind=='unequip' else None),
             b'\xbc\x03'+struct.pack('<14H',*p['stats'])+struct.pack('<HB',p['free_points'],p['budget']),
             struct.pack('<BHHBB',0x8b,actor,p['appearance'],equipment_slot,0) if kind=='unequip' else
             struct.pack('<BHB',0x8a,actor,equipment_slot)+record(item)+struct.pack('<H',p['appearance'])]
    replay=deepcopy(inv)
    for seq,b in enumerate(packets,1):
        post=a._put(replay,b,actor);model.observe(b,before['epoch'],seq,inventory_before=replay,inventory_after=post);replay=post
    after['world']['inventory']=replay
    receipt=model.public();receipt.update(assets_status=receipt['status'],status='confirmed')
    after['equipment_operation']=receipt;after['bridge_ms']+=1000
    key='zone:send:'+str(137 if kind=='unequip' else 136);after['packet_counts'][key]=after['packet_counts'].get(key,0)+1
    return after,dict(kind=kind,before=deepcopy(before),after=deepcopy(after),body=body,receipt=deepcopy(receipt)),_rows_for(before,packets)


def upgrade(before,code=0,*,material_item=1018):
    mode=a.synergy_mode(material_item)
    after=deepcopy(before);pocket=after['world']['inventory']['pocket']
    material=next(r for r in pocket.values() if r['item']==material_item);target=next(r for r in pocket.values()if r['item']==mode['target_item'])
    ms,ts=material['slot'],target['slot']
    body=dict(epoch=before['epoch'],request_id='synthetic-upgrade',material_slot=ms,expected_material=deepcopy(material),target_slot=ts,expected_target=deepcopy(target))
    model=SynergyUpgrade(body['request_id'],ms,material,ts,target,pocket)
    packets=[bytes((0xc4,code,2,ts))];model.observe_result(pocket,synergy_result(packets[0]))
    if code in (0,2) and model.public()['status']!='conflict':
        expected=model.public()['expected_after']
        for slot,item in ((ms,expected['material']),(ts,expected['target'])):
            if item is None:pocket.pop(str(slot),None)
            else:pocket[str(slot)]=item
            packets.append(delta(slot,item));model.observe(pocket,slot)
    receipt=model.public();after['world']['inventory_operation']=receipt;after['bridge_ms']+=1000
    after['packet_counts']['zone:send:195']=after['packet_counts'].get('zone:send:195',0)+1
    return after,dict(kind='synergy_upgrade',before=deepcopy(before),after=deepcopy(after),body=body,receipt=deepcopy(receipt)),_rows_for(before,packets)


def chain(code=0,*,material_item=1018):
    base=fresh(material_item=material_item);one,r1,rows=equipment(base,'unequip',material_item=material_item)
    two,r2,rr=upgrade(one,code,material_item=material_item);rows+=rr
    three,r3,rr=equipment(two,'equip',material_item=material_item);rows+=rr
    return base,three,[r1,r2,r3],rows


def entry_rows(s):
    """Encode synthetic complete entry for this offline fixture, not source evidence."""
    p=s['world']['player'];r=bytearray(106);name=p['name'].encode('gb18030');r[:len(name)]=name;r[13]=p['type']
    struct.pack_into('<H',r,14,int(s['map']));r[16:18]=bytes(p['cell']);struct.pack_into('<HIH',r,18,p['level'],p['gold'],p['color'])
    for offset,key in ((26,'experience'),(34,'base_experience'),(42,'next_experience')):struct.pack_into('<Q',r,offset,int(p[key]))
    r[50]=p['budget'];struct.pack_into('<14H',r,51,*p['stats']);struct.pack_into('<H',r,97,p['free_points']);struct.pack_into('<H',r,104,p['nickname'])
    g=p['guild'];packet=b'\x66'+struct.pack('<IH',1,p['entity_id'])+r+struct.pack('<HH',p['appearance'],g['id'])+g['name'].encode('gb18030')+b'\0'+bytes((g['rank'],0))
    pets=[b'\x67'+bytes.fromhex(pet['record_hex']) for pet in s['world']['pets'].values()]
    quests=s['world']['quests'];q=b'\x43'+struct.pack('<H',len(quests))+b''.join(struct.pack('<HB',int(k),v)for k,v in quests.items())
    skills=s['world']['skills'];skill=b'\x4a'+bytes((len(skills),))+b''.join(struct.pack('<BBHI',r['skill'],r['level'],r['allocated_sp'],0) for r in skills)
    packets=[packet,*pets,full(s['world']['inventory']),q,b'\x44'+bytes.fromhex(s['world']['initial_sections']['0x44']['payload_hex']),skill,b'\x46'+struct.pack('<H',s['world']['skill_points'])]
    life=PetLifecycle(s['epoch'])
    for i,b in enumerate(pets,1):life.apply(b,s['epoch'],i)
    s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
    return [dict(epoch=s['epoch'],received_ms=s['bridge_ms']-100+index,data=b.hex())for index,b in enumerate(packets)]


def recovery(before):
    s=deepcopy(before);s['epoch']+=1;s['entry_generation']+=1;s['bridge_ms']+=2000
    s['world']['map_collision'].update(epoch=s['epoch'],entry_generation=s['entry_generation'])
    s['world']['skill_effects']['epoch']=s['epoch'];s['world']['inventory_operation']=None
    s['equipment_operation']=dict(before['equipment_operation'],prior_session=True)
    s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
    return s,entry_rows(s)


class SynergyAssetTests(unittest.TestCase):
    def test_full_three_stage_up_down_and_clean_rejection(self):
        for code,level in ((0,25),(2,23),(5,24),(6,24)):
            with self.subTest(code=code):
                base,end,records,rows=chain(code);original=deepcopy((base,end,records,rows))
                result=a.synergy_asset_observation(base,records[1]['after'],end,records,rows)
                self.assertEqual(end['world']['inventory']['equipment']['6']['synergy_level'],level)
                self.assertEqual(result['proofs'][1]['outcome'],'rejected' if code>=5 else 'upgraded' if code==0 else 'downgraded')
                self.assertEqual((base,end,records,rows),original)

    def test_dynamic_source_and_first_empty_selection(self):
        s=fresh();p=s['world']['inventory']['pocket'];source=next(r for r in p.values()if r['item']==material_item)
        del p[str(source['slot'])];p['79']=dict(source,slot=79);p.pop('4',None)
        selected=a.synergy_selection(s);self.assertEqual(selected['material_slot'],79);self.assertEqual(selected['empty_slot'],4)
        for change in ('duplicate','aux','level','cap'):
            bad=deepcopy(s)
            if change=='duplicate':bad['world']['inventory']['pocket']['78']=dict(source,slot=78)
            elif change=='aux':bad['world']['inventory']['pocket']['79']['option']=1
            elif change=='level':bad['world']['inventory']['equipment']['6']['synergy_level']=0
            else:bad['synergy_upgrade_capability']['quantity']=True
            with self.assertRaises((AssertionError,ValueError)):a.synergy_selection(bad)

    def test_raw_receipt_wrong_order_partial_and_new68_never_complete(self):
        base,end,records,rows=chain();r=records[1]
        for variant in ('source_missing','reversed','duplicate','new68','wrong_target','extra_bc','extra45','extraBE'):
            raw=deepcopy(rows);part=[x for x in raw if r['before']['bridge_ms']<x['received_ms']<=r['after']['bridge_ms']]
            if variant=='source_missing':raw.remove(part[1])
            elif variant=='reversed':part[0]['data'],part[1]['data']=part[1]['data'],part[0]['data']
            elif variant=='duplicate':raw.insert(raw.index(part[1]),deepcopy(part[1]))
            elif variant=='new68':part[1]['data']=full(r['after']['world']['inventory']).hex()
            elif variant=='wrong_target':part[0]['data']='c400024f'
            else:part[1]['data']={'extra_bc':'bc03','extra45':'4503160001011d0e','extraBE':'be00000000'}[variant]
            with self.subTest(variant=variant),self.assertRaises((AssertionError,ValueError)):
                a.synergy_asset_observation(base,base,end,records,raw)

    def test_body_full_receipt_and_remote_actor_rejected(self):
        base,end,records,rows=chain()
        for variant in ('receipt','body','remote','stats','free','budget'):
            rs=deepcopy(records);raw=deepcopy(rows)
            if variant=='receipt':rs[0]['receipt']['stats_observed']=False
            elif variant=='body':rs[0]['body']['pocket_slot']=rs[0]['receipt']['pocket_slot']
            elif variant=='remote':
                b=bytearray.fromhex(raw[2]['data']);b[1:3]=(23).to_bytes(2,'little');raw[2]['data']=b.hex()
            else:
                p=rs[0]['after']['world']['player']
                if variant=='stats':p['stats'][1]+=1
                elif variant=='free':p['free_points']+=1
                else:p['budget']+=1
            with self.subTest(variant=variant),self.assertRaises((AssertionError,ValueError)):
                a.synergy_asset_observation(base,base,end,rs,raw)

    def test_full_prewrite_allowed_partial_or_hidden_protected_change_rejected(self):
        base,end,records,rows=chain();late=deepcopy(records[1]['before']);late['bridge_ms']+=50
        a.synergy_asset_observation(base,late,end,records,rows)
        for variant in ('source','gold','pet','effects','budget','cell','timer','other'):
            bad=deepcopy(late);w=bad['world']
            if variant=='source':w['inventory']['pocket']['14']['count']-=1
            elif variant=='gold':w['player']['gold']-=1
            elif variant=='pet':w['pets']['1:0']['stats'][1]+=1
            elif variant=='effects':w['skill_effects']['known_absent']=[1]
            elif variant=='budget':w['player']['budget']+=1;bad['latest'][0]['budget']+=1
            elif variant=='cell':w['player']['cell'][0]+=1
            elif variant=='timer':w['inventory']['pocket']['2']['duration']-=1
            else:w['inventory']['pocket']['1']['count']-=1
            with self.subTest(variant=variant),self.assertRaises((AssertionError,ValueError)):
                a.synergy_asset_observation(base,bad,end,records,rows)

    def test_real_recovery_history_and_nine_timer_bounds(self):
        for code in (0,5):
            base,end,records,rows=chain(code);recovered,entry=recovery(end)
            a.synergy_asset_observation(base,end,recovered,records,rows+entry)
            for variant in ('history','inventory','stats','timer_up','unknown_timer'):
                bad=deepcopy(recovered)
                if variant=='history':bad['equipment_operation']=None
                elif variant=='inventory':bad['world']['inventory_operation']=records[1]['receipt']
                elif variant=='stats':bad['world']['player']['stats'][1]+=1
                elif variant=='timer_up':bad['world']['inventory']['equipment']['1']['duration']+=1
                else:bad['world']['inventory']['equipment']['6']['duration']=1
                with self.subTest(code=code,variant=variant),self.assertRaises((AssertionError,ValueError)):
                    a.synergy_asset_observation(base,end,bad,records,rows+entry)

    def test_new_entry_entity_and_absence_history_rebind_only_after_complete(self):
        base,end,records,rows=chain()
        for state in [base,end,*[s for r in records for s in (r['before'],r['after'])]]:
            state['world']['skill_effects']['known_absent']=[1]
        recovered,_=recovery(end);recovered['world']['player']['entity_id']=23
        recovered['world']['skill_effects'].update(entity=23,known_absent=[])
        entry=entry_rows(recovered)
        a.synergy_asset_observation(base,end,recovered,records,rows+entry)
        for change in ('same_entity','same_history','effect'):
            bad=deepcopy(end if change!='effect' else recovered);bad['bridge_ms']+=20
            if change=='same_entity':bad['world']['player']['entity_id']=23;bad['world']['skill_effects']['entity']=23
            elif change=='same_history':bad['world']['skill_effects']['known_absent']=[]
            else:bad['world']['skill_effects']['effects']=[dict(skill=29,effect=14)]
            with self.subTest(change=change),self.assertRaises(AssertionError):
                a.synergy_asset_observation(base,end,bad,records,rows+entry)

    def test_matching_bc_and_public_free_point_change_is_still_rejected(self):
        base,end,records,rows=chain();r=records[0]
        b=bytearray.fromhex(rows[1]['data']);b[30:32]=(1).to_bytes(2,'little');rows[1]['data']=b.hex()
        r['after']['world']['player']['free_points']=1
        with self.assertRaises(AssertionError):
            a.synergy_equipment_proof(r['before'],r['after'],r['body'],rows,'unequip')
        with self.assertRaises(AssertionError):a.synergy_asset_observation(base,base,end,records,rows)

    def test_natural_bd_requires_exact_raw_and_never_masks_loss(self):
        base,end,records,rows=chain();grown=deepcopy(end);grown['bridge_ms']+=100
        p=grown['world']['player'];p['stats'][10]+=1;p['hp']+=1
        packet=b'\xbd\x03\x0a'+struct.pack('<H',p['hp'])
        raw=rows+[dict(epoch=end['epoch'],received_ms=end['bridge_ms']+50,data=packet.hex())]
        a.synergy_asset_observation(base,end,grown,records,raw)
        with self.assertRaises(AssertionError):a.synergy_asset_observation(base,end,grown,records,rows)
        lost=deepcopy(end);lost['bridge_ms']+=100;lost['world']['player']['stats'][10]-=1;lost['world']['player']['hp']-=1
        raw[-1]['data']=(b'\xbd\x03\x0a'+struct.pack('<H',lost['world']['player']['hp'])).hex()
        with self.assertRaises(AssertionError):a.synergy_asset_observation(base,end,lost,records,raw)

    def test_known_fresh_entry_timer_decreases_return_exact_evidence(self):
        base,end,records,rows=chain();recovered,_=recovery(end)
        for group,items in recovered['world']['inventory'].items():
            for item in items.values():
                if (group,item['item']) in a.EXISTING_TIMERS:item['duration']-=1
        entry=entry_rows(recovered)
        result=a.synergy_asset_observation(base,end,recovered,records,rows+entry)
        timers=[t for observation in result['observations']for t in observation['timers']]
        self.assertEqual(len(timers),9);self.assertEqual({t['duration_type']for t in timers},{1,2})
        self.assertTrue(all(t['before']-t['after']==1 for t in timers))
        bad=deepcopy(recovered);bad['world']['inventory']['equipment']['1']['duration']-=600
        with self.assertRaises(AssertionError):a.synergy_asset_observation(base,end,bad,records,rows+entry_rows(bad))

    def test_recovery_natural_vital_requires_preserved_66_then_exact_bd(self):
        base,end,records,rows=chain();recovered,entry=recovery(end)
        p=recovered['world']['player'];p['stats'][10]+=1;p['hp']+=1
        delta=dict(epoch=recovered['epoch'],received_ms=recovered['bridge_ms']-1,
                   data=(b'\xbd\x03\x0a'+struct.pack('<H',p['hp'])).hex())
        a.synergy_asset_observation(base,end,recovered,records,rows+entry+[delta])
        with self.assertRaises(AssertionError):
            a.synergy_asset_observation(base,end,recovered,records,rows+entry)
        for kind in ('rollback66','budget66','before66','wrong_stat','decrease'):
            packets=deepcopy(entry);bd=deepcopy(delta)
            if kind in ('rollback66','budget66'):
                packet=bytearray.fromhex(packets[0]['data'])
                if kind=='rollback66':struct.pack_into('<H',packet,7+51+20,end['world']['player']['hp']-1)
                else:packet[7+50]+=1
                packets[0]['data']=packet.hex()
            elif kind=='before66':bd['received_ms']=packets[0]['received_ms']-1
            elif kind=='wrong_stat':bd['data']='bd03010000'
            else:bd['data']=(b'\xbd\x03\x0a'+struct.pack('<H',end['world']['player']['hp']-1)).hex()
            raw=rows+sorted(packets+[bd],key=lambda r:r['received_ms'])
            with self.subTest(kind=kind),self.assertRaises(AssertionError):
                a.synergy_asset_observation(base,end,recovered,records,raw)

    def test_old_entry_tail_is_replayed_before_new66_without_hiding_changes(self):
        base,end,records,rows=chain();advanced=deepcopy(end)
        advanced['world']['player']['stats'][10]+=1;advanced['world']['player']['hp']+=1
        recovered,entry=recovery(advanced)
        tail=dict(epoch=end['epoch'],received_ms=end['bridge_ms']+10,
                  data=(b'\xbd\x03\x0a'+struct.pack('<H',advanced['world']['player']['hp'])).hex())
        a.synergy_asset_observation(base,end,recovered,records,rows+[tail]+entry)
        with self.assertRaises(AssertionError):
            a.synergy_asset_observation(base,end,recovered,records,rows+entry)
        for kind in ('late','economic','loss'):
            bad=deepcopy(tail)
            if kind=='late':bad['received_ms']=entry[0]['received_ms']+1
            elif kind=='economic':bad['data']='851500'
            else:bad['data']=(b'\xbd\x03\x0a'+struct.pack('<H',end['world']['player']['hp']-1)).hex()
            with self.subTest(kind=kind),self.assertRaises(AssertionError):
                a.synergy_asset_observation(base,end,recovered,records,rows+[bad]+entry)

    def test_cancel_refresh_zero_write_and_post_receipt_tail_rejected(self):
        s=fresh();cancel=deepcopy(s);cancel['bridge_ms']+=20
        a.synergy_asset_observation(s,s,cancel,[],[])
        base,end,records,rows=chain();reload=deepcopy(end);reload['bridge_ms']+=100
        a.synergy_asset_observation(base,end,reload,records,rows)
        for kind in ('write','extra45','budget'):
            bad=deepcopy(reload);raw=deepcopy(rows)
            if kind=='write':bad['packet_counts']['zone:send:195']+=1
            elif kind=='extra45':raw.append(dict(epoch=bad['epoch'],received_ms=end['bridge_ms']+50,data='4503160001011d0e'))
            else:bad['world']['player']['budget']+=1;bad['latest'][0]['budget']+=1
            with self.subTest(kind=kind),self.assertRaises(AssertionError):a.synergy_asset_observation(base,end,bad,records,raw)


if __name__=='__main__':unittest.main()
