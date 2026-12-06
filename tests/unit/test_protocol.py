import _paths
import unittest,struct
from protocol import Framer,frame,crypt,movement,infer_movement,decode_update,MAX_FRAME
class ProtocolTests(unittest.TestCase):
 def test_split_and_coalesced_tcp(self):
  frames=[frame(b'abc',1,37),frame(bytes(range(256))*3,200,37),frame(b'',0,37)]
  wire=b''.join(frames)
  for size in [1,2,3,7,512,4096]:
   p=Framer();got=[]
   for i in range(0,len(wire),size):got.extend(p.feed(wire[i:i+size]))
   self.assertEqual(got,frames);self.assertFalse(p.buffer)
 def test_bad_length(self):
  with self.assertRaises(ValueError):Framer().feed(struct.pack('<HB',MAX_FRAME+1,1))
 def test_movement_calibration_requires_whole_known_payload(self):
  payload=movement([[65,99],[66,100],[67,101],[68,102]])
  wire=frame(bytes(range(9))+payload,17,100)
  self.assertEqual(infer_movement(wire,payload),(100,bytes(range(9))+payload))
  self.assertIsNone(infer_movement(wire,movement([[66,99],[66,100],[67,101],[68,102]])))
 def test_server_payloads(self):
  self.assertEqual(decode_update(bytes([0x75,70,104,65,99])+struct.pack('<I',144158495)),{'slot':0,'cell':[70,104],'target':[65,99],'deadline':144158495,'budget':None})
  for slot in range(3):
   d=decode_update(bytes([0x76,slot*32+5,70,104,66,100])+struct.pack('<I',144158495));self.assertEqual(d['slot'],slot+1);self.assertEqual(d['budget'],5)
  self.assertIsNone(decode_update(bytes([0x76,0xff])+bytes(8)))
 def test_reject_invalid_commands(self):
  for value in [[[256,1]],[[1,-1]],[[1.5,2]],[[True,2]],[]]:
   with self.assertRaises(ValueError):movement(value)
if __name__=='__main__':unittest.main()
