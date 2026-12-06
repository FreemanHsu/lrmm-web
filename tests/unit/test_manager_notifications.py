"""Synthetic Manager09 shapes only; not captured guild data."""
import _paths
import struct
import unittest
from manager_notifications import guild_mark_notice

class ManagerNotificationTests(unittest.TestCase):
 def test_empty_and_maximum_chunks(self):
  for gms in (0,1,255):
   for more,count in ((0,0),(0,1),(0,600),(1,600)):
    body=struct.pack('<BBBH',9,gms,more,count)+b'\xff\xff\xff'*count
    self.assertEqual(guild_mark_notice(body),dict(kind='guild_mark_list',gms_num=gms,more=bool(more),entry_count=count))
 def test_strict_shapes_and_copy(self):
  body=bytearray(b'\x09\x01\0\0\0');view=guild_mark_notice(body);body[1]=2
  self.assertEqual(view['gms_num'],1)
  for bad in (None,'09',[],b'',b'\x03\0\0\0\0',b'\x09\0\2\0\0',
              b'\x09\0\0\1\0',b'\x09\0\0\0\0x',struct.pack('<BBBH',9,0,0,601)+bytes(1803)):
   with self.subTest(body_type=type(bad).__name__),self.assertRaises(ValueError):guild_mark_notice(bad)
  full=b'\x09\1\0\1\0\xff\xff\xff'
  for n in range(len(full)):
   with self.assertRaises(ValueError):guild_mark_notice(full[:n])

if __name__=='__main__':unittest.main()
