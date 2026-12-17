import base64
import unittest

from assemble import ground, original, validate_graph


class TestGraph(unittest.TestCase):
    def test_home(self):
        validate_graph(original()['zones'])

    def test_one_way(self):
        zones = original()['zones']
        zones['130']['travel'].clear()
        with self.assertRaisesRegex(ValueError,'no return'):
            validate_graph(zones)

    def test_station_invalid(self):
        zones = original()['zones']
        zones['057']['stop']['cell'] = [0,0]
        with self.assertRaisesRegex(ValueError,'station'):
            validate_graph(zones)

    def test_barrier(self):
        for flag in (1,2,4):
            flags = bytearray(65536)
            flags[10*256:11*256] = bytes([flag])*256
            decode = lambda b:base64.b64encode(b).decode()
            doc = dict(map='001',flags_b64=decode(flags),metadata_b64=decode(bytes(131072)))
            with self.assertRaisesRegex(ValueError,'unreachable'):
                ground(doc,[1,1],[[5,12,1]])


if __name__=='__main__':
    unittest.main()
