"""T1345 finite offline source/codec check; no relay, socket, VM or actual session."""
import ast, hashlib, importlib.util, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web'); LAB=Path('/Users/jun/Documents/lrmm/resource-lab')
OUT=ROOT/'var/t1345'
paths=[ROOT/'docs/evidence/t1332-active-vital-next-conditions/REVIEW.md',ROOT/'docs/evidence/t1212-active-vital-mechanism/REVIEW.md',LAB/'live/bridge.py',LAB/'live/protocol.py',LAB/'live/cipher-table.json',ROOT/'gateway/protocol.py',ROOT/'gateway/cipher-table.json',ROOT/'gateway/client.py',ROOT/'gateway/standalone.py',ROOT/'gateway/entry.py',ROOT/'gateway/pet_control.py',ROOT/'gateway/pet_lifecycle.py',ROOT/'tools/research_inventory.py',LAB/'research/client-disassembly.txt']
sha=lambda b:hashlib.sha256(b).hexdigest()
before={str(p):sha(p.read_bytes()) for p in paths}
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
p=module('t1345_legacy_protocol',LAB/'live/protocol.py')
current=module('t1345_current_protocol',ROOT/'gateway/protocol.py')
assert p.TABLE==current.TABLE and len(p.TABLE)==512
# Formula-only known-plaintext check. No real connection mix/key/nonce captured/output.
for mix in range(256):
 for nonce in range(256):
  raw=p.frame(b'\x65',nonce,mix)
  candidate=raw[3]^p.TABLE[511]^p.TABLE[2*raw[2]+1]^0x65
  assert candidate==mix
  assert p.crypt(raw[3:],raw[2],candidate)==b'\x65'
# Strict known challenge shape is necessary, not sufficient provenance.
def anchor(raw):
 if len(raw)!=4 or raw[:2]!=b'\x01\x00':raise ValueError('challenge frame shape')
 return raw[3]^p.TABLE[511]^p.TABLE[2*raw[2]+1]^0x65
stats=list(range(14));bc=b'\xbc\x01'+struct.pack('<14H',*stats)+b'\x00'
record=bytearray(120);record[0]=0;record[1]=1;record[2:4]=struct.pack('<H',2035);record[62:90]=struct.pack('<14H',*stats)
pet=b'\x67'+record;bd=b'\xbd\x01\x0b'+struct.pack('<H',731)
frames=[p.frame(body,17,93) for body in (b'\x65',bc,pet,bd)]
stream=b''.join(frames)
for split in range(len(stream)+1):
 f=p.Framer();actual=f.feed(stream[:split])+f.feed(stream[split:]);assert actual==frames
 factor=anchor(actual[0]);decoded=[p.crypt(x[3:],x[2],factor) for x in actual[1:]]
 assert decoded==[bc,pet,bd]
# First-byte TCP fragmentation and coalescing are both covered, including 65+BC.
f=p.Framer();actual=[]
for b in stream:actual.extend(f.feed(bytes([b])))
assert actual==frames
for bad in (b'',b'\x00\x00\x01',p.frame(b'\x65\x00',17,93)):
 try:anchor(bad)
 except ValueError:pass
 else:raise AssertionError('invalid frame shape accepted')
wrong=p.frame(b'\x66',17,93);wrong_factor=anchor(wrong)
assert p.crypt(wrong[3:],wrong[2],wrong_factor)==b'\x65' # circular check!
assert p.crypt(frames[1][3:],17,wrong_factor)[0]!=0xbc
# Reuse pure existing parsers, no Standalone/client import or runtime initialization.
sys.path.insert(0,str(ROOT/'gateway'))
from pet_control import parse_pet_control
from entry import pet_entry
assert parse_pet_control(bc)['stats']==tuple(stats)
assert pet_entry(pet)['stats']==stats
assert parse_pet_control(bd)['value']==731
# Validate opcode jump table from fixed original PE, no disassembly/execution.
research=module('t1345_research',ROOT/'tools/research_inventory.py')
client=research.CLIENT.read_bytes();assert sha(client)==research.HASHES['client']
selector=research.virtual_read(client,0x415024+0x65,1)[0]
target=struct.unpack('<I',research.virtual_read(client,0x414e3c+4*selector,4))[0]
assert target==0x414966
assert research.virtual_read(client,0x41496b,5)==bytes.fromhex('e890e4feff')
assert research.virtual_read(client,0x402e35,2)==bytes.fromhex('6a64')
assert research.virtual_read(client,0x4010b0,5)==bytes.fromhex('807c240465')
text=(LAB/'live/bridge.py').read_text()
assert 'return_when=asyncio.FIRST_COMPLETED' in text and 'for t in tasks:t.cancel()' in text
proxy=next(n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.AsyncFunctionDef) and n.name=='proxy')
assert 'wait_closed' not in ast.get_source_segment(text,proxy) and 'infer_movement(raw,self.bridge.expected)' in text
assert 'if session.mix is not None:' in text
client_text=(ROOT/'gateway/client.py').read_text()
assert "if b!=b'\\x65':raise ProtocolError('Missing zone challenge')" in client_text
assert client_text.index("if b!=b'\\x65'")<client_text.index("await zone.send(b'\\x64'")
after={str(p):sha(p.read_bytes()) for p in paths};assert after==before
result={'status':'passed','synthetic_only':True,'actual_native_capture':False,'source_unchanged':True,'known_plaintext_vectors':65536,'tcp_two_chunk_splits':len(stream)+1,'bytewise_fragmentation':True,'malformed_challenge_shapes_rejected':3,'wrong_first_plaintext_demonstrates_circular_validation':True,'native_client_sha256':sha(client),'native_opcode65_dispatch':hex(target),'native_dispatch_calls':'0x402e00; constructs 0x64','legacy_close_incomplete_for_audit':True,'limits':['No new server or original Windows runtime evidence','65 first-frame semantics require a fresh connection; one-byte XOR is not authentication','Mix remains transient decoder state; no real key/index/ticket was read or persisted','No normal-exit TX payload or database ACK proven']}
(OUT/'check-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(OUT/'source-sha256.json').write_text(json.dumps({'before':before,'after':after,'original_client':{'path':str(research.CLIENT),'sha256':sha(client)}},ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False))
