from pathlib import Path
import json
src=Path(__file__).with_name('public-fixtures.json');out=Path(__file__).with_name('ui-model-fixtures02.json')
r=json.loads(src.read_text());original=r['cases'];r['cases']=[dict(name=name,operations=operations) for name,operations in original.items()]
assert {v['name']:v['operations'] for v in r['cases']}==original
assert not out.exists();out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print('adapted',len(r['cases']),'cases',sum(len(v['operations']) for v in r['cases']),'unchanged real public snapshots')
