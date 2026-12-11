from pathlib import Path
import difflib,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
names=['fireball_growth_once.py','fireball_growth_assets.py','fireball_growth_motion_ledger.py']
for name in names:
 s=(R/('var/t1705/'+name) if name==names[0] else R/'tests/browser'/name).read_text()
 (D/(name+'.before')).write_text(s);old=s
 if name==names[0]:
  s=s.replace("checkpoint=False, map_id='003'):","checkpoint=False, map_id='003', recall_only=False):")
  s=s.replace('    context(s,s,map_id=map_id);w=',"    require(type(recall_only)is bool and (not recall_only or prepared_active is True and map_id=='023' and not checkpoint),'Recall-only requires prepared023 without checkpoint')\n    context(s,s,map_id=map_id);w=")
  s=s.replace("require(map_id!='023' or not prepared_active,","require(recall_only or map_id!='023' or not prepared_active,")
  s=s.replace("pet['hp']==182 and pet['stats'][11]==58", "(type(pet['hp'])is int and 180<=pet['hp']<=182 if recall_only else pet['hp']==182) and pet['stats'][11]==58")
  s=s.replace("    if checkpoint or map_id=='023':", "    if (checkpoint or map_id=='023') and not recall_only:")
  s=s.replace("and pet['hp']==pet['max_hp']>0 and pet['stats'][11]==pet['stats'][13],", "and (0<pet['hp']<=pet['max_hp'] if recall_only else pet['hp']==pet['max_hp']>0) and pet['stats'][11]==pet['stats'][13],")
  s=s.replace("    require(p['hp']==p['max_hp']>0,", "    require(p['hp']==p['max_hp']>0,") # no change
  marker="    require(p['hp']==p['max_hp']>0 and p.get('status')!=1"
  s=s.replace(marker,"    if recall_only:\n        require(type(pet['level'])is int and pet['level']==20 and type(pet['stats'][11])is int and pet['stats'][11]==58 and pet['stats'][10]==pet['hp'] and (p['level'],w['skill_points'])==(20,3),'Fixed living208 recall-only source and owner20/SP3')\n"+marker)
  s=s.replace("checkpoint=checkpoint,map_id=map_id)","checkpoint=checkpoint,map_id=map_id,recall_only=recall_only)")
  s=s.replace("    if prepared_active:result['prepared_active']=True", "    if prepared_active:result['prepared_active']=True\n    if recall_only:result['recall_only']=True")
  start=s.index("        p=x.page") if "        p=x.page" in s else -1
  a=s.index("        x.panel('battle')",s.index("    try:"));b=s.index('        hooks.wait_idle()',a)
  s=s[:a]+"        if not recall_only:\n"+''.join('    '+line if line.strip() else line for line in s[a:b].splitlines(True))+s[b:]
  s=s.replace("    def pet_action(kind,before):\n", "    def pet_action(kind,before):\n        require(not recall_only or kind=='recall','Recall-only rejects non-recall action')\n")
 elif name==names[1]:
  s=s.replace("prepared_active=False,map_id='003'):","prepared_active=False,map_id='003',recall_only=False):",1)
  s=s.replace("  self.map_id=growth.growth_map(map_id)","  require(type(recall_only)is bool and (not recall_only or prepared_active is True and map_id=='023'),'Recall-only requires prepared023')\n  self.recall_only=recall_only\n  self.map_id=growth.growth_map(map_id)",1)
  s=s.replace("require(self.map_id=='003' or not prepared_active,", "require(recall_only or self.map_id=='003' or not prepared_active,")
  s=s.replace("p['hp']==182 and p['stats'][11]==58", "(type(p['hp'])is int and 180<=p['hp']<=182 if recall_only else p['hp']==182) and p['stats'][11]==58",1)
  s=s.replace("and p['hp']==p['max_hp']>0 and p['stats'][11]==p['stats'][13]", "and (0<p['hp']<=p['max_hp'] if recall_only else p['hp']==p['max_hp']>0) and p['stats'][11]==p['stats'][13]",1)
  s=s.replace("  if self.map_id=='023':", "  if recall_only:\n   require(type(p['level'])is int and p['level']==20 and type(p['stats'][11])is int and p['stats'][11]==58 and p['stats'][10]==p['hp'] and (owner['level'],fresh['world']['skill_points'])==(20,3),'Fixed living208 recall-only source and owner20/SP3')\n  elif self.map_id=='023':",1)
  s=s.replace("  result.prepared_active=False", "  require(not previous.recall_only,'Recall-only cannot start another growth cycle')\n  result.prepared_active=False\n  result.recall_only=False",1)
  s=s.replace("  require(stage in STAGES,'Closed root hook stage')", "  require(stage in STAGES,'Closed root hook stage')\n  require(not self.recall_only or stage in ('fresh','recall_eligibility','before_recall','recall_prewrite','recall','complete'),'Recall-only rejects non-recall stage')",1)
  s=s.replace("  raw,logical,es=self._raw(after,rows,events)","""  raw,logical,es=self._raw(after,rows,events)
  if self.recall_only:
   vitals=list(self.initial['world']['pets']['0:0']['stats'])
   for row in logical:
    if row['received_ms']<=self.initial['bridge_ms']:continue
    wire=bytes.fromhex(row['data'])
    if wire[0] in (0xbc,0xbd,0xb6,0xb8) and len(wire)>1 and wire[1]==0:
     require(wire[0]==0xbd and len(wire)==5 and wire[2] in (10,11),'Recall-only active208 changes require natural BD')
     index=wire[2];value=int.from_bytes(wire[3:],'little')
     require(vitals[index]<=value<=vitals[index+2],'Recall-only active208 vital decrease or overflow')
     vitals[index]=value""",1)
 elif name==names[2]:
  s=s.replace("prepared_active=False,map_id='003'):","prepared_active=False,map_id='003',recall_only=False):",1)
  s=s.replace("        self.map_id=map_id", "        require(type(recall_only)is bool and (not recall_only or prepared_active is True and map_id=='023'),'Recall-only requires prepared023')\n        self.recall_only=recall_only\n        self.map_id=map_id",1)
  s=s.replace('p.get("hp")==182', '(type(p.get("hp"))is int and 180<=p["hp"]<=182 if recall_only else p.get("hp")==182)',1)
  s=s.replace("        proof=motion.motion_proof(fresh", "        if recall_only:\n            require(type(p.get('level'))is int and p['level']==20 and type(p['stats'][11])is int and p['stats'][11]==58 and p['stats'][10]==p['hp'] and p['storage']==0 and p['slot']==0,'Fixed living208 recall-only source')\n        proof=motion.motion_proof(fresh",1)
  s=s.replace("        require(phase in PATHS", "        require(not self.recall_only or phase=='recall','Recall-only rejects non-recall registration')\n        require(phase in PATHS",1)
  s=s.replace("        require(stage in STAGES,'Closed growth callback stage')", "        require(stage in STAGES,'Closed growth callback stage')\n        require(not self.recall_only or stage in ('fresh','recall_eligibility','before_recall','recall_prewrite','recall','complete'),'Recall-only rejects non-recall stage')",1)
 (D/name).write_text(s);(D/(name+'.patch')).write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/tests/browser/'+name,tofile='b/tests/browser/'+name)))
print(json.dumps({n:hashlib.sha256((D/n).read_bytes()).hexdigest() for n in names}))
