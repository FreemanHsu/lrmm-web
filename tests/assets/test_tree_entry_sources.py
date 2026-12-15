"""Normal NPC placement and unplaced tree follow-up. No database or game I/O."""
import csv
import os
import unittest

from _paths import ROOT
from original_program import IMAGE, code


def rows(name):
    with (ROOT / 'research/s0' / name).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream, delimiter='\t' if name.endswith('.tsv') else ','))


class TreeEntry(unittest.TestCase):
    def test_unplaced_script_and_map_control(self):
        zones = {r['idx'] for r in rows('c/zone.csv')}
        self.assertEqual(len(zones), 201)
        self.assertNotIn('0', zones)
        npcs = rows('c/npc.csv')
        by_id = {r['idx']:r for r in npcs}
        self.assertEqual(len(npcs), 1052)
        self.assertEqual(len(by_id), len(npcs))
        placed = {i for i,r in by_id.items() if r['birth_zone_idx'] in zones}
        scripts = {r['id']:r for r in rows('d/npcs.tsv')}
        self.assertEqual(len(npcs)-len(placed), 20)
        # Scripts lacking an NPC row are distinct from orphaned map references.
        self.assertEqual(len(scripts),681)
        self.assertEqual(len(scripts.keys()-by_id.keys()),144)
        self.assertTrue(all(not scripts[i]['offset'] and scripts[i]['status']=='partial'
                            for i in scripts.keys()-by_id.keys()))
        self.assertEqual({int(i) for i in scripts.keys() & by_id.keys() if i not in placed}, {208,209,212,214,225,262})
        self.assertNotIn('146', by_id)
        self.assertEqual([i for i,r in scripts.items() if 'D116.1' in r['functions']], ['262'])
        for i,zone,x,y,issue in [('251',17,125,87,''), ('262',0,0,0,'no_zone')]:
            entry, script = by_id[i], scripts[i]
            self.assertEqual(entry['issues'], issue)
            self.assertEqual(entry['source'], 's_npc@'+script['offset'])
            self.assertEqual([int(entry[k]) for k in ('birth_zone_idx','birth_zone_x','birth_zone_y')], [zone,x,y])
            self.assertEqual([int(script[k]) for k in ('zone','x','y')], [zone,x,y])

    def test_dialogue_does_not_establish_acceptance(self):
        quest, = (r for r in rows('d/quests.tsv') if r['id']=='3')
        self.assertEqual((quest['title'],quest['start'],quest['end']),
                         ('树之诅咒','D116.1@27','D116.1@66'))
        fn, = (r for r in rows('d/functions.tsv') if r['id']=='D116.1')
        self.assertEqual((fn['entry'],fn['npc'],fn['comment_only']),('NPC_QUEST_262','262','64:AddHeroFreePoint'))
        calls = {(r['api'],r['args'],r['positions']) for r in rows('d/calls.tsv') if r['function']=='D116.1'}
        for step in [('StartQuest','cnum,3','27'), ('GetSwitchCount','cnum,10','31'),
                     ('AddSwitchCount','cnum,11,1','65'), ('EndQuest','cnum,3','66')]:
            self.assertIn(step,calls)
        self.assertNotIn('AddHeroFreePoint', {api for api,_,_ in calls})

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'Requires pinned S0-B image')
    def test_direct_placement_paths_in_zone_program(self):
        z = code('zs1')
        def calls(name):
            return [pc for pc,s in z.items() if s.startswith('calll ') and '<'+name+'(' in s]
        self.assertEqual(calls('XNPC::Create'), [0x80d52a0])
        self.assertEqual(calls('X_ZONE::MakeMyNpc'), [0x80d7b01,0x80d88a8])
        for load,compare,branch,skip in [(0x80d7aea,0x80d7af1,0x80d7af8,0x80d7ad0),
                                         (0x80d8891,0x80d8898,0x80d889f,0x80d8874)]:
            self.assertEqual(z[load],'movzwl 0x8756292(%ebx), %eax')
            self.assertIn('cmpw 0x25b110(', z[compare])
            self.assertIn(f'jne {skip:#x}', z[branch])
        self.assertEqual(z[0x80d5289], 'movzbl 0x15(%esi), %eax')
        self.assertEqual(z[0x80d5291], 'movzbl 0x14(%esi), %eax')
