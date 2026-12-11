from pathlib import Path
R=Path.cwd();s=(R/'var/t1782/growth_root.py').read_text().replace('t1782','t1785').replace('T1782','T1785').replace('var/t1781/reentry_assets.py','var/t1783/reentry_assets.py')
s=s.replace("\nROOT_REVIEWED=True",'\nROOT_REVIEWED=False').replace('max_seconds=180','max_seconds=360').replace('max_summon=0','max_summon=1').replace("'/api/pets/recall':1}","'/api/pets/recall':1,'/api/pets/summon':1}")
s=s.replace('slot2-recall-only023','slot2-recovery-only023').replace('slot2_recall_only023','slot2_recovery_only023').replace('strict991 saved entry then one normal existing208 recall only; no attack summon move or resync','strict993 six-pocket saved entry; one summon, at most240s passive naturalBD, one recall; no attack move or resync')
a=s.index('def predecessor_offline(s):');b=s.index('\ndef attest(',a)
s=s[:a]+'''def predecessor_offline(s):
 prior_reference();terminal=reference.fixed(reference.REFERENCE.files['report'])['terminal_state']
 require(all(reference.equal(s[k],terminal[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact normal close993/offline994; no intervening login')
 return s
''' +s[b:]
a=s.index("ENTRY_AFTER=");b=s.index('LOCAL_IDLE=',a);s=s[:a]+s[b:]
s=s.replace("prepared_active=True,map_id='023',recall_only=True", "prepared_active=False,map_id='023',recovery_only=True")
s=s.replace('<180000','<360000').replace('Whole recall-only180-second deadline','Whole recovery-only360-second deadline')
s=s.replace("require(path=='/api/pets/recall','Only normal recall business');kind='recall'", "require(path in ('/api/pets/summon','/api/pets/recall'),'Only normal summon/recall business');kind='summon'if path.endswith('/summon')else'recall'\n   if kind=='summon':require(cross.clock()['monotonic_ms']-self.report['clock_start']['monotonic_ms']<30000,'Initial summon within30seconds; reserve330seconds for observation/recall/cleanup')")
s=s.replace("<30000,'Recall must start within30seconds; reserve150seconds for response and owned cleanup'", "<300000,'Business within300seconds; reserve60seconds for response and owned cleanup'")
s=s.replace("self.assets=CurrentActiveEntry(s,self.rows());", "self.assets=route.Route023Assets(s,self.rows(),allow_terminal_interior=True);")
a=s.index('class CurrentActiveEntry:');b=s.index('def aligned_fresh',a);s=s[:a]+s[b:]
s=s.replace("set(s['world']['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}", "set(s['world']['pets'])=={f'1:{i}'for i in range(6)}")
s=s.replace('Only verified fresh active208 roster','Only verified fresh six-pocket roster')
s=s.replace("enabled=True,prepared_active=True,cycle_index=0,map_id='023',recall_only=True", "enabled=True,prepared_active=False,cycle_index=0,map_id='023',recovery_only=True")
s=s.replace("and (not result.get('summon'))", "and result.get('summon')")
s=s.replace("and not result.get('summon')", "and result.get('summon')")
s=s.replace('Exactly one normal recall with no attack or summon','Exactly one normal summon/recall with no attack')
s=s.replace('seconds=180','seconds=360').replace('==180','==360').replace('<=180000','<=360000')
s=s.replace('One strict fresh slot2/023 existing active208 entry; one normal recall only; zero attack/summon/move/gate/learn/allocation/cast/pickup/resync; preserve partial and normal owned close within180s','Strict fresh993 six-pocket save; one normal summon, at most240s zero-HTTP natural recovery, one normal recall; no attack/move/gate/learn/allocation/cast/pickup/resync; close within360s')
(R/'var/t1785/growth_root.py').write_text(s)
s=(R/'var/t1782/inspect_closure.py').read_text().replace('t1782','t1785').replace('|set(r.entry_after.EXTRA)','')
(R/'var/t1785/inspect_closure.py').write_text(s)
