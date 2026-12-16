"""Static listing and persistence cross-check. No program execution or login."""
import csv
import os
import struct
import unittest

from _paths import ROOT
from original_program import IMAGE, code, table, verified_bytes


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==str(IMAGE),'Requires pinned S0-B image')
class StoreSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manager = code('gms')
        cls.zone = code('zs1')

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
        zone = self.zone
        for pos,token in [(0x808ad40,'$0xc8'),(0x808ad56,'subl $0x8'),(0x808ad61,'addl $0x8'),
                          (0x808ad6f,'XPACKET::AddStruct'),(0x808ad82,'AddTo_ZC_SendQ')]:
            self.assertIn(token,zone[pos])

    def test_clerk_eligibility_and_exclusive_holder(self):
        # Admission of grades 10–12 does not imply a successful item transfer.
        for pos,token in [(0x80dee4e,'cmpl 0x4(%edx), %eax'),(0x80dee51,'jne 0x80deec1'),
                          (0x80dee53,'movzbl 0x260(%edx)'),(0x80dee5a,'subl $0xa'),
                          (0x80dee5d,'cmpb $0x2'),(0x80dee5f,'ja 0x80deee0'),
                          (0x80deeeb,'Guild_SendStoreErrCode')]:
            self.assertIn(token,self.zone[pos])
        for pos,token in [(0x806177b,'CompareName'),(0x806188f,'LookupGuildMember'),
                          (0x80618ab,'SyncClientInfo'),(0x80618b8,'cmpb $0x0, 0x60b4'),
                          (0x80618bf,'je 0x8061ab4'),(0x80618cb,'movzbl 0x8(%eax)'),
                          (0x80618cf,'movl 0x4(%eax)'),(0x80618d2,'cmpl 0x60b8'),
                          (0x80618d8,'jne 0x80618e6'),(0x80618da,'cmpb 0x60bc'),
                          (0x80618e0,'je 0x8061ad4'),(0x8061aba,'movb $0x1, 0x60b4'),
                          (0x8061ac4,'movl %eax, 0x60b8'),(0x8061ace,'movb %al, 0x60bc'),
                          (0x8061b60,'movb $0x0, 0x60b4'),(0x8061b67,'movl $0x0, 0x60b8'),
                          (0x8061b71,'movb $0x0, 0x60bc')]:
            self.assertIn(token,self.manager[pos])

    def test_item_modes_and_catalog(self):
        # The two verified S0-B i386 images map the first segment at 08048000.
        for name,program,jump,base,targets in [
                ('zs1',self.zone,0x80deef9,0x812eb40,(0x80def3e,0x80defbc)),
                ('gms',self.manager,0x8061ae8,0x80bf338,(0x8061b7d,0x8061c14))]:
            self.assertIn(f'jmpl *{base:#x}',program[jump])
            self.assertEqual(struct.unpack_from('<II',verified_bytes(name),base-0x8048000+8),targets)
        z = self.zone
        for pos,token in [(0x80dee2a,'ExtractByte'),(0x80dee38,'ExtractDWord'),
                          (0x80def41,'ExtractByte'),(0x80def4f,'ExtractWord'),
                          (0x80def54,'cmpb $0x4f'),(0x80def96,'cmpw'),(0x80df1f1,'IsStored'),
                          (0x8064377,'0x86('),(0x806437e,'shrl $0x3'),(0x8064381,'notl'),
                          (0x8064383,'andl $0x1'),(0x80df2bb,'AddByte'),(0x80df2d4,'AddWord'),
                          (0x80df2df,'$0x28'),(0x80df2ee,'AddStruct'),(0x80defbf,'ExtractByte'),
                          (0x80defcd,'ExtractWord'),(0x80defd9,'cmpb $0x4f'),
                          (0x80df011,'AddByte'),(0x80df026,'AddWord')]:
            self.assertIn(token,z[pos])
        with (ROOT/'research/s0/c/item.csv').open(encoding='utf8') as f:
            row, = [r for r in csv.DictReader(f) if r['idx']=='4370']
        self.assertEqual([row[k] for k in ('status','name','maxCnt','duration','restrict_type')],
                         ['verified','超级药水','999','0','0'])

    def test_two_independent_receipts(self):
        for pos,token in [(0x8061b8e,'ExtractByte'),(0x8061b9f,'ExtractWord'),
                          (0x8061bbd,'ExtractStruct'),(0x8061bf4,'AddGuildStoreItem'),
                          (0x8061c0a,'SendStoreList'),(0x8061c1a,'ExtractByte'),
                          (0x8061c2a,'ExtractWord'),(0x8061c51,'RemoveGuildStoreItem'),
                          (0x8061c58,'je '),(0x805eb66,'SaveDBGuildItem'),(0x8061d7c,'AddStruct'),
                          (0x8061d95,'AddTo_ZS_SendQ'),(0x8061dab,'SendStoreList')]:
            self.assertIn(token,self.manager[pos])
        for notify,save in [(0x805e25c,0x805e281),(0x805e3c4,0x805e3ed),(0x805e862,0x805e887)]:
            self.assertIn('AddTo_ZS_SendQ',self.manager[notify])
            self.assertIn('SaveDBGuildItem',self.manager[save])
            self.assertLess(notify,save)
        for pos,token in [(0x808ad18,'cmpb $0x3'),(0x808ad1a,'0x808ae81'),
                          (0x808aea3,'ExtractStruct'),(0x808aec5,'AddMyPocketItem'),
                          (0x808ad22,'cmpb $0x2'),(0x808ad24,'0x808af02'),
                          (0x808af05,'ExtractByte'),(0x808af0f,'ExtractWord'),
                          (0x808af43,'RemoveMyPocketItem'),(0x80a414b,'SendRefreshPocketItem'),
                          (0x80a7316,'SendRefreshPocketItem'),(0x809f981,'$0x85'),
                          (0x809f9dd,'MakeItemPacketData'),(0x809f9f5,'AddStruct'),
                          (0x809fa12,'AddTo_ZC_SendQ')]:
            self.assertIn(token,self.zone[pos])

    def test_requested_quantity_replaces_whole_stack_in_both_directions(self):
        # Both 40-byte copies overwrite count at offset 0x14. The transfer
        # amount is independent from the original quantity in the stack.
        for address,fragment in [(0x80def4f,'ExtractWord'),(0x80def5b,'movw %ax, -0x1500('),
                                 (0x80def92,'0x14(%esi)'),(0x80def96,'cmpw %ax, -0x1500('),
                                 (0x80def9d,'ja '),(0x80df240,'-0x34(%ebp), %edi'),
                                 (0x80df26f,'0x14(%esi)'),(0x80df272,'-0x20(%ebp)'),
                                 (0x80df298,'movzwl -0x1500('),(0x80df29f,'movw %ax, -0x20('),
                                 (0x80df2c0,'movzwl -0x1500('),(0x80df2e7,'movl %edi, 0x4(')]:
            self.assertIn(fragment,self.zone[address])
        for address,fragment in [(0x8061b9f,'ExtractWord'),(0x8061ba4,'movw %ax, -0xce8('),
                                 (0x8061bd4,'movzwl -0xce8('),(0x8061bdf,'movl %eax, 0x10('),
                                 (0x805e080,'movzwl 0x18('),(0x805e094,'movw %dx, -0x10a8('),
                                 (0x805e835,'movzwl -0x10a8('),(0x805e849,'AddWord'),
                                 (0x8061c2a,'ExtractWord'),(0x8061c3b,'movl %eax, %esi'),
                                 (0x8061ca2,'movl %eax, -0x30('),(0x8061cc0,'movw %si, -0x30('),
                                 (0x8061d64,'leal -0x44('),(0x8061d6d,'$0x28'),(0x8061d7c,'AddStruct')]:
            self.assertIn(fragment,self.manager[address])
