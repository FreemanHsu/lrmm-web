"""T1213 fixed1018 byte evidence only. Never executes original code or game IO."""
import hashlib,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import CLIENT,CLIENT_ASM,HASHES,virtual_read
from research_hp_item import RawExt,ROOT_IMAGE,TABLE_HASHES,SCT,crypt,TABLE
from research_ordinary_consumables import matching_rows,SCT_HASH
sha=lambda b:hashlib.sha256(b).hexdigest()
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':ROOT/'var/research-sources/ZoneServer','server_asm':ROOT/'var/research-sources/ZoneServer.asm'}
data={k:p.read_bytes()for k,p in paths.items()};assert all(sha(data[k])==v for k,v in HASHES.items())
spans={
'client':[(0x48400f,0x4840ed),(0x487279,0x4872d8),(0x487533,0x4876ae),(0x414d7f,0x414d8b),(0x403d70,0x403f34)],
'server':[(0x8088aec,0x8088b03),(0x80dd300,0x80dd41f),(0x80bc6c0,0x80bc817),(0x80bc8f5,0x80bc917),(0x80bd210,0x80bd316),(0x80a8070,0x80a82e3),(0x80a1440,0x80a1621),(0x8064560,0x80645e4),(0x806b010,0x806b03d),(0x806b0f0,0x806b11d),(0x80e9f32,0x80e9f3e),(0x8064330,0x8064347),(0x8064620,0x806473e),(0x807fd00,0x807fd44),(0x809f940,0x809fa80),(0x80a7240,0x80a7331)]}
windows=[]
for source,ranges in spans.items():
 lines=data[source+'_asm'].decode().splitlines()
 for lo,hi in ranges:
  raw=virtual_read(data[source],lo,hi-lo);asm=[l for l in lines if (m:=re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )',l))and lo<=int(m[1],16)<hi]
  assert asm
  windows.append(dict(source=source,start=hex(lo),end_exclusive=hex(hi),hex=raw.hex(),sha256=sha(raw),assembly=asm))
getu32=lambda source,addr:struct.unpack('<I',virtual_read(data[source],addr,4))[0]
assert getu32('server',0x812cdd8+(0xc3-0x3f)*4)==0x8088aec
assert getu32('server',0x812dedc+7*4)==0x80bc8f5
assert virtual_read(data['client'],0x415024+0xc4,1)==bytes([100])
assert getu32('client',0x414e3c+100*4)==0x414d7f
assert struct.unpack('<f',virtual_read(data['server'],0x812bda8,4))[0]==2**-31
fs=RawExt(ROOT_IMAGE)
try:tabs={n:fs.static_table(n)for n in TABLE_HASHES}
finally:fs.f.close()
assert all(sha(tabs[k])==v for k,v in TABLE_HASHES.items())
fields=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tabs['s_item.frm']);fields=[x.decode()for x in fields[fields.index(b'idx'):][:50]]
sct=SCT.read_bytes();assert sha(sct)==SCT_HASH
catalog=[l.split('\t')for l in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines()]
rows=[]
for item in (1018,201,9004):
 found=matching_rows(tabs['s_item.MYD'],item,50);assert len(found)==1
 offset,values,raw=found[0];client=[r for r in catalog if r and r[0]==str(item)];assert len(client)==1
 rows.append(dict(item=item,offset=offset,fields=dict(zip(fields,values)),hex=raw,effects=[dict(offset=o,values=v,hex=h)for o,v,h in matching_rows(tabs['s_ItemEffectiveData.MYD'],item,6)],client_sct=client[0]))
old=json.loads((ROOT/'var/t1209/candidate-rows.json').read_text());a=rows[0];b=next(r for r in old['rows']if r['item']==1018);assert all(a[k]==b[k]for k in ('item','offset','fields','hex','effects'))
assert a['fields']['type']=='4'and a['fields']['equip_type']=='7'and a['fields']['restrict_type']=='2'and a['effects']==[]
report=ROOT/'var/t1201-prepared01/report.json';r=json.loads(report.read_text());states=[x['state']for x in r['steps']if x['step']=='refined_recovered'];assert len(states)==1
s=states[0];assert s['epoch']==810;inv=s['world']['inventory'];assert len(s['world']['pets'])==8
current=dict(report=str(report.relative_to(ROOT)),sha256=sha(report.read_bytes()),step='refined_recovered',epoch=s['epoch'],material=inv['pocket']['14'],target201=[v for v in inv['pocket'].values()if v['item']==201],equipped9004=inv['equipment']['6'],pocket_positive_synergy=[v for v in inv['pocket'].values()if v['synergy_level']>0],pets=[dict(key=k,resource=p['resource'],level=p['level'],storage=p['storage'],slot=p['slot'],synergy=p['synergy'])for k,p in s['world']['pets'].items()])
assert current['equipped9004']==dict(slot=6,item=9004,count=1,option=8,option_level=10,duration=0,synergy=194,synergy_level=24)
result=dict(task='T1213',kind='original_static_and_root_accepted_historical_snapshot_not_new_live',source_sha256={str(paths[k]):sha(v)for k,v in data.items()},table_sha256=TABLE_HASHES,client_catalog_sha256=SCT_HASH,windows=windows,dispatch=dict(request='c3 00 targetPocket:u8 sourcePocket:u8',server_c3='0x8088aec',item_equip7_table='0x812def8',item_equip7_target='0x80bc8f5',synergy_function='0x80a8070',upgrade_function='0x80a1440',random_core='0x8064560',c4_client='0x414d7f',rand_scale_float_hex=virtual_read(data['server'],0x812bda8,4).hex()),item_rows=rows,current=current)
(OUT/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('PASS four whole-source hashes;',len(windows),'bounded original windows; C3/item7/C4 dispatch; three full original item rows; actual810 historical candidates')
for row in rows:print(row['item'],row['offset'],row['fields']['name'],'client description',row['client_sct'][23])
print('current candidate',current['equipped9004']);print('current pocket eligible',current['pocket_positive_synergy'])
