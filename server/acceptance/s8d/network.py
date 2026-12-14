"""Two Chrome contexts with a pinned certificate. Only designated new test accounts."""
import base64
import hashlib
from ipaddress import IPv4Address, IPv4Network
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from server.acceptance.s7a.browser import send, seen, ui, world


def run(folder):
    assert __debug__ and folder.parent == ROOT/'var/s8' and folder == folder.resolve()
    assert folder.stat().st_mode & 0o777 == 0o700
    private = folder/'pair.json'
    assert private == private.resolve() and private.stat().st_mode & 0o777 == 0o600
    setup = json.loads(private.read_bytes())
    lan, vpn = map(IPv4Address, setup['hosts'])
    assert lan.is_private and not lan.is_loopback and vpn in IPv4Network('100.64.0.0/10')
    cert = folder/'mini.crt'
    pub = subprocess.check_output(['openssl','x509','-in',cert,'-pubkey','-noout'])
    der = subprocess.check_output(['openssl','pkey','-pubin','-outform','DER'],input=pub)
    pin = base64.b64encode(hashlib.sha256(der).digest()).decode()
    assert pin == setup['spki']
    import http.client
    tls = ssl.create_default_context(cafile=str(cert))
    tls.minimum_version = ssl.TLSVersion.TLSv1_3
    urls = [f'https://{addr}:18976' for addr in (lan, vpn)]
    for i, host in enumerate([lan, vpn]):
        c = http.client.HTTPSConnection(str(host),18976,context=tls,timeout=8)
        for path, origin, status in [('/healthz',i,200),('/api/state',i,401),('/api/config',1-i,403),
                                      ('/ops/',i,404),('/debug/pprof/',i,404)]:
            c.request('GET', path, headers={'Origin':urls[origin]})
            r = c.getresponse()
            assert r.status == status
            body = r.read()
            if path == '/healthz':
                assert json.loads(body) == dict(mode='remake',ok=True,schema=15)
        c.close()
    ui.credentials = setup['accounts']
    ui.ART = folder
    ui.NAMES[:2] = setup['heroes']

    def select(i):
        ui.BASE = urls[i]
        ui.URL = ui.BASE + '/?mode=remake'

    def route(r):
        if not any(r.request.url.startswith(u+'/') and
                   ('?' not in r.request.url or r.request.url == u+'/?mode=remake') for u in urls):
            ui.errors.append('unexpected origin')
            return r.abort()
        return r.continue_()

    ui.only_local = route
    with world.sync_playwright() as pw:
        chrome = pw.chromium.launch(executable_path=ui.CHROME,headless=True,
            args=['--no-proxy-server','--ignore-certificate-errors-spki-list='+pin])
        try:
            pages = []
            for i,key in enumerate('AB'):
                select(i)
                p = ui.open_page(chrome)
                pages.append(p)
                rows = ui.login(p,key)
                assert len(rows) <= 1
                if rows:
                    assert rows[0]['name'] == ui.NAMES[i] and rows[0]['map'] == '057'
                cid = rows[0]['id'] if rows else ui.create(p,i)
                world.enter(p,ui.NAMES[i],cid)
                cookies = p.context.cookies(ui.BASE+'/api/state')
                assert len(cookies) == 2 and all(c['secure'] and c['httpOnly'] and
                    c['sameSite']=='Strict' and c['path']=='/api/' for c in cookies)
                assert not p.context.cookies(urls[1-i]+'/api/state')
                print(('LAN','VPN')[i], 'entered', 'returning' if rows else 'new', flush=True)
            for p in pages:
                world.wait(p,map='057',peers=1)
            for i,channel in enumerate(['nearby','private']):
                select(i)
                marker = secrets.token_hex(12)
                send(pages[i],channel,marker,ui.NAMES[1-i] if i else '')
                seen(pages[1-i],marker)
            for i,p in enumerate(pages):
                select(i)
                p.locator('#social-close').click()
                ui.logout(p)
            assert not ui.errors
            print('two origins, TLS 1.3, cross-origin rejection, Secure cookies, peers, nearby, private, logout OK',chrome.version)
        finally:
            chrome.close()


if __name__ == '__main__':
    os.umask(0o077)
    try:
        run(Path(sys.argv[1]))
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):
            if f.filename.startswith(str(ROOT)): print(Path(f.filename).name, f.lineno)
        raise SystemExit(type(exc).__name__) from None
