from pathlib import Path
R=Path.cwd();old=(R/'var/t1752/growth_root.py').read_text();s=old.replace('t1752','t1754').replace('T1752','T1754').replace("REFERENCE='var/t1751/reentry_assets.py'","REFERENCE='var/t1753/reentry_assets.py'").replace('Fixed957','Completed959').replace('fixed957','completed959')
s=s.replace('ROOT_REVIEWED=True # Root reviewed completed959 full bridge and unchanged business gates with original geometry recording.','ROOT_REVIEWED=False # Pending root completed-reference integration review.')
a=s.index('def predecessor_offline(s):');b=s.index('\ndef attest(',a)
s=s[:a]+'''def predecessor_offline(s):
 prior_reference();f=reference.REFERENCE.files;r=reference.fixed(f['report']);l=reference.fixed(f['lease']);t=r['terminal_state']
 require(l['status']=='released' and l['offline_epoch']==960 and l['report_sha256']==hashlib.sha256(reference.REFERENCE.fixed_bytes(f['report'])).hexdigest() and l['normal_close_verified']is True,'Accepted959 three complete growth cycles and released960 required')
 require(route.c.raw_equal(t['transport']['last_close'],dict(epoch=959,complete=True,roles=['login','manager','zone'])),'Actual original959 normal close')
 require(all(reference.equal(s[k],t[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact latest offline960 required; no implicit adoption')
 return s
''' + s[b:]
assert 'ROOT_REVIEWED=False' in s
(R/'var/t1754/growth_root.py').write_text(s)
s=(R/'var/t1752/inspect_closure.py').read_text().replace('t1752','t1754');(R/'var/t1754/inspect_closure.py').write_text(s)
