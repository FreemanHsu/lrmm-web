"""Cross-city fare checks with a synthetic gateway and no original connection."""
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import struct
import tempfile
import unittest

import _paths
from dialogs import DialogSession
from fare_session import FareSession, FARES, route_for
from npc import npc_dialog
from npc_policy import SPECIAL_READS
from test_fare_session import B0, B1, PAY, host, menu
from test_region_travel import arrived


CITIES = {229:('060','063','059','067'), 230:('060','063','057','067'),
          231:('057','063','059','067'), 232:('060','057','059','067'),
          233:('060','063','059','057')}
NAMES = {'060':'贝赫鲁','063':'黑尔斯波','059':'米格瑞塔','067':'鲁狄斯','057':'马吉利塔'}


def town(rid):
    h=host()
    route=FARES[rid]
    h.world['map']=h.world['map_collision']['map']=route.source
    h.world['entities']['5:7'].update(resource=rid,cell=list(route.npc_cell))
    x,y=route.npc_cell
    h.latest[0].update(cell=[x-2,y],target=[x-2,y])
    f=h.dialog_session=DialogSession()
    f.request('visit',7,rid)
    f.fare_speaker=('visit',26)
    titles=[NAMES[dest] for dest in CITIES[rid]]+['PK场',
            {229:'伊斯拉布湿地',231:'马吉利塔西海岸',232:'巴尔干入口'}.get(rid,'罗林克斯平原')]
    body=menu(h.world['player']['name'])
    labels=[body['items'][0]['text']]+['传送至 '+s for s in titles]
    raw=bytes((0xa7,7,0,7))+b''.join(struct.pack('<H',n)+text.encode('gb18030')+b'\0'
                                     for n,text in zip((0,2,3,4,5,6,7),labels))
    f.receive(npc_dialog(raw),rid)
    return h


class TownFare(unittest.IsolatedAsyncioTestCase):
    def trip(self,rid):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path=Path(temp.name).resolve()/'fare.json'
        h=town(rid)
        self.addCleanup(lambda:[t.close() for t in h.timers])
        fare=FareSession(path)
        offer=fare.prepare(h)[0]
        self.assertEqual((offer['resource'],offer['choice'],offer['menu_id'],offer['speaker_generation']),
                         (rid,5,'visit',26))
        self.assertEqual(offer['destination'],CITIES[rid][3])
        return h,fare,dict(epoch=4,request_id='travel',expected=offer),path

    async def test_fare_idempotence_inventory_and_exact_landing(self):
        for rid in (229,233):
            route=FARES[rid]
            self.assertEqual(SPECIAL_READS[rid],(route.source,*route.npc_cell))
            for packet in (B0,B1):
                h,f,obj,path=self.trip(rid)
                first,dup=await asyncio.gather(f.submit(h,obj),f.submit(h,deepcopy(obj)))
                self.assertEqual(first,dup)
                self.assertEqual(h.sent,[PAY])
                self.assertEqual(first['resource'],rid)
                f.balance(h,937)
                f.transition(h,packet)
                inv=deepcopy(h.world['inventory'])
                arrived(h,route)
                if packet==B1:
                    h.transition['cell'][:]=list(route.bounds[1::2])
                h.world['inventory']=inv
                h.world['player']['gold']=937
                f.arrived(h)
                record=FareSession(path).record
                self.assertEqual(record['before'],obj['expected'])
                self.assertEqual(record['operation']['status'],'confirmed')
                self.assertEqual(record['operation']['resource'],rid)
                self.assertTrue(record['operation']['ring_unchanged'])
                self.assertEqual(h.sent,[PAY])

    async def test_each_city_binds_choice_to_destination_receipt_and_restart(self):
        for rid,targets in CITIES.items():
            for choice,zone in enumerate(targets,2):
                h,f,obj,path = self.trip(rid)
                view = f.view(h)
                choices = view['fare_alternatives'] + [view['fare_candidate']]
                self.assertEqual([(c['choice'],c['destination']) for c in choices],
                                 list(enumerate(targets,2)))
                obj['expected'] = choices[choice-2]
                route = route_for(rid,choice)
                self.assertEqual((route.destination,route.layer),(zone,253))
                self.assertEqual(SPECIAL_READS[rid],(route.source,*route.npc_cell))
                first,again = await asyncio.gather(f.submit(h,obj),f.submit(h,deepcopy(obj)))
                self.assertEqual(first,again)
                self.assertEqual(first.get('choice',5),choice)
                self.assertEqual(h.sent,[bytes((0xa6,7,0,choice,0))])
                bad = dict(obj,expected=choices[(choice-1)%4])
                with self.assertRaises(ValueError):
                    await f.submit(h,bad)
                f.balance(h,937)
                f.transition(h,B0)
                inv = deepcopy(h.world['inventory'])
                arrived(h,route)
                h.world['inventory'] = inv
                h.world['player']['gold'] = 937
                f.arrived(h)
                saved = FareSession(path).record
                self.assertEqual(saved['operation']['status'],'confirmed')
                self.assertEqual(saved['before'],obj['expected'])
                self.assertEqual(len(h.sent),1)
                saved['operation']['choice'] = (choice-1)%4+2
                path.write_text(json.dumps(saved))
                with self.assertRaises(ValueError):
                    FareSession(path)

    async def test_other_choice_wrong_destination_or_unpriced_branch_never_submits(self):
        for rid in CITIES:
            h,f,obj,path = self.trip(rid)
            for choice in (True, 2.0, 1, 2, 3, 4, 6, 7, None, []):
                bad = dict(obj,expected=dict(obj['expected'],choice=choice))
                with self.assertRaises(ValueError):
                    await f.submit(h,bad)
            self.assertFalse(h.sent or path.exists())
            obj['expected'] = f.view(h)['fare_alternatives'][0]
            await f.submit(h,obj)
            f.balance(h,937)
            f.transition(h,B0)
            inv = deepcopy(h.world['inventory'])
            arrived(h,FARES[rid])
            h.world['inventory'] = inv
            h.world['player']['gold'] = 937
            f.arrived(h)
            self.assertEqual(FareSession(path).record['operation']['status'],'conflict')

    async def test_no_city_or_pk_action_from_wrong_page_or_expired_quote(self):
        for rid in (229,233):
            for key,bad in [('resource',233 if rid==229 else 229),('choice',6),('menu_id','expired'),
                            ('destination','070'),('speaker_generation',27),('layer',101)]:
                h,f,obj,path=self.trip(rid)
                obj['expected'][key]=bad
                with self.assertRaises(ValueError):
                    await f.submit(h,obj)
                self.assertFalse(h.sent or path.exists())
            for mutate in [lambda h:h.dialog_session.dialog['options'][4].update(text='其他'),
                           lambda h:h.world['entities']['5:7'].update(entry_generation=27),
                           lambda h:h.world['inventory']['pocket']['4'].update(duration=2),
                           lambda h:h.world['player'].update(gold=499),
                           lambda h:h.dialog_session.requests['visit'].update(choice=5)]:
                h,f,obj,path=self.trip(rid)
                mutate(h)
                self.assertIsNone(f.view(h)['fare_candidate'])
                with self.assertRaises(ValueError):
                    await f.submit(h,obj)
                self.assertFalse(h.sent or path.exists())

    async def test_partial_payment_or_inconsistent_reentry_freezes_across_restart(self):
        for rid in (229,233):
            for fault in ('no landing','gold','inventory','wrong town','outside layer','wrong origin'):
                h,f,obj,path=self.trip(rid)
                await f.submit(h,obj)
                f.balance(h,937)
                if fault=='no landing':
                    f.phase(h,'offline')
                else:
                    f.transition(h,B0)
                    inv=deepcopy(h.world['inventory'])
                    arrived(h,FARES[rid])
                    h.world['inventory']=inv
                    h.world['player']['gold']=1437 if fault=='gold' else 937
                    if fault=='inventory':
                        inv['equipment']['2']={}
                    if fault=='wrong town':
                        h.transition['to_map']=h.world['map']=h.world['map_collision']['map']='070'
                    if fault=='outside layer':
                        h.transition['cell'][0]-=1
                    if fault=='wrong origin':
                        h.transition['from_map']='111'
                    f.arrived(h)
                reopened=FareSession(path)
                self.assertEqual(reopened.record['operation']['status'],
                                 'unconfirmed' if fault=='no landing' else 'conflict')
                with self.assertRaises(ValueError):
                    reopened.check_idle()
                self.assertEqual(h.sent,[PAY])

    async def test_wrong_direction_on_disk_is_not_a_valid_receipt(self):
        h,f,obj,path=self.trip(229)
        await f.submit(h,obj)
        saved=json.loads(path.read_text())
        for key,value in [('destination','057'),('resource',233),('speaker_generation',0),('menu_id','')]:
            broken=deepcopy(saved)
            broken['before'][key]=value
            path.write_text(json.dumps(broken))
            with self.assertRaises(ValueError):
                FareSession(path)
