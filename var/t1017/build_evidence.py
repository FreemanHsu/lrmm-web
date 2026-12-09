"""Finite offline T1017 extraction; no runtime/config-account/network access."""
import gzip,hashlib,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import SERVER,SERVER_ASM,HASHES,virtual_read
from research_core_save import Ext3Snapshot
sha=lambda b:hashlib.sha256(b).hexdigest()
z=SERVER.read_bytes();asm=SERVER_ASM.read_bytes()
assert sha(z)==HASHES['server'] and sha(asm)==HASHES['server_asm']
windows=[]
for start,end in [(0x8084042,0x808418f),(0x8090410,0x8090459),(0x80b47c0,0x80b48c5),(0x80e800c,0x80e8020),(0x80e8164,0x80e81a3),(0x80e82ae,0x80e82d2),(0x80e839a,0x80e83be),(0x80b3d27,0x80b3d40)]:
 b=virtual_read(z,start,end-start);lines=[]
 for line in asm.decode().splitlines():
  m=re.match(r'\s*([0-9a-f]+):',line)
  if m and start<=int(m[1],16)<end:lines.append(line)
 windows.append(dict(start=hex(start),end_exclusive=hex(end),hex=b.hex(),sha256=sha(b),assembly=lines))
s=Ext3Snapshot(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
frm=s.file('/var/lib/mysql/S_Data/s_LvUserInfo.frm');myd=s.file('/var/lib/mysql/S_Data/s_LvUserInfo.MYD');s.handle.close()
assert sha(frm)=='fb4a03a8a54fe175acfb5fc6bf9dd58513ad6719ab45f5bb8ea1019410435dd4'
assert sha(myd)=='c55cacecf47627fb7fb610f626a28a6570f8805fc4d3fca459ef5cfe94a4e252'
marker=b'\xffLv\xffLvUpExp\xff\x00';at=frm.index(marker);rows=[]
for level in range(14,31):
 off=(level-1)*11;b=myd[off:off+11];lv,xp=struct.unpack('<HQ',b[1:]);assert b[0]==255 and lv==level
 rows.append(dict(Lv=lv,LvUpExp=str(xp),offset=off,hex=b.hex()))
names=['docs/tasks/T355-summon-level-prerequisite.md','docs/evidence/t356-summon-locale-01.json','docs/evidence/t912-pet21-prerequisite-failure/summon-level-source.json','docs/evidence/t944-map014-actual02/report.json.gz','docs/evidence/t944-map014-actual02/root-review.json','docs/evidence/t924-map006-config/root-review.json','docs/evidence/t618-pet-leaf-actual01/report.json','docs/evidence/t618-pet-leaf-actual01/transition-packets.ndjson','docs/evidence/t618-root-verification-01.json','var/t1013_selected_attack.py','gateway/player_growth.py','tests/browser/test_pet_leaf_collection_live.py','tests/browser/test_map113_live.py','tests/browser/live_owned_session.py','tests/browser/owner_weaken_assets.py']
pins={n:sha((ROOT/n).read_bytes())for n in names}
r=json.loads(gzip.decompress((ROOT/names[3]).read_bytes()));state=next(q['state']for q in r['steps']if q['step']=='final_assets');w=state['world']
projection=dict(epoch=state['epoch'],map=w['map'],player={k:w['player'][k]for k in ('name','level','cell','experience','base_experience','next_experience','free_points','gold','stats')},pets={k:{f:v[f]for f in ('resource','level','variant','stats')}for k,v in w['pets'].items()},active_count=sum(v['storage']==0 for v in w['pets'].values()))
out=dict(task='T1017',scope='original static source and historical archive only; no current runtime claim',source_sha256={k:HASHES[k]for k in ('server','server_asm')},windows=windows,table=dict(member='/var/lib/mysql/S_Data/s_LvUserInfo',frm_sha256=sha(frm),myd_sha256=sha(myd),frm_column_names=dict(offset=at,hex=marker.hex()),format='fixed11: active marker ff + Lv u16LE + LvUpExp u64LE',rows=rows),archive_pins=pins,historical_t944_final=projection,targets=[dict(hero_level=L,pet_level=35,delta=35-L,base_experience=next(q['LvUpExp']for q in rows if q['Lv']==L-1),needed_from_historical23100=str(int(next(q['LvUpExp']for q in rows if q['Lv']==L-1))-23100))for L in (20,30)])
(ROOT/'var/t1017/source.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print('PASS finite original source extraction: 8 windows, 17 table rows, historical final and 15 archive pins')
