"""A single temporary, approved Fusion host-only route. Never modifies host networking."""
import argparse
import base64
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import tempfile
import time

from server.acceptance.client11 import lab
from . import peer

HOST='172.16.75.1'
IFACE='bridge100'  # Fusion VNET_1 on this Mac. Fail closed on interface change.
VM=lab.LAB/'win11/LRMMClient11.vmx'
LEASES=Path('/var/db/vmware/vmnet-dhcpd-vmnet1.leases')


def scope(guest, vmx, interface, leases, now):
    address=ipaddress.IPv4Address(guest)
    net=ipaddress.IPv4Network(HOST+'/24',strict=False)
    assert address in net and str(address)==guest and guest!=HOST
    assert address not in (net.network_address,net.broadcast_address)
    assert interface.startswith(IFACE+':') and re.search(r'\binet '+re.escape(HOST)+r' netmask 0xffffff00\b',interface)
    vm={k.lower():v.lower() for k,v in re.findall(r'^([\w.]+)\s*=\s*"([^"]*)"',vmx,re.M)}
    assert vm['ethernet0.connectiontype']=='hostonly' and vm['displayname'].lower()=='lrmmclient11'
    mac=vm['ethernet0.generatedaddress']
    assert re.fullmatch(r'00:0c:29(:[0-9a-f]{2}){3}',mac)
    assert [k for k,v in vm.items() if re.fullmatch(r'ethernet\d+\.present',k) and v=='true']==['ethernet0.present']
    records=re.findall(r'lease\s+([0-9.]+)\s*\{([^}]+)\}',leases)
    relevant=[(ip,block) for ip,block in records if ip==guest or mac in block.lower()]
    ip,block=relevant[-1]
    assert ip==guest and 'hardware ethernet '+mac+';' in block.lower()
    import calendar
    def stamp(field):
        date=re.search(field+r'\s+\d\s+(\d{4}/\d\d/\d\d \d\d:\d\d:\d\d);',block)
        return calendar.timegm(time.strptime(date[1],'%Y/%m/%d %H:%M:%S'))
    assert stamp('starts')<=now<stamp('ends')
    return [dict(local=HOST,clients=[guest])]


def route(guest):
    assert str(ipaddress.IPv4Address(guest))==guest
    conf=Path('/Library/Preferences/VMware Fusion/networking').read_text().splitlines()
    assert 'answer VNET_1_HOSTONLY_SUBNET 172.16.75.0' in conf
    assert 'answer VNET_1_HOSTONLY_NETMASK 255.255.255.0' in conf
    assert 'answer VNET_1_VIRTUAL_ADAPTER yes' in conf and 'answer VNET_1_NAT yes' not in conf
    local=subprocess.check_output(['/sbin/route','-n','get',guest],text=True)
    assert re.search(r'^\s*interface:\s*'+IFACE+r'\s*$',local,re.M)
    interface=subprocess.check_output(['/sbin/ifconfig',IFACE],text=True)
    return scope(guest,lab.owned(VM).read_text(),interface,LEASES.read_text(),time.time())


def public_key(path):
    pub=subprocess.check_output(['/usr/bin/openssl','x509','-in',path,'-noout','-pubkey'])
    der=subprocess.check_output(['/usr/bin/openssl','pkey','-pubin','-outform','DER'],input=pub)
    return base64.b64encode(hashlib.sha256(der).digest()).decode()


def listen(site):
    lines=subprocess.check_output(['/usr/sbin/lsof','-nP','-a','-p',str(site.pids[0]),
                                    '-iTCP','-sTCP:LISTEN','-Fn'],text=True)
    return sorted(row[1:] for row in lines.splitlines() if row.startswith('n'))


def window(name,group,guest):
    assert re.fullmatch('winpc[1-9][0-9]*',name) and re.fullmatch('windows[1-9][0-9]*',group)
    site=lab.Installation(name)
    assert not site.check()['active'] and site.check()['accounts']==2
    assert listen(site)==['127.0.0.1:18975','[::1]:18974']
    proposal=route(guest)
    net=site.profile/'network.json'
    audit=Path(tempfile.mkdtemp(prefix='tls-',dir=lab.LAB))
    print(audit,flush=True)
    site.call('stop')
    assert not os.path.lexists(net)
    lab.save(net,proposal)
    attempted=False
    try:
        pin=public_key(site.profile/'server.crt') if (site.profile/'server.crt').exists() else None
        if not pin:
            output=subprocess.check_output([site.app,'cert','candidate'],cwd=site.root,
                                           env=lab.restricted_env(),text=True)
            pin=public_key(lab.owned(site.profile/'server.crt',private=True))
            assert output.startswith('SPKI '+pin+' expires ')
        assert proposal==route(guest)==json.loads(lab.owned(net,private=True).read_bytes())
        print('Verified leaf SPKI',pin,flush=True)
        attempted=True
        site.call('start')
        site.pids=site.health()
        expected=sorted(['127.0.0.1:18975','[::1]:18974',HOST+':18976'])
        assert listen(site)==expected and not site.check()['active']
        lab.save(audit/'window.json',dict(site.proof,started=time.time(),pin=pin,bind=expected,route=proposal))
        def close(signum,frame):
            raise TimeoutError('test window closed')
        signal.signal(signal.SIGALRM,close)
        signal.alarm(2100)
        peer.run(site,group,'receive')
        while site.check()['active']:
            time.sleep(3)
        assert route(guest)==proposal and listen(site)==expected
        print('Client signed out',flush=True)
    finally:
        signal.alarm(0)
        if attempted:
            # stop revalidates both the executable owner and the PG cluster,
            # including partial startup. Never kill an unrecognised PID.
            site.call('stop')
        assert not os.path.lexists(site.profile/'server.pid') and not os.path.lexists(site.data/'postmaster.pid')
        assert json.loads(lab.owned(net,private=True).read_bytes())==proposal
        net.rename(audit/'disabled.json')
        lab.save(audit/'closed.json',dict(stopped=time.time(),absent=not os.path.lexists(net)))
        print('Isolated service stopped and route disabled',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('site',choices=tuple(lab.PINS))
    ap.add_argument('group')
    ap.add_argument('verified_guest_ip')
    a=ap.parse_args()
    window(a.site,a.group,a.verified_guest_ip)
