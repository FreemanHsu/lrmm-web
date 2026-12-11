from pathlib import Path
import difflib,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
names=['fireball_growth_once.py','fireball_growth_assets.py','fireball_growth_motion_ledger.py']
helper='''def _recall_source(p):
    """Closed recovery scope, not a battle health policy or save proof."""
    stats=p.get('stats')
    return (type(stats)is list and len(stats)==14 and all(type(v)is int and 0<=v<=65535 for v in stats)
        and all(type(p.get(k))is int for k in ('resource','variant','level','storage','slot','hp','max_hp'))
        and (p['resource'],p['variant'],p['storage'],p['slot'])==(208,0,0,0)
        and 20<=p['level']<=21 and p.get('stats_current')is True
        and 0<p['hp']==stats[10]<=p['max_hp']==stats[12] and 0<=stats[11]<=stats[13])


'''
manifest={}
for name in names:
 original=(R/'tests/browser'/name).read_text();(D/(name+'.before')).write_text(original);s=original
 marker='def fresh_scope(' if name.endswith('once.py') else 'class GrowthAssets:' if name.endswith('assets.py') else 'class MotionLedger:'
 s=s.replace(marker,helper+marker,1)
 if name.endswith('once.py'):
  s=s.replace("(type(pet['hp'])is int and 180<=pet['hp']<=182 if recall_only else pet['hp']==182) and pet['stats'][11]==58", "(_recall_source(pet) if recall_only else pet['hp']==182 and pet['stats'][11]==58)")
  s=s.replace("and pet['stats'][11]==pet['stats'][13],", "and (_recall_source(pet) if recall_only else pet['stats'][11]==pet['stats'][13]),")
  s=s.replace("type(pet['level'])is int and pet['level']==20 and type(pet['stats'][11])is int and pet['stats'][11]==58 and pet['stats'][10]==pet['hp']", "_recall_source(pet)")
 elif name.endswith('assets.py'):
  s=s.replace("(type(p['hp'])is int and 180<=p['hp']<=182 if recall_only else p['hp']==182) and p['stats'][11]==58", "(_recall_source(p) if recall_only else p['hp']==182 and p['stats'][11]==58)")
  s=s.replace("and p['stats'][11]==p['stats'][13],'Ordinary", "and (_recall_source(p) if recall_only else p['stats'][11]==p['stats'][13]),'Ordinary")
  s=s.replace("type(p['level'])is int and p['level']==20 and type(p['stats'][11])is int and p['stats'][11]==58 and p['stats'][10]==p['hp']", "_recall_source(p) and type(owner['level'])is int and type(fresh['world']['skill_points'])is int")
  old="    wire=bytes.fromhex(row['data'])\n    if wire[0] in (0xbc,0xbd,0xb6,0xb8)"
  new="""    wire=bytes.fromhex(row['data'])
    # Zero battle policy: no new progression, owner BC, owned hit or death,
    # even if a later frame would restore the final numerical values.
    require(wire[0] not in (0xb6,0xb8,0x46),'Recall-only forbids new XP/level/SP')
    require(wire[0]!=0xbc or len(wire)>1 and wire[1]==0,'Recall-only BC is bound to active0 recall only')
    if wire[0] in (0x7b,0x7c):
     hit=attack_event(wire,self.initial['world']['player']['entity_id'])
     require(hit['target'] not in ('0:'+str(self.initial['world']['player']['entity_id']),'3:'+str(self.initial['world']['player']['entity_id'])) or hit['damage']==0,'Recall-only owned damage stop')
    if wire[0]==0x6e:
     require(len(wire)==11,'Recall-only full state frame')
     identity=int.from_bytes(wire[1:3],'little')
     require(identity not in (self.initial['world']['player']['entity_id'],(3<<13)|self.initial['world']['player']['entity_id']) or wire[3]!=1,'Recall-only owned death stop')
    if wire[0] in (0xbc,0xbd,0xb6,0xb8)"""
  assert s.count(old)==1;s=s.replace(old,new)
  s=s.replace("  require(g.growth_health(reference,after,es)is None,'Historical health stop; no further business')", """  if self.recall_only:
   owner=after['world']['player']
   require(owner['hp']==owner['max_hp']==self.initial['world']['player']['max_hp'] and owner.get('status')!=1,'Recall-only owner remains full and alive')
  else:require(g.growth_health(reference,after,es)is None,'Historical health stop; no further business')""")
 else:
  s=s.replace('and p.get("level")==20 and p.get("variant")==0 and (type(p.get("hp"))is int and 180<=p["hp"]<=182 if recall_only else p.get("hp")==182) and p.get("stats",[])[11:12]==[58]', 'and p.get("variant")==0 and (_recall_source(p) if recall_only else p.get("level")==20 and p.get("hp")==182 and p.get("stats",[])[11:12]==[58])')
  s=s.replace("type(p.get('level'))is int and p['level']==20 and type(p['stats'][11])is int and p['stats'][11]==58 and p['stats'][10]==p['hp'] and p['storage']==0 and p['slot']==0", "_recall_source(p)")
  # Existing asset checkpoint rejects recall-only; the ledger must do so itself too.
  s=s.replace("require(isinstance(previous,cls),'Actual previous motion ledger required')", "require(isinstance(previous,cls),'Actual previous motion ledger required')\n        require(not previous.recall_only,'Recall-only cannot create a growth checkpoint')")
 assert s!=original
 compile(s,name,'exec');(D/name).write_text(s)
 (D/(name+'.patch')).write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='a/tests/browser/'+name,tofile='b/tests/browser/'+name)))
 manifest[name]={'before':hashlib.sha256(original.encode()).hexdigest(),'candidate':hashlib.sha256(s.encode()).hexdigest()}
(D/'candidate-sha256.json').write_text(json.dumps(manifest,indent=2)+'\n')
