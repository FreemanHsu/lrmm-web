"""Finite generated-resource fixtures and production reducer tests; no network."""
import _paths
import asyncio
import base64
import copy
import json
import struct
import unittest
from unittest.mock import patch

import map_collision
from entry import entity_entry
from map_collision import DECODER, PROFILE, load_collision
import test_standalone


def resource(map_id='111'):
    # Archived finite region geometry; cell flags/attributes deliberately synthetic.
    row = json.loads((_paths.ROOT/'tests/fixtures/registered-map-regions/evidence.json').read_text())['maps'][map_id]
    original = row['inspection']['tail']
    spec = json.loads(map_collision.MANIFEST.read_text())['maps'][map_id]
    suffix = original['opaque_suffix']['hex']
    regions = [{k: r[k] for k in ('label', 'xmin', 'xmax', 'ymin', 'ymax')} for r in original['regions']]
    meta = dict(schema=1, profile=PROFILE, map=map_id, static_label=0,
        source_sha256={f'map/{map_id}.xmp': spec['sha256'], 'script/map.sct': map_collision.SCT_SHA256},
        ordered_regions=regions, decoder_provenance=copy.deepcopy(DECODER), scope='region_geometry_and_static_label_only',
        tail=dict(offset=spec['tail_offset'], bytes=original['bytes'], sha256=spec['tail_sha256'],
            region_count=len(regions), background_byte=spec['background_byte'],
            background_offset=spec['tail_offset']+1+10*len(regions), suffix_bytes=spec['suffix_bytes'],
            suffix_sha256=spec['suffix_sha256'], suffix_hex=suffix,
            scope='region_prefix_with_opaque_suffix' if suffix else 'region_background_layout'))
    return dict(map=map_id, width=256, height=256, flags_b64=base64.b64encode(bytes(65536)).decode(),
        metadata_b64=base64.b64encode(bytes(131072)).decode(), region_metadata=meta)


def npc(op=0x6a, cell=(100, 100), ident=32):
    return bytes([op])+struct.pack('<HH', (5<<13)|(ident<<3), 283<<5)+bytes([0, *cell])+bytes(8)


def ee(mode, label, op=2, value=7):
    return bytes([0xee, mode, 1, 0, label, op, value, 0])


class Resources(unittest.TestCase):
    def test_four_pinned_profiles_and_old_missing_only(self):
        for map_id in ('057', '111', '112', '130'):
            grid, flags, sha = load_collision(resource(map_id), map_id)
            self.assertEqual(len(grid.snapshot().attributes), 65536)
            self.assertEqual(len(flags), 65536)
            self.assertEqual(len(sha), 64)
        self.assertIsNone(load_collision({}, '111'))

    def test_bad_present_resource_never_falls_back(self):
        edits = [lambda d: d.update(region_metadata=None), lambda d: d.update(width=True),
            lambda d: d.update(map='057'), lambda d: d.update(flags_b64='*'),
            lambda d: d.update(metadata_b64='AA=='),
            lambda d: d['region_metadata'].update(static_label=1),
            lambda d: d['region_metadata'].update(profile='unknown'),
            lambda d: d['region_metadata']['source_sha256'].update({'map/111.xmp': '0'*64}),
            lambda d: d['region_metadata']['ordered_regions'][0].update(xmin=1),
            lambda d: d['region_metadata']['decoder_provenance'].update(nonce=1)]
        for edit in edits:
            data = resource();edit(data)
            with self.assertRaises(ValueError):load_collision(data, '111')

    def test_npc_minimum_is_not_an_exact_tail_policy(self):
        for op in (0x6a, 0x6b):
            with self.assertRaises(ValueError):entity_entry(npc(op)[:15])
            self.assertEqual(entity_entry(npc(op)+b'extra')['kind'], 5)


class Production(test_standalone.SessionTests):
    async def active(self):
        self.b.world = None;self.b.loaded=False;self.b.ready=False
        self.b.client.characters=[]
        fixture=json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
        self.data=resource()
        # Only generated test assets in the inherited private temporary WEB.
        import standalone
        (standalone.WEB/'maps/111/world.json').write_text(json.dumps(self.data))
        entry=next(bytes.fromhex(p) for p in fixture['entry_packets'] if p.startswith('66'))
        selected=standalone.map_entry(entry,0)['player']
        self.b.client.character=dict(slot=0,name=selected['name'],type=selected['type'],pets=[])
        self.b.set_phase('entering')
        await self.b.on_packet(entry, 1)
        return self.data['region_metadata']['ordered_regions'][0]

    async def test_66_initializes_before_npc_and_before_69(self):
        await self.active()
        p=self.b.world['map_collision']
        self.assertEqual((p['revision'], p['status'], p['initial_list_observed'], p['complete']), (0,'active',False,False))
        self.assertFalse(self.b.ready);self.assertEqual(self.sent, [])
        await self.b.on_packet(npc(), 2)
        self.assertEqual(self.b.world['map_collision']['revision'], 1)
        self.assertEqual(self.b.flags[100*256+100], 7)
        self.assertEqual(self.b.world['npc_block_centers'], [])

    async def test_normal_ready_does_not_wait_for_ee_or_reinitialize_npc_counts(self):
        await self.active();await self.b.on_packet(npc(),2)
        fixture=json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
        for wire in fixture['entry_packets'][1:]:
            await self.b.on_packet(bytes.fromhex(wire),3)
        self.assertTrue(self.b.ready);self.assertEqual(self.sent,[b'\x69'])
        self.assertEqual(self.b.world['map_collision']['revision'],1)
        self.assertFalse(self.b.world['map_collision']['initial_list_observed'])
        self.assertEqual(self.b.collision_grid.snapshot().primary_1[100*256+100],1)
        self.assertEqual(self.b.flags,base64.b64decode(self.b.world['map_collision']['flags_b64']))
        # Current replace-only SSE is detached from mutable public dictionaries.
        event=next(e for e in reversed(self.b.events) if e['type']=='map_collision')
        event['collision']['revision']=999
        self.assertEqual(self.b.world['map_collision']['revision'],1)

    async def test_same_body_different_receives_shared_ee_counts_and_no_or(self):
        r=await self.active();cell=(r['xmin'],r['ymin']);at=cell[0]*256+cell[1]
        await self.b.on_packet(npc(cell=cell), 2)
        await self.b.on_packet(npc(cell=cell), 2)
        await self.b.on_packet(ee(2,r['label']), 3)
        self.assertEqual(self.b.flags[at],7)
        await self.b.on_packet(ee(2,r['label']), 4)
        self.assertEqual(self.b.flags[at],0)
        self.assertEqual(self.b.world['entities']['5:32']['cell'],list(cell))
        self.assertEqual(self.b.world['map_collision']['revision'],4)
        self.assertEqual(self.sent, [])

    async def test_6b_replaces_visible_6d_removes_neither_changes_grid(self):
        await self.active();await self.b.on_packet(npc(),2)
        before=self.b.world['map_collision']
        await self.b.on_packet(npc(0x6b,(120,120)),3)
        self.assertEqual(self.b.world['entities']['5:32']['cell'],[120,120])
        self.assertIs(self.b.world['map_collision'],before)
        self.assertEqual(self.b.flags[120*256+120],0)
        await self.b.on_packet(b'\x6d'+struct.pack('<H',(5<<13)|(32<<3)),4)
        self.assertEqual(self.b.world['entities'],{})
        self.assertEqual(self.b.flags[100*256+100],7)

    async def test_kind5_6c_6e_78_ignored_and_regular_npc_unchanged(self):
        await self.active();await self.b.on_packet(npc(),2)
        before=copy.deepcopy(self.b.world)
        for op,length in ((0x6c,21),(0x6e,11),(0x78,12)):
            await self.b.on_packet(bytes([op])+struct.pack('<H',(5<<13)|32)+bytes(length-3),3)
        self.assertEqual(self.b.world,before)

    async def test_ee_attribute_sync_high_flags_and_observed_not_completion(self):
        r=await self.active();at=r['xmin']*256+r['ymin']
        flags=bytearray(65536);flags[at]=128
        self.data['flags_b64']=base64.b64encode(flags).decode();self.b.reset_map_collision(self.data)
        await self.b.on_packet(ee(0,r['label'],1,102),2)
        self.assertEqual(self.b.attrs[at],102);self.assertEqual(self.b.flags[at],132)
        p=self.b.world['map_collision']
        self.assertTrue(p['initial_list_observed']);self.assertFalse(p['complete'])
        self.assertEqual(struct.unpack_from('<H',base64.b64decode(p['metadata_b64']),at*2)[0],102)
        await self.b.on_packet(ee(255,r['label'],1,102),3)
        self.assertEqual(self.b.attrs[at],0);self.assertEqual(self.b.flags[at],132)
        self.assertEqual(self.sent,[])

    async def test_bad_packet_and_projection_failure_are_atomic(self):
        r=await self.active();before=copy.deepcopy(self.b.world);flags=self.b.flags;seq=self.b.collision_last_sequence
        with self.assertRaises(ValueError):await self.b.on_packet(b'\xee\0\1\0',2)
        self.assertEqual(self.b.world,before);self.assertIs(self.b.flags,flags)
        self.assertEqual(self.b.collision_last_sequence,seq);self.assertNotIn(0xee,self.b.seen)
        with patch.object(self.b,'_collision_projection',side_effect=MemoryError):
            with self.assertRaises(MemoryError):await self.b.on_packet(ee(0,r['label']),3)
        self.assertEqual(self.b.world,before);self.assertIs(self.b.flags,flags)
        self.assertEqual(self.b.collision_last_sequence,seq)

    async def test_same_rx_old_context_and_snapshot_reads_do_not_replay(self):
        r=await self.active();wire=ee(0,r['label'])
        await self.b.on_packet(wire,2);before=copy.deepcopy(self.b.world['map_collision'])
        self.assertFalse(self.b.observe_map_collision(wire))
        for _ in range(3):self.assertEqual(self.b.state()['world']['map_collision'],before)
        self.assertEqual(self.b.world['map_collision'],before)
        old=self.b.collision_context
        self.b.reset_map_collision(self.data);self.b.skill_rx_seq+=1
        self.assertFalse(self.b.observe_map_collision(wire,context=old))
        self.assertEqual(self.b.world['map_collision']['revision'],0)
        for coordinate in ('epoch','client','world','zone','entry_generation'):
            self.b.reset_map_collision(self.data)
            if coordinate=='world':self.b.world=copy.deepcopy(self.b.world)
            elif coordinate=='zone':self.b.client.zone=copy.copy(self.b.client.zone)
            elif coordinate=='client':self.b.client=copy.copy(self.b.client)
            else:setattr(self.b,coordinate,getattr(self.b,coordinate)+1)
            self.b.skill_rx_seq+=1
            self.assertFalse(self.b.observe_map_collision(wire))

    async def test_pending_move_rejects_changed_projection_before_write(self):
        r=await self.active();self.b.ready=True;self.b.loaded=True
        self.b.owner_pets=None
        async def delayed(payload,guard):
            await self.b.on_packet(ee(1,r['label']),2)
            if not guard():raise test_standalone.standalone.ProtocolError('Stale collision revision')
            self.sent.append(payload)
        self.b.client.send_guarded=delayed
        with self.assertRaises(ValueError):await self.b.send_move([[100,100]])
        self.assertEqual(self.sent,[]);self.assertFalse(self.b.ready)

    async def test_missing_region_metadata_is_explicit_old_path(self):
        await self.active();old=copy.deepcopy(self.data);del old['region_metadata']
        self.b.reset_map_collision(old)
        self.assertEqual(self.b.world['map_collision'],dict(schema=1,status='unavailable',reason='region_assets_missing',
            map='111',epoch=self.b.epoch,entry_generation=self.b.entry_generation,revision=0,complete=False))
        self.b.loaded=True;self.b.flags=bytes(65536)
        await self.b.on_packet(npc(),2)
        self.assertEqual(self.b.world['npc_block_centers'],[[100,100]])
        self.assertEqual(self.b.flags[100*256+100],7)


if __name__=='__main__':unittest.main()
