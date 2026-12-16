"""Static Sky City script evidence. Does not execute Lua or contact the server."""
from hashlib import sha256
import os
import sys
import unittest

import _paths
import review_sky_routes as sky
from research_npc_dialog import Lua51Reader

sys.path.insert(0,str(_paths.ROOT/'research/s0/d'))
from scan import DIR, IMG, debug


def chunk(code):
    row,=[r for r in sky.table('d/scripts.tsv') if r['id']==code]
    raw=debug('cat '+DIR+'/'+row['source'].split('/')[-1])
    if sha256(raw).hexdigest()!=row['sha256']:
        raise AssertionError('unexpected Lua source')
    reader=Lua51Reader(raw)
    result=reader.prototype()
    if reader.pos!=len(raw):
        raise AssertionError('incomplete source')
    return result


def load(fn,pc):
    w=fn['code'][pc-1]
    if w&63 not in (1,5):
        raise AssertionError('not a literal or global')
    return fn['constants'][w>>14]


def compare(fn,pc):
    w=fn['code'][pc-1]
    b,c=w>>23,(w>>14)&511
    if (b>=256)==(c>=256):
        raise AssertionError('expected one literal')
    return w&63,(w>>6)&255,b>=256,fn['constants'][max(b,c)-256]


class SkyTables(unittest.TestCase):
    def test_pairs_and_collision_notes(self):
        import csv
        import io
        text=sky.report()
        self.assertEqual(text.encode(),sky.OUT.read_bytes())
        routes=list(csv.DictReader(io.StringIO(text),delimiter='\t'))
        self.assertEqual(len(routes),64)
        self.assertEqual(sum(r['D105返图'] not in ('—',r['D085返图']) for r in routes),28)
        self.assertEqual([r['支图'] for r in routes if r['碰撞差格']=='0'],['168'])
        self.assertEqual([r['支图'] for r in routes if 'layers' in r['其他差异']],['140'])
        self.assertEqual(sum(int(r['正出现率物种']) for r in routes),205)

    def test_invented_reverse_or_missing_identity(self):
        calls=sky.table('d/calls.tsv')
        npc=sky.table('d/npcs.tsv')
        for code in ('D085.0.10','D105.0.10'):
            record,=[r for r in calls if r['function']==code and r['api']=='MoveZone']
            with self.assertRaises(ValueError):
                sky.pairs(npc,[dict(r,args='%cnum,107,254') if r is record else r for r in calls])
            with self.assertRaises(ValueError):
                sky.pairs([r for r in npc if code not in r['functions'].split(',')],calls)

    def test_drops_do_not_identify_a_quest(self):
        _,items=sky.monsters()
        self.assertEqual([sorted(items[k]) for k in sky.PIECES],
                         [[125,126,213],[135,136,213],[143,144,214],[155,156,214],
                          [45,46,213],[168,169,213],[214,221,222],[214,229,230]])
        titles={int(r['id']):r for r in sky.table('d/quests.tsv')}
        for q in range(212,216):
            self.assertFalse(titles[q]['start'] or titles[q]['end'])

    def test_unverified_travel_and_exchange_remain_disabled(self):
        from npc_policy import capabilities
        from shop_session import shop_capabilities
        closed={1127,377}
        for row in sky.table('d/npcs.tsv'):
            if row['functions'].startswith(('D084.','D085.','D088.')):
                closed.add(int(row['id']))
        self.assertEqual(len(closed),146)
        self.assertTrue(closed.isdisjoint(map(int,capabilities())))
        self.assertTrue(closed.isdisjoint(map(int,shop_capabilities())))
        self.assertEqual(capabilities()['283'],dict(open=True,choices=[2]))


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==IMG,'Set LRMM_QUEST_IMAGE to the S0-D reference')
class SkySources(unittest.TestCase):
    def test_distinct_exchange_costs_are_not_task_delivery(self):
        fn=chunk('D022')['children'][0]
        self.assertEqual([load(fn,i) for i in range(8,24,2)],[2,4,5,3,6,7,8,9])
        for i,fragment in enumerate([8622,8625,8783,8786,8789,8628,8631,8792]):
            for grade in (0,1):
                pc=41+88*i+38*grade
                item=fragment+grade
                self.assertEqual([load(fn,pc+j) for j in (0,2,3,11,20,22,23,25,27,28)],
                                 ['GetItemCount',item,0,'GetRemainPocket','AddItemCount',item,-50,
                                  'AddItemCount',item+1,10])
                self.assertEqual(compare(fn,pc+5),(24,0,False,50))
                self.assertEqual(compare(fn,pc+14),(24,0,False,1))
        self.assertFalse({'StartQuest','EndQuest'} & set(fn['constants']))

    def test_distinct_town_entrances(self):
        mage=chunk('D030')['children'][3]
        self.assertEqual([load(mage,i) for i in (2,14,15,55,57,58)],
                         ['GetHeroLv',3,'[天空1层传送]','MoveZone',103,254])
        self.assertEqual([compare(mage,i) for i in (47,50,53)],
                         [(23,0,False,3),(24,0,True,0),(24,0,False,201)])
        captain=chunk('D083')['children'][1]
        self.assertEqual([load(captain,i) for i in (291,300,302,411,413,414,419,429,431,433,435,436)],
                         ['GetHeroLv','GetItemCount',8634,'MoveZone',103,254,'GetMoney','AddMoney',
                          -2000000,'MoveZone',103,254])
        self.assertEqual([compare(captain,i) for i in (294,305,422)],
                         [(24,0,False,70),(23,0,False,0),(24,0,False,2000000)])

    def test_floor_menus_and_destinations(self):
        root=chunk('D084')
        self.assertEqual(root['constants'][:12],[68,69,95,96,940,1316,3711,8178,8226,8499,8582,8641])
        helper,*floors=root['children']
        self.assertEqual((helper['upvalues'],load(helper,9)),(['ruinpass'],'GetItemCount'))
        self.assertEqual(len(floors),8)
        for zone,fn in enumerate(floors,103):
            self.assertEqual(fn['upvalues'],['checkpass'])
            self.assertEqual([load(fn,i) for i in (9,11)],['GetSwitchCount',600])
            self.assertEqual([compare(fn,i) for i in (13,24,37,52,69,88,109,132)],
                             [(24,0,False,2)]+[(23,0,False,n) for n in range(2,9)])
            destinations=sorted(sky.FLOORS-{zone})
            for n,pc in enumerate(range(173,222,8)):
                self.assertEqual([load(fn,i) for i in (pc,pc+2,pc+3)],['MoveZone',destinations[n],254])
                self.assertEqual(fn['code'][pc+3]&63,28)

    def test_all_statue_calls_and_independent_return_targets(self):
        calls=sky.table('d/calls.tsv')
        dest=sky.moves(calls)
        for code,size in [('D085',128),('D105',64)]:
            fns=chunk(code)['children']
            self.assertEqual(len(fns),size)
            for i,fn in enumerate(fns):
                key=f'{code}.0.{i+1}'
                recording=code=='D105' and i%16<8
                pc=20 if recording else 15
                self.assertEqual(len(fn['code']),pc+5)
                self.assertEqual([load(fn,k) for k in (pc,pc+2,pc+3)],['MoveZone',*dest[key],254])
                self.assertEqual(fn['code'][pc+3]&63,28)
                if recording:
                    self.assertEqual([load(fn,k) for k in (15,17,18)],['SetSwitchCount',582+i//16,i%16+1])
        doctor=chunk('D088')['children'][0]
        self.assertEqual([load(doctor,i) for i in range(471,514,6)],list(range(582,590)))
        self.assertEqual([load(doctor,i) for i in (452,454,542,544)],['StartQuest',188,'EndQuest',188])

    @unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'),'Set LRMM_CLIENT_ROOT to the private client')
    def test_common_map_approach(self):
        results=sky.raw_paths(sky.Path(os.environ['LRMM_CLIENT_ROOT']))
        self.assertEqual(len(results),128)
        for floors,expected in [(True,(2320,6,10)),(False,(984,5,9))]:
            sample=[r for r in results if (r[0] in sky.FLOORS)==floors]
            self.assertEqual((sum(r[1] for r in sample),min(r[6] for r in sample),max(r[7] for r in sample)),expected)
            self.assertTrue(all(r[1]==r[2]==r[3]==r[5]>0 and r[4]==0 for r in sample))
