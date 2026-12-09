#!/usr/bin/env python3
"""T1106 bounded, offline source extraction. Writes only this directory."""
import hashlib,json,pathlib,struct,sys,subprocess
sys.dont_write_bytecode=True
ROOT=pathlib.Path('/Users/jun/Repos/lrmm-web')
OUT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import virtual_read
CLIENT=pathlib.Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe')
ASM=pathlib.Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
ACE=CLIENT.parent/'data/interface/game.ace'
BASE='e3b9c5c8ba0a440c82aa1b0a635f7f8f4bbadbee'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,obj): (OUT/p).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
expected={CLIENT:'666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',ASM:'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e',ACE:'1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca'}
sources=[]
for p,h in expected.items():
 b=p.read_bytes();assert sha(b)==h,(str(p),sha(b));sources.append({'path':str(p),'bytes':len(b),'sha256':h})
b=CLIENT.read_bytes(); ace=ACE.read_bytes()
def u32(buf,off):return struct.unpack_from('<I',buf,off)[0]
def pe(va,n):return virtual_read(b,va,n)
def word(va):return u32(pe(va,4),0)
def cstr(buf):return buf.split(b'\0',1)[0]
records=[];p=4;counter=0
for wi in range(u32(ace,0)):
 parent=cstr(ace[p:p+101]).decode('ascii');n=u32(ace,p+706)
 records.append({'name':parent,'id':counter,'offset':p,'parent':None,'window_index':wi});counter+=1
 for ci in range(n):
  off=p+710+ci*706;name=cstr(ace[off:off+101]).decode('ascii')
  records.append({'name':name,'id':counter,'offset':off,'parent':parent,'window_index':wi,'child_index':ci});counter+=1
 p+=710+n*706
assert p==len(ace)==846072 and counter==1198
names=['ID_RECT_INVENTORYINFO_SPARE1','ID_RECT_INVENTORYINFO_TOP1','ID_RECT_INVENTORYINFO_BOTTOM1']
controls=[]
for name,ident,off in zip(names,[0xb2,0xb4,0xb9],[125728,127140,130670]):
 r=next(r for r in records if r['name']==name);assert (r['id'],r['offset'])==(ident,off)
 raw=ace[off:off+706];(OUT/(name+'.bin')).write_bytes(raw)
 selva=0x492054+ident-8;sel=pe(selva,1)[0];ptrva=0x491c74+4*sel;target=word(ptrva)
 rightva=0x485e40+ident-0x1d;right=pe(rightva,1)[0];righttarget=word(0x485e08+4*right)
 assert sel==0xf7 and target==0x491c3d and right==13 and righttarget==0x485de5
 assert ((ident-0xbf)&0xffffffff)>0x94 # left down branch 4876f3
 assert ((ident-0xdc)&0xffffffff)>0x37 # wheel branch 482d6e
 assert ident>0xab and ident<0x3da and ident not in(0xac,0x3d9) # double click
 assert ((ident-0x49d)&0xffffffff)>6 and ((ident-0x4a9)&0xffffffff)>4 # generic leftup
 assert ident not in(0x49c,0x49f,0x4a0,0x4a9,0x4ac,0x4ad) # generic leftdown
 assert ident not in(0x49d,0x49e,0x4aa,0x4ab) # generic rightup
 controls.append({**r,'id_hex':hex(ident),'record_length':706,'record_sha256':sha(raw),'record_hex':raw.hex(),'aux_string_hex':cstr(raw[101:202]).hex(),'resource_path_hex':cstr(raw[202:459]).hex(),'resource_name_hex':cstr(raw[459:560]).hex(),'u32_fields_560_through_580':list(struct.unpack_from('<6I',raw,560)),'flags_584_585':list(raw[584:586]),'ten_triples_586':list(struct.unpack_from('<30I',raw,586)),'leftup_table':{'selector_va':hex(selva),'selector_hex':hex(sel),'pointer_va':hex(ptrva),'pointer_le_hex':pe(ptrva,4).hex(),'target':hex(target)},'rightup_table':{'selector_va':hex(rightva),'selector_hex':hex(right),'pointer_va':hex(0x485e08+4*right),'target':hex(righttarget)}})
# Every asm excerpt carries independent original PE bytes. Table data is not interpreted as code.
wins={
 'loader_count_parent_id':(0x442b90,0x442c90),'loader_parent_fields':(0x442c90,0x442df0),
 'loader_child_id':(0x442e60,0x442eaa),'loader_child_fields':(0x442f09,0x442fda),
 'loader_pointer_table':(0x443074,0x443178),'control_lookup':(0x4409a0,0x4409b8),
 'mouse_message_dispatch':(0x4925f0,0x4926b3),'leftup_entry':(0x48a520,0x48a5dd),'leftup_default':(0x491c3d,0x491c74),
 'transient_visibility_reset':(0x48a4c0,0x48a513),'prehandler_object_creation':(0x4803f0,0x48049e),
 'first_constructor':(0x4afb10,0x4afb69),'second_constructor':(0x4ae420,0x4ae432),
 'first_leftup_gate':(0x4af7a0,0x4af7c5),'first_leftup_default':(0x4af916,0x4af93f),
 'second_leftup_gate':(0x4aebf0,0x4aec15),'second_leftup_default':(0x4aed54,0x4aed7d),
 'visibility_helper':(0x481bd0,0x481bf6),'visibility_setter':(0x4038e0,0x403929),
 'leftdown_entry':(0x486920,0x486a1f),'leftdown_rejection':(0x4876f3,0x487712),'leftdown_return':(0x489bf0,0x489c18),
 'first_leftdown_prehandler':(0x4af010,0x4af059),'second_leftdown_prehandler':(0x4ae530,0x4ae579),
 'doubleclick_entry':(0x4835e0,0x48364f),'doubleclick_rejection':(0x483c1c,0x483c46),'doubleclick_return':(0x484640,0x484664),
 'rightup_entry':(0x484690,0x484730),'rightup_return':(0x485de5,0x485e08),
 'first_rightup_gate':(0x4af060,0x4af073),'first_rightup_return':(0x4af10f,0x4af113),
 'second_rightup_gate':(0x4ae580,0x4ae593),'second_rightup_return':(0x4ae62f,0x4ae633),
 'wheel_entry':(0x482bb0,0x482c15),'wheel_rejection':(0x482d6e,0x482d8a),'wheel_return':(0x483277,0x483288),
 'known_scroll_id_anchor':(0x48b75b,0x48b824),
}
lines=[]
for line in ASM.read_text().splitlines():
 try:a=int(line[:8],16)
 except ValueError:continue
 lines.append((a,line))
windows=[]
for name,(start,end) in wins.items():
 raw=pe(start,end-start);txt='\n'.join(l for a,l in lines if start<=a<end)+'\n'
 (OUT/(name+'.asm')).write_text(txt)
 windows.append({'name':name,'start_va':hex(start),'end_exclusive_va':hex(end),'pe_hex':raw.hex(),'pe_sha256':sha(raw),'asm_sha256':sha(txt.encode())})
vtables={hex(v):{'bytes':pe(v,16).hex(),'functions':[hex(x) for x in struct.unpack('<4I',pe(v,16))]} for v in (0x51e0c8,0x51e050)}
assert vtables['0x51e0c8']['functions'][1:]==['0x4af010','0x4af7a0','0x4af060']
assert vtables['0x51e050']['functions'][1:]==['0x4ae530','0x4aebf0','0x4ae580']
messages={hex(0x201+i):hex(x) for i,x in enumerate(struct.unpack('<10I',pe(0x4926b4,40)))}
doc_sources=[]
for path in ['docs/tasks/T771-inventory-sort-behavior.md','docs/research/t771-inventory-sort-behavior.md','docs/evidence/t771-inventory-sort-source.json','docs/CONTRACTS.md','docs/FEATURES.md','tools/research_inventory.py','tools/research_inventory_sort.py']:
 data=subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':'+path]);doc_sources.append({'git_commit':BASE,'path':path,'sha256':sha(data),'bytes':len(data)})
report={'task':'T1106','status':'bounded_original_three_control_routes_verified_no_business_entry','baseline':BASE,'sources':sources,'documentation_sources':doc_sources,'scope':names,'ace_layout':{'header_window_count':u32(ace,0),'fixed_record_bytes':706,'total_control_records':counter,'parsed_end':p,'global_id_proof':'442c4b parent/442e78 child assign the same increasing counter; 4430c0 and 443130 create pointer table; 4409a0 indexes it by ID'},'controls':controls,'mouse_message_table':{'va':'0x4926b4','bytes':pe(0x4926b4,40).hex(),'entries':messages},'vtables':vtables,'windows':windows,'checks':{'source_sha':True,'complete_ace_structure':True,'three_expected_ids_offsets':True,'leftup_default_selectors':True,'leftdown_unsigned_range_reject':True,'doubleclick_range_reject':True,'rightup_default_selectors':True,'wheel_unsigned_range_reject':True,'six_generic_handlers_reject_three_ids':True},'result':{'sorting_entry_proved':False,'paging_entry_proved':False,'packet_fields_proved':None,'leftup_effect':'Generic transient flags can be cleared/hidden; selected control switch goes to default, clears existing byte 0x19ec18c if set, then returns. No inventory reorder/paging/packet emission in this finite path.','scope_limit':'Only SPARE1/TOP1/BOTTOM1 and their mouse dispatch paths. No actual original client UI click was performed; not a proof that every similarly named control or every client feature lacks sorting.','next_minimum':'No product change justified. To pursue another mechanism, choose one concrete remaining original control/hotkey with its ID and event branch; to prove actual clickability/overlap of these three regions, a same-SHA original client offline UI/hit-test trace is needed. Do not synthesize bulk opcode 83.'}}
save('report.json',report)
print(json.dumps({'status':report['status'],'controls':[(c['name'],c['id_hex']) for c in controls],'checks':report['checks'],'report_sha256':sha((OUT/'report.json').read_bytes())},ensure_ascii=False))
