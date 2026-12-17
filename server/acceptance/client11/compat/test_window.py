import unittest
from .window import scope, HOST


class LocalOnly(unittest.TestCase):
    vmx = '''displayName = "LRMMClient11"
ethernet0.present = "TRUE"
ethernet0.connectionType = "hostonly"
ethernet0.generatedAddress = "00:0c:29:01:02:03"'''
    interface = f'bridge100: flags\n inet {HOST} netmask 0xffffff00 '
    lease = '''lease 172.16.75.55 {
    starts 4 2026/12/17 09:00:00;
    ends 4 2026/12/17 10:00:00;
    hardware ethernet 00:0c:29:01:02:03;
}'''

    def test_single_peer(self):
        guest='172.16.75.55'
        self.assertEqual(scope(guest,self.vmx,self.interface,self.lease,1797499500),
                         [{'local':HOST,'clients':[guest]}])

    def test_deny(self):
        for key,value in [('guest',HOST),('guest','10.1.2.3'),('now',1797499800+7200),
                          ('vmx',self.vmx+'\nethernet1.present = "TRUE"'),
                          ('vmx',self.vmx.replace('hostonly','nat')),
                          ('leases',self.lease+self.lease.replace('02:03','02:04')),
                          ('interface',self.interface.replace('bridge100','en0'))]:
            args=dict(guest='172.16.75.55',vmx=self.vmx,interface=self.interface,
                      leases=self.lease,now=1797499500)
            args[key]=value
            with self.subTest(key=key), self.assertRaises(AssertionError):
                scope(**args)
