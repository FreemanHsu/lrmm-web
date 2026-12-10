"""Finite archived-byte and current AST checks; no binary/config/runtime execution."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1458';results=[]
def ok(name,value):
 assert value,name
 results.append(name)
e=json.loads((ROOT/'docs/evidence/t1349-native-exit-static/evidence.json').read_text())
ok('archived static-only provenance',e['status']=='passed_static_only')
ok('20 archived window byte digests',len(e['windows'])==20 and all(len(bytes.fromhex(w['hex']))==w['size'] and hashlib.sha256(bytes.fromhex(w['hex'])).hexdigest()==w['sha256']for w in e['windows']))
ok('342/341 remain separate exact dispatch',[(x['control'],x['selector'],x['target'])for x in e['controls']]==[(341,70,'0x48c3ac'),(342,71,'0x48c4bf')])
def method(file,cls,name):
 t=ast.parse((ROOT/file).read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef)and n.name==cls);return next(n for n in c.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))and n.name==name)
t=ast.parse((ROOT/'gateway/standalone.py').read_text());c=next(n for n in t.body if isinstance(n,ast.ClassDef)and any(isinstance(f,ast.AsyncFunctionDef)and f.name=='logout'for f in n.body));logout=next(f for f in c.body if isinstance(f,ast.AsyncFunctionDef)and f.name=='logout');run=next(f for f in c.body if isinstance(f,ast.AsyncFunctionDef)and f.name=='run_session')
s=ast.unparse(logout);ok('logout cancels and awaits runner, no send', 'self.runner.cancel()'in s and 'await asyncio.gather(self.runner, return_exceptions=True)'in s and '.send('not in s)
close=method('gateway/client.py','GameClient','close');s=ast.unparse(close)
ok('all writers revoked before awaited close, no send',s.index('c.writer.close()')<s.index('await asyncio.gather')and '.send('not in s and '_close_wait_incomplete' in s)
s=ast.unparse(run);ok('session finally awaits close and records completion','await client.close()'in s and "self.last_connection_close = {'epoch': attempt_epoch, 'complete': closed"in s)
s=ast.unparse(method('gateway/client.py','Connection','close'));ok('connection waits normal closed','self.writer.close()'in s and 'await self.writer.wait_closed()'in s)
js=(ROOT/'web/live-connection.js').read_text();block=js[js.index(' async disconnect('):js.index(' refresh(){')]
ok('normal standalone route awaits logout; browser close is event stream',"await this.post(selection?'/api/characters/cancel':'/api/logout',selection||{})"in block and 'transport.abort'not in block)
(OUT/'checks.json').write_text(json.dumps({'status':'passed_finite_static_only','checks':results,'not_done':['original executable run','current Windows trace','network or SQL','same-cycle load-input trace','claim save ACK']},indent=2)+'\n');print('PASS',len(results),'finite static checks')
