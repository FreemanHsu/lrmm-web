"""Static listing and persistence cross-check. No program execution or login."""
import _paths
import csv
import hashlib
import os
import re
import subprocess
import sys
import unittest

BASE = _paths.ROOT/'research/s0/b'
sys.path.insert(0,str(BASE))
from schema import IMAGE, read


def table(name):
    with (BASE/name).open(encoding='utf8') as stream:
        return list(csv.DictReader(stream,delimiter='\t'))


def code(name):
    program, = [r for r in table('programs.tsv') if r['id']==name and r['status']=='verified']
    raw = read('cat '+program['source'].split(':',1)[1])
    if hashlib.sha256(raw).hexdigest()!=program['sha256']:
        raise ValueError('Unrecognized snapshot')
    asm = subprocess.check_output(['/usr/bin/objdump','-d','-C','--no-show-raw-insn','-'],
                                  input=raw).decode('ascii','replace')
    return {int(m[1],16):' '.join(m[2].split()) for m in
            re.finditer(r'^ +([a-f0-9]+):[ \t]+([^\n]+)',asm,re.M)}


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==str(IMAGE),'Requires pinned S0-B image')
class StoreSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manager = code('gms')

    def test_private_listing(self):
        m = self.manager
        fields = [(0x80596ab,0x390,0x80596bf,'Byte'),
                  (0x8059735,0x3a2,0x8059749,'Word'),
                  (0x8059763,0x3b6,0x8059777,'Word'),
                  (0x805977c,0x3b1,0x8059790,'Byte'),
                  (0x8059795,0x3da,0x80597a9,'Byte'),
                  (0x80597ae,0x3b2,0x80597c2,'Byte'),
                  (0x80597cf,0x392,0x80597e3,'Byte'),
                  (0x8059829,0x5d98,0x805983d,'Word'),
                  (0x8059842,0x5da8,0x8059856,'Word')]
        for pos,offset,write,kind in fields:
            self.assertIn(('movzbl' if kind=='Byte' else 'movzwl')+f' {offset:#x}(',m[pos])
            self.assertIn('XPACKET::Add'+kind,m[write])
        for start in (0x8059707,0x8059809,0x8059864):
            self.assertIn('cmpl $0x14',m[start])
        for pos in (0x8059730,0x8059824):
            self.assertIn('XPACKET::AddByte',m[pos])
        self.assertIn('XPACKET::AddString',m[0x805975e])
        self.assertIn('AddTo_ZS_SendQ',m[0x805987d])

    def test_same_fields_in_saved_records(self):
        m = self.manager
        fields = {(r['table'],int(r['ordinal'])):r for r in table('fields.tsv')}
        self.assertEqual(fields['gamedata.u_guild_hench',5]['precision'],'12 B max')
        # Positions after the guild ID, 64-bit serial and the other arguments
        # of the persistence format string. No values from the database.
        for domain,ordinal,field,load,source,store,arg in [
            ('hench',4,'monster_type',0x807e7d9,0x3a2-0x394,0x807e7dd,0x18),
            ('hench',9,'baselevel',0x807e7b5,0x3b6-0x394,0x807e7b9,0x2c),
            ('item',3,'item_idx',0x8078a5a,0x5d98-0x5d94,0x8078a5d,0x14),
            ('item',5,'count',0x8078a4b,0x5da8-0x5d94,0x8078a4f,0x1c)]:
            self.assertEqual(fields['gamedata.u_guild_'+domain,ordinal]['name'],field)
            self.assertIn(f'{source:#x}(',m[load])
            self.assertIn(f'%eax, {arg:#x}(%esp)',m[store])

    def test_zone_relay(self):
        zone = code('zs1')
        for pos,token in [(0x808ad40,'$0xc8'),(0x808ad56,'subl $0x8'),(0x808ad61,'addl $0x8'),
                          (0x808ad6f,'XPACKET::AddStruct'),(0x808ad82,'AddTo_ZC_SendQ')]:
            self.assertIn(token,zone[pos])
