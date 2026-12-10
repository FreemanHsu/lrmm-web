import ast,asyncio,collections,copy,datetime as dt,hashlib,json,sys
from pathlib import Path
from urllib.parse import urlsplit,unquote
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1121-bulk-http-audit')
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import pet_revive_all_flow as f
from entry import pet_entry
from pet_summon_session import strict_equal
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads((ROOT/'var/t1114-actual02/report.json').read_text());rt=json.loads((ROOT/'var/t1114-runtime02.json').read_text());lease=json.loads((ROOT/'var/t1114-lease02-active.json').read_text())
raw=(ROOT/'var/t1114-actual02/packets.ndjson').read_bytes();rows=[json.loads(l)for l in raw.splitlines()]
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
assert sha(ROOT/'var/t1114-runtime02.json')==r['root_runtime_sha256']==lease['runtime_sha256']
assert sha(ROOT/'var/t1114-lease02-active.json')==r['root_lease_sha256']
assert r['source_commit']==rt['execution_source_commit']==lease['source_commit']=='fff00b28b6b3086b2eac490d216c4944caca18a4'
assert rt['source_commit']=='90abddd8249d2f2eb57bc1cc2134661f5d466ea4'
assert r['source_sha256']==rt['driver_source_sha256']
source_check={p:sha(ROOT/p)==h for p,h in r['source_sha256'].items()};loaded_check={p:sha(ROOT/p)==h for p,h in rt['source_sha256'].items()}
assert r['status']=='failed' and r['failure']['type']=='TimeoutError'
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select',f.OPEN,f.PAY,'/api/logout']
pay=r['requests'][3];assert pay.get('http_status') is None and all(q.get('http_status')==200 for q in r['requests']if q is not pay)
worlds=[q for q in r['steps']if q['state'].get('world')is not None];fresh=worlds[0]['state'];last=worlds[-1]['state'];terminal=r['terminal_state']
before=next(q['state']for q in worlds if q['step']=='bulk_before_confirm')
assert strict_equal({k:v for k,v in pay['body'].items()if k!='request_id'},f.selection(before))
assert fresh['epoch']==last['epoch']==781 and fresh['retry']==last['retry']==1
entry=f.entry_proof(rows,fresh);previous=fresh;assets=[]
for q in worlds:
 s=q['state'];assert s['epoch']==fresh['epoch'] and s['entry_generation']==fresh['entry_generation'] and s['transport']==fresh['transport']
 assets.append(dict(step=q['step'],evidence=f.asset_observation(fresh,previous,s)));previous=s
 assert strict_equal(s['world']['pets'],fresh['world']['pets'])
 assert s['world']['player']['gold']==8004626 and s['world']['player']['stats']==[0,17,5,15,5,3,3,1,5,0,73,15,73,15]
 assert s['pet_revive_all_operation'] is None and s['pet_revive_all_operations']==[] and s['pet_revive_operation'] is None and s['pet_revive_scroll_operation'] is None
pets=[]
for row in rows:
 if row['data'].startswith('67'):
  p=pet_entry(bytes.fromhex(row['data']));view=last['world']['pets'][f"{p['storage']}:{p['slot']}"]
  assert all(strict_equal(v,view[k])for k,v in p.items())
  pets.append({k:view[k]for k in ('slot','resource','level','variant','raw_hash','generation','stats')})
assert len(pets)==6
assert not any(int(q['data'][:2],16)in(0xbe,0xa4,0x85,0xbc,0xbd,0xb6,0xb8,0x6e,0x75)for q in rows)
counts=terminal['packet_counts'];assert counts==last['packet_counts']
assert {k:v for k,v in counts.items()if k.startswith('zone:send:')and not k.endswith(':None')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':1}
assert type(counts['zone:send:None'])is int and counts['zone:send:None']==1<=24
assert counts['zone:receive:156']==1 and len([q for q in rows if q['data'].startswith('9c')])==2
assert terminal['epoch']==782 and terminal['phase']=='offline' and terminal['retry']==1 and terminal['world'] is None and terminal['latest']==[] and terminal['pending'] is None and not terminal['ready'] and not terminal['connected']
assert terminal['transport']['last_close']==dict(epoch=781,complete=True,roles=['login','manager','zone']) and terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[]
assert r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required'] and not r['errors']
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['manager_rejections']==0 and auth[0]['authentication_timeouts']==0 and auth[0]['selection_id']==4 and auth[0]['context']==dict(epoch=781,retry=1,last_close=dict(epoch=779,complete=True,roles=['login','manager','zone']))
# Verify only bounded sanitized metadata, without any authentication payload.
journal=ROOT/'var/standalone-events.ndjson';offset=r['authentication_journal_offset'];assert 0<=journal.stat().st_size-offset<=16*1024*1024
metadata=[]
with journal.open('rb')as stream:
 stream.seek(offset)
 for line in stream:
  q=json.loads(line)
  if q['id']>terminal['last_event_id']:break
  if q['type']in('protocol','phase','login_status'):
   metadata.append({k:v for k,v in q.items()if k in('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes')})
assert all(e in metadata or e['type']=='character_selection'for e in auth[0]['events'])
start,end=map(dt.datetime.fromisoformat,(r['observed_start_utc'],r['observed_end_utc']));issued,expires=map(dt.datetime.fromisoformat,(lease['issued_at_utc'],lease['expires_at_utc']))
assert issued<=start<end<expires and(expires-issued).total_seconds()==600
# Execute the exact frozen http method with only in-memory streams and a spy.
bridge_source=(ROOT/'gateway/bridge.py').read_bytes();assert hashlib.sha256(bridge_source).hexdigest()==r['source_sha256']['gateway/bridge.py']
(OUT/'frozen-bridge.py').write_bytes(bridge_source)
tree=ast.parse(bridge_source);cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Bridge');method=next(n for n in cls.body if isinstance(n,ast.AsyncFunctionDef)and n.name=='http')
namespace=dict(asyncio=asyncio,json=json,urlsplit=urlsplit,unquote=unquote,HTTP_PORT=18800)
exec(compile(ast.Module(body=[method],type_ignores=[]),'<frozen Bridge.http AST>','exec'),namespace)
class Reader(asyncio.StreamReader):
 def __init__(self,data):super().__init__();self.exact_reads=[];self.feed_data(data);self.feed_eof()
 async def readexactly(self,n):self.exact_reads.append(n);return await super().readexactly(n)
class Writer:
 def __init__(self):self.data=[];self.closed=False
 def write(self,v):self.data.append(v)
 async def drain(self):pass
 def close(self):self.closed=True
class Spy:
 token='synthetic-memory-only'
 def __init__(self):self.calls=[]
 async def api_post(self,path,obj):self.calls.append((path,obj));return {'spy':True}
async def run_http(obj):
 body=json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode();head=(f'POST {f.PAY} HTTP/1.1\r\nHost: 127.0.0.1:18800\r\nX-Bridge-Token: synthetic-memory-only\r\nContent-Length: {len(body)}\r\n\r\n').encode();reader=Reader(head+body);writer=Writer();spy=Spy()
 await namespace['http'](spy,reader,writer)
 return dict(bytes=len(body),api_post_calls=len(spy.calls),body_reads=reader.exact_reads,response_bytes=sum(map(len,writer.data)),writer_closed=writer.closed)
http_actual=asyncio.run(run_http(pay['body']));http_control=asyncio.run(run_http({'epoch':781}))
assert http_actual==dict(bytes=7468,api_post_calls=0,body_reads=[],response_bytes=0,writer_closed=True)
assert http_control['api_post_calls']==1 and http_control['response_bytes']>0 and http_control['writer_closed']
out=dict(status='audited_failed_http_before_api_post',original_status=r['status'],original_failure=r['failure'],source_commit=r['source_commit'],loaded_commit=rt['source_commit'],source_count=len(source_check),source_current_mismatches=[p for p,v in source_check.items()if not v],loaded_source_count=len(loaded_check),loaded_current_mismatches=[p for p,v in loaded_check.items()if not v],http_actual=http_actual,http_small_control=http_control,raw_rows=len(rows),raw_opcode_counts=dict(collections.Counter(q['data'][:2]for q in rows)),requests=r['requests'],zone_send_counts={k:v for k,v in counts.items()if k.startswith('zone:send:')},gold=8004626,pets=pets,assets=assets,entry_proof=entry,normal_close=terminal['transport']['last_close'],duration_seconds=(end-start).total_seconds(),lease_seconds=600,metadata=metadata)
(OUT/'evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k]for k in('status','source_count','source_current_mismatches','loaded_source_count','loaded_current_mismatches','http_actual','http_small_control','raw_rows','zone_send_counts','normal_close','duration_seconds')},indent=2))
