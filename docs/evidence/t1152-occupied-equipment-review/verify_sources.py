"""Bounded existing evidence verification; no native execution/config/database IO."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import virtual_read,HASHES,CLIENT,CLIENT_ASM
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':ROOT/'var/research-sources/ZoneServer','server_asm':ROOT/'var/research-sources/ZoneServer.asm'}
h=lambda b:hashlib.sha256(b).hexdigest()
blobs={k:p.read_bytes() for k,p in paths.items()}
assert all(h(blobs[k])==v for k,v in HASHES.items())
prior=ROOT/'docs/evidence/t1120-pocket-equipment-source/source-evidence.json'
x=json.loads(prior.read_text());windows=[]
for i in (0,3,4,5,6):
 w=x['windows'][i];raw=virtual_read(blobs[w['source']],int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16))
 assert raw.hex()==w['bytes_hex'] and h(raw)==w['sha256']
 windows.append(dict(t1120_index=i,**w))
result={'classification':'static_native_read_only_no_live','sources':{str(paths[k]):h(v) for k,v in blobs.items()},'prior_evidence_sha256':h(prior.read_bytes()),'windows':windows,'conclusion':'occupied_slot_returns_1_before_any_equip_mutation_no_swap','wire_size_correction':{'4f':'opcode plus three u8 = 4 bytes','4d':'opcode plus two u8 = 3 bytes'}}
(OUT/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'pass','verified_existing_windows':len(windows),'native_sources_all_match':True,'new_disassembly_scan':False,'config_or_db_read':False}))
