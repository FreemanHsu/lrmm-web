from pathlib import Path
import hashlib
D=Path('var/t1738');original=Path('var/t1713/entry_after_fresh.py').read_text()
for stem,base,pin in [('entry_after_saved948','saved948_entry','pins948'),('entry_after_fresh','reentry_assets','pins')]:
 s=original;start=s.index('PINS=');end=s.index('for path,want in PINS.items():')
 pins={f'var/t1738/{n}':hashlib.sha256((D/n).read_bytes()).hexdigest()for n in (base+'.py',pin+'.json')}
 s=s[:start]+'PINS='+repr(pins)+'\n'+s[end:];s=s.replace("ROOT/'var/t1707/reentry_assets.py'",f"ROOT/'var/t1738/{base}.py'").replace('var/t1713/entry_after_fresh.py',f'var/t1738/{stem}.py').replace('fixed-current180','explicit saved-entry initial fields').replace('T1707','T1738')
 (D/(stem+'.py')).write_text(s)
